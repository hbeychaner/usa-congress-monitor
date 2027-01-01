"""Planning and submission of every refresh that is not the bill refresh."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from unittest.mock import Mock

import pytest

from cdm.config.app_config import LedgerConfig
from cdm.config.sources import SourceCatalog, SourceOrigin, WeeklyGroup
from cdm.data_collection.endpoint_registry import get_spec
from cdm.data_collection.specs.congress_list_specs import FIRST_LISTED_CONGRESS
from cdm.ingest.missing_details import MissingDetailReader
from cdm.ingest.resource_config import congress_scoped, date_windowed, static_resources
from cdm.ingest.runner import Resource
from cdm.ingest.unchecked_bills import UncheckedBill, UncheckedBillReader
from cdm.jobs.freshness import RefreshHistory
from cdm.jobs.payloads import (
    DetailResource,
    IngestMode,
    IngestPayload,
    MissingDetailsPayload,
)
from cdm.jobs.store import JobKind, JobStatus, JobStore
from cdm.workers.dispatch import JobDispatcher, JobSubmitter
from cdm.workers.planners import (
    BULK_RESOURCES,
    WEEKLY_DETAIL_RESOURCES,
    CoverageGapPlanner,
    DailyIngestPlanner,
    DetailBackfillPlanner,
    MissingDetailPlanner,
    StaticRefreshPlanner,
    UncheckedBillPlanner,
    VoteRefreshPlanner,
)
from cdm.workers.source_refresh import SourceRefreshScheduler

MONDAY = date(2026, 12, 14)
NEW_CONGRESS = date(2027, 1, 11)


class RefreshHarness:
    def __init__(self, root: Path) -> None:
        self.store = JobStore(root / "jobs.sqlite3")
        self.dispatcher = Mock(spec=JobDispatcher)
        self.bills = Mock(spec=UncheckedBillReader)
        self.bills.before.return_value = []
        self.details = self._reader(DetailResource.BILL)
        self.amendment_details = self._reader(DetailResource.AMENDMENT)
        self.scheduler = SourceRefreshScheduler(
            self.store,
            JobSubmitter(self.store, self.dispatcher),
            SourceCatalog(),
            DailyIngestPlanner(),
            CoverageGapPlanner(self.store, LedgerConfig()),
            StaticRefreshPlanner(SourceCatalog()),
            VoteRefreshPlanner(),
            DetailBackfillPlanner(SourceCatalog()),
            UncheckedBillPlanner(lambda: self.bills),
            MissingDetailPlanner(lambda: [self.details, self.amendment_details]),
        )

    @staticmethod
    def _reader(resource: DetailResource) -> Mock:
        reader = Mock(spec=MissingDetailReader, resource=resource)
        reader.before.side_effect = lambda *_: iter(())
        return reader

    def payloads(self, job_ids: list[str]) -> list[IngestPayload]:
        return [
            IngestPayload.model_validate(self.store.get(job_id)["payload"])
            for job_id in job_ids
        ]

    def finish(self, job_ids: list[str], *, error: str | None = None) -> None:
        for job_id in job_ids:
            self.store.mark_running(job_id)
            if error:
                self.store.mark_failed(job_id, error)
            else:
                self.store.mark_succeeded(job_id)


@pytest.fixture
def harness(tmp_path: Path) -> RefreshHarness:
    return RefreshHarness(tmp_path)


def test_every_api_resource_has_exactly_one_schedule() -> None:
    api = [
        source for source in SourceCatalog().sources
        if source.origin is SourceOrigin.CONGRESS_API
    ]
    assert len({source.key for source in api}) == len(api)
    assert {source.key for source in api} == {r.value for r in Resource} - BULK_RESOURCES
    weekly = {source.key for source in api if source.group is not None}
    assert weekly == {config.resource.value for config in static_resources()}


def test_daily_jobs_cover_each_dated_source_separately(harness: RefreshHarness) -> None:
    payloads = harness.payloads(harness.scheduler.submit_daily(MONDAY))
    resources = [payload.resources for payload in payloads]
    expected = {
        config.resource.value for config in (*date_windowed(), *congress_scoped())
    } - {"bill", "summaries"}
    assert sorted(resources) == [[name] for name in sorted(expected)]
    assert {payload.congress for payload in payloads} == {119}
    assert payloads[0].from_date == "2026-12-12T00:00:00Z"


def test_the_outgoing_congress_keeps_receiving_laws_and_votes(
    harness: RefreshHarness,
) -> None:
    daily = harness.payloads(harness.scheduler.submit_daily(NEW_CONGRESS))
    laws = {p.congress for p in daily if p.resources == ["law"]}
    assert laws == {119, 120}
    assert len([p for p in daily if p.resources == ["member"]]) == 1
    votes = [
        harness.store.get(job)["payload"]
        for job in harness.scheduler.submit_votes(NEW_CONGRESS)
    ]
    assert [(v["congress"], v["may_be_unpublished"]) for v in votes] == [
        (120, True), (119, False),
    ]


def test_votes_are_refreshed_once_per_day(harness: RefreshHarness) -> None:
    (first,) = harness.scheduler.submit_votes(MONDAY)
    assert harness.scheduler.submit_votes(MONDAY) == [first]
    assert harness.scheduler.submit_votes(MONDAY + timedelta(days=1)) != [first]
    assert harness.store.get(first)["kind"] == JobKind.VOTE_REFRESH


def test_a_week_of_nights_refreshes_every_group_once(harness: RefreshHarness) -> None:
    seen: list[set[str]] = []
    for offset in range(7):
        day = MONDAY + timedelta(days=offset)
        jobs = harness.scheduler.submit_weekly_group(day)
        seen.append({r for p in harness.payloads(jobs) for r in p.resources or ()})
        harness.finish(jobs)
    assert seen[-1] == set(), "Six groups leave the seventh night free"
    refreshed = [name for night in seen for name in night]
    assert sorted(refreshed) == sorted(c.resource.value for c in static_resources())


def test_a_new_congress_reopens_a_group_already_refreshed_that_week(
    harness: RefreshHarness,
) -> None:
    saturday = date(2027, 1, 2)
    for offset in range(5, -1, -1):
        harness.finish(
            harness.scheduler.submit_weekly_group(saturday - timedelta(days=offset))
        )
    assert harness.scheduler.submit_weekly_group(saturday) == []
    jobs = harness.scheduler.submit_weekly_group(saturday + timedelta(days=1))
    assert 120 in {payload.congress for payload in harness.payloads(jobs)}


def test_a_group_still_running_is_not_joined_by_another(
    harness: RefreshHarness,
) -> None:
    assert harness.scheduler.submit_weekly_group(MONDAY)
    assert harness.scheduler.submit_weekly_group(MONDAY + timedelta(days=1)) == []


def test_a_failed_group_runs_again_after_the_untried_ones(
    harness: RefreshHarness,
) -> None:
    failed = harness.scheduler.submit_weekly_group(MONDAY)
    harness.finish(failed, error="HTTP 500")
    for offset in range(1, 6):
        jobs = harness.scheduler.submit_weekly_group(MONDAY + timedelta(days=offset))
        assert not set(jobs) & set(failed)
        harness.finish(jobs)
    assert harness.scheduler.submit_weekly_group(MONDAY + timedelta(days=6)) == failed


def test_a_computer_used_two_nights_a_week_still_reaches_every_group(
    harness: RefreshHarness,
) -> None:
    refreshed: set[str] = set()
    for week in range(3):
        for night in (0, 3):
            day = MONDAY + timedelta(weeks=week, days=night)
            jobs = harness.scheduler.submit_weekly_group(day)
            refreshed |= {r for p in harness.payloads(jobs) for r in p.resources or ()}
            harness.finish(jobs)
    assert refreshed == {config.resource.value for config in static_resources()}


def test_weekly_groups_hydrate_only_open_congresses() -> None:
    planner = StaticRefreshPlanner(SourceCatalog())
    payloads = [
        payload for group in WeeklyGroup for payload in planner.payloads(MONDAY, group)
    ]
    assert {payload.schedule_week for payload in payloads} == {"2026-W51"}
    hydrated = [p for p in payloads if p.mode is IngestMode.STATIC_REFRESH_CONGRESS]
    assert {p.congress for p in hydrated} == {119}
    assert all(p.changed_only for p in hydrated)
    assert {Resource((p.resources or [""])[0]) for p in hydrated} <= WEEKLY_DETAIL_RESOURCES
    assert not any(
        p.fetch_items for p in payloads if p.mode is IngestMode.STATIC_REFRESH
    )
    in_transition = planner.payloads(NEW_CONGRESS, WeeklyGroup.AMENDMENTS)
    assert [p.congress for p in in_transition] == [None, 120, 119]


def test_by_congress_specs_render_congress_path() -> None:
    for resource in FIRST_LISTED_CONGRESS:
        spec = get_spec(f"{resource}_list_by_congress")
        assert spec.render_path("https://x", {"congress": 119}).endswith("/119")


def test_an_outage_longer_than_the_lookback_is_filled(harness: RefreshHarness) -> None:
    before = IngestPayload(
        outdir="data/daily", resources=["treaty"],
        from_date="2026-10-20T00:00:00Z", to_date="2026-10-31T00:00:00Z",
        mode=IngestMode.COVERAGE_GAP,
    )
    submitter = JobSubmitter(harness.store, harness.dispatcher)
    old = submitter.submit(JobKind.INGEST, before.to_json())
    harness.finish([old["id"]])
    # A daily window after the outage must not hide the hole before it.
    harness.finish(harness.scheduler.submit_daily(MONDAY))

    now = datetime(2026, 12, 14, 12, tzinfo=UTC)
    spans: list[tuple[str | None, str | None]] = []
    while jobs := harness.scheduler.submit_gaps(now):
        spans += [(p.from_date, p.to_date) for p in harness.payloads(jobs)]
        harness.finish(jobs)
    assert spans[0][0] == "2026-10-31T00:00:00Z"
    assert spans[-1][1] == "2026-12-12T00:00:00Z"
    assert all(a[1] == b[0] for a, b in pairwise(spans))


def test_gap_jobs_never_request_what_govinfo_supplies(harness: RefreshHarness) -> None:
    submitter = JobSubmitter(harness.store, harness.dispatcher)
    old = submitter.submit(
        JobKind.INGEST,
        IngestPayload(
            outdir="data/daily", resources=["bill", "summaries", "member"],
            from_date="2026-12-01T00:00:00Z", to_date="2026-12-20T00:00:00Z",
        ).to_json(),
    )
    harness.finish([old["id"]])
    jobs = harness.scheduler.submit_gaps(datetime(2026, 12, 28, tzinfo=UTC))
    assert {r for p in harness.payloads(jobs) for r in p.resources or ()} == {"member"}
    assert harness.store.get(jobs[0])["status"] == JobStatus.QUEUED


def test_older_details_are_fetched_one_congress_at_a_time_and_only_once(
    harness: RefreshHarness,
) -> None:
    submit = harness.scheduler.submit_older_details
    order: list[tuple[int | None, str]] = []
    while queued := submit(MONDAY):
        assert submit(MONDAY) == []
        payload = harness.payloads(queued)[0]
        assert payload.missing_only and payload.changed_only and payload.fetch_items
        order.append((payload.congress, (payload.resources or [""])[0]))
        harness.finish(queued)
    assert order[:2] == [(118, "senate_communication"), (118, "house_communication")]
    assert order[-1] == (96, "senate_communication")
    assert len(order) == len(set(order)) == (119 - 96) + (119 - 114)


@pytest.mark.parametrize(
    "kind", [JobKind.INGEST, JobKind.INDEX, JobKind.VOTE_REFRESH, JobKind.MISSING_DETAILS]
)
def test_older_details_wait_for_regular_work(
    harness: RefreshHarness, kind: JobKind
) -> None:
    harness.store.create(kind, "regular", {})
    assert harness.scheduler.submit_older_details(MONDAY) == []


def test_older_details_do_not_make_a_source_look_current(harness: RefreshHarness) -> None:
    harness.finish(harness.scheduler.submit_older_details(MONDAY))
    history = RefreshHistory(harness.store.refresh_jobs(""))
    assert all(not history.of(source) for source in SourceCatalog().sources)


def test_bills_known_only_from_a_list_are_fetched_first_in_small_jobs(
    harness: RefreshHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(UncheckedBillPlanner, "BILLS_PER_JOB", 2)
    waiting = [
        UncheckedBill(id=f"bill:{congress}:hr:{number}", congress=congress)
        for congress, number in [(95, 1), (95, 2), (95, 3), (94, 1)]
    ]
    harness.bills.before.side_effect = lambda _: list(waiting)
    chosen: list[list[str]] = []
    for _ in range(4):
        queued = harness.scheduler.submit_older_details(MONDAY)
        (payload,) = harness.payloads(queued)
        harness.finish(queued)
        if payload.resources != ["bill"]:
            break
        assert payload.missing_only and payload.fetch_items and payload.retain_records
        assert {f"bill:{payload.congress}"} == {
            bill.rsplit(":", 2)[0] for bill in payload.bill_ids or []
        }
        chosen.append(payload.bill_ids or [])
        # The source cannot supply the first bill, so it stays on the list.
        waiting = [
            bill for bill in waiting
            if bill.id not in chosen[-1] or bill.id == "bill:95:hr:1"
        ]
    assert chosen == [
        ["bill:95:hr:1", "bill:95:hr:2"], ["bill:95:hr:1", "bill:95:hr:3"],
        ["bill:95:hr:1"], ["bill:94:hr:1"],
    ]
    # A bill that stays unavailable is not requested again and again.
    (payload,) = harness.payloads(harness.scheduler.submit_older_details(MONDAY))
    assert payload.resources == ["senate_communication"]
    harness.bills.before.assert_called_with(119)


def test_bills_lacking_only_a_few_details_come_before_all_other_older_records(
    harness: RefreshHarness,
) -> None:
    harness.bills.before.return_value = [UncheckedBill(id="bill:95:hr:1", congress=95)]
    pages = [["bill:107:hr:1", "bill:107:hr:2"], ["bill:106:hr:1"]]
    harness.details.before.side_effect = lambda *_: iter(pages)
    amendments = [["amendment:107:samdt:1"]]
    harness.amendment_details.before.side_effect = lambda *_: iter(amendments)
    fetched: list[tuple[DetailResource, list[str]]] = []
    for _ in range(3):
        queued = harness.scheduler.submit_older_details(MONDAY)
        (job,) = [harness.store.get(job_id) for job_id in queued]
        assert job["kind"] == JobKind.MISSING_DETAILS
        payload = MissingDetailsPayload.model_validate(job["payload"])
        fetched.append((payload.resource, payload.ids))
        harness.finish(queued)
    assert fetched == [
        *((DetailResource.BILL, page) for page in pages),
        *((DetailResource.AMENDMENT, page) for page in amendments),
    ]
    harness.details.before.assert_called_with(119)
    # Records the source cannot supply are not requested again and again.
    (unchecked,) = harness.payloads(harness.scheduler.submit_older_details(MONDAY))
    assert unchecked.bill_ids == ["bill:95:hr:1"]
