"""The one way in which bills are searched, filtered and ordered."""

from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar

from cdm.backend.services.bill_scope_resolver import (
    BillScopeResolver,
    RelationshipQuery,
)
from cdm.backend.services.bill_vote_index import BillVoteIndex
from cdm.backend.services.committee_service import CommitteeService
from cdm.backend.services.member_subject_overlay import SUBJECT_FIELD, SUBJECTS_PATH
from cdm.config.query_reads import QueryReadConfig
from cdm.contracts.bill_filters import BillFilters, BillSort
from cdm.contracts.queries import QueryReadError
from cdm.graph.models import PartyGroup
from cdm.store.bill_search import BillFinder, BillHits
from cdm.utils.json_types import JsonObject


class BillFilterCompiler:
    """Turns filters into Elasticsearch queries that must all match."""

    _PARTY: ClassVar[str] = "sponsors.party"
    _PARTY_CODES: ClassVar[dict[PartyGroup, str]] = {
        PartyGroup.DEMOCRATIC: "D", PartyGroup.REPUBLICAN: "R",
    }

    def __init__(self, votes: BillVoteIndex, scopes: BillScopeResolver) -> None:
        self._votes = votes
        self._scopes = scopes

    def compile(self, filters: BillFilters) -> list[JsonObject]:
        terms = {
            "congress": filters.congress,
            "origin_chamber": filters.chamber,
            "sponsor_bioguide_ids": filters.sponsor,
            "policy_area.name": filters.policy_area,
        }
        compiled: list[JsonObject] = [
            {"term": {field: value}} for field, value in terms.items() if value is not None
        ]
        if filters.bill_type:
            # Sources differ in case.
            kind = filters.bill_type.value
            compiled.append({"terms": {"type": [kind, kind.upper()]}})
        if filters.party:
            compiled.append(self._party(filters.party))
        if filters.committee:
            compiled.append(CommitteeService.referred_to(filters.committee))
        if filters.subject:
            compiled.append(self._subject(filters.subject))
        if filters.introduced_from or filters.introduced_to:
            compiled.append(self._introduced(filters))
        if filters.enacted is not None:
            compiled.append(self._enacted(filters.enacted))
        return [*compiled, *self._listed(filters)]

    def _listed(self, filters: BillFilters) -> list[JsonObject]:
        """Filters whose bills are recorded in another index."""
        scopes = [
            RelationshipQuery(topic=filters.topic, congress=filters.congress)
            if filters.topic is not None else None,
            RelationshipQuery(metasubject=filters.metasubject, congress=filters.congress)
            if filters.metasubject is not None else None,
        ]
        listed = [self._scopes.resolve(scope).bill_ids for scope in scopes if scope]
        if filters.has_votes:
            listed.append(self._votes.bill_ids(filters.congress))
        return [{"terms": {"id": bill_ids}} for bill_ids in listed]

    @classmethod
    def _party(cls, party: PartyGroup) -> JsonObject:
        code = cls._PARTY_CODES.get(party)
        if code is not None:
            return {"term": {cls._PARTY: code}}
        return {
            "bool": {
                "filter": [{"exists": {"field": cls._PARTY}}],
                "must_not": [{"terms": {cls._PARTY: list(cls._PARTY_CODES.values())}}],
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
        words = (text or "").strip()
        if words:
            self._reads.text(words, "query")
            order = sort or BillSort.RELEVANCE
        elif sort is BillSort.RELEVANCE:
            raise QueryReadError("Sorting by relevance needs search text.", "sort")
        else:
            order = sort or BillSort.UPDATED
        compiled = self._compiler.compile(filters)
        if words:
            return self._finder.find(words, fields, limit, offset, compiled, order)
        return self._finder.browse(fields, limit, offset, compiled, order)
