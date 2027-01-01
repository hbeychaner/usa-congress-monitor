"""Runs one durable fetch of the details that older records lack."""

from __future__ import annotations

from collections.abc import Mapping

from cdm.ingest.missing_details import MissingDetailLoader
from cdm.ingest.runner import IncompleteIngestError
from cdm.jobs.payloads import DetailResource, MissingDetailsPayload
from cdm.jobs.store import JobStore
from cdm.store.index_manager import IndexManager
from cdm.store.opensearch import resource_target
from cdm.workers.results import JobResult, SkippedClaim


class MissingDetailsRunner:
    def __init__(
        self,
        store: JobStore,
        loaders: Mapping[DetailResource, MissingDetailLoader],
        indexes: IndexManager,
        max_failed_share: float,
    ) -> None:
        self._store = store
        self._loaders = loaders
        self._indexes = indexes
        self._max_failed_share = max_failed_share

    def run(self, job_id: str) -> JobResult:
        job = self._store.mark_running(job_id, update_windows=False)
        if job is None:
            return SkippedClaim(self._store).result(job_id)
        payload = MissingDetailsPayload.model_validate(job["payload"])
        # Unmapped fields cannot be searched, so finished records would be fetched again.
        definition, _ = resource_target(payload.resource)
        self._indexes.update(definition)
        report = self._loaders[payload.resource].load(payload.ids)
        if report.failed > max(1, report.requested * self._max_failed_share):
            raise IncompleteIngestError(
                f"{report.failed} of {report.requested} records could not be fetched; "
                "the worker log names each one"
            )
        self._store.mark_succeeded(job_id)
        return JobResult(
            job_id=job_id, resource=payload.resource, records_updated=report.saved
        )
