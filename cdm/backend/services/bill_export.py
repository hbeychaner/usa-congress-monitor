"""Writes a whole result set as CSV or JSON Lines without holding it in memory."""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
from abc import ABC, abstractmethod
from collections.abc import Callable, Generator
from typing import ClassVar

from pydantic import BaseModel

from cdm.backend.services.bill_search import BillSearch
from cdm.config.sources import DataSourceName
from cdm.contracts.bill_export import (
    BillExportQuery,
    ExportedBill,
    ExportEnding,
    ExportFormat,
    ExportHeading,
)
from cdm.contracts.bill_filters import BillFilters
from cdm.jobs.freshness import SourceFreshnessService
from cdm.store.bill_scan import BillScan, BillScanPage
from cdm.store.bill_search import BillHit
from cdm.utils.json_types import JsonObject


class ExportWriter(ABC):
    media_type: ClassVar[str]

    def __init__(self, heading: ExportHeading) -> None:
        self._heading = heading

    @abstractmethod
    def start(self) -> str: ...

    @abstractmethod
    def rows(self, bills: list[ExportedBill]) -> str: ...

    @abstractmethod
    def end(self, ending: ExportEnding) -> str: ...


class JsonLinesWriter(ExportWriter):
    media_type = "application/x-ndjson"

    def start(self) -> str:
        return self._line({"export": self._heading.model_dump(mode="json")})

    def rows(self, bills: list[ExportedBill]) -> str:
        return "".join(self._line(bill.model_dump(mode="json")) for bill in bills)

    def end(self, ending: ExportEnding) -> str:
        return self._line({"complete": ending.model_dump(mode="json")})

    @staticmethod
    def _line(value: JsonObject) -> str:
        return json.dumps(value, ensure_ascii=False) + "\n"


class CsvWriter(ExportWriter):
    media_type = "text/csv"
    _BYTE_ORDER_MARK: ClassVar[str] = "\ufeff"
    _FORMULA_STARTS: ClassVar[tuple[str, ...]] = ("=", "+", "-", "@", "\t", "\r")

    def start(self) -> str:
        return self._BYTE_ORDER_MARK + self._lines([list(ExportedBill.model_fields)])

    def rows(self, bills: list[ExportedBill]) -> str:
        return self._lines(
            [[self._cell(value) for _, value in bill] for bill in bills]
        )

    def end(self, ending: ExportEnding) -> str:
        about = self._heading.model_dump(mode="json") | ending.model_dump(mode="json")
        return self._lines([["# complete: " + json.dumps(about, ensure_ascii=False)]])

    @classmethod
    def _cell(cls, value: object) -> str:
        if value is None:
            return ""
        text = "; ".join(value) if isinstance(value, list) else str(value)
        # An apostrophe makes spreadsheets show such text instead of running it.
        return f"'{text}" if text.startswith(cls._FORMULA_STARTS) else text

    @staticmethod
    def _lines(rows: list[list[str]]) -> str:
        buffer = io.StringIO()
        csv.writer(buffer).writerows(rows)
        return buffer.getvalue()


class Sponsor(BaseModel):
    full_name: str | None = None
    bioguide_id: str | None = None
    party: str | None = None
    state: str | None = None


class ExportFile(BaseModel):
    name: str
    media_type: str


class BillExportService:
    _PAGE: ClassVar[int] = 1000
    _WRITERS: ClassVar[dict[ExportFormat, type[ExportWriter]]] = {
        ExportFormat.CSV: CsvWriter, ExportFormat.JSON_LINES: JsonLinesWriter,
    }
    _FIELDS: ClassVar[tuple[str, ...]] = (
        "title", "congress", "type", "number", "origin_chamber", "introduced_date",
        "latest_action", "sponsors", "cosponsor_bioguide_ids", "policy_area.name",
        "subjects.legislative_subjects.name", "committees.name", "laws.number", "update_date",
    )

    def __init__(
        self, search: BillSearch, scan: BillScan, freshness: SourceFreshnessService,
        row_limit: int, now: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.UTC),
    ) -> None:
        self._search = search
        self._scan = scan
        self._freshness = freshness
        self._row_limit = row_limit
        self._now = now

    def export(self, query: BillExportQuery) -> tuple[ExportFile, Generator[str]]:
        """The file and its parts. The first bills are read at once, so errors come first."""
        pages = self._scan.pages(
            self._search.complete(query.query, query, query.sort), self._FIELDS,
            min(self._PAGE, self._row_limit),
        )
        first = next(pages)
        moment = self._now()
        heading = ExportHeading(
            search=query.query,
            filters={
                name: str(value)
                for name, value in query.model_dump(
                    mode="json", include=set(BillFilters.model_fields), exclude_defaults=True
                ).items()
            },
            sort=query.sort, exported_at=moment, bills_refreshed_at=self._refreshed_at(moment),
            matching_bills=first.total, row_limit=self._row_limit,
        )
        writer = self._WRITERS[query.format](heading)
        name = f"bills-{moment:%Y-%m-%d-%H%M}.{query.format.value}"
        return (
            ExportFile(name=name, media_type=writer.media_type),
            self._parts(writer, first, pages),
        )

    def _parts(
        self, writer: ExportWriter, first: BillScanPage, rest: Generator[BillScanPage]
    ) -> Generator[str]:
        try:
            yield writer.start()
            written, page = 0, first
            while True:
                bills = [self._row(hit) for hit in page.hits[: self._row_limit - written]]
                written += len(bills)
                yield writer.rows(bills)
                if page.next is None or written >= self._row_limit:
                    break
                page = next(rest)
            yield writer.end(ExportEnding(rows=written, cut_at_limit=written < first.total))
        finally:
            # Also reached when the reader goes away.
            rest.close()

    def _refreshed_at(self, now: dt.datetime) -> str | None:
        return next(
            (
                source.last_success_at for source in self._freshness.report(now).sources
                if source.name is DataSourceName.BILL_STATUS
            ),
            None,
        )

    @classmethod
    def _row(cls, hit: BillHit) -> ExportedBill:
        source = hit.source
        sponsor = Sponsor.model_validate(next(iter(cls._entries(source.get("sponsors"))), {}))
        action = source.get("latest_action") or {}
        subjects = (source.get("subjects") or {}).get("legislative_subjects")
        law = next(iter(cls._names(source.get("laws"), "number")), None)
        return ExportedBill(
            bill_id=hit.id,
            title=str(source.get("title") or hit.id),
            congress=source.get("congress"),
            bill_type=str(source.get("type") or "").lower() or None,
            number=str(source["number"]) if source.get("number") is not None else None,
            chamber=source.get("origin_chamber"),
            introduced_date=cls._day(source.get("introduced_date")),
            latest_action_date=cls._day(action.get("action_date")),
            latest_action=action.get("text"),
            sponsor=sponsor.full_name,
            sponsor_id=sponsor.bioguide_id,
            sponsor_party=sponsor.party,
            sponsor_state=sponsor.state,
            cosponsors=len(source.get("cosponsor_bioguide_ids") or []),
            policy_area=(source.get("policy_area") or {}).get("name"),
            subjects=cls._names(subjects, "name"),
            committees=cls._names(source.get("committees"), "name"),
            public_law=law,
            updated_at=source.get("update_date"),
        )

    @staticmethod
    def _day(value: str | None) -> str | None:
        # Some sources add a time of midnight.
        return value[:10] if value else None

    @classmethod
    def _names(cls, value: object, field: str) -> list[str]:
        return [str(item[field]) for item in cls._entries(value) if item.get(field)]

    @staticmethod
    def _entries(value: object) -> list[JsonObject]:
        """Records not yet fetched hold a count and a link instead of a list."""
        return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []
