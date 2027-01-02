"""Every filter and order selects the expected bills on the real mapping."""

import os
from collections.abc import Iterator
from unittest.mock import Mock
from uuid import uuid4

import pytest
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from cdm.backend.services.bill_counters import ClauseCounter, TopicCounters
from cdm.backend.services.bill_scope_resolver import (
    BillScopeResolver,
    RelationshipQuery,
    ResolvedScope,
)
from cdm.backend.services.bill_vote_index import BillVoteIndex
from cdm.contracts.bill_chart import BillChartQuery, ChartDimension
from cdm.contracts.bill_filters import (
    BillCountsQuery,
    BillFilterName,
    BillListQuery,
    BillScanQuery,
    SearchQuery,
)
from cdm.contracts.relationships import BillScopeKind, RelationshipScope
from cdm.store.index_manager import load_definitions
from cdm.utils.json_types import JsonObject
from tests.search_fixture import SearchServices

LAW = "bill:107:hr:1"
SENATE = "bill:118:s:2"
RESOLUTION = "bill:118:hjres:3"
SPARSE = "bill:95:hr:4"
ALL = [LAW, SENATE, RESOLUTION, SPARSE]


def bill(identity: str, kind: str, **fields: object) -> JsonObject:
    _, congress, _, number = identity.split(":")
    return {
        "id": identity, "source_type": "bill", "congress": int(congress), "type": kind,
        "number": number, "title": "Harbor Act", "title_lemma": "harbor act", **fields,
    }


BILLS = [
    bill(
        LAW, "HR", origin_chamber="House", sponsors=[{"party": "R"}],
        sponsor_bioguide_ids=["B000589"], laws=[{"number": "107-110"}],
        committees=[{
            "system_code": "hsed00", "subcommittees": [{"system_code": "hsed14"}],
        }],
        policy_area={"name": "Education"}, introduced_date="2001-03-22",
        latest_action={"action_date": "2002-01-08"}, update_date="2020-01-01",
    ),
    bill(
        SENATE, "s", origin_chamber="Senate", sponsors=[{"party": "I"}],
        sponsor_bioguide_ids=["S000033"], committees=[{"system_code": "ssju00"}],
        subjects={"legislative_subjects": [{"name": "Education"}]},
        introduced_date="2023-02-01", latest_action={"action_date": "2023-02-02"},
        update_date="2024-01-01",
    ),
    bill(
        RESOLUTION, "hjres", origin_chamber="House", sponsors=[{"party": "D"}],
        sponsor_bioguide_ids=["A000370"], introduced_date="2023-05-05",
        latest_action={"action_date": "2023-05-05"}, update_date="2023-06-01",
    ),
    bill(SPARSE, "hr", origin_chamber="House", update_date="2025-01-01"),
]


class IndexedServer:
    """The temporary index, for tests that change it."""

    def __init__(self, client: Elasticsearch, index: str) -> None:
        self.client = client
        self.index = index

    def add(self, document: JsonObject) -> None:
        self.client.index(
            index=self.index, id=str(document["id"]), document=document, refresh=True
        )

    def remove(self, ids: list[str]) -> None:
        for item in ids:
            self.client.delete(index=self.index, id=item, refresh=True)


@pytest.fixture(scope="module")
def server() -> Iterator[IndexedServer]:
    url = os.environ.get("QUERY_READS_TEST_URL")
    if not url:
        pytest.skip("Set QUERY_READS_TEST_URL to an isolated Elasticsearch server")
    client = Elasticsearch(url, request_timeout=30)
    index = f"bill-filters-test-{uuid4().hex}"
    try:
        client.indices.create(
            index=index, mappings=load_definitions()["legislation"]["mappings"]
        )
        bulk(
            client, ({"_index": index, "_id": b["id"], "_source": b} for b in BILLS),
            refresh="wait_for",
        )
        yield IndexedServer(client, index)
    finally:
        client.indices.delete(index=index, ignore_unavailable=True)
        client.close()


@pytest.fixture(scope="module")
def services(server: IndexedServer) -> SearchServices:
    scopes = Mock(spec=BillScopeResolver)
    scopes.resolve.side_effect = lambda query: assigned(query)
    votes = Mock(
        spec=BillVoteIndex,
        **{"counts.return_value": {}},
    )
    votes.bill_ids.side_effect = lambda congress: [
        item for item in (LAW, RESOLUTION) if congress is None or f":{congress}:" in item
    ]
    redirected = Mock(spec=Elasticsearch)
    redirected.search.side_effect = lambda **request: server.client.search(
        **{**request, **({} if "pit" in request.get("body", {}) else {"index": server.index})}
    )
    redirected.open_point_in_time.side_effect = lambda **request: (
        server.client.open_point_in_time(**{**request, "index": server.index})
    )
    redirected.options.return_value = server.client
    topics = Mock(spec=TopicCounters, **{"current.return_value": [
        ClauseCounter(BillFilterName.TOPIC, {"7": {"terms": {"id": [LAW, SENATE]}}}, {}),
        ClauseCounter(
            BillFilterName.METASUBJECT, {"2": {"terms": {"id": [SENATE, RESOLUTION]}}}, {}
        ),
    ]})
    return SearchServices(redirected, votes=votes, scopes=scopes, topics=topics)


def assigned(query: RelationshipQuery) -> ResolvedScope:
    by_topic = query.topic is not None
    bills = [LAW, SENATE] if by_topic else [SENATE, RESOLUTION]
    return ResolvedScope(
        bill_ids=[
            item for item in bills
            if query.congress is None or f":{query.congress}:" in item
        ],
        scope=RelationshipScope(
            kind=BillScopeKind.TOPIC if by_topic else BillScopeKind.METASUBJECT, bills=2
        ),
    )


@pytest.mark.parametrize(("filters", "expected"), [
    ({}, ALL),
    ({"congress": 118}, [SENATE, RESOLUTION]),
    ({"bill_type": "hr"}, [LAW, SPARSE]),
    ({"chamber": "Senate"}, [SENATE]),
    ({"sponsor": "b000589"}, [LAW]),
    ({"party": "republican"}, [LAW]),
    ({"party": "democratic"}, [RESOLUTION]),
    # A bill without a known sponsor belongs to no party.
    ({"party": "other"}, [SENATE]),
    ({"committee": "hsed00"}, [LAW]),
    ({"committee": "hsed14"}, [LAW]),
    ({"policy_area": "Education"}, [LAW]),
    ({"subject": "Education"}, [LAW, SENATE]),
    ({"topic": 7}, [LAW, SENATE]),
    ({"metasubject": 2}, [SENATE, RESOLUTION]),
    ({"topic": 7, "metasubject": 2}, [SENATE]),
    ({"introduced_from": "2023-02-01"}, [SENATE, RESOLUTION]),
    ({"introduced_to": "2023-02-01"}, [LAW, SENATE]),
    ({"introduced_from": "2023-02-01", "introduced_to": "2023-02-01"}, [SENATE]),
    ({"enacted": True}, [LAW]),
    ({"enacted": False}, [SENATE, RESOLUTION, SPARSE]),
    ({"has_votes": True}, [LAW, RESOLUTION]),
    ({"chamber": "House", "enacted": False, "congress": 118}, [RESOLUTION]),
    ({"subject": "Education", "party": "republican", "has_votes": True}, [LAW]),
    ({"chamber": "Senate", "enacted": True}, []),
])
@pytest.mark.parametrize("text", [None, "harbor act"])
def test_each_filter_alone_and_combined(
    services: SearchServices, text: str | None, filters: dict[str, object],
    expected: list[str],
) -> None:
    page = services.bills.list_bills(BillListQuery.model_validate({"query": text, **filters}))
    assert sorted(item.bill_id for item in page.bills) == sorted(expected)
    assert page.total == len(expected)
    if text:
        found = services.search.search(
            SearchQuery.model_validate({"q": text, "types": "bill", **filters})
        )
        assert [item.id for item in found.results] == [b.bill_id for b in page.bills]


@pytest.mark.parametrize("given", [
    {}, {"query": "harbor act"}, {"query": '"harbor act"', "chamber": "House"},
    {"query": "harbr act"}, {"congress": 118, "party": "democratic"},
    {"topic": 7, "committee": "hsed00"}, {"has_votes": True, "enacted": False},
    {"topic": 7, "congress": 118}, {"has_votes": True, "congress": 118},
])
def test_choosing_a_counted_value_returns_that_many_bills(
    services: SearchServices, given: dict[str, object]
) -> None:
    counts = services.counts.count(BillCountsQuery.model_validate(given))
    assert counts.total == services.bills.list_bills(BillListQuery.model_validate(given)).total
    assert len(counts.filters) == 8
    assert any(item.values for item in counts.filters)
    for item in counts.filters:
        for value in item.values:
            chosen = {**given, item.filter.value: value.value}
            page = services.bills.list_bills(BillListQuery.model_validate(chosen))
            assert page.total == value.bills, (item.filter, value)


@pytest.mark.parametrize("given", [{}, {"query": "harbor act"}, {"congress": 118}])
@pytest.mark.parametrize("split", [None, *(item for item in ChartDimension if not item.is_period)])
@pytest.mark.parametrize("by", list(ChartDimension))
def test_every_number_of_a_chart_is_that_of_its_search(
    services: SearchServices, by: ChartDimension, split: ChartDimension | None,
    given: dict[str, object],
) -> None:
    if by is split:
        return
    chart = services.charts.chart(
        BillChartQuery.model_validate({**given, "by": by, "split": split})
    )

    def chosen(dimension: ChartDimension, value: str) -> dict[str, object]:
        if dimension is ChartDimension.YEAR:
            return {"introduced_from": f"{value}-01-01", "introduced_to": f"{value}-12-31"}
        return {dimension.value: value}

    def found(filters: dict[str, object]) -> int:
        return services.bills.list_bills(BillListQuery.model_validate(filters)).total

    assert chart.total == found(given)
    counted = sum(group.bills for group in chart.groups)
    assert counted + chart.groups_coverage.without_value == chart.total
    for group in chart.groups:
        if not group.bills:
            continue
        bills = {**given, **chosen(by, group.value)}
        assert found(bills) == group.bills
        for part, count in zip(chart.parts, group.parts, strict=True):
            assert split is not None
            assert found({**bills, **chosen(split, part.value)}) == count


@pytest.mark.parametrize(("sort", "expected"), [
    ("introduced", [RESOLUTION, SENATE, LAW, SPARSE]),
    ("latest_action", [RESOLUTION, SENATE, LAW, SPARSE]),
    ("updated", [SPARSE, SENATE, RESOLUTION, LAW]),
    ("relevance", [LAW, RESOLUTION, SENATE, SPARSE]),
])
def test_orders_and_pages_agree_in_both_searches(
    services: SearchServices, sort: str, expected: list[str]
) -> None:
    page = services.bills.list_bills(
        BillListQuery.model_validate({"query": "harbor", "sort": sort})
    )
    assert [item.bill_id for item in page.bills] == expected
    paged = [
        item.id
        for number in range(1, 5)
        for item in services.search.search(SearchQuery.model_validate(
            {"q": "harbor", "types": "bill", "sort": sort, "limit": 1, "page": number}
        )).results
    ]
    assert paged == expected


@pytest.mark.parametrize("sort", ["introduced", "updated", "relevance"])
def test_all_bills_are_read_once_while_the_index_changes(
    services: SearchServices, server: IndexedServer, sort: str
) -> None:
    search = {"query": "harbor", "sort": sort}
    listed = services.bills.list_bills(BillListQuery.model_validate(search))
    read: list[str] = []
    cursor: str | None = None
    for step in range(len(ALL)):
        part = services.bills.scan(
            BillScanQuery.model_validate({**search, "limit": 1, "cursor": cursor})
        )
        read += [item.bill_id for item in part.bills]
        assert part.total == len(ALL)
        cursor = part.next_cursor
        # Neither a new bill nor a removed one may move the following pages.
        server.add(bill(f"bill:119:hr:{900 + step}", "hr", update_date="2026-01-01"))
    assert cursor is None
    assert read == [item.bill_id for item in listed.bills]
    server.remove([f"bill:119:hr:{900 + step}" for step in range(len(ALL))])
