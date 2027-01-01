"""Restores the searchable sponsors of stored amendments."""

from __future__ import annotations

from collections.abc import Iterator

from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan, streaming_bulk
from pydantic import BaseModel, Field

from cdm.store.bill_merge import CosponsorLinks
from cdm.store.opensearch import read_alias, write_alias
from cdm.utils.json_types import JsonObject


class _StoredSponsors(BaseModel):
    sponsors: list[JsonObject] | None = None
    sponsor_bioguide_ids: list[str] | None = None


class _StoredAmendment(BaseModel):
    id: str = Field(alias="_id")
    seq_no: int = Field(alias="_seq_no")
    primary_term: int = Field(alias="_primary_term")
    source: _StoredSponsors = Field(alias="_source")


class SponsorRepairReport(BaseModel):
    checked: int = 0
    outdated: int = 0
    updated: int = 0
    # Changed by another writer meanwhile; a second run picks them up.
    not_updated: int = 0


class AmendmentSponsorRepair:
    """Recomputes the sponsor IDs from each amendment's own sponsors."""

    _RESOURCE = "amendment"
    _PAGE = 2000

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client

    def run(self, *, write: bool) -> SponsorRepairReport:
        report = SponsorRepairReport()
        updates = self._updates(report)
        if not write:
            for _ in updates:
                pass
            return report
        for succeeded, _ in streaming_bulk(
            self._client, updates, chunk_size=1000, raise_on_error=False
        ):
            report.updated += succeeded
            report.not_updated += not succeeded
        return report

    def _updates(self, report: SponsorRepairReport) -> Iterator[JsonObject]:
        for hit in scan(
            self._client, index=read_alias(self._RESOURCE), size=self._PAGE,
            query={
                "_source": list(_StoredSponsors.model_fields),
                "seq_no_primary_term": True,
            },
        ):
            amendment = _StoredAmendment.model_validate(hit)
            report.checked += 1
            members = CosponsorLinks.active(amendment.source.sponsors)
            if not members or members == amendment.source.sponsor_bioguide_ids:
                continue
            report.outdated += 1
            yield {
                "_op_type": "update", "_index": write_alias(self._RESOURCE),
                "_id": amendment.id, "if_seq_no": amendment.seq_no,
                "if_primary_term": amendment.primary_term,
                "doc": {"sponsor_bioguide_ids": members},
            }
