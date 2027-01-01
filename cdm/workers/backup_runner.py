"""Submits and runs durable backup jobs."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date

from cdm.backup.models import BackupOrigin
from cdm.backup.service import BackupService
from cdm.jobs.payloads import BackupPayload
from cdm.jobs.store import JobKind, JobRow, JobStore
from cdm.workers.dispatch import JobSubmitter
from cdm.workers.results import JobResult, SkippedClaim


class BackupJobs:
    def __init__(self, submitter: JobSubmitter) -> None:
        self._submitter = submitter

    def submit(self, day: date, origin: BackupOrigin) -> JobRow:
        payload = BackupPayload(requested_for=day, origin=origin)
        return self._submitter.submit(JobKind.BACKUP, payload.to_json())


class BackupRunner:
    def __init__(self, store: JobStore, service: Callable[[], BackupService]) -> None:
        self._store = store
        # Built when needed, so a missing destination fails the job and not the worker.
        self._service = service

    def run(self, job_id: str) -> JobResult:
        job = self._store.mark_running(job_id, update_windows=False)
        if job is None:
            return SkippedClaim(self._store).result(job_id)
        payload = BackupPayload.model_validate(job["payload"])
        summary = self._service().create(payload.origin)
        self._store.report_progress(job_id, summary.model_dump(mode="json"))
        self._store.mark_succeeded(job_id)
        return JobResult(job_id=job_id, status=summary.folder)
