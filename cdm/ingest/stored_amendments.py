"""Applies the amendments in the stored BILLSTATUS ZIPs to the amendment index."""

from __future__ import annotations

from collections.abc import Iterator
from itertools import batched
from pathlib import Path

from elasticsearch import Elasticsearch
from pydantic import BaseModel, Field

from cdm.ingest.billstatus_amendments import BillStatusAmendments
from cdm.ingest.govinfo_refresh import GovInfoRefreshWorkspace, GovInfoZip
from cdm.store.indexer import to_document
from cdm.store.opensearch import bulk_upsert, read_alias
from cdm.utils.json_types import JsonObject


class AmendmentLoadReport(BaseModel):
    files: int = 0
    amendments: int = 0
    with_cosponsors: int = 0
    updated: int = 0
    # Listed in a bill's file, but not in the index.
    unknown: list[str] = Field(default_factory=list)


class StoredAmendmentLoader:
    _RESOURCE = "amendment"
    _BATCH = 1000

    def __init__(self, client: Elasticsearch, archive_root: Path) -> None:
        self._client = client
        self._root = archive_root / GovInfoRefreshWorkspace.DIRECTORY

    def load(self, congress: int, *, write: bool) -> AmendmentLoadReport:
        report = AmendmentLoadReport()
        for batch in batched(self._records(congress, report), self._BATCH):
            stored = self._stored([str(record["id"]) for record in batch])
            known = [record for record in batch if record["id"] in stored]
            report.unknown += [
                str(record["id"]) for record in batch if record["id"] not in stored
            ]
            if write and known:
                bulk_upsert(
                    self._client, self._RESOURCE,
                    [to_document(record, self._RESOURCE) for record in known],
                )
                report.updated += len(known)
        return report

    def _records(
        self, congress: int, report: AmendmentLoadReport
    ) -> Iterator[JsonObject]:
        for path in sorted(self._root.glob(f"BILLSTATUS-{congress}-*/BILLSTATUS/*.zip")):
            for file in GovInfoZip(path).files():
                report.files += 1
                for record in BillStatusAmendments(file.content).records():
                    report.amendments += 1
                    report.with_cosponsors += bool(record["cosponsors"])
                    yield record

    def _stored(self, identities: list[str]) -> set[str]:
        response = self._client.mget(
            index=read_alias(self._RESOURCE), ids=identities, source=False
        )
        return {str(doc["_id"]) for doc in response["docs"] if doc.get("found")}
