"""Fetches single details, such as committees, for records that lack only those."""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from itertools import batched
from typing import ClassVar, override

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
from cdm.jobs.payloads import DetailResource
from cdm.models.bills import Action, CommitteeMetadata, Sponsor, Subjects
from cdm.store.amendment_links import AmendmentLinks
from cdm.store.bill_scope import BillReadScope
from cdm.store.indexer import checked_kinds
from cdm.store.opensearch import read_alias, resource_target
from cdm.utils.json_types import JsonObject
from cdm.utils.logger import get_logger

logger = get_logger(__name__)


class StoredDetails(BaseModel):
    """What a stored record says about its own details."""

    checked_details: list[BillDetailKind] = Field(default_factory=list)
    # Lists, or a count with a link in their place.
    cosponsors: object = None
    actions: object = None


class DetailUpdate(BaseModel):
    """The fetched details of one record, without any of its other fields."""

    id: str
    checked_details: list[BillDetailKind]
    committees: list[CommitteeMetadata] | None = None
    subjects: Subjects | None = None
    cosponsors: list[Sponsor] | None = None
    actions: list[Action] | None = None
    detail_hydration: dict[BillDetailKind, DetailEvidence]


class DetailTarget(ABC):
    """Which details one kind of record can lack, and where they come from."""

    resource: ClassVar[DetailResource]
    kinds: ClassVar[tuple[BillDetailKind, ...]]
    # One job fits in the ten minutes between two runs of the schedule.
    page_size: ClassVar[int]

    @property
    def library(self) -> str:
        return f"{self.resource}_details"

    @abstractmethod
    def scope(self) -> JsonObject:
        """Records whose other details are complete."""

    def known_empty(self, stored: StoredDetails) -> set[BillDetailKind]:
        """Details that the source is already known not to have."""
        del stored
        return set()

    @staticmethod
    def endpoint(identity: str, kind: BillDetailKind) -> str:
        resource, congress, record_type, number = identity.split(":")
        return f"{resource}/{congress}/{record_type}/{number}/{kind.endpoint}"

    def document(self, update: DetailUpdate) -> JsonObject:
        _, metadata = resource_target(self.resource)
        return {**update.model_dump(mode="json", exclude_none=True), **metadata}


class BillDetailTarget(DetailTarget):
    resource = DetailResource.BILL
    # These are the details that earlier imports stored as a count and a link.
    kinds = (BillDetailKind.COMMITTEES, BillDetailKind.SUBJECTS)
    page_size = 1000

    @override
    def scope(self) -> JsonObject:
        return {
            "bool": {
                "filter": [BillReadScope.query()],
                "must_not": [
                    # Official bill files always hold every detail.
                    {"term": {"source_metadata.source": SourceName.BILLSTATUS.value}},
                    # Bills known only from a list get all their details at once.
                    {"term": {"hydration_status": HydrationStatus.UNKNOWN.value}},
                ],
            }
        }


class AmendmentDetailTarget(DetailTarget):
    resource = DetailResource.AMENDMENT
    kinds = (BillDetailKind.ACTIONS, BillDetailKind.COSPONSORS)
    page_size = 1600

    @override
    def scope(self) -> JsonObject:
        return {"match_all": {}}

    @override
    def known_empty(self, stored: StoredDetails) -> set[BillDetailKind]:
        # The source leaves the field out of an amendment without cosponsors.
        fetched = stored.actions is not None
        return (
            {BillDetailKind.COSPONSORS}
            if fetched and stored.cosponsors is None
            else set()
        )

    @override
    def document(self, update: DetailUpdate) -> JsonObject:
        document = super().document(update)
        document.pop("detail_hydration")
        return {**document, **AmendmentLinks.of(document).known()}


DETAIL_TARGETS: tuple[DetailTarget, ...] = (BillDetailTarget(), AmendmentDetailTarget())


class DetailNeed(BaseModel):
    """What to request for one record, and what needs no request."""

    id: str
    request: list[BillDetailKind]
    checked: list[BillDetailKind]


class _IdFields(BaseModel):
    id: list[str]


class _IdHit(BaseModel):
    fields: _IdFields
    sort: list[int | str]


class _StoredRecord(BaseModel):
    id: str = Field(alias="_id")
    found: bool = False
    source: StoredDetails = Field(default_factory=StoredDetails, alias="_source")


class MissingDetailReader:
    """Finds records whose details were requested before, but not all received."""

    def __init__(self, client: Elasticsearch, target: DetailTarget) -> None:
        self._client = client
        self._target = target

    @property
    def resource(self) -> DetailResource:
        return self._target.resource

    def before(self, congress: int) -> Iterator[list[str]]:
        """Pages of records of Congresses earlier than *congress*, newest first."""
        query = {
            "bool": {
                "filter": [
                    self._target.scope(), {"range": {"congress": {"lt": congress}}},
                ],
                "should": [
                    {"bool": {"must_not": {"term": {"checked_details": kind.value}}}}
                    for kind in self._target.kinds
                ],
                "minimum_should_match": 1,
            }
        }
        after: list[int | str] | None = None
        while True:
            response = self._client.search(
                index=read_alias(self.resource), size=self._target.page_size,
                query=query, sort=[{"congress": "desc"}, {"id": "asc"}],
                # Asking for _id or _source would open every full record.
                stored_fields="_none_", docvalue_fields=[{"field": "id"}],
                search_after=after, track_total_hits=False,
            )
            hits = [_IdHit.model_validate(hit) for hit in response["hits"]["hits"]]
            if not hits:
                return
            yield [hit.fields.id[0] for hit in hits]
            after = hits[-1].sort

    def needs(self, ids: Sequence[str]) -> list[DetailNeed]:
        """What each stored record still lacks; complete records are left out."""
        response = self._client.mget(
            index=read_alias(self.resource), ids=list(ids),
            source_includes=list(StoredDetails.model_fields),
        )
        needs: list[DetailNeed] = []
        for record in map(_StoredRecord.model_validate, response["docs"]):
            checked = set(record.source.checked_details)
            lacking = set(self._target.kinds) - checked
            if not record.found or not lacking:
                continue
            empty = lacking & self._target.known_empty(record.source)
            needs.append(
                DetailNeed(
                    id=record.id, request=sorted(lacking - empty),
                    checked=sorted(checked | empty),
                )
            )
        return needs


class DetailLoadReport(BaseModel):
    requested: int = 0
    saved: int = 0
    failed: int = 0


class MissingDetailLoader:
    """Requests the details that records lack and adds them to the stored records."""

    WRITE_EVERY = 200
    MAX_PAGES = 100

    def __init__(
        self,
        target: DetailTarget,
        reader: MissingDetailReader,
        client_factory: Callable[[], BillDetailClient],
        write: Callable[[list[JsonObject]], object],
        library: LatestRecordArchive,
        concurrency: int,
    ) -> None:
        self._target = target
        self._reader = reader
        self._client_factory = client_factory
        self._write = write
        self._library = library
        self._concurrency = concurrency
        self._threads = threading.local()

    def load(self, ids: Sequence[str]) -> DetailLoadReport:
        needs = self._reader.needs(ids)
        report = DetailLoadReport(requested=len(needs))
        with ThreadPoolExecutor(self._concurrency) as pool:
            for batch in batched(needs, self.WRITE_EVERY):
                updates = [
                    update
                    for update in pool.map(self._try_fetch, batch)
                    if update is not None
                ]
                self._save(updates)
                report.saved += len(updates)
                report.failed += len(batch) - len(updates)
        return report

    def _save(self, updates: list[DetailUpdate]) -> None:
        if not updates:
            return
        for update in updates:
            self._library.write(
                self._target.library, update.model_dump(mode="json", exclude_none=True)
            )
        self._write([self._target.document(update) for update in updates])

    def _try_fetch(self, need: DetailNeed) -> DetailUpdate | None:
        try:
            return self._fetch(need)
        except (requests.RequestException, RuntimeError, ValueError) as exc:
            logger.warning("Could not fetch details of %s: %s", need.id, exc)
            return None

    def _fetch(self, need: DetailNeed) -> DetailUpdate:
        fetcher = BillDetailFetcher(self._client(), self.MAX_PAGES)
        results = {
            kind: fetcher.fetch(self._target.endpoint(need.id, kind), kind)
            for kind in need.request
        }
        evidence = {kind: result.evidence for kind, result in results.items()}
        return DetailUpdate.model_validate(
            {
                "id": need.id,
                "detail_hydration": evidence,
                "checked_details": sorted({*need.checked, *checked_kinds(evidence)}),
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
