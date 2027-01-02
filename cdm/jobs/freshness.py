"""When each data source last completed a refresh, read from the job ledger."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from datetime import datetime, timedelta

from pydantic import BaseModel, TypeAdapter

from cdm.config.schedules import ScheduleCatalog
from cdm.config.sources import DataSource, DataSourceName, SourceCatalog
from cdm.contracts.api import (
    FreshnessState,
    SourceFreshness,
    SourceFreshnessResponse,
)
from cdm.jobs.analytics import AnalysisRequest
from cdm.jobs.payloads import GovInfoPackagePayload, IngestMode, IngestPayload
from cdm.jobs.store import JobKind, JobRow, JobStatus, JobStore


class RefreshRun(BaseModel):
    """The jobs that together refresh one source once."""

    started: str
    finished: str | None
    statuses: set[JobStatus]

    @classmethod
    def of(cls, jobs: list[JobRow]) -> RefreshRun:
        return cls(
            started=max(job["created_at"] for job in jobs),
            finished=max((job["finished_at"] or "" for job in jobs), default="") or None,
            statuses={JobStatus(job["status"]) for job in jobs},
        )

    @property
    def succeeded(self) -> bool:
        return self.statuses == {JobStatus.SUCCEEDED}

    @property
    def failed(self) -> bool:
        return bool(self.statuses & {JobStatus.FAILED, JobStatus.CANCELLED})


class RefreshHistory:
    """Groups ledger jobs into runs, keyed by the source they refreshed."""

    # Gap and repair jobs fill older windows; they do not make a source current.
    _REFRESH_MODES = frozenset(
        {
            IngestMode.DAILY_INCREMENTAL,
            IngestMode.STATIC_REFRESH,
            IngestMode.STATIC_REFRESH_CONGRESS,
        }
    )

    def __init__(self, jobs: Iterable[JobRow]) -> None:
        runs: defaultdict[str, defaultdict[str, list[JobRow]]] = defaultdict(
            lambda: defaultdict(list)
        )
        for job in jobs:
            for source_key, run_key in self._keys(job):
                runs[source_key][run_key].append(job)
        self._runs = {
            source: sorted(
                (RefreshRun.of(members) for members in grouped.values()),
                key=lambda run: run.started,
            )
            for source, grouped in runs.items()
        }

    def of(self, source: DataSource) -> list[RefreshRun]:
        return self._runs.get(source.key, [])

    @classmethod
    def _keys(cls, job: JobRow) -> list[tuple[str, str]]:
        """Pairs of source key and run key; one run may span several jobs."""
        kind = JobKind(job["kind"])
        if kind is JobKind.GOVINFO_BULK:
            package = GovInfoPackagePayload.model_validate(job["payload"])
            return [(package.collection, str(package.refresh_date))]
        if kind is JobKind.INGEST:
            payload = IngestPayload.model_validate(job["payload"])
            if payload.mode not in cls._REFRESH_MODES:
                return []
            run = payload.schedule_week or payload.schedule_date or job["id"]
            return [(resource, run) for resource in payload.resources or ()]
        if kind is JobKind.VOTE_REFRESH:
            return [(kind.value, str(job["payload"]["refresh_date"]))]
        request = TypeAdapter[AnalysisRequest](AnalysisRequest).validate_python(
            job["payload"]
        )
        return [] if request.preview else [(kind.value, job["id"])]


class SourceFreshnessService:
    # Long enough to show how old a neglected source is, short enough to read quickly.
    HISTORY = timedelta(days=180)

    def __init__(
        self, store: JobStore, sources: SourceCatalog, schedules: ScheduleCatalog
    ) -> None:
        self._store = store
        self._sources = sources
        self._schedules = schedules

    def report(self, now: datetime) -> SourceFreshnessResponse:
        history = RefreshHistory(
            self._store.refresh_jobs((now - self.HISTORY).isoformat())
        )
        return SourceFreshnessResponse(
            generated_at=now.isoformat(),
            sources=[
                self._freshness(source, history.of(source), now)
                for source in self._sources.sources
            ],
        )

    def last_success(self, name: DataSourceName, now: datetime) -> str | None:
        return next(
            (
                source.last_success_at for source in self.report(now).sources
                if source.name is name
            ),
            None,
        )

    def _freshness(
        self, source: DataSource, runs: list[RefreshRun], now: datetime
    ) -> SourceFreshness:
        last_success = max(
            (run.finished for run in runs if run.succeeded and run.finished),
            default=None,
        )
        age = now - datetime.fromisoformat(last_success) if last_success else None
        enabled = self._schedules.is_enabled(source.schedule)
        return SourceFreshness(
            name=source.name,
            title=source.title,
            origin=source.origin,
            timing=self._schedules.get(source.schedule).timing,
            last_success_at=last_success,
            age_hours=round(age.total_seconds() / 3600, 1) if age else None,
            overdue_after_hours=source.overdue_after.total_seconds() / 3600,
            state=self._state(source, age, enabled=enabled),
            last_run_failed=bool(runs) and runs[-1].failed,
        )

    @staticmethod
    def _state(
        source: DataSource, age: timedelta | None, *, enabled: bool
    ) -> FreshnessState:
        if not enabled:
            return FreshnessState.DISABLED
        if age is None:
            return FreshnessState.NEVER
        return (
            FreshnessState.OVERDUE
            if age > source.overdue_after
            else FreshnessState.CURRENT
        )
