"""Stored bills lose their print marks, and nothing else about them changes."""

import logging
import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from elasticsearch import Elasticsearch

from cdm.store import lemma_refresh, print_mark_repair
from cdm.store.index_manager import load_definitions
from cdm.store.lemma_refresh import LemmaUpdater
from cdm.store.print_mark_repair import PrintMarkRepair
from cdm.utils.json_types import JsonObject
from cdm.utils.lemmatize import lemmatize_text

STRUCK, QUOTED, PLAIN = "bill:103:s:1", "bill:110:hr:2", "bill:118:hr:3"
BILLS: dict[str, JsonObject] = {
    STRUCK: {
        "title": "Antarctic Act", "full_text": "-T-h-e -A-n-t-a-r-c-t-i-c -L-a-w",
        "full_text_lemma": "-t h e -a n t a r c t i c -l a w",
    },
    QUOTED: {
        "title": "Lantern Act", "full_text": "cited as the ``Lantern Act''",
        "full_text_lemma": "cite ` ` lantern act",
    },
    PLAIN: {
        "title": "Harbor Act", "full_text": "the harbor", "full_text_lemma": "harbor",
    },
}


@pytest.fixture
def index(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[Elasticsearch, str]]:
    url = os.environ.get("QUERY_READS_TEST_URL")
    if not url:
        pytest.skip("Set QUERY_READS_TEST_URL to an isolated Elasticsearch server")
    client = Elasticsearch(url, request_timeout=30)
    name = f"print-marks-test-{uuid4().hex}"
    for module in (lemma_refresh, print_mark_repair):
        monkeypatch.setattr(module, "read_alias", lambda _: name)
        monkeypatch.setattr(module, "write_alias", lambda _: name)
    try:
        client.indices.create(
            index=name, mappings=load_definitions()["legislation"]["mappings"]
        )
        for bill_id, document in BILLS.items():
            client.index(index=name, id=bill_id, document=document)
        client.indices.refresh(index=name)
        yield client, name
    finally:
        client.indices.delete(index=name, ignore_unavailable=True)
        client.close()


def test_only_marked_lemmas_change(index: tuple[Elasticsearch, str]) -> None:
    client, name = index
    repair = PrintMarkRepair(
        client, LemmaUpdater(client, lemmatize_text), logging.getLogger(__name__)
    )

    struck = repair.recompute_struck_text()
    client.indices.refresh(index=name)
    quoted = repair.drop_quote_marks(limit=10, per_second=100)
    again = repair.drop_quote_marks(limit=10, per_second=100)

    stored = {key: client.get(index=name, id=key)["_source"] for key in BILLS}
    assert (struck.selected, struck.updated) == (1, 1)
    assert (quoted.found, quoted.updated, again.found) == (1, 1, 0)
    assert stored[STRUCK]["full_text_lemma"] == "antarctic law"
    assert stored[QUOTED]["full_text_lemma"] == "cite lantern act"
    assert client.get(index=name, id=PLAIN)["_version"] == 1
    for key, document in BILLS.items():
        assert {**stored[key], "full_text_lemma": ""} == {**document, "full_text_lemma": ""}
