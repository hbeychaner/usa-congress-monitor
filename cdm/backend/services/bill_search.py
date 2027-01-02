"""The one way in which bills are searched, filtered and ordered."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import ClassVar

from cdm.backend.services.bill_scope_resolver import (
    BillScopeResolver,
    RelationshipQuery,
)
from cdm.backend.services.bill_vote_index import BillVoteIndex
from cdm.backend.services.committee_service import CommitteeService
from cdm.backend.services.member_subject_overlay import SUBJECT_FIELD, SUBJECTS_PATH
from cdm.config.query_reads import QueryReadConfig
from cdm.contracts.bill_filters import BillFilterName, BillFilters, BillSort
from cdm.contracts.queries import QueryReadError
from cdm.graph.models import PartyGroup
from cdm.store.bill_scan import BillCursor, OrderedBillQuery
from cdm.store.bill_search import BillFinder, BillHits
from cdm.utils.json_types import JsonObject


class BillFilterCompiler:
    """Turns filters into Elasticsearch queries that must all match."""

    PARTY_FIELD: ClassVar[str] = "sponsors.party"
    _PARTY_CODES: ClassVar[dict[PartyGroup, str]] = {
        PartyGroup.DEMOCRATIC: "D", PartyGroup.REPUBLICAN: "R",
    }

    def __init__(self, votes: BillVoteIndex, scopes: BillScopeResolver) -> None:
        self._votes = votes
        self._scopes = scopes

    def compile(self, filters: BillFilters) -> list[JsonObject]:
        return list(self.by_filter(filters).values())

    def by_filter(self, filters: BillFilters) -> dict[BillFilterName, JsonObject]:
        """One query per given filter; those of `_listed` hold only bills of the Congress."""
        terms = {
            BillFilterName.CONGRESS: ("congress", filters.congress),
            BillFilterName.CHAMBER: ("origin_chamber", filters.chamber),
            BillFilterName.SPONSOR: ("sponsor_bioguide_ids", filters.sponsor),
            BillFilterName.POLICY_AREA: ("policy_area.name", filters.policy_area),
        }
        compiled: dict[BillFilterName, JsonObject] = {
            name: {"term": {field: value}}
            for name, (field, value) in terms.items() if value is not None
        }
        if filters.bill_type:
            # Sources differ in case.
            kind = filters.bill_type.value
            compiled[BillFilterName.BILL_TYPE] = {"terms": {"type": [kind, kind.upper()]}}
        if filters.party:
            compiled[BillFilterName.PARTY] = self.party(filters.party)
        if filters.committee:
            compiled[BillFilterName.COMMITTEE] = CommitteeService.referred_to(filters.committee)
        if filters.subject:
            compiled[BillFilterName.SUBJECT] = self._subject(filters.subject)
        if filters.introduced_from or filters.introduced_to:
            compiled[BillFilterName.INTRODUCED] = self._introduced(filters)
        if filters.enacted is not None:
            compiled[BillFilterName.ENACTED] = self._enacted(filters.enacted)
        for name, bill_ids in self._listed(filters):
            compiled[name] = {"terms": {"id": bill_ids}}
        return compiled

    def _listed(self, filters: BillFilters) -> Iterator[tuple[BillFilterName, list[str]]]:
        """Filters whose bills are recorded in another index."""
        if filters.topic is not None:
            topic = RelationshipQuery(topic=filters.topic, congress=filters.congress)
            yield BillFilterName.TOPIC, self._scopes.resolve(topic).bill_ids
        if filters.metasubject is not None:
            group = RelationshipQuery(
                metasubject=filters.metasubject, congress=filters.congress
            )
            yield BillFilterName.METASUBJECT, self._scopes.resolve(group).bill_ids
        if filters.has_votes:
            yield BillFilterName.HAS_VOTES, self._votes.bill_ids(filters.congress)

    @classmethod
    def party(cls, party: PartyGroup) -> JsonObject:
        code = cls._PARTY_CODES.get(party)
        if code is not None:
            return {"term": {cls.PARTY_FIELD: code}}
        return {
            "bool": {
                "filter": [{"exists": {"field": cls.PARTY_FIELD}}],
                "must_not": [{"terms": {cls.PARTY_FIELD: list(cls._PARTY_CODES.values())}}],
            }
        }

    @staticmethod
    def _subject(subject: str) -> JsonObject:
        return {
            "bool": {
                "should": [
                    {
                        "nested": {
                            "path": SUBJECTS_PATH,
                            "query": {"term": {SUBJECT_FIELD: subject}},
                        }
                    },
                    {"term": {"policy_area.name": subject}},
                ],
                "minimum_should_match": 1,
            }
        }

    @staticmethod
    def _introduced(filters: BillFilters) -> JsonObject:
        bounds = {"gte": filters.introduced_from, "lte": filters.introduced_to}
        return {
            "range": {
                "introduced_date": {
                    name: day.isoformat() for name, day in bounds.items() if day
                }
            }
        }

    @staticmethod
    def _enacted(enacted: bool) -> JsonObject:
        law: JsonObject = {
            "nested": {"path": "laws", "query": {"exists": {"field": "laws.number"}}}
        }
        return law if enacted else {"bool": {"must_not": [law]}}


class BillSearch:
    """Gives every caller the same bills in the same order for the same request."""

    def __init__(
        self, finder: BillFinder, compiler: BillFilterCompiler, reads: QueryReadConfig
    ) -> None:
        self._finder = finder
        self._compiler = compiler
        self._reads = reads

    def run(
        self,
        text: str | None,
        filters: BillFilters,
        sort: BillSort | None,
        fields: Sequence[str],
        *,
        page: int,
        limit: int,
    ) -> BillHits:
        offset = self._reads.offset(page, limit)
        words, order = self._checked(text, sort)
        compiled = self._compiler.compile(filters)
        if words:
            return self._finder.find(words, fields, limit, offset, compiled, order)
        return self._finder.browse(fields, limit, offset, compiled, order)

    def complete(
        self, text: str | None, filters: BillFilters, sort: BillSort | None,
        cursor: BillCursor | None = None,
    ) -> OrderedBillQuery:
        """The same bills in the same order as `run`, for reading all of them."""
        words, order = self._checked(text, sort)
        near = cursor.near_matches if cursor else bool(words) and self._finder.near_matches(words)
        request = self._finder.request(words, self._compiler.compile(filters), order, near)
        return OrderedBillQuery.model_validate({**request, "near_matches": near})

    def _checked(self, text: str | None, sort: BillSort | None) -> tuple[str, BillSort]:
        words = (text or "").strip()
        if words:
            self._reads.text(words, "query")
            return words, sort or BillSort.RELEVANCE
        if sort is BillSort.RELEVANCE:
            raise QueryReadError("Sorting by relevance needs search text.", "sort")
        return words, sort or BillSort.UPDATED
