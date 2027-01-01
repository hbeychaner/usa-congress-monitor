"""Chooses which records of a weekly list need their details fetched again."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, date, datetime
from enum import StrEnum
from zlib import crc32

from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan
from pydantic import BaseModel, ConfigDict

from cdm.store.opensearch import read_alias


class DetailMarker(BaseModel):
    """What a record's stored details are based on."""

    model_config = ConfigDict(extra="ignore")

    # The date in the list entry; the details can carry another one.
    details_update_date: str | None = None
    details_fetched_at: datetime | None = None


class ListedRecord(BaseModel):
    """The parts of a list entry that show whether its record changed."""

    model_config = ConfigDict(extra="ignore")

    id: str | None = None
    update_date: str | None = None

    def marker(self, fetched_at: datetime) -> DetailMarker:
        return DetailMarker(
            details_update_date=self.update_date, details_fetched_at=fetched_at
        )


class FetchReason(StrEnum):
    NEW = "new"
    CHANGED = "changed"
    UNDATED = "undated"
    RECHECK = "regular check"
    UNCHANGED = "unchanged"


class RecheckSchedule:
    """Spreads a full check over some weeks, one fixed group of records per week."""

    _DAYS_PER_WEEK = 7

    def __init__(self, weeks: int) -> None:
        self._weeks = weeks

    def is_due(self, record_id: str, fetched_at: datetime, now: datetime) -> bool:
        current = self._week(now.astimezone(UTC).date())
        age = current - self._week(fetched_at.astimezone(UTC).date())
        in_turn = crc32(record_id.encode()) % self._weeks == current % self._weeks
        # A group can miss its turn while the computer is off.
        return age > 0 and (in_turn or age >= self._weeks)

    @classmethod
    def _week(cls, day: date) -> int:
        """Number of the week, counted from Monday."""
        return (day.toordinal() - 1) // cls._DAYS_PER_WEEK


class ChangedRecordFilter:
    """Keeps records that are new, changed, or due for their regular check."""

    def __init__(
        self,
        markers: Mapping[str, DetailMarker],
        schedule: RecheckSchedule,
        now: datetime,
        *,
        missing_only: bool = False,
    ) -> None:
        self._markers = markers
        self._schedule = schedule
        self._now = now
        self._missing_only = missing_only
        self.reasons: Counter[FetchReason] = Counter()

    def needs_refresh(self, meta: BaseModel) -> bool:
        reason = self._reason(ListedRecord.model_validate(meta.model_dump(mode="json")))
        self.reasons[reason] += 1
        return reason is not FetchReason.UNCHANGED

    def _reason(self, listed: ListedRecord) -> FetchReason:
        marker = self._markers.get(listed.id or "")
        if marker is None or marker.details_fetched_at is None:
            return FetchReason.NEW
        if self._missing_only:
            return FetchReason.UNCHANGED
        if listed.update_date is None:
            return FetchReason.UNDATED
        # The source sometimes moves a date back, so any difference counts.
        if listed.update_date != marker.details_update_date:
            return FetchReason.CHANGED
        if self._schedule.is_due(listed.id or "", marker.details_fetched_at, self._now):
            return FetchReason.RECHECK
        return FetchReason.UNCHANGED


class IndexedMarkerReader:
    """Loads the markers of a resource's stored records."""

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client

    def read(self, resource: str, congress: int | None) -> dict[str, DetailMarker]:
        query = (
            {"match_all": {}} if congress is None else {"term": {"congress": congress}}
        )
        return {
            str(hit["_id"]): DetailMarker.model_validate(hit.get("_source") or {})
            for hit in scan(
                self._client,
                index=read_alias(resource),
                query={"query": query, "_source": list(DetailMarker.model_fields)},
            )
        }


class ChangedRecordSelector:
    """Builds the filter for one run."""

    def __init__(
        self,
        markers: IndexedMarkerReader,
        schedule: RecheckSchedule,
        clock: Callable[[], datetime],
    ) -> None:
        self._markers = markers
        self._schedule = schedule
        self._clock = clock

    def select(
        self,
        resources: Iterable[str],
        congress: int | None,
        *,
        missing_only: bool = False,
    ) -> ChangedRecordFilter:
        stored: dict[str, DetailMarker] = {}
        for resource in resources:
            stored |= self._markers.read(resource, congress)
        return ChangedRecordFilter(
            stored, self._schedule, self._clock(), missing_only=missing_only
        )
