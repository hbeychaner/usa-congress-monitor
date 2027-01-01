"""Where backups are stored. Another store only needs the same few operations."""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import BinaryIO, Protocol, cast

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from cdm.backup.models import BackupError
from cdm.config.app_config import BackupConfig


class DestinationError(BackupError):
    """The remote store refused or lost something."""


class StoredFile(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    path: str = Field(alias="Path")
    bytes: int = Field(alias="Size")
    hashes: dict[str, str] = Field(default_factory=dict, alias="Hashes")

    @property
    def sha256(self) -> str | None:
        return self.hashes.get("sha256")


class BackupDestination(Protocol):
    def folders(self) -> list[str]: ...

    def upload(self, source: Path, folder: str) -> None: ...

    def files(self, folder: str) -> list[StoredFile]: ...

    def read(self, folder: str, path: str) -> bytes | None: ...

    def open(self, folder: str, path: str) -> AbstractContextManager[BinaryIO]: ...

    def download(self, folder: str, target: Path) -> None: ...

    def delete(self, folder: str) -> None: ...


class RcloneDestination:
    """Stores backups with rclone, for example in a private Google Drive folder."""

    _NOT_FOUND = frozenset({3, 4})
    _LISTING = TypeAdapter(list[StoredFile])

    def __init__(self, config: BackupConfig) -> None:
        self._remote = config.backup_remote.rstrip("/")
        self._binary = config.rclone_binary
        self._transfers = str(config.rclone_transfers)

    def folders(self) -> list[str]:
        output = self._run("lsf", "--dirs-only", self._remote)
        return sorted(line.rstrip("/") for line in output.decode().splitlines())

    def upload(self, source: Path, folder: str) -> None:
        # Immutable: an existing file that differs is an error, never overwritten.
        self._run(
            "copy", str(source), self._path(folder), "--immutable", "--checksum",
            "--transfers", self._transfers, "--drive-chunk-size", "32M",
        )

    def files(self, folder: str) -> list[StoredFile]:
        output = self._run(
            "lsjson", "--recursive", "--files-only", "--hash", "--hash-type", "sha256",
            self._path(folder),
        )
        return self._LISTING.validate_json(output)

    def read(self, folder: str, path: str) -> bytes | None:
        """A small file's content, or None when it does not exist."""
        wanted = [name for name in self._names(folder) if name == path]
        return self._run("cat", self._path(folder, path)) if wanted else None

    @contextmanager
    def open(self, folder: str, path: str) -> Iterator[BinaryIO]:
        """Stream a file; closing early stops the download."""
        process = subprocess.Popen(
            [self._binary, "cat", self._path(folder, path)],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        assert process.stdout is not None
        try:
            yield cast(BinaryIO, process.stdout)
        finally:
            process.stdout.close()
            process.terminate()
            process.wait(timeout=30)

    def download(self, folder: str, target: Path) -> None:
        self._run(
            "copy", self._path(folder), str(target), "--checksum",
            "--transfers", self._transfers,
        )

    def delete(self, folder: str) -> None:
        # Google Drive keeps deleted files in its trash for 30 days.
        self._run("purge", self._path(folder))

    def _names(self, folder: str) -> list[str]:
        return self._run("lsf", "--files-only", self._path(folder)).decode().splitlines()

    def _path(self, *parts: str) -> str:
        if not all(parts) or any(".." in Path(part).parts for part in parts):
            raise DestinationError(f"Unsafe remote path: {parts}")
        return "/".join((self._remote, *parts))

    def _run(self, *arguments: str) -> bytes:
        try:
            result = subprocess.run(
                [self._binary, *arguments], capture_output=True, check=False
            )
        except FileNotFoundError as exc:
            raise DestinationError("rclone is not installed") from exc
        if result.returncode:
            lines = result.stderr.decode(errors="replace").strip().splitlines()
            errors = [line for line in lines if "ERROR" in line or "Failed" in line]
            raise DestinationError(
                f"rclone {arguments[0]} failed: {' | '.join((errors or lines)[-3:])}"
            )
        return result.stdout
