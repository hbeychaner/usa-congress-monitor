"""Creates, verifies and expires backups."""

from __future__ import annotations

import hashlib
import shutil
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, Field

from cdm.backup.destination import BackupDestination
from cdm.backup.exporters import BackupExporter
from cdm.backup.models import (
    BackupError,
    BackupFile,
    BackupManifest,
    BackupName,
    BackupOrigin,
    BackupVerification,
    RestoredSample,
)
from cdm.backup.payload import BackupPayload, SecretGuard
from cdm.backup.restore import BackupReader, IndexRestorer
from cdm.backup.retention import RetentionPolicy, StoredBackup
from cdm.config.app_config import BackupConfig


class BackupSummary(BaseModel):
    """Kept in the job history, so the Admin page need not ask the remote store."""

    folder: str
    verified_at: datetime
    files: int
    bytes: int
    deleted: list[str] = Field(default_factory=list)


class RevisionReader:
    """The checked-out commit, without needing git in the container."""

    def __init__(self, repository: Path) -> None:
        self._git = repository / ".git"

    def commit(self) -> str | None:
        try:
            head = (self._git / "HEAD").read_text().strip()
            if not head.startswith("ref: "):
                return head
            reference = head.removeprefix("ref: ")
            loose = self._git / reference
            if loose.is_file():
                return loose.read_text().strip()
            for line in (self._git / "packed-refs").read_text().splitlines():
                if line.endswith(f" {reference}"):
                    return line.split()[0]
        except OSError:
            pass
        return None


class BackupService:
    _STANDING_EXCLUSIONS = (
        "Credentials, and the application code, which is in git.",
        "Message broker and Redis contents; unfinished work is repeated instead.",
    )

    def __init__(
        self,
        config: BackupConfig,
        destination: BackupDestination,
        exporters: Sequence[BackupExporter],
        restorer: IndexRestorer,
        retention: RetentionPolicy,
        guard: SecretGuard,
        revision: RevisionReader,
        search_version: Callable[[], str],
    ) -> None:
        self._config = config
        self._destination = destination
        self._exporters = exporters
        self._restorer = restorer
        self._retention = retention
        self._guard = guard
        self._revision = revision
        self._search_version = search_version

    def create(self, origin: BackupOrigin) -> BackupSummary:
        name = str(BackupName(created=datetime.now(UTC), origin=origin))
        staging = self._config.backup_staging_dir
        # Left over from a run that was interrupted; only one backup runs at a time.
        shutil.rmtree(staging, ignore_errors=True)
        root = staging / name
        root.mkdir(parents=True)
        self._require_space(root)
        try:
            digest = self._export(root)
            self._destination.upload(root, name)
            reader = BackupReader(self._destination, name)
            manifest = reader.verify(manifest_sha256=digest)
            verification = BackupVerification(
                verified_at=datetime.now(UTC), manifest_sha256=digest,
                files=len(manifest.artifacts), bytes=manifest.total_bytes,
                restored=self._restore_samples(reader, manifest),
            )
            (root / BackupFile.VERIFIED).write_text(verification.model_dump_json(indent=1))
            self._destination.upload(root, name)
            if reader.verification() != verification:
                raise BackupError("The verification record was not stored correctly")
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        return BackupSummary(
            folder=name, verified_at=verification.verified_at,
            files=verification.files, bytes=verification.bytes, deleted=self._expire(),
        )

    def _export(self, root: Path) -> str:
        payload = BackupPayload(root, self._guard, self._config.backup_compression)
        for exporter in self._exporters:
            exporter.export(payload)
        manifest = BackupManifest(
            created_at=datetime.now(UTC), source_commit=self._revision.commit(),
            elasticsearch_version=self._search_version(),
            exclusions=[*self._STANDING_EXCLUSIONS, *payload.exclusions],
            artifacts=payload.artifacts,
        )
        encoded = manifest.model_dump_json(indent=1).encode()
        (root / BackupFile.MANIFEST).write_bytes(encoded)
        return hashlib.sha256(encoded).hexdigest()

    def _restore_samples(
        self, reader: BackupReader, manifest: BackupManifest
    ) -> list[RestoredSample]:
        return [
            self._restorer.check_sample(
                reader, index, paths[0], self._config.backup_sample_docs
            )
            for index, paths in BackupReader.indices(manifest).items()
        ]

    def stored(self) -> list[StoredBackup]:
        names = filter(None, map(BackupName.parse, self._destination.folders()))
        return [
            StoredBackup(
                name=name,
                verified=BackupReader(self._destination, str(name)).verification()
                is not None,
            )
            for name in names
        ]

    def _expire(self) -> list[str]:
        expired = [str(name) for name in self._retention.expired(self.stored())]
        for folder in expired:
            self._destination.delete(folder)
        return expired

    def _require_space(self, root: Path) -> None:
        free = shutil.disk_usage(root).free
        if free < self._config.backup_min_free_bytes:
            raise BackupError(
                f"A backup needs {self._config.backup_min_free_bytes / 1e9:.0f} GB of "
                f"free disk space; {free / 1e9:.0f} GB is available"
            )
