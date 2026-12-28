"""Lists that repeat and skip records between pages are still read completely."""

import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from cdm.config import get_config
from cdm.data_collection.client import get_client
from cdm.data_collection.specs.congress_list_specs import FIRST_LISTED_CONGRESS
from cdm.ingest.listing import PassPlanner
from cdm.ingest.pipeline import ResourceResult
from cdm.ingest.runner import (
    IncompleteIngestError,
    IngestCounts,
    IngestRunner,
    Resource,
)
from cdm.jobs.payloads import IngestPayload
from cdm.workers.ingest_runner import IngestJobRunner

API = "https://api.congress.gov/v3"
PAGE_SIZE = 25
FIRST_PAGE_SIZE_OF_REPEAT = 23


class UnstableApi:
    """Lists where a page border hides a record and repeats its neighbour."""

    def __init__(
        self,
        lists: dict[str, list[dict[str, object]]],
        data_key: str,
        *,
        never_shown: int = 0,
        only_first_size: bool = True,
    ) -> None:
        self._lists, self._data_key = lists, data_key
        self._never_shown, self._only_first_size = never_shown, only_first_size
        self.requests: list[tuple[str, int, int]] = []

    def __call__(
        self, url: str, params: dict[str, str] | None = None, **_: object
    ) -> Mock:
        values = params or {}
        path = url.removeprefix(API)
        offset, limit = int(values["offset"]), int(values["limit"])
        self.requests.append((path, offset, limit))
        rows = self._lists.get(path, [])
        page = rows[offset : offset + limit]
        if offset and page and (limit == PAGE_SIZE or not self._only_first_size):
            page = [rows[offset - 1], *page[1:]]
        hidden = rows[len(rows) - self._never_shown :] if self._never_shown else []
        page = [rows[0] if row in hidden else row for row in page]
        pagination: dict[str, object] = {"count": len(rows)}
        if offset + limit < len(rows):
            pagination["next"] = f"{url}?offset={offset + limit}&limit={limit}"
        body = json.dumps({self._data_key: page, "pagination": pagination})
        response = Mock(status_code=200, headers={"content-type": "application/json"})
        response.json.side_effect = lambda: json.loads(body)
        return response


def _treaties(congress: int, count: int) -> list[dict[str, object]]:
    return [
        {
            "congressReceived": congress,
            "number": number,
            "suffix": "",
            "url": f"{API}/treaty/{congress}/{number}",
        }
        for number in range(1, count + 1)
    ]


def _read(
    monkeypatch: pytest.MonkeyPatch,
    folder: Path,
    api: UnstableApi,
    resource: Resource = Resource.TREATY,
    **options: object,
) -> tuple[IngestCounts, list[str]]:
    client = get_client(api_key="test")
    monkeypatch.setattr(client, "_request_with_backoff", api)
    monkeypatch.setattr("cdm.ingest.runner.get_client", lambda *_, **__: client)
    ids: list[str] = []
    runner = IngestRunner(
        outdir=folder,
        resource=resource,
        fetch_items=False,
        list_page_size=PAGE_SIZE,
        record_sink=lambda _, record: ids.append(str(record["id"])),
        record_archive_sink=lambda *_: None,
        **options,  # type: ignore[arg-type]
    )
    return runner.run(), ids


def _by_congress(lists: dict[int, list[dict[str, object]]]) -> dict[str, list[dict[str, object]]]:
    whole = [row for rows in lists.values() for row in rows]
    return {"/treaty": whole} | {f"/treaty/{key}": rows for key, rows in lists.items()}


def test_another_page_size_finds_what_the_first_pass_missed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = UnstableApi(_by_congress({118: _treaties(118, 60)}), "treaties")
    counts, ids = _read(monkeypatch, tmp_path, api)

    assert sorted(ids) == sorted(f"treaty:118:{number}" for number in range(1, 61))
    assert (counts["list_count"], counts["missing_count"]) == (60, 0)
    sizes = {limit for path, _, limit in api.requests if path == "/treaty/118"}
    assert sizes == {PAGE_SIZE, FIRST_PAGE_SIZE_OF_REPEAT}


def test_a_complete_list_is_read_once(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = UnstableApi(_by_congress({118: _treaties(118, 20)}), "treaties")
    _read(monkeypatch, tmp_path, api)
    assert [r for r in api.requests if r[0] == "/treaty/118"] == [("/treaty/118", 0, PAGE_SIZE)]
    # The total of the whole list is checked, its pages are not read again.
    assert [r for r in api.requests if r[0] == "/treaty"] == [("/treaty", 0, 1)]


def test_records_outside_the_known_congresses_are_read_from_the_whole_list(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    older = FIRST_LISTED_CONGRESS["treaty"] - 1
    lists = _by_congress({118: _treaties(118, 3), older: _treaties(older, 2)})
    counts, ids = _read(monkeypatch, tmp_path, UnstableApi(lists, "treaties"))
    assert len(ids) == len(set(ids)) == 5
    assert counts["missing_count"] == 0


def test_records_that_no_pass_shows_are_reported(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = UnstableApi({"/treaty/118": _treaties(118, 60)}, "treaties", never_shown=2)
    monkeypatch.setattr(
        IngestRunner, "_list_scopes", _one_congress_only(IngestRunner._list_scopes)
    )
    counts, _ = _read(monkeypatch, tmp_path, api)
    assert (counts["list_count"], counts["missing_count"]) == (58, 2)
    passes = {limit for _, _, limit in api.requests}
    assert len(passes) <= PassPlanner.MAX_PASSES


def _one_congress_only(original):  # type: ignore[no-untyped-def]
    def scopes(self, client, list_spec):  # type: ignore[no-untyped-def]
        return [
            entry
            for entry in original(self, client, list_spec)
            if entry[1].congress == 118
        ]

    return scopes


def test_a_repeated_run_uses_the_finished_passes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    lists = _by_congress({118: _treaties(118, 60)})
    _read(monkeypatch, tmp_path, UnstableApi(lists, "treaties"))
    again = UnstableApi(lists, "treaties")
    counts, _ = _read(monkeypatch, tmp_path, again)
    assert counts["list_count"] == 60
    assert not [request for request in again.requests if request[0] == "/treaty/118"]


def test_a_day_listed_once_per_section_is_not_a_missing_record(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    day: dict[str, object] = {
        "date": "1887-01-28",
        "url": f"{API}/bound-congressional-record/1887/1/28",
    }
    api = UnstableApi({"/bound-congressional-record": [day] * 3}, "boundCongressionalRecord")
    counts, _ = _read(monkeypatch, tmp_path, api, Resource.BOUND_CONGRESSIONAL_RECORD)
    assert (counts["list_count"], counts["missing_count"]) == (1, 0)


@pytest.mark.parametrize(("missing", "fails"), [(1, False), (10, True)])
def test_a_job_fails_when_too_many_listed_records_are_missing(
    missing: int, fails: bool
) -> None:
    runner = IngestJobRunner.__new__(IngestJobRunner)
    runner._queues = get_config().queue
    result = ResourceResult(resource=Resource.TREATY, success=True)
    result.list_count, result.missing_count = 500, missing
    payload = IngestPayload(outdir="x", resources=["treaty"])
    if not fails:
        runner._check_complete(payload, [result])
        return
    with pytest.raises(IncompleteIngestError, match="10 of 510 treaty"):
        runner._check_complete(payload, [result])


def test_a_page_that_times_out_is_requested_again_in_smaller_size(tmp_path: Path) -> None:
    served = Mock(status_code=200)
    client = Mock()
    client._request_with_backoff.side_effect = [requests.ReadTimeout("slow"), served]
    runner = IngestRunner(outdir=tmp_path, resource=Resource.HEARING)
    page = runner._request_list_page(client, f"{API}/hearing/109", {"offset": 0}, 250)
    assert page == (served, IngestRunner._LIST_PAGE_FALLBACK_LIMITS[0])


@pytest.mark.parametrize(("changed_only", "failed", "fails"), [
    (True, 1, False),
    (True, 20, True),
    (False, 1, True),
])
def test_skipped_records_count_as_current(
    changed_only: bool, failed: int, fails: bool
) -> None:
    runner = IngestJobRunner.__new__(IngestJobRunner)
    runner._queues = get_config().queue
    result = ResourceResult(
        Resource.HEARING, success=True, list_count=1000, failed_count=failed
    )
    payload = IngestPayload(outdir="x", changed_only=changed_only)
    if not fails:
        runner._check_complete(payload, [result])
        return
    with pytest.raises(IncompleteIngestError):
        runner._check_complete(payload, [result])
