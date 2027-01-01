"""Thin Celery wrappers around durable ingest and indexing services."""

from __future__ import annotations

import gc
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from functools import lru_cache
from typing import NoReturn

from celery.signals import worker_init
from celery.worker.worker import WorkController

from cdm.backup.models import BackupOrigin
from cdm.config import get_config
from cdm.config.schedules import ScheduledTask
from cdm.jobs.analytics import GraphRequest, PerspectiveRequest, TopicRequest
from cdm.utils.json_types import JsonObject
from cdm.utils.lemmatize import warm_lemmatizer
from cdm.utils.log_trimmer import LogTrimmer
from cdm.workers.celery_app import celery_app
from cdm.workers.dispatch import TaskModule, TaskName
from cdm.workers.operations import OperationsContainer
from cdm.workers.results import JobResult


# Worker-wide composition root; shares one set of clients across tasks.
@lru_cache(maxsize=1)
def _container() -> OperationsContainer:
    return OperationsContainer(get_config())


@worker_init.connect
def warm_store(sender: WorkController | None = None, **_: object) -> None:
    """Warm the store/NLP and preserve indexing parent pages before fork."""
    app = sender.app if sender is not None else None
    if (
        app is not None
        and get_config().queue.celery_analytics_queue in app.amqp.queues.consume_from
    ):
        app.loader.import_task_module(TaskModule.ANALYTICS.value)
    _container().job_store.repair_legacy_windows()
    if (
        app is not None
        and get_config().queue.celery_index_queue in app.amqp.queues.consume_from
    ):
        warm_lemmatizer()
        gc.collect()
        # Child collections must not copy the long-lived parent model/import graph.
        gc.freeze()
        logging.getLogger(__name__).info(
            "Frozen %s parent objects before indexing worker fork",
            gc.get_freeze_count(),
        )


def _execute(
    task: object, job_id: str, run: Callable[[str], JobResult],
    container: OperationsContainer | None = None,
) -> JsonObject:
    """Run a job and hand failures to the retry policy."""
    try:
        with (container if container is not None else _container()).job_heartbeat.watch(job_id):
            return run(job_id).model_dump(mode="json", exclude_none=True)
    except Exception as exc:  # noqa: BLE001 - Celery must retry all ordinary task failures.
        _retry(task, job_id, exc, container)


def _retry(
    task: object, job_id: str, exc: Exception, container: OperationsContainer | None = None,
) -> NoReturn:
    (container if container is not None else _container()).task_retrier.handle(
        task,  # type: ignore[arg-type]
        job_id, exc,
    )


@celery_app.task(
    bind=True,
    name=TaskName.RUN_INGEST.value,
    soft_time_limit=get_config().queue.celery_ingest_soft_time_limit,
    time_limit=get_config().queue.celery_ingest_time_limit,
)
def run_ingest_job(self: object, job_id: str) -> JsonObject:
    return _execute(self, job_id, _container().ingest_runner.run)


@celery_app.task(
    bind=True,
    name=TaskName.RUN_MISSING_DETAILS.value,
    soft_time_limit=get_config().queue.celery_ingest_soft_time_limit,
    time_limit=get_config().queue.celery_ingest_time_limit,
)
def run_missing_details_job(self: object, job_id: str) -> JsonObject:
    """Fetch the details that older bills and amendments lack."""
    return _execute(self, job_id, _container().missing_details_runner.run)


@celery_app.task(bind=True, name=TaskName.RUN_ANALYTICS_CLEANUP.value)
def run_analytics_cleanup(self: object, job_id: str) -> JsonObject:
    """Verify live analytics and prune superseded derived generations."""
    return _execute(self, job_id, _container().analytics_cleanup.run)


@celery_app.task(bind=True, name=TaskName.RUN_GOVINFO_BULK.value)
def run_govinfo_bulk_job(self: object, job_id: str) -> JsonObject:
    """Run one durable GovInfo package job."""
    return _execute(self, job_id, _container().govinfo_package_runner.run)


@celery_app.task(bind=True, name=TaskName.RUN_GOVINFO_BATCH.value)
def run_govinfo_bulk_batch(self: object, batch_id: str) -> JsonObject:
    """Fan out a durable batch into independently retryable package tasks."""
    return _execute(self, batch_id, _container().govinfo_batch_runner.run)


@celery_app.task(bind=True, name=TaskName.RUN_INDEX.value)
def run_index_job(self: object, job_id: str) -> JsonObject:
    return _execute(self, job_id, _container().index_runner.run)


@celery_app.task(bind=True, name=TaskName.RUN_RECONCILIATION.value)
def run_reconciliation_job(self: object, job_id: str) -> JsonObject:
    """Replay archived GovInfo records into a validated staging index."""
    return _execute(self, job_id, _container().reconciliation_runner.run)


@celery_app.task(bind=True, name=TaskName.RUN_VOTE_REFRESH.value)
def run_vote_refresh_job(self: object, job_id: str) -> JsonObject:
    """Reload one Congress's roll calls from Voteview."""
    return _execute(self, job_id, _container().vote_refresh_runner.run)


@celery_app.task(
    bind=True,
    name=TaskName.RUN_BACKUP.value,
    soft_time_limit=get_config().backup.backup_soft_time_limit,
    time_limit=get_config().backup.backup_time_limit,
)
def run_backup_job(self: object, job_id: str) -> JsonObject:
    """Create one verified backup and expire old automatic ones."""
    return _execute(self, job_id, _container().backup_runner.run)


def _queued(job_ids: list[str]) -> JsonObject:
    return {"queued": job_ids, "count": len(job_ids)}


@celery_app.task(name=ScheduledTask.DAILY_INGEST.value)
def schedule_daily_ingest() -> JsonObject:
    """Queue today's incremental Congress.gov job for each dated source."""
    today = datetime.now(UTC).date()
    return _queued(_container().source_refresh_scheduler.submit_daily(today))


@celery_app.task(name=ScheduledTask.COVERAGE_GAPS.value)
def schedule_coverage_gaps() -> JsonObject:
    """Queue idempotent jobs for date-windowed coverage gaps over 24 hours."""
    now = datetime.now(UTC)
    return _queued(_container().source_refresh_scheduler.submit_gaps(now))


@celery_app.task(name=ScheduledTask.STATIC_REFRESH.value)
def schedule_static_refresh() -> JsonObject:
    """Queue tonight's group of weekly Congress.gov lists."""
    today = datetime.now(UTC).date()
    return _queued(_container().source_refresh_scheduler.submit_weekly_group(today))


@celery_app.task(name=ScheduledTask.VOTE_REFRESH.value)
def schedule_vote_refresh() -> JsonObject:
    """Queue today's roll-call refresh."""
    today = datetime.now(UTC).date()
    return _queued(_container().source_refresh_scheduler.submit_votes(today))


@celery_app.task(name=ScheduledTask.GOVINFO_REFRESH.value)
def schedule_govinfo_refresh() -> JsonObject:
    """Queue today's check of every GovInfo ZIP that is still being updated."""
    congresses, queued = _container().govinfo_refresh_scheduler.run(datetime.now(UTC))
    return {"congresses": congresses, "queued": len(queued)}


@celery_app.task(name=ScheduledTask.ANALYTICS_REBUILD.value)
def schedule_analytics_rebuild() -> JsonObject:
    """Queue topics, then the member graph and perspectives that read them."""
    jobs = _container().analytics_jobs
    submissions = [
        jobs.submit(request)
        for request in (
            TopicRequest(), GraphRequest(), PerspectiveRequest(top_topics=None)
        )
    ]
    return _queued([submission.job_id for submission in submissions])


@celery_app.task(name=ScheduledTask.WEEKLY_BACKUP.value)
def schedule_backup() -> JsonObject:
    """Queue this week's backup."""
    today = datetime.now(UTC).date()
    return _queued([_container().backup_jobs.submit(today, BackupOrigin.SCHEDULED)["id"]])


@celery_app.task(name=ScheduledTask.DETAIL_BACKFILL.value)
def schedule_detail_backfill() -> JsonObject:
    """Queue one older Congress without details while nothing else is waiting."""
    today = datetime.now(UTC).date()
    return _queued(_container().source_refresh_scheduler.submit_older_details(today))


@celery_app.task(name=ScheduledTask.JOB_RECOVERY.value)
def recover_failed_ingest_jobs() -> JsonObject:
    """Requeue jobs stranded by a worker crash and redispatch rare orphaned jobs."""
    result = _container().recovery_service.recover()
    return result.model_dump(mode="json", exclude_none=True)


@celery_app.task(name=ScheduledTask.STREAM_RELEASE.value)
def release_finished_streams() -> JsonObject:
    """Free the Redis memory held by streams whose records are indexed."""
    return {"streams_deleted": _container().retention_service.release_streams()}


@celery_app.task(name=ScheduledTask.LOG_TRIM.value)
def trim_logs() -> JsonObject:
    """Cap every log file at its newest lines."""
    trimmed = LogTrimmer().trim_all()
    return {"trimmed": [result.model_dump() for result in trimmed]}


@celery_app.task(name=ScheduledTask.RETENTION.value)
def run_retention_maintenance() -> JsonObject:
    """Prune old terminal jobs and their Redis streams."""
    return _container().retention_service.run().model_dump(mode="json")
