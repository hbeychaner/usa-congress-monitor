"""Weekly lists fetch details only for records that need it."""

import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

import pytest

from cdm.config.app_config import CongressApiConfig
from cdm.data_collection.client import ALLOWANCE_HEADER, CDGClient, get_client
from cdm.ingest.changed_records import (
    ChangedRecordFilter,
    DetailMarker,
    FetchReason,
    RecheckSchedule,
)
from cdm.ingest.runner import IngestCounts, IngestRunner, Resource
from cdm.models.other_models import HearingListItem
from cdm.store.indexer import to_document

API = "https://api.congress.gov/v3"
MONDAY = datetime(2026, 12, 28, 3, tzinfo=UTC)
WEEK = timedelta(weeks=1)
WEEKS = 4
LISTED = "2026-12-20T03:21:15Z"
type Document = dict[str, object]


def _hearing(number: int = 1, updated: str | None = LISTED) -> Document:
    return {
        "congress": 119,
        "chamber": "House",
        "jacketNumber": number,
        "updateDate": updated,
        "url": f"{API}/hearing/119/house/{number}",
    }


def _filter(
    markers: dict[str, DetailMarker], now: datetime = MONDAY
) -> ChangedRecordFilter:
    return ChangedRecordFilter(markers, RecheckSchedule(WEEKS), now)


@pytest.mark.parametrize(
    ("listed", "fetched_at", "reason"),
    [
        (LISTED, MONDAY, FetchReason.UNCHANGED),
        ("2026-12-21T00:00:00Z", MONDAY, FetchReason.CHANGED),
        ("2026-12-19T00:00:00Z", MONDAY, FetchReason.CHANGED),
        (None, MONDAY, FetchReason.UNDATED),
        (LISTED, None, FetchReason.NEW),
        (LISTED, MONDAY - WEEKS * WEEK, FetchReason.RECHECK),
    ],
)
def test_why_a_record_is_fetched(
    listed: str | None, fetched_at: datetime | None, reason: FetchReason
) -> None:
    entry = HearingListItem.model_validate(_hearing(updated=listed))
    marker = DetailMarker(details_update_date=LISTED, details_fetched_at=fetched_at)
    chosen = _filter({"hearing:119:house:1": marker})
    assert chosen.needs_refresh(entry) is (reason is not FetchReason.UNCHANGED)
    assert dict(chosen.reasons) == {reason: 1}


@pytest.mark.parametrize("fetched_at, needed", [(None, True), (MONDAY, False)])
def test_a_run_for_missing_details_leaves_fetched_records_alone(
    fetched_at: datetime | None, needed: bool
) -> None:
    marker = DetailMarker(details_update_date="2001-01-01", details_fetched_at=fetched_at)
    chosen = ChangedRecordFilter(
        {"hearing:119:house:1": marker}, RecheckSchedule(WEEKS), MONDAY + 9 * WEEK,
        missing_only=True,
    )
    assert chosen.needs_refresh(HearingListItem.model_validate(_hearing())) is needed


def test_a_record_that_is_not_stored_is_fetched() -> None:
    assert _filter({}).needs_refresh(HearingListItem.model_validate(_hearing()))


def test_every_record_is_checked_once_in_four_weeks() -> None:
    schedule = RecheckSchedule(WEEKS)
    for number in range(200):
        fetched, checks = MONDAY, []
        for week in range(1, WEEKS + 1):
            now = MONDAY + week * WEEK
            if schedule.is_due(f"hearing:{number}", fetched, now):
                checks.append(week)
                fetched = now
        assert len(checks) == 1


def test_a_missed_turn_is_made_up() -> None:
    late = MONDAY + (WEEKS + 1) * WEEK
    schedule = RecheckSchedule(WEEKS)
    assert all(schedule.is_due(f"hearing:{n}", MONDAY, late) for n in range(50))


def test_nothing_is_checked_twice_in_one_week() -> None:
    sunday = MONDAY + timedelta(days=6)
    schedule = RecheckSchedule(WEEKS)
    assert not any(schedule.is_due(f"hearing:{n}", MONDAY, sunday) for n in range(50))


class HearingSource:
    """Serves a list of hearings and their details, except the broken ones."""

    def __init__(self) -> None:
        self.dates = {1: LISTED, 2: LISTED}
        self.broken: set[int] = set()
        self.detail_requests: list[int] = []

    def __call__(self, url: str, **_: object) -> Mock:
        number = url.rpartition("/")[2]
        response = Mock(status_code=200, headers={"content-type": "application/json"})
        if "/house/" in url:
            self.detail_requests.append(int(number))
            if int(number) in self.broken:
                raise ValueError("not served")
            entry = _hearing(int(number), self.dates[int(number)])
            body: Document = {"hearing": entry | {"title": "Oversight"}}
        else:
            rows = [_hearing(n, date) for n, date in self.dates.items()]
            body = {"hearings": rows, "pagination": {"count": len(rows)}}
        response.json.side_effect = lambda: json.loads(json.dumps(body))
        return response


class WeeklyRuns:
    """Runs the hearing list as the scheduler does and stores what it returns."""

    def __init__(self, folder: Path) -> None:
        self.source = HearingSource()
        self._folder, self._runs = folder, 0
        self.stored: dict[str, Document] = {}

    def run(self, *, details: bool) -> list[int]:
        self._runs += 1
        self.source.detail_requests.clear()
        markers = {
            key: DetailMarker.model_validate(document)
            for key, document in self.stored.items()
        }
        runner = IngestRunner(
            outdir=self._folder / str(self._runs),
            resource=Resource.HEARING,
            congress=119,
            fetch_items=details,
            item_filter=_filter(markers, datetime.now(UTC)) if details else None,
            record_archive_sink=lambda _resource, _record: None,
            record_sink=self._store,
        )
        result: IngestCounts = runner.run()
        assert result["list_count"] == len(self.source.dates)
        return sorted(self.source.detail_requests)

    def _store(self, resource: str, record: Document) -> None:
        # The index merges each document into the stored one in the same way.
        document = to_document(record, resource)
        self.stored.setdefault(str(document["id"]), {}).update(document)


@pytest.fixture
def weekly(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> WeeklyRuns:
    runs = WeeklyRuns(tmp_path)
    client: CDGClient = get_client(api_key="test")
    monkeypatch.setattr(client, "_request_with_backoff", runs.source)
    monkeypatch.setattr("cdm.ingest.runner.get_client", lambda *_, **__: client)
    return runs


def test_a_second_run_requests_only_what_changed(weekly: WeeklyRuns) -> None:
    assert weekly.run(details=True) == [1, 2]
    assert weekly.run(details=True) == []
    weekly.source.dates[2] = "2026-12-27T00:00:00Z"
    # This pass stores the new date before the details are compared.
    assert weekly.run(details=False) == []
    assert weekly.run(details=True) == [2]
    assert weekly.run(details=True) == []


def test_a_failed_fetch_is_repeated_in_the_next_run(weekly: WeeklyRuns) -> None:
    weekly.run(details=True)
    weekly.source.dates[1] = "2026-12-27T00:00:00Z"
    weekly.source.broken = {1}
    assert weekly.run(details=True) == [1]
    weekly.source.broken = set()
    assert weekly.run(details=True) == [1]


@pytest.mark.parametrize(
    ("headers", "stated"), [({ALLOWANCE_HEADER: "20000"}, [20000]), ({}, [])]
)
def test_the_client_reports_the_stated_allowance(
    monkeypatch: pytest.MonkeyPatch, headers: dict[str, str], stated: list[int]
) -> None:
    seen: list[int] = []
    limiter = Mock()
    observe: Callable[[int], None] = seen.append
    limiter.observe_allowance.side_effect = observe
    client = CDGClient(api_key="test", rate_limiter=limiter)
    response = Mock(status_code=200, headers=headers)
    monkeypatch.setattr(client.session, "get", lambda *_, **__: response)
    client._request_with_backoff(f"{API}/hearing")
    assert seen == stated


def test_an_unset_limit_follows_the_source() -> None:
    assert CongressApiConfig().request_rate.fixed_per_hour is None
    fixed = CongressApiConfig(ingest_rate_limit_per_hour=1000).request_rate
    assert fixed.fixed_per_hour == 1000
