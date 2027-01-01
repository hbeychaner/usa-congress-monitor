"""Finds stored bills that are known only from a list."""

from __future__ import annotations

from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan
from pydantic import BaseModel, Field

from cdm.contracts.hydration import HydrationStatus
from cdm.ingest.source_contract import SourceName
from cdm.store.opensearch import read_alias


class UncheckedBill(BaseModel):
    id: str
    congress: int


class _UncheckedHit(BaseModel):
    source: UncheckedBill = Field(alias="_source")


class UncheckedBillReader:
    """Lists bills whose details were never fetched from any source."""

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client

    def before(self, congress: int) -> list[UncheckedBill]:
        """Bills of Congresses earlier than *congress*, newest Congress first."""
        query = {
            "bool": {
                "filter": [
                    {"range": {"congress": {"lt": congress}}},
                    {"term": {"hydration_status": HydrationStatus.UNKNOWN.value}},
                ],
                "must_not": [
                    {"term": {"source_metadata.source": SourceName.BILLSTATUS.value}}
                ],
            }
        }
        bills = [
            _UncheckedHit.model_validate(hit).source
            for hit in scan(
                self._client, index=read_alias("bill"), size=5000,
                query={"query": query, "_source": list(UncheckedBill.model_fields)},
            )
        ]
        return sorted(bills, key=lambda bill: (-bill.congress, bill.id))
