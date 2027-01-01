"""List, create, verify and restore backups.

    backups.py list
    backups.py create
    backups.py verify FOLDER
    backups.py restore FOLDER [--index congress-member ...] [--prefix restored-]
    backups.py download FOLDER TARGET
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.backup.models import BackupError, BackupOrigin
from cdm.backup.restore import BackupReader
from cdm.config import get_config
from cdm.workers.operations import OperationsContainer


class BackupCommands:
    def __init__(self, container: OperationsContainer) -> None:
        self._container = container

    def list(self) -> None:
        for backup in sorted(
            self._container.backup_service.stored(), key=lambda item: item.name.created
        ):
            state = "verified" if backup.verified else "no verification record"
            print(f"{backup.name}  {backup.name.origin.value}  {state}")

    def create(self) -> None:
        """Queue a manual backup; automatic clean-up never deletes those."""
        today = datetime.now(UTC).date()
        job = self._container.backup_jobs.submit(today, BackupOrigin.MANUAL)
        print(f"{job['id']}: {job['status']}")

    def verify(self, folder: str) -> None:
        manifest = self._reader(folder).verify()
        print(f"{len(manifest.artifacts)} files match, {manifest.total_bytes:,} bytes")

    def restore(self, folder: str, wanted: list[str], prefix: str) -> None:
        reader = self._reader(folder)
        manifest = reader.verify()
        indices = BackupReader.indices(manifest)
        if unknown := set(wanted) - set(indices):
            raise BackupError(f"Not in this backup: {', '.join(sorted(unknown))}")
        expected = {item.path: item.records for item in manifest.artifacts}
        restorer = self._container.index_restorer
        for index in wanted or sorted(indices):
            target = f"{prefix}{index}"
            restorer.create(target, reader.metadata(index), aliases=target == index)
            written = sum(
                restorer.load(target, reader.documents(path)) for path in indices[index]
            )
            total = sum(expected[path] or 0 for path in indices[index])
            if written != total:
                raise BackupError(f"{target} has {written} of {total} records")
            print(f"{target}: {written:,} records")

    def download(self, folder: str, target: Path) -> None:
        self._reader(folder).verify()
        self._container.backup_destination.download(folder, target)
        print(f"Downloaded to {target}")

    def _reader(self, folder: str) -> BackupReader:
        return BackupReader(self._container.backup_destination, folder)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("create")
    commands.add_parser("verify").add_argument("folder")
    restore = commands.add_parser("restore")
    restore.add_argument("folder")
    restore.add_argument("--index", action="append", default=[])
    restore.add_argument(
        "--prefix", default="restored-",
        help="Put before each index name; use '' only on an empty installation.",
    )
    download = commands.add_parser("download")
    download.add_argument("folder")
    download.add_argument("target", type=Path)
    args = parser.parse_args()
    backups = BackupCommands(OperationsContainer(get_config()))
    try:
        match args.command:
            case "list":
                backups.list()
            case "create":
                backups.create()
            case "verify":
                backups.verify(args.folder)
            case "restore":
                backups.restore(args.folder, args.index, args.prefix)
            case "download":
                backups.download(args.folder, args.target)
    except BackupError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
