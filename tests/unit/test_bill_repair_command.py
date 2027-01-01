"""The manual Congress.gov bill repair: naming, selection and visible failure."""

from __future__ import annotations

import argparse
from unittest.mock import Mock

import pytest

from cdm.config import get_config
from cdm.ingest.pipeline import ResourceResult
from cdm.ingest.runner import Resource
from cdm.ingest.stale_bills import SelectedBillFilter
from cdm.jobs.payloads import IngestPayload
from cdm.jobs.store import JobKind
from cdm.models.bills import BillMetadata
from cdm.workers.ingest_runner import IncompleteIngestError, IngestJobRunner
from scripts import repair_bills


class TestBillReference:
    @pytest.mark.parametrize("name", ["hr12", "HR 12", "hr.12", " hr-12 "])
    def test_common_spellings_name_the_same_bill(self, name: str) -> None:
        assert repair_bills.BillReference.canonical_id(119, name) == "bill:119:hr:12"

    @pytest.mark.parametrize("name", ["12", "xyz12", "hr0", "hr12;ls", ""])
    def test_other_text_is_rejected(self, name: str) -> None:
        with pytest.raises(argparse.ArgumentTypeError):
            repair_bills.BillReference.canonical_id(119, name)


class TestRepairSelection:
    def test_filter_keeps_only_named_bills(self) -> None:
        listed = [
            BillMetadata.model_validate(
                {
                    "congress": 119, "type": "HR", "number": number, "title": "T",
                    "url": f"https://api.congress.gov/v3/bill/119/hr/{number}",
                }
            )
            for number in ("1", "2")
        ]
        selected = SelectedBillFilter(["bill:119:hr:2"])
        assert [selected.needs_refresh(meta) for meta in listed] == [False, True]

    def test_a_bill_that_was_not_saved_fails_the_job(self) -> None:
        payload = IngestPayload(outdir="x", bill_ids=["bill:119:hr:1", "bill:119:hr:2"])
        result = ResourceResult(resource=Resource.BILL, success=True, item_count=1)
        with pytest.raises(ValueError, match="Saved 1 of 2"):
            IngestJobRunner._check_selected(payload, [result])
        result.item_count = 2
        IngestJobRunner._check_selected(payload, [result])

    @pytest.mark.parametrize(("failed", "fails"), [(1, False), (500, True)])
    def test_loading_older_bills_tolerates_a_few_failures(
        self, failed: int, fails: bool
    ) -> None:
        runner = IngestJobRunner.__new__(IngestJobRunner)
        runner._queues = get_config().queue
        payload = IngestPayload(
            outdir="x", missing_only=True,
            bill_ids=[f"bill:94:hr:{number}" for number in range(1000)],
        )
        result = ResourceResult(
            Resource.BILL, success=True, item_count=1000 - failed, failed_count=failed
        )
        IngestJobRunner._check_selected(payload, [result])
        if fails:
            with pytest.raises(IncompleteIngestError):
                runner._check_complete(payload, [result])
        else:
            runner._check_complete(payload, [result])


def test_command_queues_one_ingest_job(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    container = Mock()
    submit = container.return_value.job_submitter.submit
    submit.return_value = {"id": "ingest:1", "status": "queued"}
    monkeypatch.setattr(repair_bills, "OperationsContainer", container)
    monkeypatch.setattr("sys.argv", ["repair_bills", "--congress", "119", "hr1", "s2"])
    repair_bills.main()
    kind, payload = submit.call_args.args
    assert kind == JobKind.INGEST.value
    assert payload["bill_ids"] == ["bill:119:hr:1", "bill:119:s:2"]
    assert capsys.readouterr().out == "ingest:1\tqueued\n"
