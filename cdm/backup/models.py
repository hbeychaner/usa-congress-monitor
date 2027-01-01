"""The files that describe a backup, and the names that identify one."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from enum import StrEnum
from typing import ClassVar, Self

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from cdm.utils.json_types import JsonObject


class BackupOrigin(StrEnum):
    SCHEDULED = "scheduled"
    MANUAL = "manual"


class BackupFile(StrEnum):
    MANIFEST = "manifest.json"
    VERIFIED = "VERIFIED.json"


class BackupFolder(StrEnum):
    INDICES = "indices"
    SOURCES = "sources"


class BackupSuffix(StrEnum):
    DOCUMENTS = ".jsonl.gz"
    METADATA = ".metadata.json"
    TREE = ".tar.gz"


class BackupError(RuntimeError):
    """A backup that must not be trusted or started."""


class BackupName(BaseModel):
    """A dated folder; only names with the automatic prefix may ever be deleted."""

    model_config = ConfigDict(frozen=True)

    AUTOMATIC_PREFIX: ClassVar[str] = "auto-"
    STAMP: ClassVar[str] = "%Y%m%dT%H%M%SZ"
    PATTERN: ClassVar[re.Pattern[str]] = re.compile(r"(auto-)?(\d{8}T\d{6}Z)")

    created: datetime
    origin: BackupOrigin

    def __str__(self) -> str:
        prefix = self.AUTOMATIC_PREFIX if self.origin is BackupOrigin.SCHEDULED else ""
        return prefix + self.created.strftime(self.STAMP)

    @classmethod
    def parse(cls, folder: str) -> Self | None:
        match = cls.PATTERN.fullmatch(folder)
        if match is None:
            return None
        return cls(
            created=datetime.strptime(match[2], cls.STAMP).replace(tzinfo=UTC),
            origin=BackupOrigin.SCHEDULED if match[1] else BackupOrigin.MANUAL,
        )


class ArtifactRecord(BaseModel):
    path: str
    bytes: int = Field(ge=0)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    records: int | None = Field(default=None, ge=0)


class BackupManifest(BaseModel):
    schema_version: int = 2
    created_at: datetime
    source_commit: str | None = None
    elasticsearch_version: str | None = None
    exclusions: list[str] = Field(default_factory=list)
    artifacts: list[ArtifactRecord]

    @property
    def total_bytes(self) -> int:
        return sum(artifact.bytes for artifact in self.artifacts)


class RestoredSample(BaseModel):
    index: str
    records: int = Field(ge=0)


class BackupVerification(BaseModel):
    """Written last, so a folder without it is an unfinished backup."""

    verified_at: datetime
    manifest_sha256: str
    # The first backup, of November 2026, used the longer names.
    files: int = Field(ge=0, validation_alias=AliasChoices("files", "payload_files"))
    bytes: int = Field(ge=0, validation_alias=AliasChoices("bytes", "payload_bytes"))
    restored: list[RestoredSample] = Field(default_factory=list)


class IndexDocument(BaseModel):
    """One exported record; sequence numbers of older backups are ignored."""

    model_config = ConfigDict(extra="ignore")

    id: str = Field(alias="_id")
    source: JsonObject = Field(alias="_source")


class IndexMetadata(BaseModel):
    aliases: dict[str, JsonObject] = Field(default_factory=dict)
    mappings: JsonObject
    settings: JsonObject
