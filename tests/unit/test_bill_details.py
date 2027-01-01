"""Older bills receive the committees and subjects they lack, and nothing else."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from cdm.config.bill_lists import BillListPolicy
from cdm.contracts.hydration import BillDetailKind, DetailEvidence, DetailState
from cdm.ingest.archive import LatestRecordArchive
from cdm.ingest.bill_details import (
    BillDetailLoader,
    DetailLoadReport,
    MissingDetailReader,
)
from cdm.ingest.runner import IncompleteIngestError
from cdm.jobs.payloads import BillDetailsPayload
from cdm.jobs.store import JobKind, JobStatus, JobStore
from cdm.store.bill_merge import BillMerger
from cdm.store.bill_writer import BillWriter
from cdm.store.index_manager import IndexManager
from cdm.store.indexer import checked_kinds
from cdm.utils.json_types import JsonObject
from cdm.workers.bill_details_runner import BillDetailsRunner

REFERENCE: JsonObject = {"count": 1, "url": "https://api.congress.gov/v3/bill/100/s/378"}
COMMITTEES: JsonObject = {
    "committees": [{
        "name": "Finance Committee", "systemCode": "ssfi00", "chamber": "Senate",
        "activities": [{"name": "Referred To", "date": "1987-01-22T05:00:15Z"}],
        "subcommittees": [{"name": "Trade", "systemCode": "ssfi12"}],
    }],
    "pagination": {"count": 1},
}
SUBJECTS: JsonObject = {
    "subjects": {
        "legislativeSubjects": [{"name": "Tariff"}], "policyArea": {"name": "Trade"},
    },
    "pagination": {"count": 2},
}
NO_SUBJECTS: JsonObject = {
    "subjects": {"legislativeSubjects": []}, "pagination": {"count": 0},
}
BOTH = [BillDetailKind.COMMITTEES, BillDetailKind.SUBJECTS]


class LoaderHarness:
    def __init__(self, root: Path) -> None:
        self.reader = Mock(spec=MissingDetailReader)
        self.client = Mock()
        self.writer = Mock(spec=BillWriter)
        self.library = Mock(spec=LatestRecordArchive)
        self.loader = BillDetailLoader(
            self.reader, lambda: self.client, self.writer, self.library, 2
        )

    def answer(self, responses: dict[str, JsonObject | Exception]) -> None:
        def reply(endpoint: str) -> JsonObject:
            response = responses[endpoint]
            if isinstance(response, Exception):
                raise response
            return response

        self.client.get_json.side_effect = reply

    def written(self) -> list[JsonObject]:
        return [doc for call in self.writer.write.call_args_list for doc in call.args[1]]


@pytest.fixture
def harness(tmp_path: Path) -> LoaderHarness:
    return LoaderHarness(tmp_path)


def test_only_lacking_details_are_requested_and_stored(harness: LoaderHarness) -> None:
    harness.reader.needs.return_value = {
        "bill:100:s:378": BOTH, "bill:92:hr:1": [BillDetailKind.SUBJECTS],
    }
    harness.answer({
        "bill/100/s/378/committees": COMMITTEES, "bill/100/s/378/subjects": SUBJECTS,
        "bill/92/hr/1/subjects": NO_SUBJECTS,
    })
    report = harness.loader.load(["bill:100:s:378", "bill:92:hr:1"])
    assert report == DetailLoadReport(requested=2, saved=2, failed=0)
    assert harness.client.get_json.call_count == 3
    senate, house = harness.written()
    assert set(senate) == {
        "id", "committees", "subjects", "detail_hydration", "checked_details",
        "source_type",
    }
    (committee,) = senate["committees"]
    assert committee["system_code"] == "ssfi00"
    assert committee["subcommittees"][0]["system_code"] == "ssfi12"
    assert senate["subjects"]["legislative_subjects"] == [{"name": "Tariff"}]
    assert senate["checked_details"] == ["committees", "subjects"]
    # Having none is recorded, so the bill is not asked for again.
    assert house["checked_details"] == ["subjects"]
    assert "committees" not in house
    assert harness.library.write.call_count == 2


def test_an_unavailable_bill_does_not_stop_the_others(harness: LoaderHarness) -> None:
    harness.reader.needs.return_value = {
        "bill:91:hr:1": [BillDetailKind.SUBJECTS], "bill:92:hr:1": [BillDetailKind.SUBJECTS],
    }
    harness.answer({
        "bill/91/hr/1/subjects": requests.HTTPError("404"),
        "bill/92/hr/1/subjects": NO_SUBJECTS,
    })
    report = harness.loader.load(["bill:91:hr:1", "bill:92:hr:1"])
    assert report == DetailLoadReport(requested=2, saved=1, failed=1)
    assert [doc["id"] for doc in harness.written()] == ["bill:92:hr:1"]


def test_a_reference_is_never_stored_as_the_detail(harness: LoaderHarness) -> None:
    harness.reader.needs.return_value = {"bill:100:s:378": [BillDetailKind.COMMITTEES]}
    harness.answer({"bill/100/s/378/committees": {"committees": REFERENCE}})
    harness.loader.load(["bill:100:s:378"])
    (document,) = harness.written()
    assert "committees" not in document
    assert document["checked_details"] == []


def test_received_details_replace_the_reference_and_change_nothing_else() -> None:
    merger = BillMerger(BillListPolicy())
    stored: JsonObject = {
        "id": "bill:100:s:378", "title": "Act", "actions": [{"text": "Introduced"}],
        "committees": REFERENCE, "subjects": {"legislative_subjects": []},
        "checked_details": ["committees"],
    }
    merged = merger.merge(stored, {
        "id": "bill:100:s:378", "committees": [{"system_code": "ssfi00"}],
        "subjects": {"legislative_subjects": [{"name": "Tariff"}]},
        "checked_details": ["subjects"],
    })
    assert merged == {
        **stored, "committees": [{"system_code": "ssfi00"}],
        "subjects": {"legislative_subjects": [{"name": "Tariff"}]},
        "checked_details": ["committees", "subjects"],
    }
    assert merger.merge(stored, {"committees": []})["committees"] == []
    kept: JsonObject = {"committees": [{"system_code": "ssfi00"}]}
    assert merger.merge(kept, {"committees": []}) == kept


def test_only_details_received_in_full_count_as_checked() -> None:
    received = DetailEvidence(
        page_count=1, fetched_count=0, state=DetailState.EXPANDED, complete=True, reason="ok"
    )
    partial = received.model_copy(update={"complete": False})
    assert checked_kinds({
        BillDetailKind.SUBJECTS: received, BillDetailKind.COMMITTEES: partial,
    }) == ["subjects"]


@pytest.mark.parametrize(("failed", "fails"), [(1, False), (20, True)])
def test_a_job_fails_when_the_source_is_unavailable(
    tmp_path: Path, failed: int, fails: bool
) -> None:
    store = JobStore(tmp_path / "jobs.sqlite3")
    store.create(
        JobKind.BILL_DETAILS, "details:1", BillDetailsPayload(bill_ids=["a"]).to_json()
    )
    loader = Mock(spec=BillDetailLoader)
    loader.load.return_value = DetailLoadReport(
        requested=100, saved=100 - failed, failed=failed
    )
    indexes = Mock(spec=IndexManager)
    runner = BillDetailsRunner(store, loader, indexes, 0.01)
    if fails:
        with pytest.raises(IncompleteIngestError, match="20 of 100"):
            runner.run("details:1")
    else:
        assert runner.run("details:1").bills_updated == 99
        assert store.get("details:1")["status"] == JobStatus.SUCCEEDED
    indexes.update.assert_called_once_with("legislation")
