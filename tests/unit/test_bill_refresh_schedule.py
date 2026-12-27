"""The schedule that ``make local`` starts, loaded the way Beat loads it."""

from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

PROBE = """
import json
from cdm.workers.celery_app import celery_app
print(json.dumps({
    name: [entry["task"], celery_app.amqp.router.route({}, entry["task"])["queue"].name]
    for name, entry in celery_app.conf.beat_schedule.items()
}))
"""


@pytest.fixture(scope="module", params=["true", "false"])
def schedule(request: pytest.FixtureRequest) -> tuple[bool, dict[str, list[str]]]:
    result = subprocess.run(
        [sys.executable, "-c", PROBE], check=True, capture_output=True, text=True,
        env={**os.environ, "CELERY_BILL_REFRESH_ONLY": request.param},
    )
    return request.param == "true", json.loads(result.stdout.splitlines()[-1])


def test_bills_are_refreshed_from_govinfo_and_never_from_the_api(
    schedule: tuple[bool, dict[str, list[str]]],
) -> None:
    local, entries = schedule
    assert entries["govinfo-refresh"] == [
        "cdm.workers.tasks.schedule_govinfo_refresh", "congress-maintenance",
    ]
    assert not any("bill_refresh" in task for task, _ in entries.values())
    if local:
        assert set(entries) == {
            "govinfo-refresh", "recover-failed-ingest-jobs", "release-finished-streams",
        }


def test_local_tasks_use_a_queue_the_operations_worker_reads(
    schedule: tuple[bool, dict[str, list[str]]],
) -> None:
    local, entries = schedule
    if local:
        assert {queue for _, queue in entries.values()} == {"congress-maintenance"}
