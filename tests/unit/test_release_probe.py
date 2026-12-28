"""The release check knows every kind of job, so a new one fails here first."""

from unittest.mock import Mock

import pytest

from cdm.config.app_config import QueueConfig
from cdm.jobs.store import JobKind
from cdm.workers.dispatch import JobDispatcher
from tools.release_smoke_probe import ReleaseProbe


@pytest.mark.parametrize("kind", list(JobKind))
def test_the_release_probe_reads_the_queue_each_job_is_sent_to(kind: JobKind) -> None:
    app, queues = Mock(), QueueConfig()
    JobDispatcher(app, queues).dispatch(kind, "job")
    assert app.send_task.call_args.kwargs["queue"] == (
        ReleaseProbe(app, queues).expected_queues()[kind]
    )
