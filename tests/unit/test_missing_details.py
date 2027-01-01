"""Older records receive the details they lack, and nothing else."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from cdm.config.bill_lists import BillListPolicy
from cdm.contracts.hydration import BillDetailKind, DetailEvidence, DetailState
from cdm.ingest.archive import LatestRecordArchive
from cdm.ingest.missing_details import (
    AmendmentDetailTarget,
    BillDetailTarget,
    DetailLoadReport,
    DetailNeed,
    DetailTarget,
    MissingDetailLoader,
    MissingDetailReader,
    StoredDetails,
)
from cdm.ingest.runner import IncompleteIngestError
from cdm.jobs.payloads import DetailResource, MissingDetailsPayload
from cdm.jobs.store import JobKind, JobStatus, JobStore
from cdm.store.bill_merge import BillMerger
from cdm.store.index_manager import IndexManager
from cdm.store.indexer import checked_kinds
from cdm.utils.json_types import JsonObject
from cdm.workers.missing_details_runner import MissingDetailsRunner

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
    def __init__(self, target: DetailTarget) -> None:
        self.reader = Mock(spec=MissingDetailReader)
        self.client = Mock()
        self.write = Mock()
        self.library = Mock(spec=LatestRecordArchive)
        self.loader = MissingDetailLoader(
            target, self.reader, lambda: self.client, self.write, self.library, 2
        )

    def answer(self, responses: dict[str, JsonObject | Exception]) -> None:
        def reply(endpoint: str) -> JsonObject:
            response = responses[endpoint]
            if isinstance(response, Exception):
                raise response
            return response

        self.client.get_json.side_effect = reply

    def written(self) -> list[JsonObject]:
        return [doc for call in self.write.call_args_list for doc in call.args[0]]


@pytest.fixture
def harness() -> LoaderHarness:
    return LoaderHarness(BillDetailTarget())


def test_only_lacking_details_are_requested_and_stored(harness: LoaderHarness) -> None:
    harness.reader.needs.return_value = [
        DetailNeed(id="bill:100:s:378", request=BOTH, checked=[]),
        DetailNeed(id="bill:92:hr:1", request=[BillDetailKind.SUBJECTS], checked=[]),
    ]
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
    harness.reader.needs.return_value = [
        DetailNeed(id="bill:91:hr:1", request=[BillDetailKind.SUBJECTS], checked=[]),
        DetailNeed(id="bill:92:hr:1", request=[BillDetailKind.SUBJECTS], checked=[]),
    ]
    harness.answer({
        "bill/91/hr/1/subjects": requests.HTTPError("404"),
        "bill/92/hr/1/subjects": NO_SUBJECTS,
    })
    report = harness.loader.load(["bill:91:hr:1", "bill:92:hr:1"])
    assert report == DetailLoadReport(requested=2, saved=1, failed=1)
    assert [doc["id"] for doc in harness.written()] == ["bill:92:hr:1"]


def test_a_reference_is_never_stored_as_the_detail(harness: LoaderHarness) -> None:
    harness.reader.needs.return_value = [
        DetailNeed(id="bill:100:s:378", request=[BillDetailKind.COMMITTEES], checked=[]),
    ]
    harness.answer({"bill/100/s/378/committees": {"committees": REFERENCE}})
    harness.loader.load(["bill:100:s:378"])
    (document,) = harness.written()
    assert "committees" not in document
    assert document["checked_details"] == []


AMENDMENT = "amendment:105:samdt:2100"
AMENDMENT_KINDS = [BillDetailKind.ACTIONS, BillDetailKind.COSPONSORS]


def test_an_amendment_receives_its_actions_and_searchable_cosponsors() -> None:
    harness = LoaderHarness(AmendmentDetailTarget())
    harness.reader.needs.return_value = [
        DetailNeed(id=AMENDMENT, request=AMENDMENT_KINDS, checked=[]),
        DetailNeed(
            id="amendment:97:samdt:200", request=[BillDetailKind.ACTIONS],
            checked=[BillDetailKind.COSPONSORS],
        ),
    ]
    actions: JsonObject = {
        "actions": [{"actionDate": "1998-03-04", "text": "Amendment agreed to."}]
    }
    harness.answer({
        "amendment/105/samdt/2100/actions": actions,
        "amendment/105/samdt/2100/cosponsors": {
            "cosponsors": [{
                "bioguideId": "B000243", "firstName": "MAX", "lastName": "BAUCUS",
                "fullName": "Sen. Baucus, Max [D-MT]", "party": "D", "state": "MT",
            }]
        },
        "amendment/97/samdt/200/actions": actions,
    })
    harness.loader.load([AMENDMENT, "amendment:97:samdt:200"])
    with_cosponsor, without = harness.written()
    assert with_cosponsor["cosponsor_bioguide_ids"] == ["B000243"]
    assert with_cosponsor["actions"][0]["text"] == "Amendment agreed to."
    assert "detail_hydration" not in with_cosponsor
    # Amendments are overwritten field by field, so earlier checks must be repeated.
    for document in (with_cosponsor, without):
        assert document["checked_details"] == ["actions", "cosponsors"]
    assert "cosponsors" not in without


@pytest.mark.parametrize(("stored", "empty"), [
    (StoredDetails(actions=REFERENCE), {BillDetailKind.COSPONSORS}),
    (StoredDetails(actions=REFERENCE, cosponsors=REFERENCE), set()),
    # Known only from a list: nothing was asked for yet.
    (StoredDetails(), set()),
])
def test_cosponsors_are_requested_only_where_the_source_has_some(
    stored: StoredDetails, empty: set[BillDetailKind]
) -> None:
    assert AmendmentDetailTarget().known_empty(stored) == empty
    assert BillDetailTarget().known_empty(stored) == set()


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


@pytest.mark.parametrize(("resource", "index"), [
    (DetailResource.BILL, "legislation"), (DetailResource.AMENDMENT, "amendment"),
])
@pytest.mark.parametrize(("failed", "fails"), [(1, False), (20, True)])
def test_a_job_fails_when_the_source_is_unavailable(
    tmp_path: Path, failed: int, fails: bool, resource: DetailResource, index: str
) -> None:
    store = JobStore(tmp_path / "jobs.sqlite3")
    store.create(
        JobKind.MISSING_DETAILS, "details:1",
        MissingDetailsPayload(resource=resource, ids=["a"]).to_json(),
    )
    loader = Mock(spec=MissingDetailLoader)
    loader.load.return_value = DetailLoadReport(
        requested=100, saved=100 - failed, failed=failed
    )
    indexes = Mock(spec=IndexManager)
    runner = MissingDetailsRunner(store, {resource: loader}, indexes, 0.01)
    if fails:
        with pytest.raises(IncompleteIngestError, match="20 of 100"):
            runner.run("details:1")
    else:
        assert runner.run("details:1").records_updated == 99
        assert store.get("details:1")["status"] == JobStatus.SUCCEEDED
    indexes.update.assert_called_once_with(index)
