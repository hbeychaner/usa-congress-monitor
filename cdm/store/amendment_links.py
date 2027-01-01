"""The searchable links of an amendment: its sponsors and the bill it changes."""

from __future__ import annotations

from collections.abc import Iterator, Mapping

from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan, streaming_bulk
from pydantic import BaseModel, Field

from cdm.store.bill_merge import CosponsorLinks
from cdm.store.opensearch import read_alias, write_alias
from cdm.utils.json_types import JsonObject


class AmendedBill(BaseModel):
    id: str | None = None


class AmendmentLinks(BaseModel):
    """Only these fields are indexed; the records they come from are stored but not searchable."""

    sponsor_bioguide_ids: list[str] | None = None
    cosponsor_bioguide_ids: list[str] | None = None
    amended_bill_id: str | None = None
    amendment_type: str | None = None

    @classmethod
    def of(cls, source: Mapping[str, object]) -> AmendmentLinks:
        bill = source.get("amended_bill")
        kind = source.get("type")
        return cls(
            sponsor_bioguide_ids=cls._members(source.get("sponsors")),
            cosponsor_bioguide_ids=cls._members(source.get("cosponsors")),
            amended_bill_id=AmendedBill.model_validate(bill).id if bill else None,
            amendment_type=str(kind) if kind else None,
        )

    @staticmethod
    def _members(people: object) -> list[str] | None:
        return CosponsorLinks.active(people) if isinstance(people, list) else None

    def known(self) -> JsonObject:
        """List entries lack some records; leaving those links out keeps the stored ones."""
        return self.model_dump(exclude_none=True)


class _StoredAmendment(BaseModel):
    id: str = Field(alias="_id")
    seq_no: int = Field(alias="_seq_no")
    primary_term: int = Field(alias="_primary_term")
    source: JsonObject = Field(alias="_source")

    def outdated_links(self) -> JsonObject:
        return {
            field: value
            for field, value in AmendmentLinks.of(self.source).known().items()
            if value and value != self.source.get(field)
        }


class LinkRepairReport(BaseModel):
    checked: int = 0
    outdated: int = 0
    updated: int = 0
    # Changed by another writer meanwhile; a second run picks them up.
    not_updated: int = 0
    fields: dict[str, int] = Field(default_factory=dict)


class AmendmentLinkRepair:
    """Recomputes the links from each amendment's own stored records."""

    _RESOURCE = "amendment"
    _PAGE = 2000
    _SOURCES = ("sponsors", "cosponsors", "amended_bill.id", "type")

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client

    def run(self, *, write: bool) -> LinkRepairReport:
        report = LinkRepairReport()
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

    def _updates(self, report: LinkRepairReport) -> Iterator[JsonObject]:
        for hit in scan(
            self._client, index=read_alias(self._RESOURCE), size=self._PAGE,
            query={
                "_source": [*self._SOURCES, *AmendmentLinks.model_fields],
                "seq_no_primary_term": True,
            },
        ):
            amendment = _StoredAmendment.model_validate(hit)
            report.checked += 1
            links = amendment.outdated_links()
            if not links:
                continue
            report.outdated += 1
            for field in links:
                report.fields[field] = report.fields.get(field, 0) + 1
            yield {
                "_op_type": "update", "_index": write_alias(self._RESOURCE),
                "_id": amendment.id, "if_seq_no": amendment.seq_no,
                "if_primary_term": amendment.primary_term,
                "doc": links,
            }
