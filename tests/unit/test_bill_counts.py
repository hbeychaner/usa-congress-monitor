"""Counts use the filters' own clauses and never depend on the filter they describe."""

from unittest.mock import Mock

import pytest
from elasticsearch import Elasticsearch

from cdm.backend.errors import AnalysisNotBuiltError
from cdm.backend.services.bill_counters import (
    BillAggregator,
    FilterCounters,
    TopicCounters,
)
from cdm.backend.services.bill_counts import BillCountService
from cdm.backend.services.bill_scope_resolver import BillScopeResolver
from cdm.backend.services.bill_search import BillFilterCompiler
from cdm.backend.services.bill_vote_index import BillVoteIndex
from cdm.backend.services.topic_service import TopicService
from cdm.backend.services.topic_sponsors import AssignedBillReader, BillAssignment
from cdm.config.query_reads import QueryReadConfig
from cdm.contracts.bill_counts import BillCountsResponse
from cdm.contracts.bill_filters import BillCountsQuery, BillFilterName
from cdm.store.bill_search import BillFinder, BillQueryBuilder
from cdm.utils.json_types import JsonObject


def _response(aggregations: JsonObject, total: int = 9) -> Mock:
    return Mock(body={
        "timed_out": False, "_shards": {"failed": 0},
        "hits": {"total": {"value": total}, "hits": []}, "aggregations": aggregations,
    })


def _values(**counts: int) -> JsonObject:
    return {"doc_count": 9, "values": {
        "buckets": [{"key": key, "doc_count": count} for key, count in counts.items()],
    }}


AGGREGATIONS: JsonObject = {
    "total": {"doc_count": 7},
    "congress": {"doc_count": 9, "values": {"buckets": [
        {"key": 101, "doc_count": 5}, {"key": 119, "doc_count": 1}, {"key": 118, "doc_count": 3},
    ]}},
    "chamber": _values(House=6, Senate=3),
    "bill_type": _values(hr=2, HR=3, s=4),
    "party": {"doc_count": 9, "values": {"buckets": {
        "democratic": {"doc_count": 5}, "republican": {"doc_count": 4}, "other": {"doc_count": 0},
    }}},
    "policy_area": _values(Health=1),
    "committee": {"doc_count": 9, "nested": {"doc_count": 12, "values": {"buckets": []}}},
}


@pytest.fixture
def client() -> Mock:
    client = Mock(spec=Elasticsearch)
    client.search.return_value = _response(AGGREGATIONS)
    return client


def _count(client: Mock, query: BillCountsQuery) -> BillCountsResponse:
    topics = Mock(spec=TopicCounters, **{"current.side_effect": AnalysisNotBuiltError()})
    compiler = BillFilterCompiler(Mock(spec=BillVoteIndex), Mock(spec=BillScopeResolver))
    finder = BillFinder(client, BillQueryBuilder(str.lower))
    counters = FilterCounters(client, topics)
    return BillCountService(
        BillAggregator(client), finder, compiler, counters, QueryReadConfig(), 2
    ).count(query)


def test_values_are_merged_ordered_and_cut(client: Mock) -> None:
    counts = {item.filter: item for item in _count(client, BillCountsQuery()).filters}
    listed = {
        name: [(value.value, value.bills) for value in item.values]
        for name, item in counts.items()
    }
    assert listed[BillFilterName.CONGRESS] == [("119", 1), ("118", 3)]
    assert counts[BillFilterName.CONGRESS].left_out == 1
    assert listed[BillFilterName.BILL_TYPE] == [("hr", 5), ("s", 4)]
    assert listed[BillFilterName.PARTY] == [("democratic", 5), ("republican", 4)]
    assert counts[BillFilterName.PARTY].left_out == 0


def test_a_chosen_value_is_always_listed(client: Mock) -> None:
    congress = _count(client, BillCountsQuery(congress=101)).filters[0]
    assert [value.value for value in congress.values] == ["119", "118", "101"]
    assert congress.left_out == 0
    congress = _count(client, BillCountsQuery(congress=90)).filters[0]
    assert (congress.values[-1].value, congress.values[-1].bills) == ("90", 0)
    assert congress.left_out == 1


def test_each_count_ignores_only_its_own_filter(client: Mock) -> None:
    _count(client, BillCountsQuery(congress=118, chamber="House"))
    sent = client.search.call_args.kwargs["body"]["aggs"]
    clauses = {name: str(item["filter"]) for name, item in sent.items()}
    assert "congress" not in clauses["congress"] and "House" in clauses["congress"]
    assert "congress" in clauses["chamber"] and "House" not in clauses["chamber"]
    assert "congress" in clauses["total"] and "House" in clauses["total"]


def test_missing_topics_leave_the_other_counts(client: Mock) -> None:
    response = _count(client, BillCountsQuery())
    assert response.total == 7
    assert response.unavailable == [BillFilterName.TOPIC, BillFilterName.METASUBJECT]
    assert len(response.filters) == 6


def test_topic_bills_are_read_once_per_model() -> None:
    topics = Mock(spec=TopicService)
    topics.latest_model_version.return_value = ("one", None)
    topics.topic_summaries.return_value = {-1: Mock(label="None"), 4: Mock(label="Rivers")}
    topics.metasubject_summaries.return_value = {}
    assigned = Mock(spec=AssignedBillReader)
    assigned.read_all.return_value = [
        BillAssignment(bill_id="bill:1:hr:1", topic_id=4, metasubject_id=None),
        BillAssignment(bill_id="bill:1:hr:2", topic_id=-1, metasubject_id=None),
    ]
    counters = TopicCounters(topics, assigned)
    topic, _ = counters.current()
    assert topic.aggregations() == {
        "values": {"filters": {"filters": {"4": {"terms": {"id": ["bill:1:hr:1"]}}}}}
    }
    counters.current()
    assert assigned.read_all.call_count == 1
    topics.latest_model_version.return_value = ("two", None)
    counters.current()
    assert assigned.read_all.call_count == 2


@pytest.mark.parametrize(("without_filters", "searches"), [(9, 2), (2, 3)])
def test_filters_do_not_decide_on_near_matches(without_filters: int, searches: int) -> None:
    client = Mock(spec=Elasticsearch)
    client.search.side_effect = [_response({}, 3), _response({}, without_filters), _response({}, 8)]
    finder = BillFinder(client, BillQueryBuilder(str.lower))
    found = finder.find("rivers", ["id"], 10, filters=[{"term": {"congress": 118}}])
    assert client.search.call_count == searches
    assert found.total.value == (3 if searches == 2 else 8)
