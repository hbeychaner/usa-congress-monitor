"""Turns each periodic refresh into durable jobs."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from itertools import chain

from pydantic import BaseModel

from cdm.config.sources import SourceCatalog, WeeklyGroup
from cdm.jobs.freshness import RefreshHistory
from cdm.jobs.payloads import IngestPayload
from cdm.jobs.store import JobKind, JobRow, JobStatus, JobStore
from cdm.workers.dispatch import JobSubmitter
from cdm.workers.planners import (
    CoverageGapPlanner,
    DailyIngestPlanner,
    DetailBackfillPlanner,
    MissingDetailPlanner,
    StaticRefreshPlanner,
    UncheckedBillPlanner,
    VoteRefreshPlanner,
)


class _GroupProgress(BaseModel):
    """What the ledger says about one weekly group's jobs for this week."""

    group: WeeklyGroup
    payloads: list[IngestPayload]
    statuses: list[JobStatus | None]
    last_started: str

    _SETTLED = frozenset({JobStatus.SUCCEEDED, JobStatus.CANCELLED})
    _ACTIVE = frozenset({JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING})

    @property
    def settled(self) -> bool:
        return all(status in self._SETTLED for status in self.statuses)

    @property
    def active(self) -> bool:
        return any(status in self._ACTIVE for status in self.statuses)


class SourceRefreshScheduler:
    """Submits the jobs that keep every non-bill source current."""

    HISTORY = timedelta(days=90)

    def __init__(
        self,
        store: JobStore,
        submitter: JobSubmitter,
        sources: SourceCatalog,
        daily: DailyIngestPlanner,
        gaps: CoverageGapPlanner,
        weekly: StaticRefreshPlanner,
        votes: VoteRefreshPlanner,
        older_details: DetailBackfillPlanner,
        unchecked_bills: UncheckedBillPlanner,
        missing_details: MissingDetailPlanner,
    ) -> None:
        self._store = store
        self._submitter = submitter
        self._sources = sources
        self._daily = daily
        self._gaps = gaps
        self._weekly = weekly
        self._votes = votes
        self._older_details = older_details
        self._unchecked_bills = unchecked_bills
        self._missing_details = missing_details

    def submit_daily(self, today: date) -> list[str]:
        return [self._submit(payload)["id"] for payload in self._daily.payloads(today)]

    def submit_gaps(self, now: datetime) -> list[str]:
        return [
            self._submitter.submit(
                JobKind.INGEST, payload.to_json(), dispatch_existing=False
            )["id"]
            for payload in self._gaps.payloads(now)
        ]

    def submit_votes(self, today: date) -> list[str]:
        return [
            self._submitter.submit(JobKind.VOTE_REFRESH, payload.to_json())["id"]
            for payload in self._votes.payloads(today)
        ]

    def submit_weekly_group(self, today: date) -> list[str]:
        """Queue the group that was refreshed longest ago, one per night.

        Choosing by history rather than by weekday lets a computer that is often
        off reach every group in turn, and retries a failed group the same week.
        """
        since = datetime.combine(today, time(), UTC) - self.HISTORY
        history = RefreshHistory(self._store.refresh_jobs(since.isoformat()))
        groups = [self._progress(group, today, history) for group in WeeklyGroup]
        if any(group.active for group in groups):
            return []
        waiting = [group for group in groups if not group.settled]
        if not waiting:
            return []
        chosen = min(waiting, key=lambda group: group.last_started)
        return [self._submit(payload)["id"] for payload in chosen.payloads]

    def submit_older_details(self, today: date) -> list[str]:
        """Queue the next job only when idle, so regular refreshes never wait long."""
        if any(
            self._store.has_active(kind)
            for kind in (
                JobKind.INGEST, JobKind.INDEX, JobKind.VOTE_REFRESH, JobKind.MISSING_DETAILS
            )
        ):
            return []
        # One or two requests complete these; an unchecked bill needs nine or more.
        for details in self._missing_details.payloads(today):
            if not self._submitter.exists(JobKind.MISSING_DETAILS, details.to_json()):
                job = self._submitter.submit(JobKind.MISSING_DETAILS, details.to_json())
                return [job["id"]]
        for payload in chain(
            self._unchecked_bills.payloads(today), self._older_details.payloads(today)
        ):
            if not self._submitter.exists(JobKind.INGEST, payload.to_json()):
                return [self._submit(payload)["id"]]
        return []

    def _progress(
        self, group: WeeklyGroup, today: date, history: RefreshHistory
    ) -> _GroupProgress:
        payloads = self._weekly.payloads(today, group)
        jobs = [
            self._submitter.find(JobKind.INGEST, payload.to_json())
            for payload in payloads
        ]
        return _GroupProgress(
            group=group,
            payloads=payloads,
            statuses=[JobStatus(job["status"]) if job else None for job in jobs],
            last_started=max(
                (
                    run.started
                    for source in self._sources.in_group(group)
                    for run in history.of(source)
                ),
                default="",
            ),
        )

    def _submit(self, payload: IngestPayload) -> JobRow:
        return self._submitter.submit(JobKind.INGEST, payload.to_json())
