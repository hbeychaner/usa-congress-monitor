"""SQLAlchemy-backed job records for Celery-dispatched work."""

from __future__ import annotations

import fcntl
import json
from collections.abc import Callable, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import TypedDict, cast

from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    func,
    select,
    update,
)
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import Connection, Engine, RowMapping
from sqlalchemy.pool import NullPool
from sqlalchemy.sql import Select, Update

from cdm.ingest.govinfo import GovInfoPackage
from cdm.utils.json_types import JsonObject


class JobSlotsBusy(Exception):
    """Raised when claiming a job would exceed its kind's concurrency cap."""


class JobKind(StrEnum):
    INGEST = "ingest"
    INDEX = "index"
    GOVINFO_BULK = "govinfo_bulk"
    GOVINFO_BULK_BATCH = "govinfo_bulk_batch"
    RECONCILE = "reconcile"
    TOPIC_TRAINING = "topic_training"
    MEMBER_GRAPH = "member_graph"
    PERSPECTIVES = "perspectives"
    ANALYTICS_CLEANUP = "analytics_cleanup"
    VOTE_REFRESH = "vote_refresh"
    BACKUP = "backup"
    MISSING_DETAILS = "missing_details"

    @classmethod
    def analytics(cls) -> tuple[JobKind, ...]:
        return (
            cls.TOPIC_TRAINING, cls.MEMBER_GRAPH,
            cls.PERSPECTIVES, cls.ANALYTICS_CLEANUP,
        )


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    RETRYING = "retrying"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class CoverageStage(StrEnum):
    DISCOVERY = "discovery"
    HYDRATION = "hydration"


_METADATA = MetaData()
_JOBS = Table(
    "jobs",
    _METADATA,
    Column("id", String, primary_key=True),
    Column("kind", String, nullable=False),
    Column("idempotency_key", String, nullable=False, unique=True),
    Column("payload", Text, nullable=False),
    Column("status", String, nullable=False),
    Column("attempts", Integer, nullable=False, default=0),
    Column("last_error", Text),
    Column("created_at", String, nullable=False),
    Column("updated_at", String, nullable=False),
    Column("started_at", String),
    Column("finished_at", String),
)
_INGEST_WINDOWS = Table(
    "ingest_windows",
    _METADATA,
    Column("job_id", String, primary_key=True),
    Column("resource", String, primary_key=True),
    Column("window_start", String),
    Column("window_end", String),
    Column("congress", Integer),
    Column("status", String, nullable=False),
    Column("fetch_items", Boolean, nullable=False, default=False),
    Column("discovered_count", Integer, nullable=False, default=0),
    Column("hydrated_count", Integer, nullable=False, default=0),
    Column("target_count", Integer, nullable=False, default=0),
    Column("checkpoint_offset", Integer),
    Column("last_started_at", String),
    Column("last_progress_at", String),
    Column("completed_at", String),
    Column("last_error", Text),
)
_JOB_PROGRESS = Table(
    "job_progress",
    _METADATA,
    Column("job_id", String, primary_key=True),
    Column("payload", Text, nullable=False),
)

_JOBS_STATUS_INDEX = "jobs_status_idx"
_INGEST_WINDOWS_PERIOD_INDEX = "ingest_windows_period_idx"
_INGEST_WINDOWS_STATUS_INDEX = "ingest_windows_status_idx"


# Named indices support bounded status and coverage-window queries.
from sqlalchemy import Index, event

Index(_JOBS_STATUS_INDEX, _JOBS.c.status)
Index(
    _INGEST_WINDOWS_PERIOD_INDEX,
    _INGEST_WINDOWS.c.resource,
    _INGEST_WINDOWS.c.window_start,
    _INGEST_WINDOWS.c.window_end,
)
Index(_INGEST_WINDOWS_STATUS_INDEX, _INGEST_WINDOWS.c.status)


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _decode_job(row: RowMapping) -> JobRow:
    decoded = dict(row)
    decoded["payload"] = json.loads(decoded["payload"])
    return cast(JobRow, decoded)


class PrunedJob(TypedDict):
    id: str
    kind: str
    payload: JsonObject


class JobRow(TypedDict):
    """A ledger row with its payload decoded."""

    id: str
    kind: str
    idempotency_key: str
    payload: JsonObject
    status: str
    attempts: int
    last_error: str | None
    created_at: str
    updated_at: str
    started_at: str | None
    finished_at: str | None


class CoverageRow(TypedDict):
    """An ingest-window ledger row."""

    job_id: str
    resource: str
    window_start: str | None
    window_end: str | None
    congress: int | None
    status: str
    fetch_items: bool
    discovered_count: int
    hydrated_count: int
    target_count: int
    checkpoint_offset: int | None
    last_started_at: str | None
    last_progress_at: str | None
    completed_at: str | None
    last_error: str | None


class JobStore:
    """Persist job lifecycle independently of the RabbitMQ result backend."""

    def __init__(self, path: Path | str, *, repair: bool = True) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.engine: Engine = create_engine(
            f"sqlite:///{self.path}",
            connect_args={"timeout": 60, "check_same_thread": False},
            poolclass=NullPool,
        )
        self._transaction_lock_path = self.path.with_name(
            f".{self.path.name}.transaction.lock"
        )
        event.listen(
            self.engine,
            "connect",
            lambda connection, _: (
                connection.execute("PRAGMA busy_timeout=60000"),
                connection.execute("PRAGMA journal_mode=WAL"),
                connection.execute("PRAGMA synchronous=NORMAL"),
            ),
        )
        init_lock_path = self.path.with_name(f".{self.path.name}.init.lock")
        with init_lock_path.open("w") as init_lock:
            fcntl.flock(init_lock.fileno(), fcntl.LOCK_EX)
            _METADATA.create_all(self.engine)
            fcntl.flock(init_lock.fileno(), fcntl.LOCK_UN)
        if repair:
            self.repair_legacy_windows()

    def repair_legacy_windows(self) -> None:
        """Reconcile ingest_windows with ingest jobs; slow, run once per boot."""
        init_lock_path = self.path.with_name(f".{self.path.name}.init.lock")
        with init_lock_path.open("w") as init_lock:
            fcntl.flock(init_lock.fileno(), fcntl.LOCK_EX)
            with self._transaction_lock(), self.engine.begin() as connection:
                # Register windows only for ingest jobs that have none.
                missing = connection.execute(
                    select(
                        _JOBS.c.id,
                        _JOBS.c.payload,
                        _JOBS.c.status,
                        _JOBS.c.created_at,
                    )
                    .where(_JOBS.c.kind == JobKind.INGEST.value)
                    .where(~_JOBS.c.id.in_(select(_INGEST_WINDOWS.c.job_id).distinct()))
                ).all()
                for row in missing:
                    self._register_ingest_windows(
                        connection,
                        str(row.id),
                        json.loads(row.payload),
                        str(row.created_at),
                        str(row.status),
                    )
                job_status = (
                    select(_JOBS.c.status)
                    .where(_JOBS.c.id == _INGEST_WINDOWS.c.job_id)
                    .scalar_subquery()
                )
                connection.execute(
                    update(_INGEST_WINDOWS)
                    .where(
                        _INGEST_WINDOWS.c.job_id.in_(
                            select(_JOBS.c.id).where(
                                _JOBS.c.kind == JobKind.INGEST.value
                            )
                        )
                    )
                    .where(_INGEST_WINDOWS.c.status != job_status)
                    .values(status=job_status)
                )
            fcntl.flock(init_lock.fileno(), fcntl.LOCK_UN)

    @contextmanager
    def _transaction_lock(self):
        with self._transaction_lock_path.open("w") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def create(
        self,
        kind: str,
        idempotency_key: str,
        payload: JsonObject,
        *,
        reuse_active: bool = False,
    ) -> JobRow:
        now = _now()
        job_id = idempotency_key
        with self._transaction_lock(), self.engine.begin() as connection:
            if reuse_active:
                active = (
                    connection.execute(
                        select(_JOBS)
                        .where(_JOBS.c.kind == kind)
                        .where(
                            _JOBS.c.status.in_(
                                [
                                    JobStatus.QUEUED.value,
                                    JobStatus.RUNNING.value,
                                    JobStatus.RETRYING.value,
                                ]
                            )
                        )
                        .limit(1)
                    )
                    .mappings()
                    .first()
                )
                if active is not None:
                    return _decode_job(active)
            connection.execute(
                sqlite_insert(_JOBS)
                .prefix_with("OR IGNORE")
                .values(
                    id=job_id,
                    kind=kind,
                    idempotency_key=idempotency_key,
                    payload=json.dumps(payload),
                    status=JobStatus.QUEUED.value,
                    created_at=now,
                    updated_at=now,
                )
            )
            if kind == JobKind.INGEST:
                self._register_ingest_windows(
                    connection, job_id, payload, now, JobStatus.QUEUED.value
                )
            row = (
                connection.execute(select(_JOBS).where(_JOBS.c.id == job_id))
                .mappings()
                .one()
            )
        return _decode_job(row)

    def latest(self, kind: str) -> JobRow | None:
        rows = self._fetch(
            select(_JOBS)
            .where(_JOBS.c.kind == kind)
            .order_by(_JOBS.c.created_at.desc())
            .limit(1)
        )
        return rows[0] if rows else None

    def progress(self, job_id: str) -> JsonObject:
        with self.engine.connect() as connection:
            payload = connection.execute(
                select(_JOB_PROGRESS.c.payload).where(_JOB_PROGRESS.c.job_id == job_id)
            ).scalar_one_or_none()
        return json.loads(payload) if payload is not None else {}

    def report_progress(self, job_id: str, progress: JsonObject) -> None:
        with self._transaction_lock(), self.engine.begin() as connection:
            statement = sqlite_insert(_JOB_PROGRESS).values(
                job_id=job_id, payload=json.dumps(progress)
            )
            connection.execute(
                statement.on_conflict_do_update(
                    index_elements=[_JOB_PROGRESS.c.job_id],
                    set_={"payload": statement.excluded.payload},
                )
            )

    def create_govinfo_bulk_job(
        self, package: GovInfoPackage, *, outdir: Path | str
    ) -> JobRow:
        """Create an idempotent durable job for one GovInfo package."""
        collection = str(package.collection)
        congress = int(package.congress)
        measure_type = str(package.measure_type)
        package_id = str(package.package_id)
        payload: JsonObject = {
            "collection": collection,
            "congress": congress,
            "measure_type": measure_type,
            "package_id": package_id,
            "url": str(package.url),
            "session": package.session,
            "version_code": package.version_code,
            "outdir": str(outdir),
        }
        idempotency_key = "govinfo:" + ":".join(
            (collection, str(congress), measure_type, package_id)
        )
        return self.create(JobKind.GOVINFO_BULK.value, idempotency_key, payload)

    @staticmethod
    def _register_ingest_windows(
        connection: Connection,
        job_id: str,
        payload: JsonObject,
        now: str,
        status: str,
    ) -> None:
        for resource in cast(Sequence[str], payload.get("resources") or ()):
            connection.execute(
                sqlite_insert(_INGEST_WINDOWS)
                .prefix_with("OR IGNORE")
                .values(
                    job_id=job_id,
                    resource=str(resource),
                    window_start=payload.get("from_date"),
                    window_end=payload.get("to_date"),
                    congress=payload.get("congress"),
                    status=status,
                    fetch_items=bool(payload.get("fetch_items", False)),
                    last_progress_at=now,
                )
            )

    def get(self, job_id: str) -> JobRow:
        with self.engine.connect() as connection:
            row = (
                connection.execute(select(_JOBS).where(_JOBS.c.id == job_id))
                .mappings()
                .first()
            )
        if row is None:
            raise KeyError(f"Unknown job {job_id}")
        return _decode_job(row)

    def mark_running(
        self,
        job_id: str,
        *,
        update_windows: bool = True,
        max_active: int | None = None,
        exclusive_kinds: tuple[JobKind, ...] = (),
    ) -> JobRow | None:
        """Atomically claim a job for execution, returning ``None`` if already claimed.

        RUNNING is intentionally excluded from the claimable source statuses so
        a duplicate message delivered for a job that's already in progress (or
        finished) becomes a safe no-op instead of a second concurrent run.

        ``update_windows`` is ``False`` for package jobs (e.g. GovInfo bulk)
        that have no corresponding ``_INGEST_WINDOWS`` row.
        """
        now = _now()
        with self._transaction_lock(), self.engine.begin() as connection:
            result = connection.execute(
                update(_JOBS)
                .where(
                    (_JOBS.c.id == job_id)
                    & _JOBS.c.status.in_(
                        [
                            JobStatus.QUEUED.value,
                            JobStatus.RETRYING.value,
                            JobStatus.FAILED.value,
                        ]
                    )
                )
                .values(
                    status=JobStatus.RUNNING.value,
                    attempts=_JOBS.c.attempts + 1,
                    started_at=now,
                    updated_at=now,
                    last_error=None,
                    finished_at=None,
                )
            )
            if result.rowcount != 1:
                return None
            if (
                max_active is not None
                and self._running_count(connection, job_id, exclusive_kinds) > max_active
            ):
                raise JobSlotsBusy(job_id)
            if update_windows:
                connection.execute(
                    update(_INGEST_WINDOWS)
                    .where(_INGEST_WINDOWS.c.job_id == job_id)
                    .values(
                        status=JobStatus.RUNNING.value,
                        last_started_at=now,
                        last_progress_at=now,
                    )
                )
        return self.get(job_id)

    @staticmethod
    def _running_count(
        connection: Connection, job_id: str,
        exclusive_kinds: tuple[JobKind, ...] = (),
    ) -> int:
        """Count the job's execution group, including itself."""
        kind = select(_JOBS.c.kind).where(_JOBS.c.id == job_id).scalar_subquery()
        return int(
            connection.execute(
                select(func.count())
                .select_from(_JOBS)
                .where(
                    _JOBS.c.kind.in_(exclusive_kinds)
                    if exclusive_kinds else _JOBS.c.kind == kind
                )
                .where(_JOBS.c.status == JobStatus.RUNNING.value)
            ).scalar_one()
        )

    def claim_queued(
        self,
        kind: str,
        accept: Callable[[JobRow], bool],
        limit: int,
        *,
        scan: int = 2000,
        exclude: set[str] | None = None,
    ) -> list[JobRow]:
        """Atomically move up to ``limit`` QUEUED jobs of ``kind`` accepted by
        ``accept`` to RUNNING, oldest first, and return them."""
        if limit < 1:
            return []
        now = _now()
        claimed: list[JobRow] = []
        with self._transaction_lock(), self.engine.begin() as connection:
            rows = connection.execute(
                select(_JOBS)
                .where(_JOBS.c.status == JobStatus.QUEUED.value)
                .where(_JOBS.c.kind == kind)
                .order_by(_JOBS.c.created_at)
                .limit(scan)
            ).mappings()
            for row in rows:
                if exclude and row["id"] in exclude:
                    continue
                job = _decode_job(row)
                if not accept(job):
                    continue
                claimed.append(job)
                if len(claimed) >= limit:
                    break
            if claimed:
                connection.execute(
                    update(_JOBS)
                    .where(_JOBS.c.id.in_([job["id"] for job in claimed]))
                    .values(
                        status=JobStatus.RUNNING.value,
                        attempts=_JOBS.c.attempts + 1,
                        started_at=now,
                        updated_at=now,
                        last_error=None,
                    )
                )
        return claimed

    def _transition(
        self, job_id: str, job: Update, windows: Update | None = None
    ) -> JobRow:
        with self._transaction_lock(), self.engine.begin() as connection:
            connection.execute(job.where(_JOBS.c.id == job_id))
            if windows is not None:
                connection.execute(windows.where(_INGEST_WINDOWS.c.job_id == job_id))
        return self.get(job_id)

    def mark_succeeded(self, job_id: str) -> JobRow:
        now = _now()
        return self._transition(
            job_id,
            update(_JOBS)
            .where(_JOBS.c.status == JobStatus.RUNNING)
            .values(status=JobStatus.SUCCEEDED, updated_at=now, finished_at=now),
            update(_INGEST_WINDOWS)
            .where(_INGEST_WINDOWS.c.status != JobStatus.CANCELLED)
            .values(status=JobStatus.SUCCEEDED, completed_at=now, last_progress_at=now),
        )

    def mark_failed(self, job_id: str, error: str) -> JobRow:
        now = _now()
        return self._transition(
            job_id,
            update(_JOBS)
            .where(_JOBS.c.status.in_([JobStatus.RUNNING, JobStatus.RETRYING]))
            .values(
                status=JobStatus.FAILED,
                last_error=error,
                updated_at=now,
                finished_at=now,
            ),
            update(_INGEST_WINDOWS)
            .where(_INGEST_WINDOWS.c.status != JobStatus.CANCELLED)
            .values(status=JobStatus.FAILED, last_error=error, last_progress_at=now),
        )

    def cancel(self, job_id: str, reason: str) -> JobRow:
        """Cancel a queued or running job while preserving an audit reason."""
        now = _now()
        return self._transition(
            job_id,
            update(_JOBS)
            .where(
                _JOBS.c.status.in_(
                    [
                        JobStatus.QUEUED,
                        JobStatus.RUNNING,
                        JobStatus.RETRYING,
                        JobStatus.FAILED,
                    ]
                )
            )
            .values(
                status=JobStatus.CANCELLED,
                last_error=reason,
                updated_at=now,
                finished_at=now,
            ),
            update(_INGEST_WINDOWS).values(
                status=JobStatus.CANCELLED, last_error=reason, last_progress_at=now
            ),
        )

    def mark_retrying(self, job_id: str, error: str) -> JobRow:
        now = _now()
        return self._transition(
            job_id,
            update(_JOBS)
            .where(_JOBS.c.status != JobStatus.CANCELLED)
            .values(status=JobStatus.RETRYING, last_error=error, updated_at=now),
            update(_INGEST_WINDOWS)
            .where(_INGEST_WINDOWS.c.status != JobStatus.CANCELLED)
            .values(status=JobStatus.RETRYING, last_error=error, last_progress_at=now),
        )

    def coverage(self, resource: str | None = None) -> list[CoverageRow]:
        statement = select(_INGEST_WINDOWS).order_by(
            _INGEST_WINDOWS.c.window_start,
            _INGEST_WINDOWS.c.window_end,
            _INGEST_WINDOWS.c.resource,
        )
        if resource:
            statement = statement.where(_INGEST_WINDOWS.c.resource == resource)
        with self.engine.connect() as connection:
            return [
                cast(CoverageRow, dict(row))
                for row in connection.execute(statement).mappings()
            ]

    def update_coverage(
        self, job_id: str, resource: str, **fields: int | str | None
    ) -> None:
        allowed = {
            "discovered_count": _INGEST_WINDOWS.c.discovered_count,
            "hydrated_count": _INGEST_WINDOWS.c.hydrated_count,
            "target_count": _INGEST_WINDOWS.c.target_count,
            "checkpoint_offset": _INGEST_WINDOWS.c.checkpoint_offset,
            "last_progress_at": _INGEST_WINDOWS.c.last_progress_at,
            "last_error": _INGEST_WINDOWS.c.last_error,
        }
        values = {
            allowed[key]: value for key, value in fields.items() if key in allowed
        }
        if not values:
            return
        values.setdefault(_INGEST_WINDOWS.c.last_progress_at, _now())
        with self._transaction_lock(), self.engine.begin() as connection:
            connection.execute(
                update(_INGEST_WINDOWS)
                .where(
                    (_INGEST_WINDOWS.c.job_id == job_id)
                    & (_INGEST_WINDOWS.c.resource == resource)
                )
                .values(values)
            )

    def requeue(self, job_id: str) -> JobRow:
        """Move a job back to QUEUED, also refreshing an already-QUEUED job's timestamp.

        Refreshing the timestamp on a no-op QUEUED->QUEUED transition lets
        callers rate-limit redispatch of the same stale job via ``updated_at``.
        """
        now = _now()
        return self._transition(
            job_id,
            update(_JOBS)
            .where(
                _JOBS.c.status.in_(
                    [
                        JobStatus.QUEUED,
                        JobStatus.FAILED,
                        JobStatus.RUNNING,
                        JobStatus.RETRYING,
                    ]
                )
            )
            .values(status=JobStatus.QUEUED, updated_at=now),
        )

    def prune_terminal_jobs(
        self,
        *,
        older_than: str,
        exclude_ids: set[str] | None = None,
    ) -> list[PrunedJob]:
        """Delete SUCCEEDED/CANCELLED jobs updated before ``older_than``.

        ``ingest_windows`` rows are intentionally preserved: they are the
        durable coverage history that gap scheduling extends from. Returns
        ``{id, kind, payload}`` for each pruned job so callers can clean up
        associated Redis streams and archive directories.
        """
        excluded = exclude_ids or set()
        with self._transaction_lock(), self.engine.begin() as connection:
            rows = connection.execute(
                select(_JOBS.c.id, _JOBS.c.kind, _JOBS.c.payload)
                .where(
                    _JOBS.c.status.in_(
                        [
                            JobStatus.SUCCEEDED.value,
                            JobStatus.CANCELLED.value,
                        ]
                    )
                )
                .where(_JOBS.c.updated_at < older_than)
            ).all()
            pruned = [
                PrunedJob(id=row.id, kind=row.kind, payload=json.loads(row.payload))
                for row in rows
                if row.id not in excluded
            ]
            if pruned:
                ids = [job["id"] for job in pruned]
                # SQLite caps bound parameters; delete in chunks.
                for start in range(0, len(ids), 500):
                    chunk = ids[start : start + 500]
                    connection.execute(
                        _JOB_PROGRESS.delete().where(_JOB_PROGRESS.c.job_id.in_(chunk))
                    )
                    connection.execute(_JOBS.delete().where(_JOBS.c.id.in_(chunk)))
        return pruned

    def checkpoint_wal(self) -> bool:
        """Fold the WAL back into the main file; returns False if busy."""
        try:
            with self.engine.connect() as connection:
                connection.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)")
            return True
        except Exception:  # noqa: BLE001 - opportunistic maintenance.
            return False

    def vacuum(self) -> bool:
        """Reclaim ledger disk space; returns False if busy (safe to skip)."""
        try:
            with self.engine.connect() as connection:
                connection.exec_driver_sql("VACUUM")
            return True
        except Exception:  # noqa: BLE001 - VACUUM is opportunistic maintenance.
            return False

    def _fetch(self, statement: Select[tuple[object, ...]]) -> list[JobRow]:
        """Execute a ``select(_JOBS)`` statement and decode payloads in one round trip.

        Avoids the N+1 pattern of selecting ids then calling ``get()`` per row.
        """
        with self.engine.connect() as connection:
            rows = connection.execute(statement).mappings().all()
        return [_decode_job(row) for row in rows]

    def refresh_jobs(self, since: str) -> list[JobRow]:
        """Jobs updated after *since* that refresh a data source, oldest first.

        GovInfo backfills carry no refresh date and number in the hundreds of
        thousands, so they are filtered out by the database.
        """
        return self._fetch(
            select(_JOBS)
            .where(_JOBS.c.updated_at >= since)
            .where(
                _JOBS.c.kind.in_(
                    (
                        JobKind.INGEST, JobKind.VOTE_REFRESH, JobKind.TOPIC_TRAINING,
                        JobKind.MEMBER_GRAPH, JobKind.PERSPECTIVES,
                    )
                )
                | (
                    (_JOBS.c.kind == JobKind.GOVINFO_BULK)
                    & func.json_extract(_JOBS.c.payload, "$.refresh_date").is_not(None)
                )
            )
            .order_by(_JOBS.c.created_at)
        )

    def failed(self, kind: str | None = None) -> list[JobRow]:
        statement = select(_JOBS).where(_JOBS.c.status == JobStatus.FAILED.value)
        if kind:
            statement = statement.where(_JOBS.c.kind == kind)
        statement = statement.order_by(_JOBS.c.updated_at)
        return self._fetch(statement)

    def touch(self, job_id: str) -> None:
        """Refresh ``updated_at`` of a RUNNING job so recovery sees it is alive."""
        with self._transaction_lock(), self.engine.begin() as connection:
            connection.execute(
                update(_JOBS)
                .where(
                    (_JOBS.c.id == job_id) & (_JOBS.c.status == JobStatus.RUNNING.value)
                )
                .values(updated_at=_now())
            )

    def has_active(self, kind: str) -> bool:
        """Return whether any job of ``kind`` is queued, running or retrying."""
        statement = (
            select(_JOBS.c.id)
            .where(_JOBS.c.kind == kind)
            .where(
                _JOBS.c.status.in_(
                    [
                        JobStatus.QUEUED.value,
                        JobStatus.RUNNING.value,
                        JobStatus.RETRYING.value,
                    ]
                )
            )
            .limit(1)
        )
        with self.engine.connect() as connection:
            return connection.execute(statement).first() is not None

    def pending(self, kind: JobKind) -> list[JobRow]:
        """Return jobs of ``kind`` that are queued, running or retrying."""
        return self._fetch(
            select(_JOBS)
            .where(_JOBS.c.kind == kind.value)
            .where(
                _JOBS.c.status.in_([
                    JobStatus.QUEUED.value,
                    JobStatus.RUNNING.value,
                    JobStatus.RETRYING.value,
                ])
            )
        )

    def unfinished(self, kind: str | None = None) -> list[JobRow]:
        """Return jobs that are not in a successful/cancelled terminal state."""
        statement = select(_JOBS).where(
            _JOBS.c.status.in_(
                [
                    JobStatus.QUEUED.value,
                    JobStatus.RUNNING.value,
                    JobStatus.RETRYING.value,
                    JobStatus.FAILED.value,
                ]
            )
        )
        if kind:
            statement = statement.where(_JOBS.c.kind == kind)
        return self._fetch(statement)

    def all_ids(self) -> set[str]:
        with self.engine.connect() as connection:
            return set(connection.execute(select(_JOBS.c.id)).scalars())

    def ids_with_status(self, statuses: tuple[str, ...]) -> set[str]:
        with self.engine.connect() as connection:
            return set(
                connection.execute(
                    select(_JOBS.c.id).where(_JOBS.c.status.in_(list(statuses)))
                ).scalars()
            )

    def stale_active(self, cutoff: str) -> list[JobRow]:
        """Return RUNNING/RETRYING jobs stranded past ``cutoff`` (e.g. a worker crash)."""
        statement = (
            select(_JOBS)
            .where(
                _JOBS.c.status.in_([JobStatus.RUNNING.value, JobStatus.RETRYING.value])
            )
            .where(_JOBS.c.updated_at < cutoff)
            .order_by(_JOBS.c.updated_at)
        )
        return self._fetch(statement)

    def stale_queued(
        self, kinds: tuple[str, ...], cutoff: str, limit: int
    ) -> list[JobRow]:
        """Return up to ``limit`` QUEUED jobs of ``kinds`` stale past ``cutoff``.

        This is a rare safety net for dispatch messages lost to broker hiccups;
        callers should keep ``limit`` small so a large backlog can't flood the
        broker with duplicate messages in a single sweep.
        """
        statement = (
            select(_JOBS)
            .where(_JOBS.c.status == JobStatus.QUEUED.value)
            .where(_JOBS.c.kind.in_(kinds))
            .where(_JOBS.c.updated_at < cutoff)
            .order_by(_JOBS.c.updated_at)
            .limit(limit)
        )
        return self._fetch(statement)

    def queued(self, kind: str | None = None) -> list[JobRow]:
        statement = select(_JOBS).where(_JOBS.c.status == JobStatus.QUEUED.value)
        if kind:
            statement = statement.where(_JOBS.c.kind == kind)
        statement = statement.order_by(_JOBS.c.created_at)
        return self._fetch(statement)

    def jobs(self, kind: str | None = None) -> list[JobRow]:
        """Return durable jobs ordered from newest to oldest."""
        statement = select(_JOBS).order_by(_JOBS.c.created_at.desc())
        if kind:
            statement = statement.where(_JOBS.c.kind == kind)
        return self._fetch(statement)
