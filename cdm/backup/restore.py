"""Reads backups back: verification, sample checks and full restores."""

from __future__ import annotations

import gzip
import hashlib
import itertools
import uuid
from collections.abc import Generator, Iterable
from contextlib import closing

from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from cdm.backup.destination import BackupDestination
from cdm.backup.models import (
    BackupError,
    BackupFile,
    BackupFolder,
    BackupManifest,
    BackupSuffix,
    BackupVerification,
    IndexDocument,
    IndexMetadata,
    RestoredSample,
)
from cdm.utils.json_types import JsonObject


class BackupReader:
    """One stored backup, read from its destination."""

    def __init__(self, destination: BackupDestination, folder: str) -> None:
        self._destination = destination
        self.folder = folder

    def manifest(self) -> tuple[BackupManifest, str]:
        """The manifest and its SHA-256."""
        raw = self._destination.read(self.folder, BackupFile.MANIFEST)
        if raw is None:
            raise BackupError(f"{self.folder} has no manifest")
        return BackupManifest.model_validate_json(raw), hashlib.sha256(raw).hexdigest()

    def verification(self) -> BackupVerification | None:
        raw = self._destination.read(self.folder, BackupFile.VERIFIED)
        return BackupVerification.model_validate_json(raw) if raw else None

    def verify(self, *, manifest_sha256: str | None = None) -> BackupManifest:
        """Compare every stored file with the manifest; raise naming the first ones."""
        manifest, digest = self.manifest()
        if manifest_sha256 is not None and digest != manifest_sha256:
            raise BackupError(f"{BackupFile.MANIFEST} differs from the local copy")
        stored = {file.path: file for file in self._destination.files(self.folder)}
        problems = []
        for artifact in manifest.artifacts:
            file = stored.get(artifact.path)
            if file is None:
                problems.append(f"{artifact.path} is missing")
            elif (file.bytes, file.sha256) != (artifact.bytes, artifact.sha256):
                problems.append(f"{artifact.path} differs")
        known = {artifact.path for artifact in manifest.artifacts} | set(BackupFile)
        problems += [f"{path} is unexpected" for path in sorted(set(stored) - known)]
        if problems:
            raise BackupError(
                f"{len(problems)} files are wrong: {'; '.join(problems[:5])}"
            )
        return manifest

    def metadata(self, index: str) -> IndexMetadata:
        raw = self._destination.read(
            f"{self.folder}/{BackupFolder.INDICES}", index + BackupSuffix.METADATA
        )
        if raw is None:
            raise BackupError(f"{self.folder} has no index {index}")
        return IndexMetadata.model_validate_json(raw)

    def documents(self, path: str) -> Generator[IndexDocument]:
        with (
            self._destination.open(self.folder, path) as stream,
            gzip.open(stream) as lines,
        ):
            for line in lines:
                yield IndexDocument.model_validate_json(line)

    @staticmethod
    def indices(manifest: BackupManifest) -> dict[str, list[str]]:
        """Document files by index; large indexes may be split into parts."""
        found: dict[str, list[str]] = {}
        for artifact in manifest.artifacts:
            folder, _, name = artifact.path.partition("/")
            if folder == BackupFolder.INDICES and name.endswith(BackupSuffix.DOCUMENTS):
                index = name.removesuffix(BackupSuffix.DOCUMENTS).split(".part")[0]
                found.setdefault(index, []).append(artifact.path)
        return found


class IndexRestorer:
    """Writes exported documents into new indexes, never into existing ones."""

    _GENERATED_SETTINGS = frozenset(
        {"uuid", "creation_date", "version", "provided_name", "blocks", "resize", "routing"}
    )
    _CHUNK_BYTES = 5 * 1024**2
    _COMPARE_DOCS = 10

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client.options(request_timeout=180)

    def create(
        self, target: str, metadata: IndexMetadata, *, aliases: bool = False
    ) -> None:
        """Create *target*; take over aliases only when replacing the original index."""
        if self._client.indices.exists(index=target):
            raise BackupError(f"{target} already exists")
        settings = metadata.settings["index"]
        assert isinstance(settings, dict)
        kept: JsonObject = {
            name: value for name, value in settings.items()
            if name not in self._GENERATED_SETTINGS
        }
        kept["number_of_replicas"] = 0
        self._client.indices.create(
            index=target, mappings=metadata.mappings, settings={"index": kept},
            aliases=metadata.aliases if aliases else None,
        )

    def load(self, target: str, documents: Iterable[IndexDocument]) -> int:
        written, _ = bulk(
            self._client,
            (
                {"_index": target, "_id": document.id, "_source": document.source}
                for document in documents
            ),
            chunk_size=200, max_chunk_bytes=self._CHUNK_BYTES,
        )
        self._client.indices.refresh(index=target)
        return written

    def check_sample(
        self, reader: BackupReader, index: str, path: str, count: int
    ) -> RestoredSample:
        """Restore some records into a temporary index and compare every value."""
        target = f"backup-check-{uuid.uuid4().hex}"
        with closing(reader.documents(path)) as documents:
            sample = list(itertools.islice(documents, count))
        try:
            self.create(target, reader.metadata(index))
            self.load(target, sample)
            for batch in itertools.batched(sample, self._COMPARE_DOCS):
                self._compare(target, index, batch)
        finally:
            self._client.indices.delete(index=target, ignore_unavailable=True)
        return RestoredSample(index=index, records=len(sample))

    def _compare(
        self, target: str, index: str, batch: tuple[IndexDocument, ...]
    ) -> None:
        response = self._client.search(
            index=target, size=len(batch),
            query={"ids": {"values": [document.id for document in batch]}},
            source={"exclude_vectors": False},
        )
        found = {hit["_id"]: hit["_source"] for hit in response["hits"]["hits"]}
        for document in batch:
            if found.get(document.id) != document.source:
                raise BackupError(f"{index} record {document.id} changed in the backup")
