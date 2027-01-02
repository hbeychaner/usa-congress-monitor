"""Sponsor counts for the bills in one topic, metasubject or CRS subject."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from enum import StrEnum

from elasticsearch import Elasticsearch, NotFoundError
from elasticsearch.helpers import scan
from pydantic import BaseModel

from cdm.backend.services.member_subject_overlay import SUBJECT_FIELD, SUBJECTS_PATH
from cdm.backend.services.sponsored_bills import SPONSOR_FIELD
from cdm.store.bill_scope import BillReadScope
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject

ID_CHUNK = 1024
ASSIGNMENT_PAGE = 10_000
SPONSOR_BUCKETS = 600


class CenterKind(StrEnum):
    TOPIC = "topic"
    METASUBJECT = "metasubject"
    SUBJECT = "subject"


class AssignmentField(StrEnum):
    TOPIC = "topic_id"
    METASUBJECT = "metasubject_id"


class SponsorBucket(BaseModel):
    key: str
    doc_count: int


class SponsorAggregation(BaseModel):
    buckets: list[SponsorBucket] = []


class SponsorAggregations(BaseModel):
    sponsors: SponsorAggregation = SponsorAggregation()


class SponsorResponse(BaseModel):
    aggregations: SponsorAggregations = SponsorAggregations()


class BillAssignment(BaseModel):
    bill_id: str
    topic_id: int
    metasubject_id: int | None


class AssignedBillReader:
    """Bill ids assigned to a topic or metasubject by the latest trained model."""

    def __init__(self, client: Elasticsearch, analysis_index: str) -> None:
        self.client = client
        self.index = analysis_index

    def read(self, field: AssignmentField, value: int, model_version: str) -> list[str]:
        query = {
            "bool": {
                "filter": [
                    {"term": {"kind": "assignment"}},
                    {"term": {"model_version": model_version}},
                    {"term": {field.value: value}},
                ]
            }
        }
        try:
            return [
                str(hit["fields"]["doc_id"][0])
                for hit in scan(
                    self.client,
                    index=self.index,
                    size=ASSIGNMENT_PAGE,
                    query={
                        "query": query,
                        "stored_fields": "_none_",
                        "docvalue_fields": ["doc_id"],
                    },
                )
                if hit.get("fields")
            ]
        except NotFoundError:
            return []


    def read_all(self, model_version: str) -> list[BillAssignment]:
        """Every bill of the model with its topic and group."""
        fields = ["doc_id", *(field.value for field in AssignmentField)]
        hits = scan(
            self.client, index=self.index, size=ASSIGNMENT_PAGE,
            query={
                "query": {
                    "bool": {
                        "filter": [
                            {"term": {"kind": "assignment"}},
                            {"term": {"model_version": model_version}},
                        ]
                    }
                },
                "stored_fields": "_none_",
                "docvalue_fields": fields,
            },
        )
        return [
            BillAssignment(
                bill_id=found["doc_id"][0],
                topic_id=found[AssignmentField.TOPIC][0],
                metasubject_id=next(iter(found.get(AssignmentField.METASUBJECT, [])), None),
            )
            for found in (hit["fields"] for hit in hits)
        ]


class TopicSponsorReader:
    def __init__(self, client: Elasticsearch) -> None:
        self.client = client

    def _count(self, query: JsonObject) -> Counter[str]:
        try:
            response = self.client.search(
                index=read_alias("bill"),
                body={
                    "size": 0,
                    "query": query,
                    "aggs": {"sponsors": {"terms": {"field": SPONSOR_FIELD, "size": SPONSOR_BUCKETS}}},
                },
            )
        except NotFoundError:
            return Counter()
        parsed = SponsorResponse.model_validate(response.body)
        return Counter({bucket.key: bucket.doc_count for bucket in parsed.aggregations.sponsors.buckets})

    @staticmethod
    def _filters(congress: int | None) -> list[JsonObject]:
        filters: list[JsonObject] = [BillReadScope.query()]
        if congress:
            filters.append({"term": {"congress": congress}})
        return filters

    def by_bill_ids(self, bill_ids: Iterable[str], congress: int | None) -> Counter[str]:
        ids = list(bill_ids)
        totals: Counter[str] = Counter()
        for start in range(0, len(ids), ID_CHUNK):
            filters = self._filters(congress)
            filters.append({"ids": {"values": ids[start : start + ID_CHUNK]}})
            totals.update(self._count({"bool": {"filter": filters}}))
        return totals

    def by_subject(self, subject: str, congress: int | None) -> Counter[str]:
        filters = self._filters(congress)
        filters.append({
            "nested": {
                "path": SUBJECTS_PATH,
                "query": {"term": {SUBJECT_FIELD: subject}},
            }
        })
        return self._count({"bool": {"filter": filters}})
