"""Chooses which automatic backups are old enough to delete."""

from __future__ import annotations

from pydantic import BaseModel

from cdm.backup.models import BackupName, BackupOrigin
from cdm.config.app_config import BackupConfig


class StoredBackup(BaseModel):
    name: BackupName
    verified: bool


class RetentionPolicy:
    """Keeps the newest weekly backups and the first one of each recent month."""

    def __init__(self, config: BackupConfig) -> None:
        self._weekly = config.backup_keep_weekly
        self._monthly = config.backup_keep_monthly

    def expired(self, backups: list[StoredBackup]) -> list[BackupName]:
        automatic = sorted(
            (item for item in backups if item.name.origin is BackupOrigin.SCHEDULED),
            key=lambda item: item.name.created,
            reverse=True,
        )
        verified = [item.name for item in automatic if item.verified]
        if not verified:
            return []
        keep = set(verified[: self._weekly])
        first_of_month = {name.created.strftime("%Y-%m"): name for name in verified}
        months = sorted(first_of_month, reverse=True)[: self._monthly]
        keep |= {first_of_month[month] for month in months}
        newest = verified[0]
        # An unverified folder newer than the last good backup may still be uploading.
        return [
            item.name for item in automatic
            if item.name not in keep and item.name.created < newest.created
        ]
