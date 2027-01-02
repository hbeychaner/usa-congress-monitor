"""Exported files are safe to open, describe themselves and show when they are cut short."""

import asyncio
import csv
import datetime as dt
import io
import json
from collections.abc import Generator
from unittest.mock import Mock

import pytest
from starlette.requests import ClientDisconnect
from starlette.types import Message

from cdm.backend.services.bill_export import BillExportService
from cdm.backend.services.bill_search import BillSearch
from cdm.backend.streaming import FileStream
from cdm.contracts.bill_export import BillExportQuery, ExportedBill, ExportFormat
from cdm.contracts.queries import QueryReadError
from cdm.jobs.freshness import SourceFreshnessService
from cdm.store.bill_scan import BillCursor, BillScan, BillScanPage, ScannedHit
from cdm.utils.json_types import JsonObject

BILLS: list[JsonObject] = [
    {
        "title": '=HYPERLINK("x"), a "quoted" title\nin two lines', "type": "HR", "number": 7,
        "sponsors": [{"full_name": "Rep. Velázquez, Nydia M. [D-NY-7]", "party": "D"}],
        "subjects": {"legislative_subjects": [{"name": "Water"}, {"name": "Health"}]},
        "introduced_date": "1977-02-07T00:00:00", "cosponsor_bioguide_ids": ["A", "B"],
        "laws": [{"number": "95-217"}], "policy_area": {"name": "Environmental Protection"},
    },
    {"title": "Second", "committees": {"count": 2, "url": "x"}, "sponsors": None},
    {"title": "-3 degrees"},
]


class Pages:
    """Pages of one bill each, and whether they were closed."""

    def __init__(self) -> None:
        self.closed = False
        self.read = 0

    def __call__(self, *_: object) -> Generator[BillScanPage]:
        cursor = BillCursor(point="p", after=[], total=3, search="s")
        try:
            for index, source in enumerate(BILLS):
                self.read += 1
                hit = ScannedHit.model_validate(
                    {"_id": f"bill:95:hr:{index}", "_source": source, "sort": []}
                )
                last = index == len(BILLS) - 1
                yield BillScanPage(hits=[hit], total=3, next=None if last else cursor)
        finally:
            self.closed = True


@pytest.fixture
def pages() -> Pages:
    return Pages()


def _service(pages: Pages, row_limit: int = 100) -> BillExportService:
    freshness = Mock(spec=SourceFreshnessService)
    freshness.report.return_value = Mock(sources=[])
    return BillExportService(
        Mock(spec=BillSearch), Mock(spec=BillScan, pages=pages), freshness, row_limit,
        lambda: dt.datetime(2027, 1, 2, 18, 30, tzinfo=dt.UTC),
    )


def test_csv_survives_quotes_lines_and_formulas(pages: Pages) -> None:
    file, parts = _service(pages).export(BillExportQuery(query="water", congress=95))
    content = "".join(parts)
    assert file.name == "bills-2027-01-02-1830.csv" and content.startswith("\ufeffbill_id,")
    *rows, ending = csv.reader(io.StringIO(content.removeprefix("\ufeff"), newline=""))
    header, first, second, third = rows
    assert header == list(ExportedBill.model_fields)
    bill = dict(zip(header, first, strict=True))
    assert bill["title"] == "'" + str(BILLS[0]["title"])
    assert bill["sponsor"] == "Rep. Velázquez, Nydia M. [D-NY-7]"
    assert (bill["subjects"], bill["introduced_date"]) == ("Water; Health", "1977-02-07")
    assert (bill["cosponsors"], bill["public_law"]) == ("2", "95-217")
    assert dict(zip(header, second, strict=True))["committees"] == ""
    assert dict(zip(header, third, strict=True))["title"] == "'-3 degrees"
    about = json.loads(ending[0].removeprefix("# complete: "))
    assert (about["rows"], about["search"], about["filters"]) == (3, "water", {"congress": "95"})
    assert about["cut_at_limit"] is False and pages.closed


def test_json_lines_keep_the_original_text(pages: Pages) -> None:
    query = BillExportQuery(format=ExportFormat.JSON_LINES)
    lines = [json.loads(line) for line in "".join(_service(pages).export(query)[1]).splitlines()]
    assert lines[0]["export"]["matching_bills"] == 3
    assert lines[1]["title"] == BILLS[0]["title"] and lines[1]["subjects"] == ["Water", "Health"]
    assert lines[-1] == {"complete": {"rows": 3, "cut_at_limit": False}}


def test_the_row_limit_is_reported(pages: Pages) -> None:
    content = "".join(_service(pages, row_limit=2).export(BillExportQuery())[1])
    assert '"rows": 2' in content.replace('""', '"') and "Second" in content
    assert '"cut_at_limit": true' in content.replace('""', '"') and "degrees" not in content
    assert pages.closed


def test_an_interrupted_export_has_no_ending_and_stops_reading(pages: Pages) -> None:
    _, parts = _service(pages).export(BillExportQuery())
    content = next(parts) + next(parts)
    parts.close()
    assert "# complete" not in content
    assert pages.closed and pages.read == 1


def test_an_invalid_search_fails_before_the_file_starts(pages: Pages) -> None:
    service = _service(pages)
    service._search.complete = Mock(side_effect=QueryReadError("Needs text.", "sort"))
    with pytest.raises(QueryReadError):
        service.export(BillExportQuery())


@pytest.mark.asyncio
async def test_a_reader_that_goes_away_stops_the_export(pages: Pages) -> None:
    file, parts = _service(pages).export(BillExportQuery())
    sent: list[Message] = []

    async def send(message: Message) -> None:
        sent.append(message)
        if len(sent) == 3:
            raise OSError("connection closed")

    async def receive() -> Message:
        await asyncio.sleep(60)
        return {"type": "http.disconnect"}

    scope = {"type": "http", "asgi": {"spec_version": "2.4"}}
    with pytest.raises(ClientDisconnect):
        await FileStream(parts, name=file.name, media_type=file.media_type)(scope, receive, send)
    assert pages.closed and pages.read == 1
