"""Elasticsearch-backed bill listing and detail services."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import batched
from typing import Any

from elasticsearch import Elasticsearch, NotFoundError
from pydantic import TypeAdapter

from cdm.backend.errors import EntityNotFoundError
from cdm.backend.services.bill_search import BillSearch
from cdm.backend.services.bill_vote_index import BillVoteIndex
from cdm.config.query_reads import QueryReadConfig
from cdm.contracts.api import (
    BillDetail,
    BillDetailResponse,
    BillScanResponse,
    BillsResponse,
    BillSummary,
)
from cdm.contracts.bill_filters import BillListQuery, BillScanQuery
from cdm.contracts.hydration import HydrationAssessment
from cdm.store.bill_scan import BillCursor, BillScan
from cdm.store.bill_scope import BillReadScope
from cdm.store.bill_search import BillHit
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject


class BillService:
    """Bill listing and detail lookups."""

    def __init__(
        self,
        client: Elasticsearch,
        search: BillSearch,
        vote_index: BillVoteIndex,
        reads: QueryReadConfig,
        scan: BillScan,
    ) -> None:
        self._scan = scan
        self._client = client
        self._search = search
        self._vote_index = vote_index
        self._reads = reads

    def list_bills(self, query: BillListQuery) -> BillsResponse:
        """Return one page of the bills that match the text and the filters."""
        found = self._search.run(
            query.query, query, query.sort, self._reads.bill_fields,
            page=query.page, limit=query.limit,
        )
        return BillsResponse(
            bills=self._summaries(found.hits),
            total=found.total.value,
            page=query.page,
            limit=query.limit,
            max_result_window=self._reads.max_result_window,
        )

    def scan(self, query: BillScanQuery) -> BillScanResponse:
        """Return the next bills of a search that is read in full."""
        cursor = BillCursor.decode(query.cursor) if query.cursor else None
        page = self._scan.page(
            self._search.complete(query.query, query, query.sort, cursor),
            self._reads.bill_fields, query.limit, cursor,
        )
        return BillScanResponse(
            bills=self._summaries(page.hits),
            total=page.total,
            next_cursor=page.next.encode() if page.next else None,
        )

    def get(self, bill_id: str) -> BillDetailResponse:
        """Return one bill document from the read alias."""
        normalized_id = bill_id.strip()
        try:
            response = self._client.get(index=read_alias("bill"), id=normalized_id)
        except NotFoundError as exc:
            if isinstance(exc.body, dict) and exc.body.get("found") is False:
                raise EntityNotFoundError(f"Bill not found: {normalized_id}") from exc
            raise
        source: dict[str, Any] = TypeAdapter(JsonObject).validate_python(
            response.get("_source", {})
        )
        if not BillReadScope.contains(source, normalized_id):
            raise EntityNotFoundError(f"Bill not found: {normalized_id}")

        policy_area = source.get("policy_area")
        if isinstance(policy_area, dict):
            policy_area = policy_area.get("name")

        actions = self._dict_list(source, "actions")
        actions.sort(key=lambda item: str(item.get("action_date") or ""), reverse=True)
        return BillDetailResponse(
            bill=BillDetail(
                bill_id=str(source.get("id") or normalized_id),
                title=str(source.get("title") or normalized_id),
                congress=source.get("congress"),
                bill_type=source.get("type"),
                number=str(source["number"])
                if source.get("number") is not None
                else None,
                origin_chamber=source.get("origin_chamber"),
                origin_chamber_code=source.get("origin_chamber_code"),
                introduced_date=source.get("introduced_date"),
                update_date=source.get("update_date"),
                update_date_including_text=source.get("update_date_including_text"),
                latest_action=source.get("latest_action"),
                policy_area=policy_area,
                sponsors=self._dict_list(source, "sponsors"),
                cosponsors=self._dict_list(source, "cosponsors"),
                actions=actions,
                summaries=self._dict_list(source, "summaries"),
                titles=self._dict_list(source, "titles"),
                text_versions=self._dict_list(source, "text_versions"),
                committees=self._dict_list(source, "committees"),
                related_bills=self._dict_list(source, "related_bills"),
                subjects=source.get("subjects")
                if isinstance(source.get("subjects"), dict)
                else None,
                laws=self._dict_list(source, "laws"),
                constitutional_authority_statement_text=source.get(
                    "constitutional_authority_statement_text"
                ),
                full_text=source.get("full_text"),
                full_text_version_code=source.get("full_text_version_code"),
                relationship_counts=self._relationship_counts(source),
                hydration=HydrationAssessment.from_record(source),
            )
        )

    def _summaries(self, hits: Sequence[BillHit]) -> list[BillSummary]:
        bills = [self._summary(hit) for hit in hits]
        vote_counts: dict[str, int] = {}
        for part in batched(bills, self._reads.max_page_size):
            vote_counts |= self._vote_index.counts([bill.bill_id for bill in part])
        for bill in bills:
            bill.vote_count = vote_counts.get(bill.bill_id, 0)
        return bills

    @staticmethod
    def _summary(hit: BillHit) -> BillSummary:
        source = hit.source
        return BillSummary(
            bill_id=hit.id,
            title=str(source.get("title") or hit.id),
            congress=source.get("congress"),
            bill_type=str(source.get("type") or "").upper() or None,
            number=str(source["number"]) if source.get("number") is not None else None,
            chamber=source.get("origin_chamber"),
            introduced_date=source.get("introduced_date"),
            latest_action_date=(source.get("latest_action") or {}).get("action_date"),
            updated_at=source.get("update_date"),
        )

    def _relationship_counts(self, source: dict[str, Any]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for field in self._reads.bill_relationship_fields:
            value = source.get(field)
            if isinstance(value, dict) and value.get("count") is not None:
                counts[field] = int(value["count"])
            elif isinstance(value, list):
                counts[field] = len(value)
        return counts

    @staticmethod
    def _dict_list(source: dict[str, Any], field: str) -> list[dict[str, Any]]:
        value = source.get(field)
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, dict)]
