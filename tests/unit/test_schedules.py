"""The schedules each deployment runs, loaded the way Beat loads them."""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from pydantic import BaseModel, ValidationError

from cdm.config.app_config import QueueConfig, SchedulerConfig
from cdm.config.schedules import (
    SCHEDULES,
    ScheduleCatalog,
    ScheduledTask,
    ScheduleName,
)
from cdm.config.sources import DATA_SOURCES
from cdm.workers import tasks  # noqa: F401 - registers the tasks
from cdm.workers.app_factory import CeleryAppFactory
from cdm.workers.celery_app import celery_app

ROOT = Path(__file__).resolve().parents[2]
PROBE = """
import json, sys
from cdm.workers.beat import beat_app
beat_app.loader.import_default_modules()
print(json.dumps({
    "entries": {
        name: [entry["task"], beat_app.amqp.router.route({}, entry["task"])["queue"].name]
        for name, entry in beat_app.conf.beat_schedule.items()
    },
    "loaded": [name for name in ("cdm.workers.tasks", "spacy", "torch") if name in sys.modules],
}))
"""


class BeatProbe(BaseModel):
    entries: dict[ScheduleName, tuple[ScheduledTask, str]]
    loaded: list[str]


class Deployment(BaseModel):
    """The part of a Compose file that decides which schedules run."""

    beat_environment: dict[str, str]
    queues: set[str]

    @classmethod
    def load(cls, path: Path, profiles: set[str]) -> Deployment:
        services = yaml.safe_load(path.read_text())["services"]
        queues: set[str] = set()
        for service in services.values():
            if service.get("profiles") and not profiles & set(service["profiles"]):
                continue
            command = service.get("command", "")
            command = command if isinstance(command, str) else shlex.join(command)
            command = re.sub(r"\$\{[A-Z_]+:-([^}]+)\}", r"\1", command)
            for match in re.finditer(r"--queues=([^\s\"']+)", command):
                queues.update(match.group(1).split(","))
        return cls(beat_environment=services["beat"].get("environment", {}), queues=queues)


def managed_profiles() -> set[str]:
    match = re.search(
        r"^override STACK_PROFILES := (\S+)$", (ROOT / "Makefile").read_text(), re.MULTILINE
    )
    assert match
    return set(match.group(1).split(","))


@pytest.fixture(
    scope="module",
    params=["docker-compose.fullstack.yml", "deploy/gcp/docker-compose.worker.yml"],
)
def deployment(request: pytest.FixtureRequest) -> Deployment:
    return Deployment.load(ROOT / request.param, managed_profiles())


@pytest.fixture(scope="module")
def beat(deployment: Deployment) -> BeatProbe:
    environment = {
        name: value for name, value in os.environ.items() if name != "DISABLED_SCHEDULES"
    }
    disabled = deployment.beat_environment.get("DISABLED_SCHEDULES")
    if disabled is not None:
        environment["DISABLED_SCHEDULES"] = disabled
    result = subprocess.run(
        [sys.executable, "-c", PROBE], check=True, capture_output=True, text=True,
        env=environment,
    )
    return BeatProbe.model_validate(json.loads(result.stdout.splitlines()[-1]))


def test_every_enabled_schedule_reaches_a_running_worker(
    deployment: Deployment, beat: BeatProbe
) -> None:
    unread = {
        name: queue
        for name, (_, queue) in beat.entries.items()
        if queue not in deployment.queues
    }
    assert not unread, "Schedules nobody would run"


def test_every_data_source_is_refreshed_in_both_deployments(beat: BeatProbe) -> None:
    assert {source.schedule for source in DATA_SOURCES} <= set(beat.entries)


def test_analytics_jobs_have_a_consumer(deployment: Deployment) -> None:
    assert QueueConfig.model_construct().celery_analytics_queue in deployment.queues


def test_beat_stays_free_of_task_code(beat: BeatProbe) -> None:
    assert beat.loaded == []


def test_retention_is_opt_in() -> None:
    assert not SchedulerConfig.model_construct().catalog.is_enabled(
        ScheduleName.RETENTION
    )


def test_every_schedule_names_a_registered_task_exactly_once() -> None:
    assert {entry.name for entry in SCHEDULES} == set(ScheduleName)
    assert [entry.task for entry in SCHEDULES].count(ScheduledTask.VOTE_REFRESH) == 1
    assert {entry.task for entry in SCHEDULES} == set(ScheduledTask)
    assert {entry.task.value for entry in SCHEDULES} <= set(celery_app.tasks)


def test_messages_expire_before_they_pile_up() -> None:
    app = CeleryAppFactory(QueueConfig(), SchedulerConfig()).build(load_tasks=False)
    recovery = app.conf.beat_schedule[ScheduleName.JOB_RECOVERY]
    assert 0 < recovery["options"]["expires"] < 300


def test_disabled_schedules_are_read_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DISABLED_SCHEDULES", "vote-refresh, trim-logs")
    names = {entry.name for entry in SchedulerConfig().catalog.enabled()}
    assert names == set(ScheduleName) - {ScheduleName.VOTE_REFRESH, ScheduleName.LOG_TRIM}


def test_a_misspelled_schedule_name_is_rejected_at_startup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DISABLED_SCHEDULES", "votes")
    with pytest.raises(ValidationError):
        SchedulerConfig()


def test_catalog_without_exclusions_enables_everything() -> None:
    assert len(ScheduleCatalog(frozenset()).enabled()) == len(ScheduleName)


def test_the_guide_lists_what_refreshes_when_and_from_where() -> None:
    guide = (ROOT / "documentation/guides/ingestion.md").read_text()
    for source in DATA_SOURCES:
        timing = ScheduleCatalog.get(source.schedule).timing
        overdue = f"{source.overdue_after.days} days"
        assert f"| {source.title} | {source.origin} | {timing} | {overdue} |" in guide
    upkeep = set(ScheduleName) - {source.schedule for source in DATA_SOURCES}
    for name in upkeep:
        assert f"| `{name}` | {ScheduleCatalog.get(name).timing} |" in guide
