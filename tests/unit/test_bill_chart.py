"""Charts explain every difference between their numbers and the number of bills found."""

import datetime as dt
from unittest.mock import Mock

import pytest
from elasticsearch import Elasticsearch
from pydantic import ValidationError

from cdm.backend.services.bill_chart import ChartPeriods
from cdm.backend.services.bill_counters import TopicCounters
from cdm.contracts.bill_chart import BillChartQuery, ChartDimension, PeriodState
from cdm.utils.json_types import JsonObject
from tests.search_fixture import SearchServices


def _response(aggregations: JsonObject) -> Mock:
    return Mock(body={
        "timed_out": False, "_shards": {"failed": 0},
        "hits": {"total": {"value": 9}, "hits": []}, "aggregations": aggregations,
    })


def _named(counts: dict[str, int]) -> JsonObject:
    return {"values": {"buckets": {name: {"doc_count": n} for name, n in counts.items()}}}


def _listed(counts: dict[str, int]) -> JsonObject:
    return {"values": {"buckets": [{"key": k, "doc_count": n} for k, n in counts.items()]}}


def _services(*aggregations: JsonObject) -> tuple[Mock, SearchServices]:
    client = Mock(spec=Elasticsearch)
    client.search.side_effect = [_response(item) for item in aggregations]
    return client, SearchServices(client, topics=Mock(spec=TopicCounters))


def test_years_without_bills_are_kept_and_unfinished_ones_marked() -> None:
    _, services = _services({
        "total": {"doc_count": 11}, "introduced": _named({"1972": 1, "2022": 4, "2024": 5}),
    })
    chart = services.charts.chart(BillChartQuery(by=ChartDimension.YEAR))
    groups = {group.value: (group.bills, group.period) for group in chart.groups}
    assert len(groups) == 53
    assert groups["1972"] == (1, PeriodState.BEFORE_RECORDS)
    assert groups["2023"] == (0, PeriodState.COMPLETE)
    assert groups["2024"] == (5, PeriodState.RUNNING)
    assert chart.groups_coverage.without_value == 1
    assert chart.full_text_from is None


def test_groups_left_out_are_counted_with_their_bills() -> None:
    areas = {f"Area {number:02}": 30 - number for number in range(22)}
    _, services = _services({
        "total": {"doc_count": 500}, "policy_area": _listed(areas),
    })
    chart = services.charts.chart(BillChartQuery(by=ChartDimension.POLICY_AREA))
    coverage = chart.groups_coverage
    assert (len(chart.groups), coverage.left_out, coverage.left_out_bills) == (20, 2, 19)
    shown = sum(group.bills for group in chart.groups)
    assert shown + 19 + coverage.without_value == chart.total


def test_parts_are_counted_in_their_group() -> None:
    client, services = _services(
        {
            "total": {"doc_count": 10}, "chamber": _listed({"House": 6, "Senate": 4}),
            "party": _named({"democratic": 5, "republican": 5, "other": 0}),
            "any_party": {"doc_count": 9},
        },
        {"cells": {"values": {"buckets": {
            "House": {"doc_count": 6, **_named({"democratic": 4, "republican": 2})},
            "Senate": {"doc_count": 4, **_named({"democratic": 1, "republican": 3})},
        }}}},
    )
    chart = services.charts.chart(
        BillChartQuery(by=ChartDimension.CHAMBER, split=ChartDimension.PARTY, congress=118)
    )
    assert [part.label for part in chart.parts] == ["Democratic", "Republican"]
    assert [group.parts for group in chart.groups] == [[4, 2], [1, 3]]
    # One bill has sponsors of both parties.
    assert chart.parts_coverage is not None
    assert chart.parts_coverage.several_values
    assert chart.parts_coverage.without_value == 1
    queries = [str(call.kwargs["body"]["query"]) for call in client.search.call_args_list]
    assert queries[0] == queries[1] and "118" in queries[0]


def test_searched_words_warn_about_bills_without_full_text() -> None:
    for congress, expected in (("100", 1989), ("101", None)):
        # The first answer decides whether near matches are needed.
        _, services = _services({}, {
            "total": {"doc_count": 1}, "congress": _listed({congress: 1}),
        })
        chart = services.charts.chart(
            BillChartQuery(query="water", by=ChartDimension.CONGRESS)
        )
        assert chart.full_text_from == expected


def test_a_search_without_results_has_no_groups() -> None:
    client, services = _services({
        "total": {"doc_count": 0}, "introduced": _named({}), "chamber": _listed({}),
    })
    chart = services.charts.chart(
        BillChartQuery(by=ChartDimension.YEAR, split=ChartDimension.CHAMBER)
    )
    assert (chart.total, chart.groups, chart.parts) == (0, [], [])
    assert client.search.call_count == 1


@pytest.mark.parametrize("split", ["year", "congress", "party"])
def test_impossible_parts_are_rejected(split: str) -> None:
    with pytest.raises(ValidationError, match="split must differ"):
        BillChartQuery.model_validate({"by": "party", "split": split})


@pytest.mark.parametrize(("until", "expected"), [
    (dt.date(2027, 1, 2), PeriodState.RUNNING), (dt.date(2027, 1, 3), PeriodState.COMPLETE),
])
def test_a_congress_ends_when_the_next_begins(until: dt.date, expected: PeriodState) -> None:
    assert ChartPeriods(93, until).state(ChartDimension.CONGRESS, "119") is expected
