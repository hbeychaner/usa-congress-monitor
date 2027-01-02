"""Reads every bill of a search from one unchanging state of the index."""

from __future__ import annotations

import hashlib
import json
from base64 import urlsafe_b64decode, urlsafe_b64encode
from collections.abc import Generator, Sequence
from typing import Self

from elasticsearch import Elasticsearch, NotFoundError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from cdm.contracts.queries import CursorExpiredError, QueryReadError
from cdm.store.bill_search import BillHit, HitTotal
from cdm.store.client import SearchCompletion
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject

_CURSOR = "cursor"


class OrderedBillQuery(BaseModel):
    """A complete search: which bills, and in which unique order."""

    model_config = ConfigDict(frozen=True)

    query: JsonObject
    sort: list[str | JsonObject]
    near_matches: bool = Field(default=False, exclude=True)

    @property
    def fingerprint(self) -> str:
        text = json.dumps(self.model_dump(mode="json"), sort_keys=True)
        return hashlib.sha256(text.encode()).hexdigest()[:16]


class BillCursor(BaseModel):
    """Where the next page starts; callers pass it back without reading it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    point: str
    after: list[str | int | float | None]
    total: int = Field(ge=0)
    search: str
    near_matches: bool = Field(
        default=False, description="Decided once, as new bills could change it."
    )

    def encode(self) -> str:
        content = self.model_dump_json().encode()
        return urlsafe_b64encode(self._checksum(content) + content).decode().rstrip("=")

    @classmethod
    def decode(cls, text: str) -> Self:
        try:
            raw = urlsafe_b64decode(text + "=" * (-len(text) % 4))
            checksum, content = raw[:8], raw[8:]
            if cls._checksum(content) != checksum:
                raise ValueError("checksum")
            return cls.model_validate_json(content)
        except (ValueError, ValidationError) as exc:
            raise QueryReadError(
                "This cursor is damaged; pass next_cursor back unchanged.", _CURSOR
            ) from exc

    @staticmethod
    def _checksum(content: bytes) -> bytes:
        return hashlib.sha256(content).digest()[:8]


class ScannedHit(BillHit):
    sort: list[str | int | float | None]


class ScannedHits(BaseModel):
    total: HitTotal | None = None
    hits: list[ScannedHit]


class ScanResult(BaseModel):
    pit_id: str
    hits: ScannedHits


class BillScanPage(BaseModel):
    hits: list[ScannedHit]
    total: int
    next: BillCursor | None


class BillScan:
    def __init__(self, client: Elasticsearch, keep_alive: str) -> None:
        self._client = client
        self._keep_alive = keep_alive

    def pages(
        self, search: OrderedBillQuery, fields: Sequence[str], limit: int
    ) -> Generator[BillScanPage]:
        """Every page; stopping early also closes the point in time."""
        page = self.page(search, fields, limit)
        try:
            yield page
            while page.next is not None:
                page = self.page(search, fields, limit, page.next)
                yield page
        finally:
            if page.next is not None:
                self._close(page.next.point)

    def page(
        self, search: OrderedBillQuery, fields: Sequence[str], limit: int,
        cursor: BillCursor | None = None,
    ) -> BillScanPage:
        if cursor is not None and cursor.search != search.fingerprint:
            raise QueryReadError(
                "This cursor belongs to another search, or the topics or votes that the "
                "filters use have changed; start again without a cursor.", _CURSOR,
            )
        point = cursor.point if cursor else self._open()
        try:
            found = self._read(search, fields, limit, point, cursor)
        except NotFoundError as exc:
            raise CursorExpiredError(
                "This cursor has expired; start again without a cursor."
            ) from exc
        except BaseException:
            if cursor is None:
                self._close(point)
            raise
        total = cursor.total if cursor else found.hits.total.value if found.hits.total else 0
        hits = found.hits.hits[:limit]
        if len(found.hits.hits) <= limit:
            self._close(found.pit_id)
            return BillScanPage(hits=hits, total=total, next=None)
        return BillScanPage(
            hits=hits, total=total,
            next=BillCursor(
                point=found.pit_id, after=hits[-1].sort, total=total,
                search=search.fingerprint, near_matches=search.near_matches,
            ),
        )

    def _read(
        self, search: OrderedBillQuery, fields: Sequence[str], limit: int, point: str,
        cursor: BillCursor | None,
    ) -> ScanResult:
        body: JsonObject = {
            "pit": {"id": point, "keep_alive": self._keep_alive},
            # One more shows whether another page follows.
            "size": limit + 1,
            "_source": list(fields),
            "track_total_hits": cursor is None,
            **search.model_dump(mode="json"),
        }
        if cursor is not None:
            body["search_after"] = cursor.after
        response = self._client.search(body=body, allow_partial_search_results=False)
        SearchCompletion.model_validate(response.body).require_complete()
        return ScanResult.model_validate(response.body)

    def _open(self) -> str:
        opened = self._client.open_point_in_time(
            index=read_alias("bill"), keep_alive=self._keep_alive
        )
        return str(opened["id"])

    def _close(self, point: str) -> None:
        # An expired point in time is already closed.
        self._client.options(ignore_status=404).close_point_in_time(id=point)
