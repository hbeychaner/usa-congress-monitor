"""Shared workspace that lets repeated GovInfo ZIP refreshes index only changes."""

from __future__ import annotations

import fcntl
import hashlib
import zipfile
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Column, MetaData, String, Table, create_engine, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

_METADATA = MetaData()
_ENTRIES = Table(
    "govinfo_refresh_entries",
    _METADATA,
    Column("name", String, primary_key=True),
    Column("sha256", String, nullable=False),
    Column("parser_version", String, nullable=False),
)


class EntryVersion(BaseModel):
    """The content and parser that last produced a queued record for one XML file."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    name: str
    sha256: str
    parser_version: str


class ZipXmlFile(BaseModel):
    """One XML member of a GovInfo ZIP."""

    model_config = ConfigDict(frozen=True)

    name: str
    content: bytes


class GovInfoZip:
    """Reads the XML members of a ZIP one at a time, without unpacking it."""

    XML_SUFFIX = ".xml"

    def __init__(self, path: Path) -> None:
        self._path = path

    def files(self) -> Iterator[ZipXmlFile]:
        with zipfile.ZipFile(self._path) as handle:
            for name in sorted(handle.namelist()):
                if name.endswith(self.XML_SUFFIX):
                    yield ZipXmlFile(name=name, content=handle.read(name))


class GovInfoRefreshWorkspace:
    """Download directory and processed-entry ledger kept between refresh jobs.

    The directory name must not start with a job-kind prefix, because retention
    deletes job-named directories that have no ledger row.
    """

    DIRECTORY = "refresh"

    def __init__(self, archive_root: Path, package_id: str) -> None:
        self.root = archive_root / self.DIRECTORY / package_id
        self.root.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.root / "govinfo.sqlite3"
        self._engine = create_engine(f"sqlite:///{self.root / 'entries.sqlite3'}")
        _METADATA.create_all(self._engine)

    @classmethod
    @contextmanager
    def exclusive(
        cls, archive_root: Path, package_id: str
    ) -> Iterator[GovInfoRefreshWorkspace]:
        """Open the workspace while no other job is using the same package."""
        workspace = cls(archive_root, package_id)
        try:
            with (workspace.root / ".lock").open("w") as lock:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                yield workspace
        finally:
            workspace._engine.dispose()

    def changed_entries(
        self, archive: Path, parser_version: str
    ) -> Iterator[ZipXmlFile]:
        """Yield new or changed XML files, reading one member at a time."""
        processed = self._processed()
        for file in GovInfoZip(archive).files():
            version = self.version(file, parser_version)
            if processed.get(file.name) != version:
                yield file

    @staticmethod
    def version(file: ZipXmlFile, parser_version: str) -> EntryVersion:
        return EntryVersion(
            name=file.name,
            sha256=hashlib.sha256(file.content).hexdigest(),
            parser_version=parser_version,
        )

    def mark_processed(self, versions: Iterable[EntryVersion]) -> None:
        """Record versions whose index job is already durable."""
        rows = [version.model_dump() for version in versions]
        if not rows:
            return
        statement = sqlite_insert(_ENTRIES)
        statement = statement.on_conflict_do_update(
            index_elements=(_ENTRIES.c.name,),
            set_={
                "sha256": statement.excluded.sha256,
                "parser_version": statement.excluded.parser_version,
            },
        )
        with self._engine.begin() as connection:
            connection.execute(statement, rows)

    def _processed(self) -> dict[str, EntryVersion]:
        with self._engine.connect() as connection:
            versions = [
                EntryVersion.model_validate(row)
                for row in connection.execute(select(_ENTRIES))
            ]
        return {version.name: version for version in versions}
