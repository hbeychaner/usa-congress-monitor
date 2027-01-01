"""Every periodic task: when it runs and which of them this deployment enables."""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ScheduleName(StrEnum):
    DAILY_INGEST = "daily-congress-ingest"
    COVERAGE_GAPS = "coverage-gap-ingest"
    STATIC_REFRESH = "static-resource-refresh"
    VOTE_REFRESH = "vote-refresh"
    GOVINFO_REFRESH = "govinfo-refresh"
    ANALYTICS_REBUILD = "analytics-rebuild"
    WEEKLY_BACKUP = "weekly-backup"
    DETAIL_BACKFILL = "older-details"
    JOB_RECOVERY = "recover-failed-ingest-jobs"
    STREAM_RELEASE = "release-finished-streams"
    LOG_TRIM = "trim-logs"
    RETENTION = "retention-maintenance"


class ScheduledTask(StrEnum):
    DAILY_INGEST = "cdm.workers.tasks.schedule_daily_ingest"
    COVERAGE_GAPS = "cdm.workers.tasks.schedule_coverage_gaps"
    STATIC_REFRESH = "cdm.workers.tasks.schedule_static_refresh"
    VOTE_REFRESH = "cdm.workers.tasks.schedule_vote_refresh"
    GOVINFO_REFRESH = "cdm.workers.tasks.schedule_govinfo_refresh"
    ANALYTICS_REBUILD = "cdm.workers.tasks.schedule_analytics_rebuild"
    WEEKLY_BACKUP = "cdm.workers.tasks.schedule_backup"
    DETAIL_BACKFILL = "cdm.workers.tasks.schedule_detail_backfill"
    JOB_RECOVERY = "cdm.workers.tasks.recover_failed_ingest_jobs"
    STREAM_RELEASE = "cdm.workers.tasks.release_finished_streams"
    LOG_TRIM = "cdm.workers.tasks.trim_logs"
    RETENTION = "cdm.workers.tasks.run_retention_maintenance"


class Weekday(StrEnum):
    SUNDAY = "sunday"
    MONDAY = "monday"


class CronTime(BaseModel):
    """A crontab in UTC; ``*`` matches every value."""

    model_config = ConfigDict(frozen=True)

    minute: str
    hour: str = "*"
    day_of_week: Weekday | None = None


class Schedule(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: ScheduleName
    task: ScheduledTask
    at: CronTime
    timing: str = Field(description="The same times in words, for the Admin page.")
    # Dropped when no worker took it in time, so runs never pile up behind a long job.
    expires: timedelta


_UNTIL_NEXT_DAY = timedelta(hours=20)

# Ordered by time of day. The weekly API lists finish before votes and bills arrive.
SCHEDULES: tuple[Schedule, ...] = (
    Schedule(
        name=ScheduleName.DAILY_INGEST, task=ScheduledTask.DAILY_INGEST,
        at=CronTime(hour="2", minute="0"), timing="Every day at 02:00 UTC",
        expires=_UNTIL_NEXT_DAY,
    ),
    Schedule(
        name=ScheduleName.STATIC_REFRESH, task=ScheduledTask.STATIC_REFRESH,
        at=CronTime(hour="3", minute="0"),
        timing="Once a week, one group per night at 03:00 UTC",
        expires=_UNTIL_NEXT_DAY,
    ),
    Schedule(
        name=ScheduleName.RETENTION, task=ScheduledTask.RETENTION,
        at=CronTime(hour="7", minute="30"), timing="Every day at 07:30 UTC",
        expires=_UNTIL_NEXT_DAY,
    ),
    Schedule(
        # Voteview publishes its files at about 06:45 UTC.
        name=ScheduleName.VOTE_REFRESH, task=ScheduledTask.VOTE_REFRESH,
        at=CronTime(hour="8", minute="30"), timing="Every day at 08:30 UTC",
        expires=_UNTIL_NEXT_DAY,
    ),
    Schedule(
        # GovInfo publishes the day's bill status files at about 09:00 UTC.
        name=ScheduleName.GOVINFO_REFRESH, task=ScheduledTask.GOVINFO_REFRESH,
        at=CronTime(hour="10", minute="0"), timing="Every day at 10:00 UTC",
        expires=_UNTIL_NEXT_DAY,
    ),
    Schedule(
        name=ScheduleName.ANALYTICS_REBUILD, task=ScheduledTask.ANALYTICS_REBUILD,
        at=CronTime(hour="12", minute="0", day_of_week=Weekday.SUNDAY),
        timing="Every Sunday at 12:00 UTC", expires=timedelta(days=3),
    ),
    Schedule(
        # Sunday's topics and relationships are finished by then.
        name=ScheduleName.WEEKLY_BACKUP, task=ScheduledTask.WEEKLY_BACKUP,
        at=CronTime(hour="14", minute="0", day_of_week=Weekday.MONDAY),
        timing="Every Monday at 14:00 UTC", expires=timedelta(days=5),
    ),
    Schedule(
        name=ScheduleName.COVERAGE_GAPS, task=ScheduledTask.COVERAGE_GAPS,
        at=CronTime(hour="*/6", minute="45"), timing="Every 6 hours",
        expires=timedelta(hours=5),
    ),
    Schedule(
        name=ScheduleName.DETAIL_BACKFILL, task=ScheduledTask.DETAIL_BACKFILL,
        at=CronTime(minute="*/10"), timing="Every 10 minutes",
        expires=timedelta(minutes=9),
    ),
    Schedule(
        name=ScheduleName.JOB_RECOVERY, task=ScheduledTask.JOB_RECOVERY,
        at=CronTime(minute="*/5"), timing="Every 5 minutes",
        expires=timedelta(minutes=4),
    ),
    Schedule(
        name=ScheduleName.STREAM_RELEASE, task=ScheduledTask.STREAM_RELEASE,
        at=CronTime(minute="25"), timing="Every hour", expires=timedelta(minutes=50),
    ),
    Schedule(
        name=ScheduleName.LOG_TRIM, task=ScheduledTask.LOG_TRIM,
        at=CronTime(minute="15"), timing="Every hour", expires=timedelta(minutes=50),
    ),
)


class ScheduleCatalog:
    """The schedules left after removing the ones a deployment turns off."""

    def __init__(self, disabled: frozenset[ScheduleName]) -> None:
        self._disabled = disabled

    def enabled(self) -> list[Schedule]:
        return [entry for entry in SCHEDULES if entry.name not in self._disabled]

    def is_enabled(self, name: ScheduleName) -> bool:
        return name not in self._disabled

    @staticmethod
    def get(name: ScheduleName) -> Schedule:
        return next(entry for entry in SCHEDULES if entry.name is name)
