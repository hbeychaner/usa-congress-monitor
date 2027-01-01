"""Writes backup files while hashing them and checking them for credentials."""

from __future__ import annotations

import gzip
import hashlib
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

from dotenv import dotenv_values

from cdm.backup.models import ArtifactRecord, BackupError


class SecretGuard:
    """Stops a backup that would contain a configured credential."""

    _MARKERS = ("KEY", "PASS", "SECRET", "TOKEN")
    _MINIMUM_LENGTH = 8

    def __init__(self, secrets: Iterable[tuple[str, str]]) -> None:
        self._secrets = [
            (name, value.encode())
            for name, value in secrets
            if len(value) >= self._MINIMUM_LENGTH
        ]

    @classmethod
    def from_env_files(cls, paths: Iterable[Path]) -> SecretGuard:
        return cls(
            (name, value)
            for path in paths
            for name, value in dotenv_values(path).items()
            if value and any(marker in name.upper() for marker in cls._MARKERS)
        )

    def check(self, data: bytes, where: str) -> None:
        for name, value in self._secrets:
            if value in data:
                raise BackupError(f"The value of {name} appears in {where}")


class _HashingFile:
    def __init__(self, file: BinaryIO) -> None:
        self._file = file
        self._digest = hashlib.sha256()
        self.size = 0

    def write(self, data: bytes) -> int:
        self._digest.update(data)
        self.size += len(data)
        return self._file.write(data)

    def flush(self) -> None:
        self._file.flush()

    @property
    def sha256(self) -> str:
        return self._digest.hexdigest()


class PayloadFile:
    """An open backup file; every write is checked before it is stored."""

    def __init__(self, stream: BinaryIO | gzip.GzipFile, guard: SecretGuard) -> None:
        self._stream = stream
        self._guard = guard
        self.records = 0

    def write(self, data: bytes, where: str, *, records: int = 0) -> None:
        self._guard.check(data, where)
        self._stream.write(data)
        self.records += records

    @property
    def stream(self) -> BinaryIO | gzip.GzipFile:
        """For writers such as tar that add their own framing; check the data first."""
        return self._stream

    def check(self, data: bytes, where: str) -> None:
        self._guard.check(data, where)


class BackupPayload:
    """One local backup folder and the record of every file in it."""

    def __init__(self, root: Path, guard: SecretGuard, compression: int) -> None:
        self.root = root
        self.artifacts: list[ArtifactRecord] = []
        self.exclusions: list[str] = []
        self._guard = guard
        self._compression = compression

    @contextmanager
    def file(self, path: str, *, count: bool = True) -> Iterator[PayloadFile]:
        """Open *path* for writing, compressed when its name ends in ``.gz``."""
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("wb") as raw:
            hashing = _HashingFile(raw)
            if path.endswith(".gz"):
                with gzip.GzipFile(
                    filename="", mode="wb", fileobj=hashing,  # type: ignore[arg-type]
                    compresslevel=self._compression,
                ) as packed:
                    payload = PayloadFile(packed, self._guard)
                    yield payload
            else:
                payload = PayloadFile(hashing, self._guard)  # type: ignore[arg-type]
                yield payload
        self.artifacts.append(
            ArtifactRecord(
                path=path, bytes=hashing.size, sha256=hashing.sha256,
                records=payload.records if count else None,
            )
        )
