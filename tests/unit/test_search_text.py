"""Quoted phrases are required; everything else is searched as before."""

from unittest.mock import Mock

import pytest
from elasticsearch import Elasticsearch

from cdm.store.bill_search import BillFinder, BillQueryBuilder
from cdm.store.search_text import SearchText


@pytest.mark.parametrize(
    ("text", "phrases", "words"),
    [
        ('"clean water"', ("clean water",), ""),
        ('"clean  water" grants', ("clean water",), "grants"),
        ('tax "small business" credit "rural area"', ("small business", "rural area"), "tax credit"),
        ("“clean water”", ("clean water",), ""),
        ('"clean water', (), "clean water"),
        ('"clean water" "act', ("clean water",), "act"),
        ('"" water', (), "water"),
        ("veterans' care", (), "veterans' care"),
    ],
)
def test_phrases_are_separated_from_words(text: str, phrases: tuple[str, ...], words: str) -> None:
    assert SearchText.parse(text) == SearchText(phrases=phrases, words=words)


def _search(text: str) -> Mock:
    client = Mock(spec=Elasticsearch)
    client.search.return_value = Mock(body={
        "timed_out": False, "_shards": {"failed": 0}, "hits": {"total": {"value": 0}, "hits": []},
    })
    BillFinder(client, BillQueryBuilder(str.lower)).find(text, ["id"], 10)
    return client.search


def test_near_matches_are_never_added_to_a_quoted_phrase() -> None:
    search = _search('"clean watr"')
    assert search.call_count == 1
    assert "fuzziness" not in str(search.call_args)


def test_every_phrase_and_the_other_words_are_required() -> None:
    query = _search('"clean water" "rural area" grant').call_args.kwargs["body"]["query"]
    (quoted,) = query["bool"]["must"]
    assert len(quoted["bool"]["must"]) == 3


def test_a_quoted_bill_number_is_searched_as_text() -> None:
    assert "match_phrase" in str(_search('"H.R. 3590"').call_args)
    assert "match_phrase" not in str(_search("H.R. 3590").call_args)
