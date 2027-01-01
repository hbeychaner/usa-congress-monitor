"""Builds the ingest payloads that the periodic schedulers submit."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from datetime import UTC, date, datetime, timedelta
from itertools import batched, groupby

from cdm.config.app_config import LedgerConfig
from cdm.config.sources import SourceCatalog, WeeklyGroup
from cdm.ingest.bill_details import MissingDetailReader
from cdm.ingest.resource_config import RESOURCE_CONFIGS, congress_scoped, date_windowed
from cdm.ingest.runner import Resource
from cdm.ingest.unchecked_bills import UncheckedBillReader
from cdm.jobs.payloads import (
    BillDetailsPayload,
    IngestMode,
    IngestPayload,
    VoteRefreshPayload,
)
from cdm.jobs.store import CoverageRow, JobStatus, JobStore
from cdm.utils.congress_calendar import CongressCalendar

DATA_DAILY_DIR = "data/daily"
INGEST_CONCURRENCY = 4
INDEX_BATCH_SIZE = 500
# The daily GovInfo ZIP refresh supplies these, so the API is not polled for them.
BULK_RESOURCES = frozenset({Resource.BILL.value, Resource.SUMMARIES.value})
# Records of an open Congress keep changing, and no date filter finds the changes.
WEEKLY_DETAIL_RESOURCES = frozenset({
    Resource.AMENDMENT,
    Resource.COMMITTEE_REPORT,
    Resource.HEARING,
    Resource.HOUSE_COMMUNICATION,
    Resource.HOUSE_VOTE,
    Resource.SENATE_COMMUNICATION,
})


def _iso_utc(moment: datetime) -> str:
    return moment.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _parse_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


class DailyIngestPlanner:
    """One job per source for a UTC day, so a failing endpoint delays no other.

    A small overlap finds late API updates. Bills and summaries come from the GovInfo
    refresh, and lists without a date filter are refreshed weekly.
    """

    OVERLAP = timedelta(days=2)

    def payloads(self, today: date) -> list[IngestPayload]:
        current, *settling = CongressCalendar.refreshed(today)
        by_congress = [config.resource.value for config in congress_scoped()]
        planned = [
            (resource, current)
            for resource in sorted({
                *(config.resource.value for config in date_windowed()), *by_congress,
            } - BULK_RESOURCES)
        ]
        planned += [
            (resource, congress) for congress in settling for resource in by_congress
        ]
        return [self._payload(resource, congress, today) for resource, congress in planned]

    def _payload(self, resource: str, congress: int, today: date) -> IngestPayload:
        return IngestPayload(
            outdir=DATA_DAILY_DIR,
            resources=[resource],
            from_date=(today - self.OVERLAP).isoformat() + "T00:00:00Z",
            to_date=today.isoformat() + "T23:59:59Z",
            congress=congress,
            fetch_items=True,
            index=True,
            concurrency=INGEST_CONCURRENCY,
            index_batch_size=INDEX_BATCH_SIZE,
            schedule_date=today.isoformat(),
            mode=IngestMode.DAILY_INCREMENTAL,
        )


class VoteRefreshPlanner:
    def payloads(self, today: date) -> list[VoteRefreshPayload]:
        return [
            VoteRefreshPayload(
                congress=congress,
                refresh_date=today,
                may_be_unpublished=CongressCalendar.may_be_unpublished(
                    congress, 1, today
                ),
            )
            for congress in CongressCalendar.refreshed(today)
        ]


class BillRepairPlanner:
    """Manual Congress.gov fetch for bills the GovInfo files lack or hold late."""

    def payload(
        self, congress: int, bill_ids: Sequence[str], requested_at: datetime
    ) -> IngestPayload:
        """Fetch *bill_ids*, or every missing or outdated bill when none are given."""
        payload = IngestPayload(
            outdir=DATA_DAILY_DIR,
            resources=[Resource.BILL.value],
            congress=congress,
            fetch_items=True,
            item_resources=[Resource.BILL.value],
            index=True,
            concurrency=1,
            index_batch_size=INDEX_BATCH_SIZE,
            retain_records=True,
            bill_text_optional=True,
            mode=IngestMode.BILL_REPAIR,
            requested_at=requested_at,
        )
        selection = (
            {"bill_ids": sorted(set(bill_ids))} if bill_ids else {"refresh_stale": True}
        )
        return payload.model_copy(update=selection)


class CoverageGapPlanner:
    """Jobs for uncovered spans (interior holes and a stale tail)."""

    MIN_GAP = timedelta(hours=24)
    CHUNK = timedelta(days=7)
    JOBS_PER_RESOURCE = 4
    # Pending work counts as covered so waiting jobs are never planned twice.
    COVERED_STATUSES = frozenset({
        JobStatus.SUCCEEDED.value,
        JobStatus.QUEUED.value,
        JobStatus.RUNNING.value,
        JobStatus.RETRYING.value,
    })

    def __init__(self, store: JobStore, ledger: LedgerConfig) -> None:
        self._store = store
        self._ledger = ledger

    def holes(
        self,
        intervals: list[tuple[datetime, datetime]],
        lookback_start: datetime,
        current: datetime,
    ) -> list[tuple[datetime, datetime]]:
        """Uncovered spans since the last coverage before the lookback.

        That anchor keeps an outage longer than the lookback visible. Spans
        shorter than the freshness threshold are ignored; the trailing span up
        to ``current`` is included once it exceeds 24 hours.
        """
        recent = sorted(
            (start, end) for start, end in intervals if end > lookback_start
        )
        earlier = max(
            (end for _, end in intervals if end <= lookback_start), default=None
        )
        if earlier is None and not recent:
            return []
        holes: list[tuple[datetime, datetime]] = []
        covered_to = earlier if earlier is not None else recent[0][1]
        for start, end in recent:
            if start - covered_to > self.MIN_GAP:
                holes.append((covered_to, start))
            covered_to = max(covered_to, end)
        if current - covered_to > self.MIN_GAP:
            holes.append((covered_to, current))
        return holes

    def chunk(self, start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
        chunks: list[tuple[datetime, datetime]] = []
        while start < end:
            stop = min(end, start + self.CHUNK)
            chunks.append((start, stop))
            start = stop
        return chunks

    def payloads(self, now: datetime | None = None) -> list[IngestPayload]:
        current = now or datetime.now(UTC)
        if current.tzinfo is None:
            current = current.replace(tzinfo=UTC)
        lookback_start = current - timedelta(days=self._ledger.coverage_lookback_days)
        payloads: list[IngestPayload] = []
        for config in date_windowed():
            resource = config.resource.value
            if resource in BULK_RESOURCES:
                continue
            intervals = self._intervals(self._store.coverage(resource))
            spans = [
                chunk
                for hole in self.holes(intervals, lookback_start, current)
                for chunk in self.chunk(*hole)
            ]
            for span_start, span_end in spans[: self.JOBS_PER_RESOURCE]:
                payloads.append(
                    IngestPayload(
                        outdir=DATA_DAILY_DIR,
                        resources=[resource],
                        from_date=_iso_utc(span_start),
                        to_date=_iso_utc(span_end),
                        congress=CongressCalendar.current(current.date()),
                        fetch_items=config.fetch_items_default,
                        index=True,
                        concurrency=INGEST_CONCURRENCY,
                        index_batch_size=INDEX_BATCH_SIZE,
                        mode=IngestMode.COVERAGE_GAP,
                    )
                )
        return payloads

    @staticmethod
    def _intervals(rows: list[CoverageRow]) -> list[tuple[datetime, datetime]]:
        return [
            (
                _parse_utc(row["window_start"])
                if row["window_start"]
                else datetime.min.replace(tzinfo=UTC),
                _parse_utc(row["window_end"]),
            )
            for row in rows
            if row["status"] in CoverageGapPlanner.COVERED_STATUSES and row["window_end"]
        ]


class StaticRefreshPlanner:
    """Weekly refresh of static list endpoints, which ignore date filters.

    A cheap list-only pass over everything, then the changed details of the current
    Congress, and of the previous one while its records settle.
    """

    MAX_SKIPPED_LIST_PAGES = 100

    def __init__(self, sources: SourceCatalog) -> None:
        self._sources = sources

    def payloads(self, today: date, group: WeeklyGroup) -> list[IngestPayload]:
        stamp = today.isocalendar()
        week = f"{stamp.year}-W{stamp.week:02d}"
        return [
            payload
            for source in self._sources.in_group(group)
            for payload in self._source_payloads(Resource(source.key), week, today)
        ]

    def _source_payloads(
        self, resource: Resource, week: str, today: date
    ) -> list[IngestPayload]:
        base = IngestPayload(
            outdir=DATA_DAILY_DIR,
            resources=[resource.value],
            index=True,
            concurrency=INGEST_CONCURRENCY,
            index_batch_size=INDEX_BATCH_SIZE,
            schedule_week=week,
            # The API 500s on tail pages of some full-collection lists.
            max_skipped_list_pages=self.MAX_SKIPPED_LIST_PAGES,
        )
        payloads = [
            base.model_copy(
                update={"fetch_items": False, "mode": IngestMode.STATIC_REFRESH}
            )
        ]
        if (
            resource in WEEKLY_DETAIL_RESOURCES
            and RESOURCE_CONFIGS[resource].fetch_items_default
        ):
            payloads += [
                base.model_copy(
                    update={
                        "congress": congress,
                        "fetch_items": True,
                        "changed_only": True,
                        "mode": IngestMode.STATIC_REFRESH_CONGRESS,
                    }
                )
                for congress in CongressCalendar.refreshed(today)
            ]
        return payloads


class DetailBackfillPlanner:
    """One job per source and earlier Congress, newest first, for missing details."""

    def __init__(self, sources: SourceCatalog) -> None:
        self._sources = sources

    def payloads(self, today: date) -> list[IngestPayload]:
        open_congresses = CongressCalendar.refreshed(today)
        closed = [
            (congress, source.key)
            for source in self._sources.sources
            if source.details_since is not None
            for congress in range(source.details_since, min(open_congresses))
        ]
        return [
            IngestPayload(
                outdir=DATA_DAILY_DIR,
                resources=[resource],
                congress=congress,
                fetch_items=True,
                changed_only=True,
                missing_only=True,
                index=True,
                concurrency=INGEST_CONCURRENCY,
                index_batch_size=INDEX_BATCH_SIZE,
                max_skipped_list_pages=StaticRefreshPlanner.MAX_SKIPPED_LIST_PAGES,
                mode=IngestMode.DETAIL_BACKFILL,
            )
            for congress, resource in sorted(closed, reverse=True)
        ]


class UncheckedBillPlanner:
    """Small jobs for bills known only from a list, so regular work never waits long."""

    BILLS_PER_JOB = 1000

    # A factory, so that schedules without bills also run while search is unavailable.
    def __init__(self, bills: Callable[[], UncheckedBillReader]) -> None:
        self._bills = bills

    def payloads(self, today: date) -> Iterator[IngestPayload]:
        unchecked = self._bills().before(min(CongressCalendar.refreshed(today)))
        for congress, bills in groupby(unchecked, key=lambda bill: bill.congress):
            for batch in batched((bill.id for bill in bills), self.BILLS_PER_JOB):
                yield IngestPayload(
                    outdir=DATA_DAILY_DIR,
                    resources=[Resource.BILL.value],
                    congress=congress,
                    fetch_items=True,
                    item_resources=[Resource.BILL.value],
                    bill_ids=list(batch),
                    missing_only=True,
                    index=True,
                    concurrency=INGEST_CONCURRENCY,
                    index_batch_size=INDEX_BATCH_SIZE,
                    retain_records=True,
                    bill_text_optional=True,
                    mode=IngestMode.DETAIL_BACKFILL,
                )


class MissingDetailPlanner:
    """Small jobs for bills that lack only their committees or subjects."""

    # Two requests per bill; one job fits in the ten minutes between two runs.
    BILLS_PER_JOB = 1000

    def __init__(self, bills: Callable[[], MissingDetailReader]) -> None:
        self._bills = bills

    def payloads(self, today: date) -> Iterator[BillDetailsPayload]:
        before = min(CongressCalendar.refreshed(today))
        for page in self._bills().before(before, self.BILLS_PER_JOB):
            yield BillDetailsPayload(bill_ids=page)
