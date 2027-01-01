"""The counts are right on the real mapping, for both ways of reading fields."""

import os
from collections.abc import Iterator
from unittest.mock import Mock
from uuid import uuid4

import pytest
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from cdm.config.coverage import CoverageSettings
from cdm.contracts.api import FieldCoverage, IndexCoverage
from cdm.coverage.catalog import CoverageCatalog
from cdm.coverage.service import IndexCoverageCounter
from cdm.store.index_manager import load_definitions
from cdm.utils.json_types import JsonObject

COSPONSOR = [{"bioguide_id": "A000001"}]
VERSIONS = [{"type": "ih"}]


def bill(number: int, **fields: object) -> JsonObject:
    return {
        "id": f"bill:109:hr:{number}", "source_type": "bill", "congress": 109,
        "title": "Act", "update_date": f"2026-01-0{number}", **fields,
    }


BILLS = [
    bill(1, hydration_status="complete", committees=[{"system_code": "hsju00"}], cosponsors=COSPONSOR, text_versions=VERSIONS),
    bill(2, source_metadata=[{"source": "govinfo:billstatus"}], full_text_lemma="word"),
    bill(
        3, committees={"count": 1, "url": "https://api.congress.gov/v3/bill/109/hr/3"},
        checked_details=["subjects"],
    ),
    # Text of a bill is its own document in old indexes, and not a record.
    {**bill(4), "source_type": "bill_text"},
]
HEARINGS: list[JsonObject] = [
    {"congress": 118, "title": "Oversight", "formats": [{"type": "PDF"}], "update_date": "2026-02-03T04:05:06Z"},
    {"congress": "119", "title": "  ", "committees": [], "formats": [{"type": "PDF"}], "associated_meeting": {"id": 1}},
    {"congress": None, "title": "Budget"},
]


@pytest.fixture(scope="module")
def server() -> Iterator[Elasticsearch]:
    url = os.environ.get("QUERY_READS_TEST_URL")
    if not url:
        pytest.skip("Set QUERY_READS_TEST_URL to an isolated Elasticsearch server")
    client = Elasticsearch(url, request_timeout=30)
    yield client
    client.close()


def measure(
    server: Elasticsearch, resource: str, definition: str, records: list[JsonObject]
) -> IndexCoverage:
    index = f"coverage-test-{uuid4().hex}"
    try:
        server.indices.create(
            index=index, mappings=load_definitions()[definition]["mappings"]
        )
        bulk(server, ({"_index": index, "_source": r} for r in records), refresh="wait_for")
        redirected = Mock(spec=Elasticsearch)
        redirected.options.return_value = redirected
        redirected.search.side_effect = lambda **request: server.search(
            **{**request, "index": index}
        )
        entry = CoverageCatalog().named(resource)
        assert entry is not None
        return IndexCoverageCounter(redirected, CoverageSettings()).count(entry)
    finally:
        server.indices.delete(index=index, ignore_unavailable=True)


def counts(fields: list[FieldCoverage], title: str) -> tuple[int, int, int, int]:
    (field,) = [field for field in fields if field.title == title]
    return field.present, field.none_at_source, field.missing, field.unconfirmed


def test_bills(server: Elasticsearch) -> None:
    item = measure(server, "bill", "legislation", BILLS)
    assert item.records == 3
    for fields in (item.fields, item.congresses[0].fields):
        assert counts(fields, "Title") == (3, 0, 0, 0)
        assert counts(fields, "Actions") == (0, 0, 3, 0)
        # Bill 2 was checked in full, so it has no cosponsors; bill 3 never was.
        assert counts(fields, "Cosponsors") == (1, 1, 0, 1)
        # A count with a link is no committee, and "complete" does not vouch for it.
        assert counts(fields, "Committees") == (1, 1, 0, 1)
        assert counts(fields, "Subjects") == (0, 2, 0, 1)
        # Bill 1 lists a text version whose text is not stored.
        assert counts(fields, "Text") == (1, 0, 1, 1)
    assert (item.updated_at or "").startswith("2026-01-03")


def test_stored_records(server: Elasticsearch) -> None:
    item = measure(server, "hearing", "hearing", HEARINGS)
    assert item.records == 3
    assert counts(item.fields, "Title") == (2, 0, 1, 0)
    assert counts(item.fields, "Committees") == (0, 0, 3, 0)
    assert counts(item.fields, "Meeting") == (1, 2, 0, 0)
    assert [(c.congress, c.records) for c in item.congresses] == [(119, 1), (118, 1)]
    assert (item.updated_at or "").startswith("2026-02-03")


def test_amendments(server: Elasticsearch) -> None:
    link = {"count": 2, "url": "https://api.congress.gov/v3/amendment/117/samdt/1"}
    item = measure(server, "amendment", "amendment", [
        {"congress": 117, "actions": link, "cosponsors": link},
        {"congress": 117, "actions": [{"text": "Agreed to"}], "cosponsors": [{"bioguide_id": "A000001"}], "checked_details": ["actions", "cosponsors"]},
        {"congress": 117, "actions": [{"text": "Offered"}], "cosponsors": [], "checked_details": ["actions", "cosponsors"]},
    ])
    # A count with a link is neither the list nor proof that there is none.
    assert counts(item.fields, "Actions") == (2, 0, 1, 0)
    assert counts(item.fields, "Cosponsors") == (1, 1, 0, 1)
