"""Counts the values of each bill filter with the clauses that the filter itself uses."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from typing import ClassVar

from elasticsearch import Elasticsearch
from pydantic import BaseModel, Field

from cdm.backend.errors import AnalysisNotBuiltError
from cdm.backend.services.bill_search import BillFilterCompiler
from cdm.backend.services.committee_service import CommitteeService
from cdm.backend.services.topic_service import TopicService
from cdm.backend.services.topic_sponsors import AssignedBillReader
from cdm.contracts.bill_filters import BillFilterName
from cdm.graph.models import PartyGroup
from cdm.store.bill_scope import BillReadScope
from cdm.store.client import SearchCompletion
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject


class Bucket(BaseModel):
    key: str | int = ""
    doc_count: int = 0
    bills: Bucket | None = None
    values: BucketList | None = None


class BucketList(BaseModel):
    buckets: list[Bucket] | dict[str, Bucket] = []


class FilterAggregation(BaseModel):
    """One filter's counts, possibly one level down in nested documents."""

    doc_count: int = 0
    values: BucketList = BucketList()
    nested: FilterAggregation | None = None


class CountsResponse(BaseModel):
    aggregations: dict[str, FilterAggregation] = Field(default_factory=dict)


class ValueCounter(ABC):
    """Counts the values of one filter with the same clause that the filter uses."""

    MOST_VALUES: ClassVar[int] = 1000

    def __init__(self, name: BillFilterName) -> None:
        self.name = name

    @abstractmethod
    def aggregations(self) -> JsonObject: ...

    @abstractmethod
    def clause(self, value: str) -> JsonObject:
        """What the filter asks for when it has this value."""

    def any_value(self) -> JsonObject | None:
        """Bills with a value; only needed where one bill can have several."""
        return None

    def read(self, found: FilterAggregation) -> Counter[str]:
        buckets = found.values.buckets
        named = (
            buckets.items() if isinstance(buckets, dict)
            else ((str(bucket.key), bucket) for bucket in buckets)
        )
        counts: Counter[str] = Counter()
        for value, bucket in named:
            counts[value] += (bucket.bills or bucket).doc_count
        return +counts

    def order(self, counts: Counter[str]) -> list[str]:
        return sorted(counts, key=lambda value: (-counts[value], value))

    def labels(self, values: Iterable[str]) -> Mapping[str, str]:
        return {value: value for value in values}


class TermsCounter(ValueCounter):
    def __init__(self, name: BillFilterName, field: str) -> None:
        super().__init__(name)
        self._field = field

    def aggregations(self) -> JsonObject:
        return {"values": {"terms": {"field": self._field, "size": self.MOST_VALUES}}}

    def clause(self, value: str) -> JsonObject:
        return {"term": {self._field: value}}


class CongressCounter(TermsCounter):
    def order(self, counts: Counter[str]) -> list[str]:
        return sorted(counts, key=int, reverse=True)


class BillTypeCounter(TermsCounter):
    def read(self, found: FilterAggregation) -> Counter[str]:
        counts: Counter[str] = Counter()
        for value, bills in super().read(found).items():
            # Sources differ in case.
            counts[value.lower()] += bills
        return counts

    def clause(self, value: str) -> JsonObject:
        return {"terms": {self._field: [value, value.upper()]}}


class YearCounter(ValueCounter):
    _FIELD: ClassVar[str] = "introduced_date"

    def __init__(self) -> None:
        super().__init__(BillFilterName.INTRODUCED)

    def aggregations(self) -> JsonObject:
        return {"values": {"date_histogram": {
            "field": self._FIELD, "calendar_interval": "year", "format": "yyyy",
            "min_doc_count": 1, "keyed": True,
        }}}

    def clause(self, value: str) -> JsonObject:
        return {"range": {self._FIELD: {"gte": f"{value}-01-01", "lte": f"{value}-12-31"}}}


class ClauseCounter(ValueCounter):
    """For filters whose values are no stored field."""

    def __init__(
        self, name: BillFilterName, clauses: Mapping[str, JsonObject],
        labels: Mapping[str, str],
    ) -> None:
        super().__init__(name)
        self._clauses = clauses
        self._labels = labels

    def aggregations(self) -> JsonObject:
        return {"values": {"filters": {"filters": dict(self._clauses)}}}

    def clause(self, value: str) -> JsonObject:
        return self._clauses[value]

    def labels(self, values: Iterable[str]) -> Mapping[str, str]:
        return {value: self._labels.get(value, value) for value in values}


class PartyCounter(ClauseCounter):
    def __init__(self) -> None:
        super().__init__(
            BillFilterName.PARTY,
            {party.value: BillFilterCompiler.party(party) for party in PartyGroup},
            {party.value: party.value.capitalize() for party in PartyGroup},
        )

    def any_value(self) -> JsonObject:
        # A few bills have sponsors of two parties.
        return {"exists": {"field": BillFilterCompiler.PARTY_FIELD}}


class CommitteeCounter(ValueCounter):
    _CHAMBERS: ClassVar[dict[str, str]] = {"h": "House", "s": "Senate", "j": "Joint"}
    _FIELD: ClassVar[str] = "committees.system_code"

    def __init__(self, client: Elasticsearch) -> None:
        super().__init__(BillFilterName.COMMITTEE)
        self._client = client

    def aggregations(self) -> JsonObject:
        # A committee can be listed more than once on a bill.
        values: JsonObject = {
            "terms": {"field": self._FIELD, "size": self.MOST_VALUES},
            "aggs": {"bills": {"reverse_nested": {}}},
        }
        return {"nested": {"nested": {"path": "committees"}, "aggs": {"values": values}}}

    def clause(self, value: str) -> JsonObject:
        return CommitteeService.referred_to(value)

    def any_value(self) -> JsonObject:
        return {"nested": {"path": "committees", "query": {"exists": {"field": self._FIELD}}}}

    def read(self, found: FilterAggregation) -> Counter[str]:
        return super().read(found.nested or found)

    def labels(self, values: Iterable[str]) -> Mapping[str, str]:
        codes = list(values)
        names = CommitteeService(self._client).names(codes)
        return {code: self._label(code, names.get(code)) for code in codes}

    def _label(self, code: str, name: str | None) -> str:
        chamber = self._CHAMBERS.get(code[:1])
        return f"{name} ({chamber})" if name and chamber else name or code


class TopicCounters:
    """Counters for topics and their groups; the bills of a model never change."""

    def __init__(self, topics: TopicService, assigned: AssignedBillReader) -> None:
        self._topics = topics
        self._assigned = assigned
        self._built: tuple[str, list[ValueCounter]] | None = None

    def current(self) -> list[ValueCounter]:
        version, _ = self._topics.latest_model_version()
        if version is None:
            raise AnalysisNotBuiltError("No topic analysis has been published yet.")
        built = self._built
        if built is None or built[0] != version:
            built = (version, self._build(version))
            self._built = built
        return built[1]

    def _build(self, version: str) -> list[ValueCounter]:
        # Bills outside every topic have the topic -1, which is no filter value.
        topics = {
            str(key): item.label
            for key, item in self._topics.topic_summaries(version).items() if key >= 0
        }
        groups = {
            str(key): item.name for key, item in self._topics.metasubject_summaries(version).items()
        }
        by_topic: defaultdict[str, list[str]] = defaultdict(list)
        by_group: defaultdict[str, list[str]] = defaultdict(list)
        for item in self._assigned.read_all(version):
            by_topic[str(item.topic_id)].append(item.bill_id)
            by_group[str(item.metasubject_id)].append(item.bill_id)
        return [
            self._counter(BillFilterName.TOPIC, by_topic, topics),
            self._counter(BillFilterName.METASUBJECT, by_group, groups),
        ]

    @staticmethod
    def _counter(
        name: BillFilterName, bills: Mapping[str, list[str]], labels: Mapping[str, str]
    ) -> ValueCounter:
        clauses: dict[str, JsonObject] = {
            value: {"terms": {"id": bills[value]}} for value in labels if value in bills
        }
        return ClauseCounter(name, clauses, labels)


class FilterCounters:
    """One counter per filter that has a closed set of values."""

    TOPICS: ClassVar[tuple[BillFilterName, ...]] = (
        BillFilterName.TOPIC, BillFilterName.METASUBJECT,
    )

    def __init__(self, client: Elasticsearch, topics: TopicCounters) -> None:
        self._topics = topics
        self.stored: tuple[ValueCounter, ...] = (
            CongressCounter(BillFilterName.CONGRESS, "congress"),
            TermsCounter(BillFilterName.CHAMBER, "origin_chamber"),
            BillTypeCounter(BillFilterName.BILL_TYPE, "type"),
            PartyCounter(),
            TermsCounter(BillFilterName.POLICY_AREA, "policy_area.name"),
            CommitteeCounter(client),
        )
        self._years = YearCounter()

    def topics(self) -> list[ValueCounter]:
        return self._topics.current()

    def of(self, name: BillFilterName) -> ValueCounter:
        if name is BillFilterName.INTRODUCED:
            return self._years
        counters = self.topics() if name in self.TOPICS else self.stored
        return next(counter for counter in counters if counter.name is name)


class BillAggregator:
    """Runs aggregations over the bills that match a text."""

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client

    def run(
        self, matching: list[JsonObject], aggregations: JsonObject
    ) -> dict[str, FilterAggregation]:
        response = self._client.search(
            index=read_alias("bill"), allow_partial_search_results=False,
            body={
                "size": 0,
                "query": {"bool": {"filter": [BillReadScope.query(), *matching]}},
                "aggs": aggregations,
            },
        )
        SearchCompletion.model_validate(response.body).require_complete()
        return CountsResponse.model_validate(response.body).aggregations

    @staticmethod
    def limited(clauses: Iterable[JsonObject], aggregations: JsonObject) -> JsonObject:
        limited: JsonObject = {"filter": {"bool": {"filter": list(clauses)}}}
        return {**limited, "aggs": aggregations} if aggregations else limited
