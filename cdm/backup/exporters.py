"""Each exporter copies one part of the system into a backup."""

from __future__ import annotations

import io
import json
import sqlite3
import tarfile
import tempfile
from collections.abc import Iterator
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Protocol

from elasticsearch import Elasticsearch

from cdm.backup.models import (
    BackupError,
    BackupFolder,
    BackupSuffix,
    IndexMetadata,
)
from cdm.backup.payload import BackupPayload
from cdm.config.app_config import BackupConfig
from cdm.jobs.store import JobKind, JobStore
from cdm.store.client import SearchCompletion
from cdm.utils.json_types import JsonObject


class BackupExporter(Protocol):
    def export(self, payload: BackupPayload) -> None: ...


class IndexExporter:
    """Copies every index as it was at one moment, vectors included."""

    _KEEP_ALIVE = "15m"

    def __init__(self, client: Elasticsearch, config: BackupConfig) -> None:
        self._client = client.options(request_timeout=180)
        self._config = config

    def export(self, payload: BackupPayload) -> None:
        indices = self._client.indices.get(index=self._config.backup_index_pattern)
        for name in sorted(indices):
            metadata = IndexMetadata.model_validate(indices[name])
            base = f"{BackupFolder.INDICES}/{name}"
            with payload.file(base + BackupSuffix.METADATA, count=False) as file:
                file.write(metadata.model_dump_json().encode(), name)
            with payload.file(base + BackupSuffix.DOCUMENTS) as file:
                for page in self._pages(name):
                    lines = b"".join(self._line(hit) for hit in page)
                    file.write(lines, name, records=len(page))

    def _pages(self, index: str) -> Iterator[list[JsonObject]]:
        point = self._client.open_point_in_time(index=index, keep_alive=self._KEEP_ALIVE)
        point_id = point["id"]
        after: list[str | int | float | bool | None] | None = None
        size = self._config.backup_page_docs
        try:
            while True:
                response = self._client.search(
                    size=size, pit={"id": point_id, "keep_alive": self._KEEP_ALIVE},
                    sort=[{"_shard_doc": "asc"}], search_after=after,
                    # Elasticsearch drops vectors from results unless told otherwise.
                    source={"exclude_vectors": False}, track_total_hits=False,
                    allow_partial_search_results=False,
                )
                SearchCompletion.model_validate(response.body).require_complete()
                point_id = response["pit_id"]
                hits = response["hits"]["hits"]
                if not hits:
                    return
                yield hits
                after = hits[-1]["sort"]
                size = self._next_size(hits)
        finally:
            self._client.close_point_in_time(id=point_id)

    def _next_size(self, hits: list[JsonObject]) -> int:
        """Smaller pages for indexes with long texts or shapes, to bound memory."""
        average = max(1, sum(len(self._line(hit)) for hit in hits[:20]) // len(hits[:20]))
        fitting = self._config.backup_page_bytes // average
        return max(10, min(self._config.backup_page_docs, fitting))

    @staticmethod
    def _line(hit: JsonObject) -> bytes:
        record = {"_id": hit["_id"], "_source": hit["_source"]}
        return json.dumps(
            record, ensure_ascii=False, separators=(",", ":")
        ).encode() + b"\n"


class TreeArchiver:
    """Packs folders of files; databases still in use are copied consistently."""

    _DATABASE = ".sqlite3"
    _IGNORED_NAMES = frozenset({".DS_Store"})
    _IGNORED_SUFFIXES = (".lock", "-wal", "-shm", "-journal")
    _SETTLED_AFTER = timedelta(days=1)

    def __init__(self, config: BackupConfig, store: JobStore) -> None:
        self._config = config
        self._store = store

    def export(self, payload: BackupPayload) -> None:
        running = self._running_jobs()
        for name in self._config.backup_source_roots:
            root = self._config.backup_data_root / name
            if not root.is_dir():
                payload.exclusions.append(f"{name}: the folder does not exist")
                continue
            self._pack(
                payload, f"{BackupFolder.SOURCES}/{name}", self._config.backup_data_root,
                (path for path in self._files(root) if not running & set(path.parts)),
            )
        payload.exclusions += [f"Files of the unfinished job {job}" for job in sorted(running)]
        models = self._config.backup_model_root
        if models.is_dir():
            self._pack(payload, "models", models.parent, self._files(models))
        self._pack(
            payload, "official-pdfs", self._config.backup_data_root, self._documents()
        )

    def _documents(self) -> Iterator[Path]:
        """Official PDFs outside the packed folders, such as scanned statutes."""
        packed = set(self._config.backup_source_roots)
        staging = self._config.backup_staging_dir
        for path in self._files(self._config.backup_data_root, "*.pdf"):
            if path.relative_to(self._config.backup_data_root).parts[0] in packed:
                continue
            if not path.is_relative_to(staging):
                yield path

    def _running_jobs(self) -> set[str]:
        active = [
            *self._store.pending(JobKind.INGEST),
            *self._store.pending(JobKind.GOVINFO_BULK),
        ]
        return {job["id"] for job in active}

    def _files(self, root: Path, pattern: str = "*") -> Iterator[Path]:
        for path in sorted(root.rglob(pattern)):
            if path.name in self._IGNORED_NAMES or path.name.endswith(self._IGNORED_SUFFIXES):
                continue
            if path.is_file() and not path.is_symlink():
                yield path

    def _pack(
        self, payload: BackupPayload, name: str, base: Path, paths: Iterator[Path]
    ) -> None:
        with (
            payload.file(name + BackupSuffix.TREE) as file,
            tarfile.open(fileobj=file.stream, mode="w|") as archive,  # type: ignore[call-overload]
        ):
            for path in paths:
                try:
                    modified = path.stat().st_mtime
                    data = self._read(path, modified)
                except FileNotFoundError:
                    payload.exclusions.append(f"{path.relative_to(base)}: removed meanwhile")
                    continue
                file.check(data, str(path))
                # Built by hand so no user name or other local detail is stored.
                member = tarfile.TarInfo(str(path.relative_to(base)))
                member.size, member.mtime, member.mode = len(data), int(modified), 0o644
                archive.addfile(member, io.BytesIO(data))
                file.records += 1

    def _read(self, path: Path, modified: float) -> bytes:
        age = datetime.now(UTC) - datetime.fromtimestamp(modified, UTC)
        if path.suffix != self._DATABASE or age > self._SETTLED_AFTER:
            return path.read_bytes()
        with tempfile.NamedTemporaryFile(suffix=self._DATABASE) as copy:
            SqliteCopier().copy(path, Path(copy.name))
            return Path(copy.name).read_bytes()


class SqliteCopier:
    """Copies a database that other processes may be writing to."""

    def copy(self, source: Path, target: Path) -> None:
        uri = f"{source.absolute().as_uri()}?mode=ro"
        with (
            closing(sqlite3.connect(uri, uri=True, timeout=60)) as reader,
            closing(sqlite3.connect(target)) as writer,
        ):
            reader.backup(writer)
            if writer.execute("PRAGMA quick_check").fetchone() != ("ok",):
                raise BackupError(f"The copy of {source.name} is damaged")


class LedgerExporter:
    PATH = "job-history/jobs.sqlite3.gz"
    _CHUNK = 8 * 1024**2
    # Long enough that no credential is missed where two chunks meet.
    _OVERLAP = 1024

    def __init__(self, ledger: Path) -> None:
        self._ledger = ledger

    def export(self, payload: BackupPayload) -> None:
        with tempfile.TemporaryDirectory(dir=payload.root) as folder:
            copy = Path(folder) / self._ledger.name
            SqliteCopier().copy(self._ledger, copy)
            with payload.file(self.PATH, count=False) as file, copy.open("rb") as source:
                tail = b""
                while chunk := source.read(self._CHUNK):
                    file.check(tail + chunk, self._ledger.name)
                    file.stream.write(chunk)
                    tail = chunk[-self._OVERLAP :]
