"""Members are found by name, state and party, and not by one stray word."""

import os
from collections.abc import Iterator
from unittest.mock import Mock
from uuid import uuid4

import pytest
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from cdm.contracts.bill_filters import SearchQuery
from cdm.store.index_manager import load_definitions
from cdm.utils.json_types import JsonObject
from tests.search_fixture import SearchServices

BOEHNER = "B000589"
JOHN = "J000174"
SANDERS = "S000033"
CRENSHAW = "C001045"
SCHUMER = "S000148"
DENTON = "D000259"


def member(identity: str, name: str, state: str, party: str) -> JsonObject:
    return {
        "id": f"person:{identity}", "bioguide_id": identity, "name": name,
        "state": state, "party_name": party,
    }


@pytest.fixture(scope="module")
def client() -> Iterator[Mock]:
    """The real client, redirected from the read alias to a temporary index."""
    url = os.environ.get("QUERY_READS_TEST_URL")
    if not url:
        pytest.skip("Set QUERY_READS_TEST_URL to an isolated Elasticsearch server")
    server = Elasticsearch(url, request_timeout=30)
    index = f"member-search-test-{uuid4().hex}"
    documents = [
        member(BOEHNER, "Boehner, John A.", "Ohio", "Republican"),
        member(JOHN, "John, Christopher", "Louisiana", "Democratic"),
        member(SANDERS, "Sanders, Bernard", "Vermont", "Independent"),
        member(CRENSHAW, "Crenshaw, Ander", "Florida", "Republican"),
        member(SCHUMER, "Schumer, Charles E.", "New York", "Democratic"),
        member(DENTON, "Denton, Jeremiah A.", "Alabama", "Republican"),
    ]
    try:
        server.indices.create(index=index, mappings=load_definitions()["member"]["mappings"])
        bulk(
            server,
            ({"_index": index, "_id": item["id"], "_source": item} for item in documents),
            refresh="wait_for",
        )
        redirected = Mock(spec=Elasticsearch)
        redirected.search.side_effect = lambda **request: server.search(
            **{**request, "index": index}
        )
        yield redirected
    finally:
        server.indices.delete(index=index, ignore_unavailable=True)
        server.close()


@pytest.mark.parametrize(
    "text,expected",
    [
        ("John A. Boehner", [BOEHNER]),
        ("boehner", [BOEHNER]),
        ("Bohner", [BOEHNER]),
        ('"John Boehner"', [BOEHNER]),
        ("Senator Sanders", [SANDERS, CRENSHAW]),
        ("Bernie Sanders", [SANDERS]),
        ("sanders vermont", [SANDERS]),
        ("New York", [SCHUMER]),
        ("ny", [SCHUMER]),
        ("republican ohio", [BOEHNER]),
        (SCHUMER, [SCHUMER]),
        ('"means testing, if the debtor is a disabled veteran"', []),
        ("means testing, if the debtor is a disabled veteran", []),
        ("affordable care act", []),
    ],
)
def test_expected_members(client: Mock, text: str, expected: list[str]) -> None:
    page = SearchServices(client).search.search(SearchQuery(q=text, types="member"))

    assert [item.id for item in page.results] == expected
