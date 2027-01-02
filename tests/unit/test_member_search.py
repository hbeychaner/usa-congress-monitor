"""The member query uses only fields that the index can search."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from cdm.store.index_manager import load_definitions
from cdm.store.member_search import MemberQueryBuilder

BUILDER = MemberQueryBuilder({"New York": "NY", "Ohio": "OH"})
CLAUSES = ("term", "terms", "match", "prefix", "span_term")


def _fields(node: object) -> Iterator[str]:
    if isinstance(node, list):
        for item in node:
            yield from _fields(item)
    elif isinstance(node, dict):
        for key, value in node.items():
            if key == "span_first":
                yield from _fields(value["match"])
            elif key in CLAUSES:
                yield from (name for name in value if name != "boost")
            else:
                yield from _fields(value)


@pytest.mark.parametrize("text", ["Bernie Sanders", '"Nancy Pelosi"', "ny", "a", '"'])
def test_every_searched_field_is_indexed(text: str) -> None:
    indexed = load_definitions()["member"]["mappings"]["properties"]

    assert set(_fields(BUILDER.build(text))) <= set(indexed)


def test_titles_and_initials_are_not_required() -> None:
    query = BUILDER.build("Rep. John A. Boehner")
    words = next(part for part in query["bool"]["should"] if "bool" in part)

    assert len(words["bool"]["must"]) == 2


@pytest.mark.parametrize("text", ['"John Boehner"', "“John Boehner”"])
def test_quoted_text_is_not_split_into_words(text: str) -> None:
    query = BUILDER.build(text)

    assert not any("bool" in part for part in query["bool"]["should"])
