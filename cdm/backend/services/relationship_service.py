"""Ranks members by their ties to a set of bills, straight from the source records."""

from __future__ import annotations

from collections import Counter, defaultdict

from elasticsearch import Elasticsearch
from pydantic import BaseModel, ConfigDict, Field

from cdm.backend.services.bill_scope_resolver import (
    BillScopeResolver,
    RelationshipQuery,
    ResolvedScope,
)
from cdm.backend.services.member_service import MemberService
from cdm.config.query_reads import QueryReadConfig
from cdm.contracts.api import MemberSummary
from cdm.contracts.relationships import (
    CongressRange,
    LinkRole,
    RankedMember,
    RankedMembersResponse,
    RelationshipQuestion,
    RelationshipRecord,
    RelationshipRecordsResponse,
)
from cdm.graph.models import PartyGroup
from cdm.ingest.vote_classes import VoteClass
from cdm.ingest.voteview import FIRST_CONGRESS, Chamber
from cdm.store.bill_scope import BillReadScope
from cdm.store.client import IncompleteSearchError, SearchCompletion
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject

# More than all members since 1973.
MEMBER_BUCKETS = 10_000
VOTE_CLASS_FIELD = "vote_class"


class RelationshipSource(BaseModel):
    """Where one question finds its bills, members, dates and chambers."""

    model_config = ConfigDict(frozen=True)

    question: RelationshipQuestion
    resource: str
    bill_field: str
    date_field: str
    roles: dict[LinkRole, str]
    chamber_field: str
    chambers: dict[Chamber, tuple[str, ...]]
    fields: tuple[str, ...]
    counts_bills: bool = False

    def filters(self, scope: ResolvedScope, query: RelationshipQuery) -> list[JsonObject]:
        filters: list[JsonObject] = [{"terms": {self.bill_field: scope.bill_ids}}]
        if self.question is RelationshipQuestion.SPONSORS:
            filters.append(BillReadScope.query())
        if query.chamber is not None:
            filters.append(
                {"terms": {self.chamber_field: list(self.chambers[query.chamber])}}
            )
        dates: JsonObject = {
            bound: day.isoformat()
            for bound, day in (("gte", query.start_date), ("lte", query.end_date))
            if day is not None
        }
        if dates:
            filters.append({"range": {self.date_field: dates}})
        return filters


SPONSORS = RelationshipSource(
    question=RelationshipQuestion.SPONSORS, resource="bill",
    bill_field="id", date_field="introduced_date",
    roles={
        LinkRole.SPONSORED: "sponsor_bioguide_ids",
        LinkRole.COSPONSORED: "cosponsor_bioguide_ids",
    },
    chamber_field="origin_chamber",
    chambers={Chamber.HOUSE: ("House",), Chamber.SENATE: ("Senate",)},
    fields=("id", "title", "congress", "introduced_date", "latest_action.text"),
)
VOTERS = RelationshipSource(
    question=RelationshipQuestion.VOTERS, resource="rollcall",
    bill_field="legislation_id", date_field="date",
    roles={
        LinkRole.YEA: "yea_ids", LinkRole.NAY: "nay_ids",
        LinkRole.PRESENT: "present_ids", LinkRole.NOT_VOTING: "not_voting_ids",
    },
    chamber_field="chamber",
    chambers={chamber: (chamber.value,) for chamber in Chamber},
    fields=("id", "question", "congress", "date", "legislation_id", "vote_class", "result"),
)
AMENDERS = RelationshipSource(
    question=RelationshipQuestion.AMENDERS, resource="amendment",
    bill_field="amended_bill_id", date_field="submitted_date",
    roles={LinkRole.AMENDED: "sponsor_bioguide_ids"},
    chamber_field="amendment_type",
    chambers={Chamber.HOUSE: ("HAMDT",), Chamber.SENATE: ("SAMDT", "SUAMDT")},
    fields=("id", "type", "number", "purpose", "description", "congress", "submitted_date", "amended_bill_id", "latest_action.text"),
    counts_bills=True,
)


class _Value(BaseModel):
    value: float | None = None


class _MemberBucket(BaseModel):
    key: str
    doc_count: int
    bills: _Value | None = None


class _MemberBuckets(BaseModel):
    buckets: list[_MemberBucket]
    sum_other_doc_count: int
    doc_count_error_upper_bound: int


class _Missing(BaseModel):
    doc_count: int


class _Counted(BaseModel):
    model_config = ConfigDict(extra="allow")

    doc_count: int
    first: _Value
    last: _Value
    without_member: _Missing

    def role(self, role: LinkRole) -> list[_MemberBucket]:
        found = _MemberBuckets.model_validate((self.model_extra or {})[role.value])
        if found.sum_other_doc_count or found.doc_count_error_upper_bound:
            raise IncompleteSearchError("Member counts are incomplete")
        return found.buckets

    @property
    def congresses(self) -> CongressRange | None:
        if self.first.value is None or self.last.value is None:
            return None
        return CongressRange(first=int(self.first.value), last=int(self.last.value))


class _ClassBucket(BaseModel):
    key: VoteClass
    doc_count: int


class _ClassBuckets(BaseModel):
    buckets: list[_ClassBucket] = Field(default_factory=list)


class _Totals(BaseModel):
    counted: _Counted
    classes: _ClassBuckets | None = None


class _ActionText(BaseModel):
    text: str | None = None


class StoredRecord(BaseModel):
    id: str
    congress: int | None = None
    title: str | None = None
    question: str | None = None
    purpose: str | None = None
    description: str | None = None
    type: str | None = None
    number: str | int | None = None
    introduced_date: str | None = None
    submitted_date: str | None = None
    date: str | None = None
    legislation_id: str | None = None
    amended_bill_id: str | None = None
    vote_class: VoteClass | None = None
    result: str | None = None
    latest_action: _ActionText | None = None

    def to_record(self, question: RelationshipQuestion) -> RelationshipRecord:
        action = self.latest_action.text if self.latest_action else None
        day = self.date or self.submitted_date or self.introduced_date
        return RelationshipRecord(
            id=self.id,
            title=self.title or self.question or self.purpose or self.description
            or " ".join(str(part) for part in (self.type, self.number) if part)
            or self.id,
            congress=self.congress,
            date=day[:10] if day else None,
            bill_id=self.id if question is RelationshipQuestion.SPONSORS
            else self.legislation_id or self.amended_bill_id,
            vote_class=self.vote_class,
            outcome=self.result or action,
        )


class MemberPartyLookup:
    """The current party of every stored member."""

    _MEMBER = "bioguide_id"
    _PARTY = "party_name"

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client

    def members_of(self, parties: set[PartyGroup]) -> set[str]:
        response = self._client.search(
            index=read_alias("member"), size=MEMBER_BUCKETS,
            source=False, docvalue_fields=[{"field": self._MEMBER}, {"field": self._PARTY}],
            query={"exists": {"field": self._MEMBER}},
        )
        SearchCompletion.model_validate(response.body).require_complete()
        return {
            str(hit["fields"][self._MEMBER][0])
            for hit in response["hits"]["hits"]
            if PartyGroup.of(str(hit["fields"].get(self._PARTY, [""])[0])) in parties
        }


class RelationshipService:
    def __init__(
        self,
        client: Elasticsearch,
        scopes: BillScopeResolver,
        members: MemberService,
        parties: MemberPartyLookup,
        reads: QueryReadConfig,
    ) -> None:
        self._client = client
        self._scopes = scopes
        self._members = members
        self._parties = parties
        self._reads = reads

    def rank(
        self,
        source: RelationshipSource,
        query: RelationshipQuery,
        ranked_by: LinkRole,
        *,
        parties: set[PartyGroup],
        limit: int,
        vote_class: VoteClass | None = None,
    ) -> RankedMembersResponse:
        scope = self._scopes.resolve(query)
        totals = self._totals(source, source.filters(scope, query), vote_class)
        counts: dict[str, Counter[LinkRole]] = defaultdict(Counter)
        bills: dict[str, int] = {}
        for role in source.roles:
            for bucket in totals.counted.role(role):
                counts[bucket.key][role] = bucket.doc_count
                if bucket.bills is not None:
                    bills[bucket.key] = int(bucket.bills.value or 0)
        if parties:
            allowed = self._parties.members_of(parties)
            counts = {key: found for key, found in counts.items() if key in allowed}
        ranked = sorted(
            counts,
            key=lambda key: (-counts[key][ranked_by], -counts[key].total(), key),
        )
        summaries = self._members.get_summaries(ranked[:limit])
        return RankedMembersResponse(
            question=source.question,
            scope=scope.scope,
            ranked_by=ranked_by,
            records=totals.counted.doc_count,
            records_without_member=totals.counted.without_member.doc_count,
            congresses=totals.counted.congresses,
            votes_by_class={
                bucket.key: bucket.doc_count for bucket in totals.classes.buckets
            } if totals.classes else None,
            first_vote_congress=FIRST_CONGRESS
            if source.question is RelationshipQuestion.VOTERS else None,
            first_amendment_congress=self._reads.first_amendment_congress
            if source.question is RelationshipQuestion.AMENDERS else None,
            total_members=len(ranked),
            members=[
                RankedMember(
                    member=summaries.get(key) or self._unknown(key),
                    counts={role: counts[key][role] for role in source.roles},
                    bills=bills.get(key),
                )
                for key in ranked[:limit]
            ],
        )

    def records(
        self,
        source: RelationshipSource,
        query: RelationshipQuery,
        bioguide_id: str,
        role: LinkRole,
        *,
        page: int,
        limit: int,
        vote_class: VoteClass | None = None,
    ) -> RelationshipRecordsResponse:
        offset = self._reads.offset(page, limit)
        scope = self._scopes.resolve(query)
        filters = [
            *source.filters(scope, query),
            {"term": {source.roles[role]: bioguide_id}},
            *self._class_filter(vote_class),
        ]
        response = self._client.search(
            index=read_alias(source.resource), size=limit, from_=offset,
            track_total_hits=True, allow_partial_search_results=False,
            query={"bool": {"filter": filters}},
            sort=[{source.date_field: {"order": "desc"}}, {"id": {"order": "asc"}}],
            source_includes=list(source.fields),
        )
        SearchCompletion.model_validate(response.body).require_complete()
        return RelationshipRecordsResponse(
            question=source.question,
            scope=scope.scope,
            bioguide_id=bioguide_id,
            member=self._members.get_summaries([bioguide_id]).get(bioguide_id)
            or self._unknown(bioguide_id),
            role=role,
            total=response["hits"]["total"]["value"],
            page=page,
            limit=limit,
            max_result_window=self._reads.max_result_window,
            records=[
                StoredRecord.model_validate(hit["_source"]).to_record(source.question)
                for hit in response["hits"]["hits"]
            ],
        )

    def _totals(
        self,
        source: RelationshipSource,
        filters: list[JsonObject],
        vote_class: VoteClass | None,
    ) -> _Totals:
        distinct_bills: JsonObject = (
            {"aggs": {"bills": {"cardinality": {"field": source.bill_field}}}}
            if source.counts_bills else {}
        )
        members: JsonObject = {
            role.value: {
                "terms": {"field": field, "size": MEMBER_BUCKETS}, **distinct_bills,
            }
            for role, field in source.roles.items()
        }
        has_member: list[JsonObject] = [
            {"exists": {"field": field}} for field in source.roles.values()
        ]
        aggregations: dict[str, JsonObject] = {
            "counted": {
                "filter": {"bool": {"filter": self._class_filter(vote_class)}},
                "aggs": {
                    **members,
                    "first": {"min": {"field": "congress"}},
                    "last": {"max": {"field": "congress"}},
                    "without_member": {"filter": {"bool": {"must_not": has_member}}},
                },
            }
        }
        if source.question is RelationshipQuestion.VOTERS:
            aggregations["classes"] = {
                "terms": {"field": VOTE_CLASS_FIELD, "size": len(VoteClass)}
            }
        response = self._client.search(
            index=read_alias(source.resource), size=0,
            allow_partial_search_results=False,
            query={"bool": {"filter": filters}}, aggs=aggregations,
        )
        SearchCompletion.model_validate(response.body).require_complete()
        return _Totals.model_validate(response["aggregations"])

    @staticmethod
    def _class_filter(vote_class: VoteClass | None) -> list[JsonObject]:
        return [{"term": {VOTE_CLASS_FIELD: vote_class.value}}] if vote_class else []

    @staticmethod
    def _unknown(bioguide_id: str) -> MemberSummary:
        return MemberSummary(
            bioguide_id=bioguide_id, display_name=bioguide_id,
            party="Unknown", state="Unknown",
        )
