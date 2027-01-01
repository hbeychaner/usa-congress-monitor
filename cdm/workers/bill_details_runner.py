"""Runs one durable fetch of the details that older bills lack."""

from __future__ import annotations

from cdm.ingest.bill_details import BillDetailLoader
from cdm.ingest.runner import IncompleteIngestError
from cdm.jobs.payloads import BillDetailsPayload
from cdm.jobs.store import JobStore
from cdm.store.index_manager import IndexManager
from cdm.workers.results import JobResult, SkippedClaim


class BillDetailsRunner:
    def __init__(
        self,
        store: JobStore,
        loader: BillDetailLoader,
        indexes: IndexManager,
        max_failed_share: float,
    ) -> None:
        self._store = store
        self._loader = loader
        self._indexes = indexes
        self._max_failed_share = max_failed_share

    def run(self, job_id: str) -> JobResult:
        job = self._store.mark_running(job_id, update_windows=False)
        if job is None:
            return SkippedClaim(self._store).result(job_id)
        payload = BillDetailsPayload.model_validate(job["payload"])
        # Unmapped fields cannot be searched, so finished bills would be fetched again.
        self._indexes.update("legislation")
        report = self._loader.load(payload.bill_ids)
        if report.failed > max(1, report.requested * self._max_failed_share):
            raise IncompleteIngestError(
                f"{report.failed} of {report.requested} bills could not be fetched; "
                "the worker log names each one"
            )
        self._store.mark_succeeded(job_id)
        return JobResult(job_id=job_id, bills_updated=report.saved)
