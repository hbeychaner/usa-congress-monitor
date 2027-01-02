"""Counts how the bills of a search divide by the values of each filter."""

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
from cdm.config.query_reads import QueryReadConfig
from cdm.contracts.bill_counts import BillCountsResponse, FilterCounts, FilterValue
from cdm.contracts.bill_filters import BillCountsQuery, BillFilterName
from cdm.graph.models import PartyGroup
from cdm.store.bill_scope import BillReadScope
from cdm.store.bill_search import BillFinder
from cdm.store.client import SearchCompletion
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject


class Bucket(BaseModel):
    key: str | int = ""
    doc_count: int = 0
    bills: Bucket | None = None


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

    def labels(self, values: Iterable[str]) -> Mapping[str, str]:
        return {value: self._labels.get(value, value) for value in values}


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


class BillCountService:
    _TOTAL: ClassVar[str] = "total"
    _TOPICS: ClassVar[tuple[BillFilterName, ...]] = (
        BillFilterName.TOPIC, BillFilterName.METASUBJECT,
    )

    def __init__(
        self, client: Elasticsearch, finder: BillFinder, compiler: BillFilterCompiler,
        topics: TopicCounters, reads: QueryReadConfig, listed_values: int,
    ) -> None:
        self._client = client
        self._finder = finder
        self._compiler = compiler
        self._topics = topics
        self._reads = reads
        self._listed_values = listed_values
        parties = {party.value: compiler.party(party) for party in PartyGroup}
        self._counters: list[ValueCounter] = [
            CongressCounter(BillFilterName.CONGRESS, "congress"),
            TermsCounter(BillFilterName.CHAMBER, "origin_chamber"),
            BillTypeCounter(BillFilterName.BILL_TYPE, "type"),
            ClauseCounter(
                BillFilterName.PARTY, parties,
                {party.value: party.value.capitalize() for party in PartyGroup},
            ),
            TermsCounter(BillFilterName.POLICY_AREA, "policy_area.name"),
            CommitteeCounter(client),
        ]

    def count(self, query: BillCountsQuery) -> BillCountsResponse:
        words = (query.query or "").strip()
        if words:
            self._reads.text(words, "query")
        counters, unavailable = list(self._counters), list[BillFilterName]()
        try:
            counters += self._topics.current()
        except AnalysisNotBuiltError:
            unavailable += self._TOPICS
        filters = self._compiler.by_filter(query)
        any_congress = (
            self._compiler.by_filter(query.model_copy(update={"congress": None}))
            if query.congress is not None else filters
        )
        found = self._search(
            [self._finder.matching(words)] if words else [],
            {
                self._TOTAL: self._limited(filters.values(), {}),
                **{
                    counter.name.value: self._limited(
                        (
                            clause for name, clause in (
                                any_congress if counter.name is BillFilterName.CONGRESS
                                else filters
                            ).items() if name != counter.name
                        ),
                        counter.aggregations(),
                    )
                    for counter in counters
                },
            },
        )
        return BillCountsResponse(
            total=found.aggregations[self._TOTAL].doc_count,
            filters=[
                self._listed(counter, found.aggregations[counter.name], query)
                for counter in counters
            ],
            unavailable=unavailable,
        )

    def _listed(
        self, counter: ValueCounter, found: FilterAggregation, query: BillCountsQuery
    ) -> FilterCounts:
        counts = counter.read(found)
        ordered = counter.order(counts)
        shown = ordered[: self._listed_values]
        chosen = query.model_dump(mode="json")[counter.name]
        if chosen is not None and str(chosen) not in shown:
            shown.append(str(chosen))
        labels = counter.labels(shown)
        return FilterCounts(
            filter=counter.name,
            values=[
                FilterValue(value=value, label=labels[value], bills=counts[value])
                for value in shown
            ],
            left_out=len(set(ordered) - set(shown)),
        )

    def _search(self, matching: list[JsonObject], aggregations: JsonObject) -> CountsResponse:
        response = self._client.search(
            index=read_alias("bill"), allow_partial_search_results=False,
            body={
                "size": 0,
                "query": {"bool": {"filter": [BillReadScope.query(), *matching]}},
                "aggs": aggregations,
            },
        )
        SearchCompletion.model_validate(response.body).require_complete()
        return CountsResponse.model_validate(response.body)

    @staticmethod
    def _limited(clauses: Iterable[JsonObject], aggregations: JsonObject) -> JsonObject:
        limited: JsonObject = {"filter": {"bool": {"filter": list(clauses)}}}
        return {**limited, "aggs": aggregations} if aggregations else limited
