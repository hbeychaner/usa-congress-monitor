"""The durable roll-call refresh, from Voteview's response to the ledger."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests
from elasticsearch import Elasticsearch

from cdm.ingest.motion_texts import BillActionMotionTexts
from cdm.ingest.vote_classes import VoteClassifier
from cdm.ingest.voteview import CsvKind, VoteIngestor, VoteviewClient
from cdm.jobs.payloads import VoteRefreshPayload
from cdm.jobs.store import JobKind, JobStatus, JobStore
from cdm.workers.failures import FailureClassifier
from cdm.workers.vote_runner import VoteRefreshOutcome, VoteRefreshRunner

CSV = {
    CsvKind.MEMBERS: "congress,chamber,icpsr,party_code,bioguide_id\n120,House,1,100,A000001\n",
    CsvKind.ROLLCALLS: "congress,chamber,rollnumber,date\n120,House,1,2027-01-06\n",
    CsvKind.VOTES: "congress,chamber,rollnumber,icpsr,cast_code\n120,House,1,1,1\n",
}


class Voteview:
    """Serves the House files; the Senate has none until its first vote."""

    def __init__(self, senate_status: int) -> None:
        self.senate_status = senate_status

    def get(self, url: str, *, timeout: int) -> requests.Response:
        del timeout
        kind, name = url.rsplit("/", 2)[-2:]
        response = requests.Response()
        response.url = url
        response.status_code = 200 if name.startswith("H") else self.senate_status
        response._content = CSV[CsvKind(kind)].encode()
        return response


class VoteHarness:
    def __init__(self, root: Path, senate_status: int) -> None:
        self.store = JobStore(root / "jobs.sqlite3")
        self.runner = VoteRefreshRunner(
            self.store,
            VoteIngestor(
                Mock(spec=Elasticsearch),
                VoteviewClient(root / "cache", session=Voteview(senate_status)),  # type: ignore[arg-type]
                VoteClassifier(Mock(spec=BillActionMotionTexts)),
            ),
        )

    def job(self, *, may_be_unpublished: bool) -> str:
        payload = VoteRefreshPayload(
            congress=120, refresh_date=date(2027, 1, 7),
            may_be_unpublished=may_be_unpublished,
        )
        self.store.create(JobKind.VOTE_REFRESH, "votes:1", payload.to_json())
        return "votes:1"


def test_one_chamber_can_publish_before_the_other(tmp_path: Path) -> None:
    harness = VoteHarness(tmp_path, 404)
    job_id = harness.job(may_be_unpublished=True)
    with patch("cdm.ingest.voteview.bulk_upsert") as upsert:
        upsert.side_effect = lambda _client, _kind, documents, **_: {
            "updated": len(list(documents))
        }
        result = harness.runner.run(job_id)
    assert (result.status, result.roll_calls) == (VoteRefreshOutcome.INDEXED, 1)
    assert harness.store.get(job_id)["status"] == JobStatus.SUCCEEDED


@pytest.mark.parametrize(
    ("status", "may_be_unpublished", "transient"),
    [(404, False, False), (503, True, True)],
)
def test_missing_or_broken_files_are_failures(
    tmp_path: Path, status: int, may_be_unpublished: bool, transient: bool
) -> None:
    harness = VoteHarness(tmp_path, status)
    job_id = harness.job(may_be_unpublished=may_be_unpublished)
    with (
        patch("cdm.ingest.voteview.bulk_upsert", return_value={"updated": 1}),
        pytest.raises(requests.HTTPError) as failure,
    ):
        harness.runner.run(job_id)
    assert FailureClassifier().is_transient(failure.value) is transient


def test_a_finished_refresh_is_not_repeated(tmp_path: Path) -> None:
    harness = VoteHarness(tmp_path, 404)
    job_id = harness.job(may_be_unpublished=True)
    with patch("cdm.ingest.voteview.bulk_upsert", return_value={"updated": 1}):
        harness.runner.run(job_id)
        assert harness.runner.run(job_id).skipped is True
