"""Turns a list of bills, a topic or a subject into the bill IDs it covers."""

from __future__ import annotations

import datetime as dt
from typing import Self

from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan
from pydantic import BaseModel, ConfigDict, Field, model_validator

from cdm.backend.errors import AnalysisNotBuiltError, EntityNotFoundError
from cdm.backend.services.member_subject_overlay import SUBJECT_FIELD, SUBJECTS_PATH
from cdm.backend.services.topic_service import TopicService
from cdm.backend.services.topic_sponsors import AssignedBillReader, AssignmentField
from cdm.contracts.analysis import AnalysisStatus
from cdm.contracts.queries import QueryReadError
from cdm.contracts.relationships import BillScopeKind, RelationshipScope
from cdm.ingest.voteview import Chamber
from cdm.store.bill_scope import BillReadScope
from cdm.store.create_only import BillId
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject

MAX_LISTED_BILLS = 100
# Elasticsearch accepts at most 65,536 values in one filter.
MAX_SCOPE_BILLS = 65_000


class RelationshipQuery(BaseModel):
    """Exactly one of bill, topic, metasubject and subject says which bills are meant."""

    model_config = ConfigDict(extra="forbid")

    bill: list[BillId] = Field(default_factory=list, max_length=MAX_LISTED_BILLS)
    topic: int | None = Field(default=None, ge=0)
    metasubject: int | None = Field(default=None, ge=0)
    subject: str | None = Field(default=None, min_length=1, max_length=200)
    congress: int | None = Field(default=None, ge=1, le=200)
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    chamber: Chamber | None = None

    @model_validator(mode="after")
    def _one_scope(self) -> Self:
        given = [
            bool(self.bill), self.topic is not None,
            self.metasubject is not None, self.subject is not None,
        ]
        if sum(given) != 1:
            raise ValueError("Give exactly one of bill, topic, metasubject or subject.")
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must not be after end_date.")
        return self


class ResolvedScope(BaseModel):
    scope: RelationshipScope
    bill_ids: list[str]


class BillScopeResolver:
    _PAGE = 10_000

    def __init__(
        self, client: Elasticsearch, topics: TopicService, assigned: AssignedBillReader
    ) -> None:
        self._client = client
        self._topics = topics
        self._assigned = assigned

    def resolve(self, query: RelationshipQuery) -> ResolvedScope:
        if query.subject is not None:
            resolved = self._subject(query.subject, query.congress)
        elif query.topic is not None:
            resolved = self._topic(query.topic, query.congress)
        elif query.metasubject is not None:
            resolved = self._metasubject(query.metasubject, query.congress)
        else:
            resolved = self._listed(query.bill, query.congress)
        if len(resolved.bill_ids) > MAX_SCOPE_BILLS:
            raise QueryReadError(
                f"More than {MAX_SCOPE_BILLS:,} bills match; select a Congress.",
                "congress",
            )
        return resolved

    def _listed(self, bill_ids: list[str], congress: int | None) -> ResolvedScope:
        wanted = list(dict.fromkeys(bill_ids))
        stored = set(self._scan([{"terms": {"id": wanted}}]))
        found = self._of_congress(
            [bill_id for bill_id in wanted if bill_id in stored], congress
        )
        return ResolvedScope(
            bill_ids=found,
            scope=RelationshipScope(
                kind=BillScopeKind.BILLS, bills=len(found),
                unknown_bill_ids=[item for item in wanted if item not in stored],
            ),
        )

    def _subject(self, subject: str, congress: int | None) -> ResolvedScope:
        matches: JsonObject = {
            "nested": {
                "path": SUBJECTS_PATH, "query": {"term": {SUBJECT_FIELD: subject}},
            }
        }
        in_congress: list[JsonObject] = (
            [{"term": {"congress": congress}}] if congress is not None else []
        )
        found = self._scan([matches, *in_congress])
        if not found and not self._exists(matches):
            raise EntityNotFoundError(f"No bill has the subject '{subject}'.")
        return ResolvedScope(
            bill_ids=found,
            scope=RelationshipScope(
                kind=BillScopeKind.SUBJECT, key=subject, label=subject,
                bills=len(found),
            ),
        )

    def _topic(self, topic_id: int, congress: int | None) -> ResolvedScope:
        version = self._model_version()
        topic = self._topics.topic_summaries(version).get(topic_id)
        if topic is None:
            raise EntityNotFoundError(f"Topic {topic_id} does not exist.")
        return self._assignment(
            BillScopeKind.TOPIC, AssignmentField.TOPIC, topic_id,
            topic.label, version, congress,
        )

    def _metasubject(self, group_id: int, congress: int | None) -> ResolvedScope:
        version = self._model_version()
        group = self._topics.metasubject_summaries(version).get(group_id)
        if group is None:
            raise EntityNotFoundError(f"Metasubject {group_id} does not exist.")
        return self._assignment(
            BillScopeKind.METASUBJECT, AssignmentField.METASUBJECT, group_id,
            group.name, version, congress,
        )

    def _assignment(
        self, kind: BillScopeKind, field: AssignmentField, number: int, label: str,
        version: str, congress: int | None,
    ) -> ResolvedScope:
        found = self._of_congress(
            self._assigned.read(field, number, version), congress
        )
        return ResolvedScope(
            bill_ids=found,
            scope=RelationshipScope(
                kind=kind, key=str(number), label=label, bills=len(found),
                analysis=AnalysisStatus.for_model(version, version, bool(found)),
            ),
        )

    def _model_version(self) -> str:
        version, _ = self._topics.latest_model_version()
        if version is None:
            raise AnalysisNotBuiltError("No topic analysis has been published yet.")
        return version

    @staticmethod
    def _of_congress(bill_ids: list[str], congress: int | None) -> list[str]:
        if congress is None:
            return bill_ids
        return [item for item in bill_ids if item.startswith(f"bill:{congress}:")]

    def _scan(self, filters: list[JsonObject]) -> list[str]:
        # Asking for _id or _source would open every full bill record.
        return [
            str(hit["fields"]["id"][0])
            for hit in scan(
                self._client, index=read_alias("bill"), size=self._PAGE,
                query={
                    "stored_fields": "_none_",
                    "docvalue_fields": ["id"],
                    "query": {"bool": {"filter": [BillReadScope.query(), *filters]}},
                },
            )
        ]

    def _exists(self, matches: JsonObject) -> bool:
        response = self._client.search(
            index=read_alias("bill"), size=0, terminate_after=1, query=matches
        )
        return bool(response["hits"]["total"]["value"])
