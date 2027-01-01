"""Backups are complete, verified against the store, and expire safely."""

from __future__ import annotations

import gzip
import hashlib
import shutil
import sqlite3
import tarfile
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import BinaryIO
from unittest.mock import Mock

import pytest

from cdm.backup.destination import DestinationError, RcloneDestination, StoredFile
from cdm.backup.exporters import LedgerExporter, TreeArchiver
from cdm.backup.models import (
    BackupError,
    BackupFile,
    BackupManifest,
    BackupName,
    BackupOrigin,
    BackupVerification,
)
from cdm.backup.payload import BackupPayload, SecretGuard
from cdm.backup.restore import BackupReader, IndexRestorer
from cdm.backup.retention import RetentionPolicy, StoredBackup
from cdm.backup.service import BackupService, BackupSummary, RevisionReader
from cdm.backup.status import BackupStatusService
from cdm.config.app_config import BackupConfig
from cdm.config.schedules import ScheduleCatalog, ScheduleName
from cdm.contracts.api import FreshnessState
from cdm.jobs.payloads import BackupPayload as BackupJobPayload
from cdm.jobs.store import JobKind, JobStatus, JobStore
from cdm.workers.backup_runner import BackupRunner

START = datetime(2027, 1, 4, 14, tzinfo=UTC)


class FolderDestination:
    """Stores backups in a local folder, hashing what is really there."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir()

    def folders(self) -> list[str]:
        return [path.name for path in self.root.iterdir()]

    def upload(self, source: Path, folder: str) -> None:
        shutil.copytree(source, self.root / folder, dirs_exist_ok=True)

    def files(self, folder: str) -> list[StoredFile]:
        root = self.root / folder
        return [
            StoredFile(
                path=str(path.relative_to(root)), bytes=path.stat().st_size,
                hashes={"sha256": hashlib.sha256(path.read_bytes()).hexdigest()},
            )
            for path in root.rglob("*")
            if path.is_file()
        ]

    def read(self, folder: str, path: str) -> bytes | None:
        file = self.root / folder / path
        return file.read_bytes() if file.exists() else None

    @contextmanager
    def open(self, folder: str, path: str) -> Iterator[BinaryIO]:
        with (self.root / folder / path).open("rb") as stream:
            yield stream

    def download(self, folder: str, target: Path) -> None:
        shutil.copytree(self.root / folder, target)

    def delete(self, folder: str) -> None:
        shutil.rmtree(self.root / folder)


class NotesExporter:
    def export(self, payload: BackupPayload) -> None:
        with payload.file("notes.txt.gz") as file:
            file.write(b"one\ntwo\n", "notes", records=2)


class LosingDestination(FolderDestination):
    def upload(self, source: Path, folder: str) -> None:
        super().upload(source, folder)
        (self.root / folder / "notes.txt.gz").write_bytes(b"damaged")


@pytest.fixture
def config(tmp_path: Path) -> BackupConfig:
    data = tmp_path / "data"
    data.mkdir()
    return BackupConfig(
        backup_remote="store:Backups", backup_staging_dir=data / "backup-staging",
        backup_data_root=data, backup_model_root=tmp_path / "models/topics",
        backup_source_roots=("daily",), backup_min_free_bytes=1,
    )


def service(
    config: BackupConfig, destination: FolderDestination, tmp_path: Path
) -> BackupService:
    return BackupService(
        config, destination, (NotesExporter(),), Mock(spec=IndexRestorer),
        RetentionPolicy(config), SecretGuard([]), RevisionReader(tmp_path), lambda: "9.3.1",
    )


def test_a_backup_is_verified_and_its_staging_copy_removed(
    config: BackupConfig, tmp_path: Path
) -> None:
    destination = FolderDestination(tmp_path / "store")
    summary = service(config, destination, tmp_path).create(BackupOrigin.SCHEDULED)
    reader = BackupReader(destination, summary.folder)
    manifest = reader.verify()
    assert (summary.files, summary.bytes) == (1, manifest.total_bytes)
    assert manifest.artifacts[0].records == 2
    assert reader.verification() is not None
    assert not config.backup_staging_dir.exists()


def test_a_changed_remote_file_fails_the_backup_and_is_named(
    config: BackupConfig, tmp_path: Path
) -> None:
    destination = LosingDestination(tmp_path / "store")
    with pytest.raises(BackupError, match=r"notes\.txt\.gz differs"):
        service(config, destination, tmp_path).create(BackupOrigin.SCHEDULED)
    (folder,) = destination.folders()
    assert destination.read(folder, BackupFile.VERIFIED) is None
    assert not config.backup_staging_dir.exists()


def test_missing_and_unexpected_remote_files_are_found(
    config: BackupConfig, tmp_path: Path
) -> None:
    destination = FolderDestination(tmp_path / "store")
    folder = service(config, destination, tmp_path).create(BackupOrigin.MANUAL).folder
    (destination.root / folder / "notes.txt.gz").rename(destination.root / folder / "x")
    with pytest.raises(BackupError, match="notes.txt.gz is missing; x is unexpected"):
        BackupReader(destination, folder).verify()


def test_too_little_disk_space_stops_before_any_upload(
    config: BackupConfig, tmp_path: Path
) -> None:
    destination = FolderDestination(tmp_path / "store")
    full = config.model_copy(update={"backup_min_free_bytes": 10**18})
    with pytest.raises(BackupError, match="free disk space"):
        service(full, destination, tmp_path).create(BackupOrigin.SCHEDULED)
    assert destination.folders() == []


def test_a_credential_stops_the_export(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("SOME_API_KEY=very-secret-value\nES_LOCAL_PORT=92009200\n")
    guard = SecretGuard.from_env_files([env, tmp_path / "absent"])
    payload = BackupPayload(tmp_path / "out", guard, compression=1)
    with (
        pytest.raises(BackupError, match="SOME_API_KEY appears in page"),
        payload.file("a.gz") as file,
    ):
        file.write(b"x very-secret-value y", "page")
    guard.check(b"92009200", "ports are not secret")
    assert payload.artifacts == []


def backup(day: datetime, origin: BackupOrigin, *, verified: bool = True) -> StoredBackup:
    return StoredBackup(name=BackupName(created=day, origin=origin), verified=verified)


def test_retention_keeps_recent_weeks_and_the_first_backup_of_each_month() -> None:
    weekly = [
        backup(START + timedelta(weeks=week), BackupOrigin.SCHEDULED) for week in range(40)
    ]
    expired = RetentionPolicy(BackupConfig()).expired(weekly)
    kept = [item.name.created for item in weekly if item.name not in expired]
    assert kept[-4:] == [item.name.created for item in weekly[-4:]]
    firsts = {day.strftime("%Y-%m"): day for day in sorted((w.name.created for w in weekly), reverse=True)}
    assert set(kept) == set(kept[-4:]) | {firsts[m] for m in sorted(firsts)[-6:]}
    assert len(kept) <= 10


def test_retention_never_deletes_manual_or_the_newest_verified_backup() -> None:
    policy = RetentionPolicy(BackupConfig(backup_keep_weekly=1, backup_keep_monthly=0))
    manual = backup(START - timedelta(days=900), BackupOrigin.MANUAL)
    old = backup(START, BackupOrigin.SCHEDULED)
    broken = backup(START + timedelta(days=1), BackupOrigin.SCHEDULED, verified=False)
    newest = backup(START + timedelta(days=7), BackupOrigin.SCHEDULED)
    later = backup(START + timedelta(days=14), BackupOrigin.SCHEDULED, verified=False)
    assert set(policy.expired([manual, old, broken, newest, later])) == {old.name, broken.name}
    assert policy.expired([manual, broken, later]) == []
    assert policy.expired([newest]) == []


def test_only_dated_folders_are_backups() -> None:
    for folder in ("auto-20270104T140000Z", "20261117T220143Z"):
        name = BackupName.parse(folder)
        assert name is not None
        assert str(name) == folder
    assert BackupName.parse("Photos") is None
    assert BackupName.parse("auto-20270104T140000Z-copy") is None


def test_sources_skip_running_jobs_and_copy_databases_in_use(
    config: BackupConfig, tmp_path: Path
) -> None:
    store = JobStore(tmp_path / "jobs.sqlite3")
    store.create(JobKind.INGEST, "ingest:running", {"resources": ["bill"]})
    store.mark_running("ingest:running")
    daily = config.backup_data_root / "daily"
    for name in ("ingest:done", "ingest:running"):
        (daily / name).mkdir(parents=True)
        (daily / name / "records.json").write_text(name)
    (daily / ".DS_Store").write_text("x")
    (config.backup_data_root / "statutes").mkdir()
    (config.backup_data_root / "statutes/law.pdf").write_bytes(b"%PDF")
    database = daily / "live.sqlite3"
    with closing(sqlite3.connect(database)) as writer:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("CREATE TABLE records (id)")
        writer.execute("INSERT INTO records VALUES (1)")
        writer.commit()
        payload = BackupPayload(tmp_path / "out", SecretGuard([]), compression=1)
        TreeArchiver(config, store).export(payload)
    with tarfile.open(tmp_path / "out/sources/daily.tar.gz") as archive:
        assert archive.getnames() == ["daily/ingest:done/records.json", "daily/live.sqlite3"]
        member = archive.extractfile("daily/live.sqlite3")
        assert member is not None
        (tmp_path / "copy.sqlite3").write_bytes(member.read())
        assert {item.uname for item in archive.getmembers()} == {""}
    with closing(sqlite3.connect(tmp_path / "copy.sqlite3")) as copy:
        assert copy.execute("SELECT id FROM records").fetchall() == [(1,)]
    with tarfile.open(tmp_path / "out/official-pdfs.tar.gz") as archive:
        assert archive.getnames() == ["statutes/law.pdf"]
    assert payload.exclusions == ["Files of the unfinished job ingest:running"]


def test_the_job_history_is_copied_and_checked_for_credentials(tmp_path: Path) -> None:
    store = JobStore(tmp_path / "jobs.sqlite3")
    store.create(JobKind.INGEST, "ingest:1", {"note": "very-secret-value"})
    out = tmp_path / "out"
    out.mkdir()
    LedgerExporter(tmp_path / "jobs.sqlite3").export(BackupPayload(out, SecretGuard([]), 1))
    restored = tmp_path / "restored.sqlite3"
    restored.write_bytes(gzip.decompress((out / LedgerExporter.PATH).read_bytes()))
    assert JobStore(restored).get("ingest:1")["status"] == JobStatus.QUEUED
    guarded = BackupPayload(out, SecretGuard([("API_KEY", "very-secret-value")]), 1)
    with pytest.raises(BackupError, match="API_KEY"):
        LedgerExporter(tmp_path / "jobs.sqlite3").export(guarded)


def test_the_first_backup_is_still_recognised() -> None:
    record = {
        "verified_at": "2026-11-18T00:22:17Z", "manifest_sha256": "0" * 64,
        "payload_files": 170, "payload_bytes": 5_026_339_543, "physical_indices": 25,
    }
    assert BackupVerification.model_validate(record).files == 170


def test_split_indexes_from_earlier_backups_belong_together() -> None:
    artifact = {"bytes": 1, "sha256": "0" * 64}
    manifest = BackupManifest.model_validate(
        {
            "created_at": START,
            "artifacts": [
                {"path": path, **artifact}
                for path in (
                    "indices/bills.part0.jsonl.gz", "indices/bills.part1.jsonl.gz",
                    "indices/bills.metadata.json", "indices/votes.jsonl.gz", "models.tar.gz",
                )
            ],
        }
    )
    assert BackupReader.indices(manifest) == {
        "bills": ["indices/bills.part0.jsonl.gz", "indices/bills.part1.jsonl.gz"],
        "votes": ["indices/votes.jsonl.gz"],
    }


class TestRclone:
    @pytest.fixture
    def destination(self, tmp_path: Path) -> RcloneDestination:
        """A stand-in program that records its arguments."""
        program = tmp_path / "rclone"
        program.write_text(
            "#!/bin/sh\n"
            f'echo "$@" >> "{tmp_path}/calls"\n'
            'case "$1" in\n'
            "  lsf) printf 'auto-20270104T140000Z/\\nPhotos/\\n';;\n"
            '  lsjson) echo \'[{"Path":"a","Size":1,"Hashes":{"sha256":"ff"}}]\';;\n'
            "  purge) echo 'ERROR : storage quota exceeded' >&2; exit 1;;\n"
            "esac\n"
        )
        program.chmod(0o755)
        return RcloneDestination(
            BackupConfig(backup_remote="store:Backups/", rclone_binary=str(program))
        )

    def test_reads_folders_and_hashes(self, destination: RcloneDestination) -> None:
        assert destination.folders() == ["Photos", "auto-20270104T140000Z"]
        assert destination.files("x")[0].sha256 == "ff"

    def test_uploads_never_overwrite(
        self, destination: RcloneDestination, tmp_path: Path
    ) -> None:
        destination.upload(tmp_path, "new")
        call = (tmp_path / "calls").read_text()
        assert "store:Backups/new --immutable" in call

    def test_failures_carry_the_reason(self, destination: RcloneDestination) -> None:
        with pytest.raises(DestinationError, match="storage quota exceeded"):
            destination.delete("old")

    @pytest.mark.parametrize("folder", ["", "../other", "a/../.."])
    def test_the_whole_store_can_never_be_deleted(
        self, destination: RcloneDestination, folder: str, tmp_path: Path
    ) -> None:
        with pytest.raises(DestinationError, match="Unsafe"):
            destination.delete(folder)
        assert not (tmp_path / "calls").exists()


class TestStatus:
    @pytest.fixture
    def store(self, tmp_path: Path) -> JobStore:
        return JobStore(tmp_path / "jobs.sqlite3")

    def run(self, store: JobStore, day: date, result: BackupSummary | Exception) -> None:
        job_id = f"backup:{day}"
        store.create(JobKind.BACKUP, job_id, BackupJobPayload(requested_for=day).to_json())
        backups = Mock(spec=BackupService)
        backups.create.side_effect = [result]
        runner = BackupRunner(store, lambda: backups)
        if isinstance(result, Exception):
            with pytest.raises(type(result)):
                runner.run(job_id)
            store.mark_failed(job_id, str(result))
        else:
            runner.run(job_id)

    def test_shows_the_last_verified_backup_and_a_later_failure(self, store: JobStore) -> None:
        config = BackupConfig()
        status = BackupStatusService(store, ScheduleCatalog(frozenset()), config)
        assert status.report(START).state is FreshnessState.NEVER
        summary = BackupSummary(
            folder="auto-20270104T140000Z", verified_at=START, files=5, bytes=7_000_000_000
        )
        self.run(store, date(2027, 1, 4), summary)
        fresh = status.report(START + timedelta(days=8))
        assert (fresh.state, fresh.bytes) == (FreshnessState.CURRENT, 7_000_000_000)
        self.run(store, date(2027, 1, 11), BackupError("disk is full"))
        late = status.report(START + timedelta(days=10))
        assert late.state is FreshnessState.OVERDUE
        assert (late.folder, late.last_error) == (summary.folder, "disk is full")

    def test_a_deployment_without_backups_says_so(self, store: JobStore) -> None:
        catalog = ScheduleCatalog(frozenset({ScheduleName.WEEKLY_BACKUP}))
        status = BackupStatusService(store, catalog, BackupConfig())
        assert status.report(START).state is FreshnessState.DISABLED


def test_the_commit_is_read_without_git(tmp_path: Path) -> None:
    git = tmp_path / ".git"
    git.mkdir()
    (git / "HEAD").write_text("ref: refs/heads/main\n")
    (git / "packed-refs").write_text("# pack\nabc123 refs/heads/main\n")
    assert RevisionReader(tmp_path).commit() == "abc123"
    assert RevisionReader(tmp_path / "absent").commit() is None
