"""The roll calls and bills behind the ties between two members."""

from __future__ import annotations

from typing import ClassVar

from elasticsearch import Elasticsearch
from pydantic import BaseModel, Field

from cdm.backend.errors import AnalysisNotBuiltError, EntityNotFoundError
from cdm.backend.services.member_service import MemberService
from cdm.backend.services.relationship_service import (
    SPONSORS,
    VOTERS,
    RelationshipSource,
    StoredRecord,
)
from cdm.config.query_reads import QueryReadConfig
from cdm.contracts.relationships import (
    CongressRange,
    LinkRole,
    MemberTie,
    MemberTieResponse,
    TieRecord,
)
from cdm.graph.models import Signal
from cdm.graph.store import GraphStore
from cdm.store.bill_scope import BillReadScope
from cdm.store.client import SearchCompletion
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject


class TieRule(BaseModel):
    """Which pairs of roles, of the member and of the other, form a tie."""

    signal: Signal
    source: RelationshipSource
    roles: tuple[tuple[LinkRole, LinkRole], ...]

    def clauses(self, member: str, other: str) -> list[JsonObject]:
        fields = self.source.roles
        return [
            {
                "bool": {
                    "filter": [{"term": {fields[mine]: member}}, {"term": {fields[theirs]: other}}],
                    # As in the graph, a sponsor is not also counted as a cosponsor.
                    "must_not": [
                        {"term": {fields[LinkRole.SPONSORED]: name}}
                        for role, name in ((mine, member), (theirs, other))
                        if role is LinkRole.COSPONSORED
                    ],
                    "_name": str(number),
                }
            }
            for number, (mine, theirs) in enumerate(self.roles)
        ]


class _TieHit(BaseModel):
    source: StoredRecord = Field(alias="_source")
    matched_queries: list[str]


class _Total(BaseModel):
    value: int


class _TieHits(BaseModel):
    total: _Total
    hits: list[_TieHit]


class MemberTieService:
    """Counts the same records as the published graph, for the Congresses it covers."""

    _RULES: ClassVar[dict[MemberTie, TieRule]] = {
        MemberTie.AGREED: TieRule(
            signal=Signal.VOTING, source=VOTERS,
            roles=((LinkRole.YEA, LinkRole.YEA), (LinkRole.NAY, LinkRole.NAY)),
        ),
        MemberTie.OPPOSED: TieRule(
            signal=Signal.VOTING, source=VOTERS,
            roles=((LinkRole.YEA, LinkRole.NAY), (LinkRole.NAY, LinkRole.YEA)),
        ),
        MemberTie.SPONSORED: TieRule(
            signal=Signal.COLLABORATION, source=SPONSORS,
            roles=((LinkRole.SPONSORED, LinkRole.COSPONSORED),),
        ),
        MemberTie.COSPONSORED: TieRule(
            signal=Signal.COLLABORATION, source=SPONSORS,
            roles=((LinkRole.COSPONSORED, LinkRole.SPONSORED),),
        ),
    }

    def __init__(
        self, client: Elasticsearch, graph: GraphStore, members: MemberService,
        reads: QueryReadConfig,
    ) -> None:
        self._client = client
        self._graph = graph
        self._members = members
        self._reads = reads

    def records(
        self, bioguide_id: str, other_id: str, tie: MemberTie, *, page: int, limit: int
    ) -> MemberTieResponse:
        offset = self._reads.offset(page, limit)
        rule = self._RULES[tie]
        members = self._members.get_summaries([bioguide_id, other_id])
        for key in (bioguide_id, other_id):
            if key not in members:
                raise EntityNotFoundError(f"Member not found: {key}")
        pointer = self._graph.active_pointer(rule.signal)
        if pointer is None:
            raise AnalysisNotBuiltError("Ties between members have not been computed yet.")
        source = rule.source
        filters: list[JsonObject] = [
            {
                "bool": {
                    "should": rule.clauses(bioguide_id, other_id), "minimum_should_match": 1,
                }
            }
        ]
        if source is SPONSORS:
            filters.append(BillReadScope.query())
        if pointer.congresses:
            filters.append({"terms": {"congress": pointer.congresses}})
        response = self._client.search(
            index=read_alias(source.resource), size=limit, from_=offset,
            track_total_hits=True, allow_partial_search_results=False,
            query={"bool": {"filter": filters}},
            sort=[{source.date_field: {"order": "desc"}}, {"id": {"order": "asc"}}],
            source_includes=list(source.fields),
        )
        SearchCompletion.model_validate(response.body).require_complete()
        found = _TieHits.model_validate(response.body["hits"])
        return MemberTieResponse(
            member=members[bioguide_id], other=members[other_id], tie=tie,
            congresses=CongressRange.of(pointer.congresses),
            total=found.total.value, page=page, limit=limit,
            max_result_window=self._reads.max_result_window,
            records=[self._record(hit, rule) for hit in found.hits],
        )

    @staticmethod
    def _record(hit: _TieHit, rule: TieRule) -> TieRecord:
        mine, theirs = rule.roles[int(hit.matched_queries[0])]
        record = hit.source.to_record(rule.source.question)
        return TieRecord(**record.model_dump(), member_role=mine, other_role=theirs)
