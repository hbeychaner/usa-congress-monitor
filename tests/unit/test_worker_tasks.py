from datetime import UTC, datetime, timedelta
from typing import Any, cast
from unittest.mock import Mock

import pytest

from cdm.config import get_config
from cdm.jobs.payloads import IndexPayload
from cdm.jobs.store import JobKind, JobStatus
from cdm.workers import tasks
from cdm.workers.dispatch import JobDispatcher
from cdm.workers.failures import FailureClassifier
from cdm.workers.index_runner import ArchiveReplayer
from cdm.workers.ingest_runner import IngestJobRunner
from cdm.workers.maintenance import JobRecoveryService, RetentionService
from cdm.workers.runtime import WorkerContainer


class FakeCeleryApp:
    def __init__(self, dispatched):
        self.dispatched = dispatched

    def send_task(self, name, *, args, queue, countdown=None):
        self.dispatched.append((name, args, queue))


class FakeProbe:
    def __init__(self, depth=None):
        self.value = depth

    def depth(self, queue):
        return self.value


class FakeActiveJobs:
    def __init__(self, live=()):
        self.live = set(live)

    def job_ids(self):
        return self.live


def _install(monkeypatch, dispatched=None, probe_depth=None, **overrides):
    """Make tasks use a WorkerContainer whose providers are replaced by fakes."""
    config = get_config()
    container = WorkerContainer(config)
    container.__dict__["job_dispatcher"] = JobDispatcher(
        cast(Any, FakeCeleryApp([] if dispatched is None else dispatched)),
        config.queue,
    )
    container.__dict__["queue_depth_probe"] = FakeProbe(probe_depth)
    container.__dict__["active_job_probe"] = FakeActiveJobs()
    container.__dict__.update(overrides)
    monkeypatch.setattr(tasks, "_container", lambda: container)
    return container


def test_denormalized_summaries_are_not_queued_for_direct_indexing():
    assert not IngestJobRunner.should_queue_index_job("summaries")
    assert IngestJobRunner.should_queue_index_job("bill")


def test_daily_scheduler_submits_no_api_bill_refresh(monkeypatch):
    submitter = Mock()
    submitter.submit.return_value = {"id": "incremental", "status": "queued"}
    _install(monkeypatch, job_submitter=submitter)
    result = tasks.schedule_daily_ingest.run()
    resources = [call.args[1]["resources"] for call in submitter.submit.call_args_list]
    assert result["count"] == len(resources) > 1
    assert ["member"] in resources
    assert ["bill"] not in resources and ["summaries"] not in resources


def test_ingest_jobs_can_use_the_queue_of_the_only_running_worker():
    dispatched = []
    queues = get_config().queue.model_copy(
        update={"celery_ingest_dispatch_queue": "congress-maintenance"}
    )
    JobDispatcher(cast(Any, FakeCeleryApp(dispatched)), queues).dispatch(
        JobKind.INGEST.value, "ingest:repair"
    )
    assert dispatched == [
        ("cdm.workers.tasks.run_ingest_job", ["ingest:repair"], "congress-maintenance")
    ]


@pytest.mark.parametrize("status", [JobStatus.RUNNING, JobStatus.QUEUED])
def test_recovery_closes_an_interrupted_daily_api_refresh(monkeypatch, status):
    refresh = {
        "id": "ingest:old-refresh",
        "kind": JobKind.INGEST.value,
        "status": status.value,
        "attempts": 1,
        "payload": {"refresh_stale": True, "schedule_date": "2026-12-14"},
    }
    repair = {
        "id": "ingest:repair",
        "kind": JobKind.INGEST.value,
        "status": status.value,
        "attempts": 1,
        "payload": {"refresh_stale": True, "requested_at": "2026-12-14T00:00:00Z"},
    }
    store = FakeStore(active=[refresh, repair])
    store.cancel = Mock()
    dispatched = []
    _install(
        monkeypatch, dispatched, job_store=store,
        redis_client=FakeRedis(FakeLock(acquired=True)),
    )
    assert cast(Any, tasks.recover_failed_ingest_jobs).run() == {
        "recovered": ["ingest:repair"], "superseded": ["ingest:old-refresh"],
    }
    store.cancel.assert_called_once_with(
        "ingest:old-refresh", JobRecoveryService.SUPERSEDED_REASON
    )
    assert [args for _, args, _ in dispatched] == [["ingest:repair"]]


def test_local_recovery_never_restarts_an_api_backfill(monkeypatch):
    def failed(job_id, payload, attempts=1):
        return {
            "id": job_id, "kind": JobKind.INGEST.value, "payload": payload,
            "attempts": attempts,
            "status": JobStatus.FAILED.value,
            "last_error": "Connection closed by server.",
        }

    jobs = [
        failed("ingest:backfill", {"congress": 94, "resources": ["bill"]}),
        failed("ingest:repair", {"congress": 119, "mode": "bill_repair"}),
        failed("ingest:daily", {"congress": 119, "mode": "daily_incremental"}),
        # The next scheduled run covers a source that failed this often.
        failed("ingest:worn-out", {"congress": 119, "mode": "static_refresh"}, 24),
    ]
    container = _install(
        monkeypatch, job_store=FakeStore(failed=jobs),
        redis_client=FakeRedis(FakeLock(acquired=True)),
    )
    recover = cast(Any, tasks.recover_failed_ingest_jobs).run
    # A stack with its own ingest worker resumes the backfill too.
    assert recover() == {
        "recovered": ["ingest:backfill", "ingest:repair", "ingest:daily"]
    }
    monkeypatch.setattr(
        container.recovery_service, "_queues",
        container.config.queue.model_copy(
            update={"celery_ingest_dispatch_queue": "congress-maintenance"}
        ),
    )
    assert recover() == {"recovered": ["ingest:repair", "ingest:daily"]}


def test_soft_time_limit_failures_are_retryable():
    assert FailureClassifier().is_retryable_error("SoftTimeLimitExceeded()")
    assert not FailureClassifier().is_retryable_error("ValueError: bad payload")


class FakeLock:
    def __init__(self, acquired):
        self.acquired = acquired
        self.released = False

    def acquire(self):
        return self.acquired

    def release(self):
        self.released = True


class FakeRedis:
    def __init__(self, lock):
        self.lock_instance = lock

    def lock(self, name, *, timeout, blocking):
        assert name == "congress:workers:recover_failed_ingest_jobs"
        assert timeout == 3600
        assert blocking is False
        return self.lock_instance


class FakeStore:
    def __init__(self, jobs=None, queued=None, active=None, failed=None, ingest_active=False):
        self.requeued = []
        self._failed = failed or []
        self._ingest_active = ingest_active
        self._jobs = jobs or []
        self._queued = queued or []
        self._active = active or []

    def failed(self):
        return self._failed

    def has_active(self, kind):
        return self._ingest_active

    def stale_active(self, cutoff):
        return self._active

    def stale_queued(self, kinds, cutoff, limit):
        return [job for job in self._queued if job["kind"] in kinds][:limit]

    def jobs(self, kind=None):
        return [job for job in self._jobs if kind is None or job["kind"] == kind]

    def requeue(self, job_id):
        self.requeued.append(job_id)
        job = next(
            (job for job in (*self._jobs, *self._queued) if job["id"] == job_id),
            None,
        )
        return {
            "id": job_id,
            "kind": job["kind"] if job else JobKind.GOVINFO_BULK.value,
            "status": JobStatus.QUEUED.value,
        }


def test_recovery_skips_when_another_sweep_holds_lock(monkeypatch):
    lock = FakeLock(acquired=False)
    _install(monkeypatch, job_store=FakeStore(), redis_client=FakeRedis(lock))

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert result == {"recovered": [], "skipped": "already_running"}
    assert lock.released is False


def test_recovery_releases_lock_after_sweep(monkeypatch):
    lock = FakeLock(acquired=True)
    store = FakeStore()
    dispatched = []
    _install(
        monkeypatch, dispatched, job_store=store, redis_client=FakeRedis(lock)
    )

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert result == {"recovered": []}
    assert lock.released is True
    assert store.requeued == []
    assert dispatched == []


def test_recovery_requeues_stale_queued_govinfo_package(monkeypatch):
    lock = FakeLock(acquired=True)
    job = {
        "id": "govinfo_bulk:stale",
        "kind": JobKind.GOVINFO_BULK.value,
        "status": JobStatus.QUEUED.value,
        "updated_at": (datetime.now(UTC) - timedelta(minutes=90)).isoformat(),
        "payload": {},
    }
    store = FakeStore(queued=[job])
    dispatched = []
    _install(
        monkeypatch, dispatched, job_store=store, redis_client=FakeRedis(lock)
    )

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert result == {"recovered": [job["id"]]}
    assert store.requeued == [job["id"]]
    assert dispatched == [
        (
            "cdm.workers.tasks.run_govinfo_bulk_job",
            [job["id"]],
            get_config().queue.celery_bulk_queue,
        )
    ]


def test_recovery_requeues_stale_queued_ingest_job(monkeypatch):
    lock = FakeLock(acquired=True)
    job = {
        "id": "ingest:stale-queued",
        "kind": JobKind.INGEST.value,
        "status": JobStatus.QUEUED.value,
        "attempts": 1,
        "updated_at": (datetime.now(UTC) - timedelta(days=2)).isoformat(),
        "payload": {},
    }
    store = FakeStore(queued=[job])
    dispatched = []
    _install(
        monkeypatch, dispatched, job_store=store, redis_client=FakeRedis(lock)
    )

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert result == {"recovered": [job["id"]]}
    assert dispatched == [
        (
            "cdm.workers.tasks.run_ingest_job",
            [job["id"]],
            get_config().queue.celery_ingest_queue,
        )
    ]


def test_recovery_caps_orphaned_queued_jobs_per_tick(monkeypatch):
    lock = FakeLock(acquired=True)
    stale = (datetime.now(UTC) - timedelta(minutes=90)).isoformat()
    jobs = [
        {
            "id": f"index:{i}",
            "kind": JobKind.INDEX.value,
            "status": JobStatus.QUEUED.value,
            "updated_at": stale,
            "payload": {},
        }
        for i in range(JobRecoveryService.ORPHAN_BATCH_LIMIT + 10)
    ]
    store = FakeStore(queued=jobs)
    dispatched = []
    _install(
        monkeypatch, dispatched, job_store=store, redis_client=FakeRedis(lock)
    )
    monkeypatch.setattr(JobRecoveryService, "index_redispatch_budget", lambda self: 25)

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert len(result["recovered"]) == 25
    assert len(dispatched) == 25


def test_recovery_skips_index_redispatch_when_queue_is_deep(monkeypatch):
    lock = FakeLock(acquired=True)
    stale = (datetime.now(UTC) - timedelta(minutes=90)).isoformat()
    jobs = [
        {
            "id": f"index:{i}",
            "kind": JobKind.INDEX.value,
            "status": JobStatus.QUEUED.value,
            "updated_at": stale,
            "payload": {},
        }
        for i in range(10)
    ]
    store = FakeStore(queued=jobs)
    _install(
        monkeypatch,
        probe_depth=10_000,
        job_store=store,
        redis_client=FakeRedis(lock),
    )

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert result["recovered"] == []


def test_recovery_requeues_stale_active_job(monkeypatch):
    lock = FakeLock(acquired=True)
    job = {
        "id": "ingest:stale-running",
        "kind": JobKind.INGEST.value,
        "status": JobStatus.RUNNING.value,
        "attempts": 1,
        "payload": {},
    }
    store = FakeStore(active=[job])
    dispatched = []
    _install(
        monkeypatch, dispatched, job_store=store, redis_client=FakeRedis(lock)
    )

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert result == {"recovered": [job["id"]]}
    assert dispatched == [
        (
            "cdm.workers.tasks.run_ingest_job",
            [job["id"]],
            get_config().queue.celery_ingest_queue,
        )
    ]


def test_govinfo_batch_fans_out_package_jobs(monkeypatch):
    package_ids = ["govinfo_bulk:one", "govinfo_bulk:two"]

    class BatchStore:
        def __init__(self):
            self.succeeded = []

        def mark_running(self, job_id):
            assert job_id == "govinfo_bulk_batch:one"
            return {
                "id": job_id,
                "payload": {"job_ids": package_ids},
            }

        def mark_succeeded(self, job_id):
            self.succeeded.append(job_id)

    store = BatchStore()
    dispatched = []
    _install(monkeypatch, dispatched, job_store=store)

    result = cast(Any, tasks.run_govinfo_bulk_batch).run("govinfo_bulk_batch:one")

    assert result == {
        "job_id": "govinfo_bulk_batch:one",
        "packages_dispatched": package_ids,
    }
    assert store.succeeded == ["govinfo_bulk_batch:one"]
    assert dispatched == [
        (
            "cdm.workers.tasks.run_govinfo_bulk_job",
            [package_id],
            get_config().queue.celery_bulk_queue,
        )
        for package_id in package_ids
    ]


def test_stream_source_job_id_handles_colons_in_job_ids():
    assert (
        RetentionService.stream_source_job_id(
            "congress:ingest:manual-recovery:historical-bill:congress-116:20260907-v1:bill"
        )
        == "manual-recovery:historical-bill:congress-116:20260907-v1"
    )
    assert (
        RetentionService.stream_source_job_id("congress:ingest:govinfo_bulk:abc123:bill_text")
        == "govinfo_bulk:abc123"
    )
    assert RetentionService.stream_source_job_id("other:prefix:x") is None


class FakeRetentionRedis:
    def __init__(self, streams):
        self.streams = set(streams)
        self.deleted = []

    def scan_iter(self, match=None, count=None):
        yield from [name.encode() for name in sorted(self.streams)]

    def delete(self, key):
        name = key.decode() if isinstance(key, bytes) else key
        self.streams.discard(name)
        self.deleted.append(name)


def _backdate(store, job_id, timestamp):
    from sqlalchemy import update

    from cdm.jobs.store import _JOBS

    with store.engine.begin() as connection:
        connection.execute(
            update(_JOBS).where(_JOBS.c.id == job_id).values(updated_at=timestamp)
        )


@pytest.mark.parametrize("delete_archives", [False, True])
def test_retention_prunes_old_terminal_jobs_and_artifacts(
    tmp_path, monkeypatch, delete_archives
):
    from cdm.jobs.store import JobStore

    monkeypatch.chdir(tmp_path)
    store = JobStore(tmp_path / "data" / "jobs.sqlite3")
    old = (datetime.now(UTC) - timedelta(days=45)).isoformat()

    aged = store.create(
        "ingest", "ingest:aged", {"resources": ["bill"], "outdir": "data/daily"}
    )
    store.mark_running(aged["id"])
    store.mark_succeeded(aged["id"])
    _backdate(store, aged["id"], old)
    archive_dir = tmp_path / "data" / "daily" / aged["id"]
    archive_dir.mkdir(parents=True)
    (archive_dir / "records.sqlite3").write_bytes(b"x")

    recent = store.create("ingest", "ingest:recent", {"outdir": "data/daily"})
    store.mark_running(recent["id"])
    store.mark_succeeded(recent["id"])

    failed = store.create("ingest", "ingest:failed", {"outdir": "data/daily"})
    store.mark_running(failed["id"])
    store.mark_failed(failed["id"], "boom")
    _backdate(store, failed["id"], old)

    active = store.create("ingest", "ingest:active", {"outdir": "data/daily"})
    store.mark_running(active["id"])

    redis = FakeRetentionRedis([
        f"congress:ingest:{aged['id']}:bill",
        f"congress:ingest:{recent['id']}:bill",
        f"congress:ingest:{active['id']}:bill",
        "congress:ingest:ghost-job:bill",
    ])
    container = _install(monkeypatch, job_store=store, redis_client=redis)
    monkeypatch.setattr(
        container.config, "ledger",
        container.config.ledger.model_copy(
            update={"retention_delete_archives": delete_archives}
        ),
    )

    result = cast(Any, tasks.run_retention_maintenance).run()

    assert result["pruned_jobs"] == 1
    # Downloaded records survive unless their deletion was asked for.
    assert result["archives_deleted"] == int(delete_archives)
    assert archive_dir.exists() is not delete_archives
    # Streams of terminal jobs and orphans go; the active job's stream stays.
    assert sorted(redis.deleted) == sorted([
        f"congress:ingest:{aged['id']}:bill",
        f"congress:ingest:{recent['id']}:bill",
        "congress:ingest:ghost-job:bill",
    ])
    with pytest.raises(KeyError):
        store.get(aged["id"])
    assert store.get(recent["id"])["status"] == "succeeded"
    assert store.get(failed["id"])["status"] == "failed"
    # Coverage history survives pruning.
    assert any(row["job_id"] == aged["id"] for row in store.coverage("bill"))


def test_retention_protects_jobs_referenced_by_unfinished_index_jobs(
    tmp_path, monkeypatch
):
    from cdm.jobs.store import JobStore

    monkeypatch.chdir(tmp_path)
    store = JobStore(tmp_path / "data" / "jobs.sqlite3")
    old = (datetime.now(UTC) - timedelta(days=45)).isoformat()

    source = store.create("ingest", "ingest:source", {"outdir": "data/daily"})
    store.mark_running(source["id"])
    store.mark_succeeded(source["id"])
    _backdate(store, source["id"], old)

    index_job = store.create(
        "index",
        "index:pending",
        {"stream": f"congress:ingest:{source['id']}:bill", "resource": "bill"},
    )
    store.mark_running(index_job["id"])
    store.mark_failed(index_job["id"], "Indexed 0 records, expected 10")

    redis = FakeRetentionRedis([f"congress:ingest:{source['id']}:bill"])
    _install(monkeypatch, job_store=store, redis_client=redis)

    result = cast(Any, tasks.run_retention_maintenance).run()

    assert result["pruned_jobs"] == 0
    assert redis.deleted == []
    assert store.get(source["id"])["status"] == "succeeded"


def test_index_job_archive_fallback_replays_missing_stream(tmp_path, monkeypatch):
    from cdm.ingest.archive import SQLiteRecordArchive

    archive = SQLiteRecordArchive(tmp_path, 0)
    archive.write("bill", {"id": "bill:119:hr:1", "title": "One"})
    archive.write("bill", {"id": "bill:119:hr:2", "title": "Two"})

    upserts = []
    monkeypatch.setattr(
        "cdm.store.indexer.to_document",
        lambda record, resource, preserve_raw=False, ingest_metadata=None: record,
    )
    monkeypatch.setattr(
        "cdm.store.mapping_validation.validate_document", lambda doc, resource: None
    )

    def fake_bulk_upsert(client, resource, documents, target_index=None, replace=False):
        upserts.extend(documents)
        return {"updated": len(documents), "errors": False}

    monkeypatch.setattr("cdm.workers.index_runner.bulk_upsert", fake_bulk_upsert)

    payload = {
        "resource": "bill",
        "archive_root": str(tmp_path),
        "batch_size": 1,
        "stream": "congress:ingest:job:bill",
    }
    replayed = ArchiveReplayer(cast(Any, object())).replay(
        IndexPayload.model_validate(payload)
    )

    assert replayed == 2
    assert {doc["id"] for doc in upserts} == {"bill:119:hr:1", "bill:119:hr:2"}


def test_index_job_archive_fallback_skips_when_archive_missing(tmp_path):
    payload = {"resource": "bill", "archive_root": str(tmp_path / "nope")}
    replayer = ArchiveReplayer(cast(Any, object()))
    missing = IndexPayload(stream="s", resource="bill", archive_root=payload["archive_root"])
    assert replayer.replay(missing) == 0
    assert replayer.replay(IndexPayload(stream="s", resource="bill")) == 0


def _failed_job(job_id, kind):
    return {
        "id": job_id,
        "kind": kind.value,
        "status": JobStatus.FAILED.value,
        "last_error": "SoftTimeLimitExceeded()",
        "attempts": 1,
        "payload": {},
    }


def test_recovery_holds_failed_ingest_jobs_while_ingest_is_active(monkeypatch):
    failed = [_failed_job("ingest:a", JobKind.INGEST), _failed_job("index:a", JobKind.INDEX)]
    store = FakeStore(jobs=failed, failed=failed, ingest_active=True)
    _install(monkeypatch, job_store=store, redis_client=FakeRedis(FakeLock(True)))

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert result == {"recovered": ["index:a"]}


def test_recovery_requeues_failed_ingest_jobs_once_ingest_is_idle(monkeypatch):
    failed = [_failed_job("ingest:a", JobKind.INGEST)]
    store = FakeStore(jobs=failed, failed=failed, ingest_active=False)
    _install(monkeypatch, job_store=store, redis_client=FakeRedis(FakeLock(True)))

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert result == {"recovered": ["ingest:a"]}


def test_recovery_runs_on_its_own_queue():
    queue = get_config().queue
    routes = tasks.celery_app.conf.task_routes
    assert routes["cdm.workers.tasks.recover_failed_ingest_jobs"]["queue"] == queue.celery_maintenance_queue
    assert queue.celery_maintenance_queue not in {queue.celery_ingest_queue, queue.celery_bulk_queue}



def test_recovery_leaves_stale_jobs_that_a_worker_is_still_running(monkeypatch):
    job = {
        "id": "ingest:slept",
        "kind": JobKind.INGEST.value,
        "status": JobStatus.RUNNING.value,
        "attempts": 1,
        "payload": {},
    }
    store = FakeStore(active=[job])
    store.touch = lambda job_id: store.touched.append(job_id)
    store.touched = []
    _install(
        monkeypatch,
        job_store=store,
        redis_client=FakeRedis(FakeLock(True)),
        active_job_probe=FakeActiveJobs({"ingest:slept"}),
    )

    result = cast(Any, tasks.recover_failed_ingest_jobs).run()

    assert result == {"recovered": []}
    assert store.touched == ["ingest:slept"]
