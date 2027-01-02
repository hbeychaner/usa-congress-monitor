"""Bills are found and ordered as people expect, on the real mapping."""

import json
import os
import time
from collections import Counter
from collections.abc import Iterator
from enum import StrEnum
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import pytest
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk
from pydantic import BaseModel, TypeAdapter

from cdm.config import get_config
from cdm.container import Container
from cdm.contracts.bill_filters import BillListQuery, SearchQuery
from cdm.store.index_manager import load_definitions
from cdm.utils.json_types import JsonObject
from tests.search_fixture import SearchServices

REAL = "bill:107:hr:1"
REPEAL = "bill:118:hr:20"
MENTION = "bill:119:hr:30"
SUMMARY_ONLY = "bill:95:hr:40"
SPONSORED = "bill:119:s:50"
CASES = Path(__file__).parents[1] / "fixtures" / "bill_searches.json"


def bill(identity: str, title: str, **fields: object) -> JsonObject:
    _, congress, kind, number = identity.split(":")
    return {
        "id": identity, "source_type": "bill", "congress": int(congress), "type": kind,
        "number": number, "title": title, "title_lemma": title.lower(), **fields,
    }


@pytest.fixture(scope="module")
def client() -> Iterator[Mock]:
    """The real client, redirected from the read alias to a temporary index."""
    url = os.environ.get("QUERY_READS_TEST_URL")
    if not url:
        pytest.skip("Set QUERY_READS_TEST_URL to an isolated Elasticsearch server")
    server = Elasticsearch(url, request_timeout=30)
    index = f"bill-search-test-{uuid4().hex}"
    documents = [
        bill(
            REAL, "To close the gap with flexibility and choice",
            titles=[{"title": "Harbor Lights Act"}], laws=[{"number": "107-110"}],
        ),
        bill(REPEAL, "A bill to repeal certain parts of the Harbor Lights Act"),
        bill(
            MENTION, "Coastal Funding Act",
            full_text=(
                "To amend the HARBOR LIGHTS ACT (33 U.S.C. 1251); strike Section 2.--Insert\n"
                "``lantern keeper,'' to the extent practicable\u2014and cost-sharing of any kind.."
            ),
            full_text_lemma="amend harbor lights act strike section insert lantern keeper",
        ),
        bill(
            SUMMARY_ONLY, "A bill for other purposes",
            summaries=[{
                "text": "Requires a lantern keeper report on annual brightness.",
                "text_lemma": "require lantern keeper report annual brightness",
            }],
        ),
        bill(
            SPONSORED, "Inland Waters Act",
            sponsors=[{"full_name": "Sen. Quillfeather, Ada [D-CA]"}],
            subjects={"legislative_subjects": [{"name": "Lakes and rivers"}]},
        ),
    ]
    mappings = load_definitions()["legislation"]["mappings"]
    try:
        server.indices.create(index=index, mappings=mappings)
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
        ("harbor lights act", [REAL, REPEAL, MENTION]),
        ("H.R. 30", [MENTION]),
        ("119 hr 30", [MENTION]),
        ("bill:95:hr:40", [SUMMARY_ONLY]),
        ("lantern keeper", [MENTION, SUMMARY_ONLY]),
        ("annual brightness", [SUMMARY_ONLY]),
        ("lantern keeper strike annually section", [MENTION]),
        ("quillfeather", [SPONSORED]),
        ("LAKES AND RIVERS", [SPONSORED]),
        ("inlnd waters", [SPONSORED]),
        ("zebra", []),
        ('"harbor lights act"', [REAL, REPEAL, MENTION]),
        ('"lights harbor act"', []),
        ('"lantern keeper report"', [SUMMARY_ONLY]),
        ("“lantern keeper” strike", [MENTION]),
        ('"harbor lights" "lantern keeper"', [MENTION]),
        ('"harbor lights" lantern', [MENTION]),
        ('"inlnd waters"', []),
        ('"lantern keeper strike annually section"', []),
        ('"Section 2 insert"', [MENTION]),
        ('"section 2.--insert lantern keeper to the extent practicable"', [MENTION]),
        ('"section 2.--insert lantern keeper to the extent practical"', []),
        ('"33 U.S.C. 1251"', [MENTION]),
        ('"any kind"', [MENTION]),
        ('"extents practicable"', []),
        ('"lantern keepers"', []),
        ('"a"', [SUMMARY_ONLY, REPEAL]),
        ('"2"', [MENTION]),
    ],
)
def test_expected_bills_in_expected_order(
    client: Mock, text: str, expected: list[str]
) -> None:
    services = SearchServices(client)
    page = services.bills.list_bills(BillListQuery(query=text))
    results = services.search.search(SearchQuery(q=text, types="bill")).results
    found = [item.id for item in results]
    if text == "lantern keeper":
        found, expected = sorted(found), sorted(expected)
        assert sorted(item.bill_id for item in page.bills) == expected
    else:
        assert [item.bill_id for item in page.bills] == expected
    assert found == expected
    assert page.total == len(expected)


class SearchKind(StrEnum):
    NAME = "name"
    MISSPELLING = "misspelling"
    TEXT = "text"
    SUMMARY = "summary"
    EXAMPLE = "example"
    LAST_PAGE = "last_page"
    SUBJECT = "subject"


class SearchCase(BaseModel):
    kind: SearchKind
    query: str
    expected: list[str] = []
    expected_subject: str | None = None


@pytest.mark.skipif(
    not os.environ.get("SEARCH_QUALITY_TEST"),
    reason="Set SEARCH_QUALITY_TEST=1 to search the configured, fully loaded index",
)
def test_fixed_searches_on_the_full_index() -> None:
    cases = TypeAdapter(list[SearchCase]).validate_python(json.loads(CASES.read_text()))
    finder = Container(get_config()).bill_finder
    finder.find("load the language model first", ["id"], 1)
    missed: list[SearchCase] = []
    seconds: list[float] = []
    for case in cases:
        started = time.perf_counter()
        hits = finder.find(case.query, ["subjects", "policy_area"], 10).hits
        seconds.append(time.perf_counter() - started)
        if case.expected_subject:
            matching = sum(case.expected_subject in str(hit.source) for hit in hits)
            found = matching >= 5
        else:
            found = any(hit.id in case.expected for hit in hits)
        if not found:
            missed.append(case)
    slow = sorted(seconds)[int(len(seconds) * 0.95)]
    print(Counter(case.kind.value for case in cases), f"95% within {slow:.2f} s")
    for case in missed:
        print("missed:", case.kind.value, case.query)
    assert len(missed) <= 4
    assert slow <= 1
