"""Which refresh counts as a source's last success, and when it is overdue."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from cdm.config.app_config import SchedulerConfig
from cdm.config.schedules import ScheduleCatalog, ScheduleName
from cdm.config.sources import DataSourceName, SourceCatalog
from cdm.config.topic_analysis import TopicTrainingOptions
from cdm.contracts.api import FreshnessState, SourceFreshness
from cdm.jobs.analytics import GraphRequest, TopicRequest
from cdm.jobs.freshness import SourceFreshnessService
from cdm.jobs.payloads import (
    GovInfoPackagePayload,
    IngestMode,
    IngestPayload,
    VoteRefreshPayload,
)
from cdm.jobs.store import JobKind, JobStore
from cdm.utils.json_types import JsonObject


class LedgerHarness:
    def __init__(self, root: Path) -> None:
        self.store = JobStore(root / "jobs.sqlite3")
        self.count = 0

    def job(self, kind: JobKind, payload: JsonObject, *, succeeds: bool = True) -> None:
        self.count += 1
        job_id = f"{kind}:{self.count}"
        self.store.create(kind, job_id, payload)
        self.store.mark_running(job_id)
        if succeeds:
            self.store.mark_succeeded(job_id)
        else:
            self.store.mark_failed(job_id, "boom")

    def package(self, measure: str, day: date, *, succeeds: bool = True) -> None:
        self.job(
            JobKind.GOVINFO_BULK,
            GovInfoPackagePayload(
                collection="BILLSTATUS", congress=119, measure_type=measure,
                package_id=measure, url="https://example.test", outdir="data",
                refresh_date=day,
            ).to_json(),
            succeeds=succeeds,
        )

    def ingest(self, payload: IngestPayload, *, succeeds: bool = True) -> None:
        self.job(JobKind.INGEST, payload.to_json(), succeeds=succeeds)

    def report(
        self, *, later: timedelta = timedelta(), disabled: frozenset[ScheduleName] = frozenset()
    ) -> dict[DataSourceName, SourceFreshness]:
        service = SourceFreshnessService(
            self.store, SourceCatalog(), ScheduleCatalog(disabled)
        )
        return {
            source.name: source
            for source in service.report(datetime.now(UTC) + later).sources
        }


@pytest.fixture
def ledger(tmp_path: Path) -> LedgerHarness:
    return LedgerHarness(tmp_path)


def test_every_source_is_reported_even_before_its_first_refresh(
    ledger: LedgerHarness,
) -> None:
    report = ledger.report(disabled=SchedulerConfig.model_construct().disabled_schedules)
    assert set(report) == set(DataSourceName)
    assert {source.state for source in report.values()} == {FreshnessState.NEVER}


def test_a_day_counts_only_when_all_its_files_succeeded(ledger: LedgerHarness) -> None:
    ledger.package("hr", date(2026, 12, 1))
    ledger.package("s", date(2026, 12, 1))
    complete = ledger.report()[DataSourceName.BILL_STATUS]
    ledger.package("hr", date(2026, 12, 2))
    ledger.package("s", date(2026, 12, 2), succeeds=False)
    partial = ledger.report()[DataSourceName.BILL_STATUS]
    assert partial.last_success_at == complete.last_success_at
    assert (complete.last_run_failed, partial.last_run_failed) == (False, True)


def test_age_turns_a_current_source_overdue(ledger: LedgerHarness) -> None:
    ledger.job(
        JobKind.VOTE_REFRESH,
        VoteRefreshPayload(congress=119, refresh_date=date(2026, 12, 1)).to_json(),
    )
    votes = DataSourceName.ROLL_CALLS
    assert ledger.report()[votes].state is FreshnessState.CURRENT
    late = ledger.report(later=timedelta(days=3))[votes]
    assert (late.state, late.age_hours) == (FreshnessState.OVERDUE, 72.0)
    off = ledger.report(disabled=frozenset({ScheduleName.VOTE_REFRESH}))[votes]
    assert off.state is FreshnessState.DISABLED


def test_a_weekly_source_needs_both_its_list_and_its_details(
    ledger: LedgerHarness,
) -> None:
    listing = IngestPayload(
        outdir="data", resources=["hearing"], schedule_week="2026-W50",
        mode=IngestMode.STATIC_REFRESH,
    )
    details = listing.model_copy(
        update={"mode": IngestMode.STATIC_REFRESH_CONGRESS, "congress": 119}
    )
    ledger.ingest(listing)
    ledger.ingest(details, succeeds=False)
    assert ledger.report()[DataSourceName.HEARINGS].state is FreshnessState.NEVER


def test_backfills_and_previews_do_not_count_as_refreshes(ledger: LedgerHarness) -> None:
    ledger.ingest(IngestPayload(outdir="data", resources=["member"]))
    ledger.ingest(
        IngestPayload(outdir="data", resources=["member"], mode=IngestMode.COVERAGE_GAP)
    )
    ledger.job(
        JobKind.TOPIC_TRAINING,
        TopicRequest(options=TopicTrainingOptions(max_docs=5)).model_dump(mode="json"),
    )
    ledger.job(JobKind.MEMBER_GRAPH, GraphRequest().model_dump(mode="json"))
    report = ledger.report()
    assert report[DataSourceName.MEMBERS].state is FreshnessState.NEVER
    assert report[DataSourceName.TOPICS].state is FreshnessState.NEVER
    assert report[DataSourceName.MEMBER_GRAPH].state is FreshnessState.CURRENT
