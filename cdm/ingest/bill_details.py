"""Fetches single details, such as committees, for bills that lack only those."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from itertools import batched
from typing import ClassVar

import requests
from elasticsearch import Elasticsearch
from pydantic import BaseModel, Field

from cdm.contracts.hydration import (
    BillDetailClient,
    BillDetailFetcher,
    BillDetailKind,
    DetailEvidence,
    DetailState,
    HydrationStatus,
)
from cdm.ingest.archive import LatestRecordArchive
from cdm.ingest.source_contract import SourceName
from cdm.models.bills import CommitteeMetadata, Subjects
from cdm.store.bill_scope import BillReadScope
from cdm.store.bill_writer import BillWriter
from cdm.store.indexer import checked_kinds
from cdm.store.opensearch import read_alias, resource_target, write_alias
from cdm.utils.json_types import JsonObject
from cdm.utils.logger import get_logger

logger = get_logger(__name__)


class _IdFields(BaseModel):
    id: list[str]


class _IdHit(BaseModel):
    fields: _IdFields
    sort: list[int | str]


class _StoredChecks(BaseModel):
    checked_details: list[BillDetailKind] = Field(default_factory=list)


class _StoredBill(BaseModel):
    id: str = Field(alias="_id")
    found: bool = False
    source: _StoredChecks = Field(default_factory=_StoredChecks, alias="_source")


class MissingDetailReader:
    """Finds bills whose details were requested before, but not all received."""

    # These are the details that earlier imports stored as a count and a link.
    KINDS: ClassVar[tuple[BillDetailKind, ...]] = (
        BillDetailKind.COMMITTEES, BillDetailKind.SUBJECTS,
    )

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client

    def before(self, congress: int, page_size: int) -> Iterator[list[str]]:
        """Pages of bills of Congresses earlier than *congress*, newest first."""
        query = {
            "bool": {
                "filter": [
                    BillReadScope.query(),
                    {"range": {"congress": {"lt": congress}}},
                ],
                "must_not": [
                    # Official bill files always hold every detail.
                    {"term": {"source_metadata.source": SourceName.BILLSTATUS.value}},
                    # Bills known only from a list get all their details at once.
                    {"term": {"hydration_status": HydrationStatus.UNKNOWN.value}},
                ],
                "should": [
                    {"bool": {"must_not": {"term": {"checked_details": kind.value}}}}
                    for kind in self.KINDS
                ],
                "minimum_should_match": 1,
            }
        }
        after: list[int | str] | None = None
        while True:
            response = self._client.search(
                index=read_alias("bill"), size=page_size, query=query,
                sort=[{"congress": "desc"}, {"id": "asc"}], search_after=after,
                # Asking for _id or _source would open every full bill record.
                stored_fields="_none_", docvalue_fields=[{"field": "id"}],
                track_total_hits=False,
            )
            hits = [_IdHit.model_validate(hit) for hit in response["hits"]["hits"]]
            if not hits:
                return
            yield [hit.fields.id[0] for hit in hits]
            after = hits[-1].sort

    def needs(self, bill_ids: Sequence[str]) -> dict[str, list[BillDetailKind]]:
        """What each stored bill still lacks; complete bills are left out."""
        response = self._client.mget(
            index=read_alias("bill"), ids=list(bill_ids),
            source_includes=list(_StoredChecks.model_fields),
        )
        bills = [_StoredBill.model_validate(doc) for doc in response["docs"]]
        lacking = {
            bill.id: [k for k in self.KINDS if k not in bill.source.checked_details]
            for bill in bills
            if bill.found
        }
        return {bill_id: kinds for bill_id, kinds in lacking.items() if kinds}


class BillDetailUpdate(BaseModel):
    """The fetched details of one bill, without any of its other fields."""

    id: str
    committees: list[CommitteeMetadata] | None = None
    subjects: Subjects | None = None
    detail_hydration: dict[BillDetailKind, DetailEvidence]

    def document(self) -> JsonObject:
        _, metadata = resource_target("bill")
        return {
            **self.model_dump(mode="json", exclude_none=True), **metadata,
            "checked_details": checked_kinds(self.detail_hydration),
        }


class DetailLoadReport(BaseModel):
    requested: int = 0
    saved: int = 0
    failed: int = 0


class BillDetailLoader:
    """Requests the details that bills lack and merges them into the stored bills."""

    WRITE_EVERY = 200
    MAX_PAGES = 100
    LIBRARY_RESOURCE = "bill_details"

    def __init__(
        self,
        reader: MissingDetailReader,
        client_factory: Callable[[], BillDetailClient],
        writer: BillWriter,
        library: LatestRecordArchive,
        concurrency: int,
    ) -> None:
        self._reader = reader
        self._client_factory = client_factory
        self._writer = writer
        self._library = library
        self._concurrency = concurrency
        self._threads = threading.local()

    def load(self, bill_ids: Sequence[str]) -> DetailLoadReport:
        needs = self._reader.needs(bill_ids)
        report = DetailLoadReport(requested=len(needs))
        with ThreadPoolExecutor(self._concurrency) as pool:
            for batch in batched(needs.items(), self.WRITE_EVERY):
                updates = [
                    update
                    for update in pool.map(lambda need: self._try_fetch(*need), batch)
                    if update is not None
                ]
                self._save(updates)
                report.saved += len(updates)
                report.failed += len(batch) - len(updates)
        return report

    def _save(self, updates: list[BillDetailUpdate]) -> None:
        if not updates:
            return
        for update in updates:
            self._library.write(
                self.LIBRARY_RESOURCE, update.model_dump(mode="json", exclude_none=True)
            )
        self._writer.write(
            write_alias("bill"), [update.document() for update in updates]
        )

    def _try_fetch(
        self, bill_id: str, kinds: list[BillDetailKind]
    ) -> BillDetailUpdate | None:
        try:
            return self._fetch(bill_id, kinds)
        except (requests.RequestException, RuntimeError, ValueError) as exc:
            logger.warning("Could not fetch details of %s: %s", bill_id, exc)
            return None

    def _fetch(self, bill_id: str, kinds: list[BillDetailKind]) -> BillDetailUpdate:
        _, congress, measure_type, number = bill_id.split(":")
        fetcher = BillDetailFetcher(self._client(), self.MAX_PAGES)
        results = {
            kind: fetcher.fetch(
                f"bill/{congress}/{measure_type}/{number}/{kind.endpoint}",
                kind,
            )
            for kind in kinds
        }
        return BillDetailUpdate.model_validate(
            {
                "id": bill_id,
                "detail_hydration": {k: r.evidence for k, r in results.items()},
                # A count with a link is not the detail itself.
                **{
                    kind.attribute: result.data
                    for kind, result in results.items()
                    if result.evidence.state is not DetailState.ENVELOPE
                },
            }
        )

    def _client(self) -> BillDetailClient:
        """One client per thread, because HTTP sessions are not shared safely."""
        client: BillDetailClient | None = getattr(self._threads, "client", None)
        if client is None:
            client = self._threads.client = self._client_factory()
        return client
