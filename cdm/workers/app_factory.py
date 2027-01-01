"""Builds the Celery application shared by the workers and Beat."""

from __future__ import annotations

from typing import TypedDict

from celery import Celery
from celery.schedules import crontab

from cdm.config.app_config import QueueConfig, SchedulerConfig
from cdm.config.schedules import SCHEDULES, CronTime, ScheduledTask
from cdm.workers.dispatch import TaskName


class _EntryOptions(TypedDict):
    expires: float


class _BeatEntry(TypedDict):
    task: str
    schedule: crontab
    options: _EntryOptions


class CeleryAppFactory:
    APP_NAME = "congress_tracker"
    TASK_PACKAGES = ("cdm.workers",)

    def __init__(self, queues: QueueConfig, scheduler: SchedulerConfig) -> None:
        self._queues = queues
        self._scheduler = scheduler

    def build(self, *, load_tasks: bool) -> Celery:
        """Beat only sends messages; without the tasks it needs about 70 MB."""
        queues = self._queues
        app = Celery(self.APP_NAME, broker=queues.rabbitmq_url)
        app.conf.update(
            task_default_queue=queues.celery_task_queue,
            task_routes=self._routes(),
            task_queues=None,
            worker_prefetch_multiplier=max(1, queues.rabbitmq_prefetch // 100),
            task_acks_late=True,
            task_reject_on_worker_lost=True,
            task_track_started=True,
            task_ignore_result=True,
            task_soft_time_limit=queues.celery_task_soft_time_limit,
            task_time_limit=queues.celery_task_time_limit,
            beat_schedule=self._beat_schedule(),
        )
        if load_tasks:
            app.autodiscover_tasks(list(self.TASK_PACKAGES))
        return app

    def _routes(self) -> dict[str, dict[str, str]]:
        queues = self._queues
        # Every deployment has a maintenance consumer, so schedules cannot go unread.
        routes = {entry.task.value: queues.celery_maintenance_queue for entry in SCHEDULES}
        routes |= {
            TaskName.RUN_INGEST.value: queues.celery_ingest_queue,
            TaskName.RUN_MISSING_DETAILS.value: queues.celery_ingest_queue,
            TaskName.RUN_INDEX.value: queues.celery_index_queue,
            TaskName.RUN_ANALYTICS.value: queues.celery_analytics_queue,
            TaskName.RUN_ANALYTICS_CLEANUP.value: queues.celery_maintenance_queue,
            TaskName.RUN_VOTE_REFRESH.value: queues.celery_maintenance_queue,
            TaskName.RUN_BACKUP.value: queues.celery_backup_queue,
            # Maintenance may be busy for hours; the backup worker is idle all week.
            ScheduledTask.WEEKLY_BACKUP.value: queues.celery_backup_queue,
        }
        return {task: {"queue": queue} for task, queue in routes.items()}

    def _beat_schedule(self) -> dict[str, _BeatEntry]:
        return {
            entry.name.value: {
                "task": entry.task.value,
                "schedule": self._crontab(entry.at),
                "options": {"expires": entry.expires.total_seconds()},
            }
            for entry in self._scheduler.catalog.enabled()
        }

    @staticmethod
    def _crontab(at: CronTime) -> crontab:
        return crontab(
            minute=at.minute, hour=at.hour,
            day_of_week=at.day_of_week.value if at.day_of_week else "*",
        )
