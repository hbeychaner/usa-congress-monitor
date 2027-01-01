"""What the coverage report promises, without a search server."""

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import Mock

import pytest
from elasticsearch import ConnectionTimeout, Elasticsearch

from cdm.config.coverage import CoverageSettings
from cdm.contracts.api import CoverageState
from cdm.coverage.catalog import (
    COVERAGE_ENTRIES,
    CountMethod,
    CoverageCatalog,
    CoverageEntry,
    CoverageField,
    FieldNeed,
)
from cdm.coverage.service import CoverageService, IndexCoverageCounter
from cdm.ingest.runner import Resource
from cdm.store.index_manager import load_definitions

NOW = datetime(2027, 1, 1, tzinfo=UTC)
ENTRY = CoverageEntry(
    title="Hearings", resources=("hearing",), checked_by=("formats",),
    fields=(
        CoverageField(title="Title", paths=("title",), need=FieldNeed.REQUIRED),
        CoverageField(title="Meeting", paths=("meeting",)),
    ),
)
COUNTS = {
    "0.present": {"doc_count": 9}, "1.present": {"doc_count": 3}, "1.none": {"doc_count": 5},
}


def test_every_resource_is_described_exactly_once() -> None:
    described = [name for entry in COVERAGE_ENTRIES for name in entry.resources]
    assert len(described) == len(set(described))
    # Summaries are stored on their bill and counted there.
    assert {r.value for r in Resource} - {Resource.SUMMARIES.value} <= set(described)
    assert len({entry.index for entry in COVERAGE_ENTRIES}) == len(COVERAGE_ENTRIES)


def test_fields_counted_through_the_index_are_indexed() -> None:
    properties = load_definitions()["legislation"]["mappings"]["properties"]
    (bills,) = [e for e in COVERAGE_ENTRIES if e.method is CountMethod.INDEXED]
    for field in bills.fields:
        for path in field.paths:
            node: dict[str, Any] = {"properties": properties}
            for part in path.split("."):
                node = node["properties"][part]
            assert (node.get("type") == "nested") is field.nested
            assert node.get("index", True) and node.get("enabled", True)


@pytest.fixture
def client() -> Mock:
    client = Mock(spec=Elasticsearch)
    client.options.return_value = client
    client.search.return_value = reply(
        {
            "fields": {"buckets": COUNTS},
            "updated": {"value_as_string": "2026-12-29T00:00:00.000Z"},
            "congresses": {"buckets": [
                {"key": 119, "doc_count": 10, "fields": {"buckets": COUNTS}},
            ]},
        }
    )
    client.indices = Mock()
    client.indices.get_settings.return_value = Mock(
        body={
            "congress-hearing": {"settings": {"index": {"creation_date": "0"}}},
            "congress-new": {"settings": {"index": {"creation_date": "0"}}},
        }
    )
    client.count.return_value = {"count": 7}
    return client


def reply(aggregations: dict[str, object]) -> Mock:
    body: dict[str, Any] = {
        "timed_out": False, "_shards": {"failed": 0},
        "hits": {"total": {"value": 10}}, "aggregations": aggregations,
    }
    answer = Mock(body=body)
    answer.__getitem__ = lambda _, key: body[key]
    return answer


def service(client: Mock, now: list[datetime]) -> CoverageService:
    return CoverageService(
        client, CoverageCatalog((ENTRY,)), CoverageSettings(), lambda: now[0]
    )


def test_every_record_falls_into_one_of_four_groups(client: Mock) -> None:
    item = IndexCoverageCounter(client, CoverageSettings()).count(ENTRY)
    for fields in (item.fields, item.congresses[0].fields):
        title, meeting = fields
        assert (title.present, title.missing, title.unconfirmed) == (9, 1, 0)
        assert (meeting.present, meeting.none_at_source) == (3, 5)
        assert (meeting.missing, meeting.unconfirmed) == (0, 2)
    assert (item.first_congress, item.last_congress, item.records) == (119, 119, 10)


def test_indexes_without_a_description_are_not_measured(client: Mock) -> None:
    hearing, other = service(client, [NOW]).report().indexes
    assert hearing.state is CoverageState.MEASURED
    assert (other.index, other.state, other.records) == (
        "congress-new", CoverageState.NOT_MEASURED, 7,
    )
    assert other.fields == []


def test_a_failed_index_has_no_numbers_and_is_tried_again(client: Mock) -> None:
    answer = client.search.return_value
    client.search.side_effect = [ConnectionTimeout("slow"), answer]
    reports = service(client, [NOW])
    failed = reports.report().indexes[0]
    assert failed.state is CoverageState.FAILED and failed.records is None
    assert failed.error == "ConnectionTimeout" and failed.fields == []
    assert reports.report().indexes[0].state is CoverageState.MEASURED


def test_a_report_is_kept_for_ten_minutes(client: Mock) -> None:
    now = [NOW]
    reports = service(client, now)
    first = reports.report()
    now[0] = NOW + timedelta(minutes=9)
    assert reports.report() is first
    now[0] = NOW + timedelta(minutes=11)
    assert reports.report() is not first


def test_the_report_only_reads(client: Mock) -> None:
    service(client, [NOW]).report()
    used = {call[0].split("().")[-1] for call in client.method_calls}
    assert used <= {"options", "search", "count", "indices.get_settings"}
