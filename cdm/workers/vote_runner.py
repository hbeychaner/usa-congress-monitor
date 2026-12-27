"""Runs one durable refresh of a Congress's roll calls."""

from __future__ import annotations

from enum import StrEnum

from cdm.ingest.voteview import VoteIngestor
from cdm.jobs.payloads import VoteRefreshPayload
from cdm.jobs.store import JobStore
from cdm.workers.results import JobResult, SkippedClaim


class VoteRefreshOutcome(StrEnum):
    INDEXED = "indexed"
    NOT_PUBLISHED = "not_published"


class VoteRefreshRunner:
    def __init__(self, store: JobStore, ingestor: VoteIngestor) -> None:
        self._store = store
        self._ingestor = ingestor

    def run(self, job_id: str) -> JobResult:
        job = self._store.mark_running(job_id, update_windows=False)
        if job is None:
            return SkippedClaim(self._store).result(job_id)
        payload = VoteRefreshPayload.model_validate(job["payload"])
        roll_calls = self._ingestor.ingest_congress(
            payload.congress, refresh=True,
            allow_unpublished=payload.may_be_unpublished,
        )
        self._store.mark_succeeded(job_id)
        outcome = (
            VoteRefreshOutcome.INDEXED if roll_calls else VoteRefreshOutcome.NOT_PUBLISHED
        )
        return JobResult(job_id=job_id, status=outcome.value, roll_calls=roll_calls)
