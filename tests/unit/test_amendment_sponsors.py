"""Keeping amendments searchable by sponsor."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from unittest.mock import Mock

import pytest

from cdm.store.amendment_sponsors import AmendmentSponsorRepair
from cdm.store.indexer import to_document
from cdm.utils.json_types import JsonObject

MEMBER: JsonObject = {"bioguide_id": "A000360", "full_name": "Sen. Example"}


def test_a_list_entry_without_sponsors_leaves_the_stored_ids_alone() -> None:
    listed = to_document({"id": "amendment:118:samdt:1", "purpose": "X"}, "amendment")
    assert "sponsor_bioguide_ids" not in listed
    assert "cosponsor_bioguide_ids" not in listed


def test_details_set_the_sponsor_ids() -> None:
    record: JsonObject = {"id": "amendment:118:samdt:1", "sponsors": [MEMBER]}
    assert to_document(record, "amendment")["sponsor_bioguide_ids"] == ["A000360"]


@pytest.fixture
def written(monkeypatch: pytest.MonkeyPatch) -> list[JsonObject]:
    sources: dict[str, JsonObject] = {
        "wiped": {"sponsors": [MEMBER], "sponsor_bioguide_ids": []},
        "absent": {"sponsors": [MEMBER]},
        "correct": {"sponsors": [MEMBER], "sponsor_bioguide_ids": ["A000360"]},
        "committee": {"sponsors": [{}], "sponsor_bioguide_ids": []},
        "none": {},
    }
    hits = [
        {"_id": name, "_seq_no": 4, "_primary_term": 1, "_source": source}
        for name, source in sources.items()
    ]
    actions: list[JsonObject] = []

    def fake_bulk(
        _: object, updates: Iterable[JsonObject], **__: object
    ) -> Iterator[tuple[bool, JsonObject]]:
        for update in updates:
            actions.append(update)
            yield update["_id"] != "absent", {}

    monkeypatch.setattr("cdm.store.amendment_sponsors.scan", lambda *_, **__: iter(hits))
    monkeypatch.setattr("cdm.store.amendment_sponsors.streaming_bulk", fake_bulk)
    return actions


def test_only_amendments_with_wrong_ids_are_updated(written: list[JsonObject]) -> None:
    report = AmendmentSponsorRepair(Mock()).run(write=True)
    assert [action["_id"] for action in written] == ["wiped", "absent"]
    assert written[0]["doc"] == {"sponsor_bioguide_ids": ["A000360"]}
    assert written[0]["if_seq_no"] == 4
    assert (report.checked, report.outdated) == (5, 2)
    assert (report.updated, report.not_updated) == (1, 1)


def test_a_trial_run_writes_nothing(written: list[JsonObject]) -> None:
    report = AmendmentSponsorRepair(Mock()).run(write=False)
    assert report.outdated == 2 and written == []
