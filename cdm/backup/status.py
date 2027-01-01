"""The state of backups for the Admin page, read from the job history."""

from __future__ import annotations

from datetime import datetime, timedelta

from cdm.backup.service import BackupSummary
from cdm.config.app_config import BackupConfig
from cdm.config.schedules import ScheduleCatalog, ScheduleName
from cdm.contracts.api import BackupStatusResponse, FreshnessState
from cdm.jobs.store import JobKind, JobStatus, JobStore


class BackupStatusService:
    def __init__(
        self, store: JobStore, schedules: ScheduleCatalog, config: BackupConfig
    ) -> None:
        self._store = store
        self._schedules = schedules
        self._config = config

    def report(self, now: datetime) -> BackupStatusResponse:
        jobs = sorted(
            self._store.jobs(JobKind.BACKUP), key=lambda job: job["created_at"]
        )
        succeeded = [job for job in jobs if job["status"] == JobStatus.SUCCEEDED]
        latest = jobs[-1] if jobs else None
        summary = (
            BackupSummary.model_validate(self._store.progress(succeeded[-1]["id"]))
            if succeeded else None
        )
        age = now - summary.verified_at if summary else None
        failed = latest is not None and latest["status"] == JobStatus.FAILED
        return BackupStatusResponse(
            generated_at=now.isoformat(),
            timing=self._schedules.get(ScheduleName.WEEKLY_BACKUP).timing,
            state=self._state(age),
            last_verified_at=summary.verified_at.isoformat() if summary else None,
            age_hours=round(age.total_seconds() / 3600, 1) if age else None,
            folder=summary.folder if summary else None,
            files=summary.files if summary else None,
            bytes=summary.bytes if summary else None,
            running=latest is not None
            and latest["status"] in {JobStatus.RUNNING, JobStatus.RETRYING},
            last_run_failed=failed,
            last_error=latest["last_error"] if latest and failed else None,
        )

    def _state(self, age: timedelta | None) -> FreshnessState:
        if not self._schedules.is_enabled(ScheduleName.WEEKLY_BACKUP):
            return FreshnessState.DISABLED
        if age is None:
            return FreshnessState.NEVER
        overdue = age > timedelta(days=self._config.backup_overdue_days)
        return FreshnessState.OVERDUE if overdue else FreshnessState.CURRENT
