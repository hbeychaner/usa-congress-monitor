"""Reports for every index which records have which fields. Only reads."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from threading import Lock
from typing import Any, ClassVar

from elastic_transport import TransportError
from elasticsearch import ApiError, Elasticsearch

from cdm.config.coverage import CoverageSettings
from cdm.contracts.api import (
    CongressCoverage,
    CoverageState,
    DataCoverageResponse,
    FieldCoverage,
    IndexCoverage,
)
from cdm.coverage.catalog import (
    CoverageCatalog,
    CoverageEntry,
    CoverageField,
    FieldNeed,
)
from cdm.coverage.counting import FieldReader, reader_for
from cdm.store.client import SearchCompletion
from cdm.utils.json_types import JsonObject


class IndexCoverageCounter:
    """Measures one index with a single search."""

    _PRESENT: ClassVar[str] = "present"
    _MISSING: ClassVar[str] = "missing"
    _NONE: ClassVar[str] = "none"
    _FIELDS: ClassVar[str] = "fields"
    _BY_CONGRESS: ClassVar[str] = "congresses"
    _UPDATED: ClassVar[str] = "updated"

    def __init__(self, client: Elasticsearch, settings: CoverageSettings) -> None:
        self._client = client.options(request_timeout=settings.request_timeout)
        self._settings = settings

    def count(self, entry: CoverageEntry) -> IndexCoverage:
        reader = reader_for(entry)
        counts = self._field_counts(entry, reader)
        aggregations: dict[str, JsonObject] = {self._FIELDS: counts}
        if reader.updated:
            aggregations[self._UPDATED] = {"max": {"field": reader.updated}}
        if reader.congress:
            aggregations[self._BY_CONGRESS] = {
                "terms": {
                    "field": reader.congress,
                    "size": self._settings.max_congresses,
                    "order": {"_key": "desc"},
                },
                "aggs": {self._FIELDS: counts},
            }
        response = self._client.search(
            index=entry.index,
            size=0,
            track_total_hits=True,
            allow_partial_search_results=False,
            query=reader.scope(),
            runtime_mappings=reader.runtime_fields(),
            aggregations=aggregations,
        )
        SearchCompletion.model_validate(response.body).require_complete()
        records = int(response["hits"]["total"]["value"])
        found = response["aggregations"]
        congresses = [
            CongressCoverage(
                congress=int(bucket["key"]),
                records=int(bucket["doc_count"]),
                fields=self._fields(entry, int(bucket["doc_count"]), bucket),
            )
            for bucket in found.get(self._BY_CONGRESS, {}).get("buckets", [])
        ]
        return IndexCoverage(
            index=entry.index,
            title=entry.title,
            state=CoverageState.MEASURED,
            records=records,
            first_congress=congresses[-1].congress if congresses else None,
            last_congress=congresses[0].congress if congresses else None,
            updated_at=found.get(self._UPDATED, {}).get("value_as_string"),
            fields=self._fields(entry, records, found),
            congresses=congresses,
        )

    def _field_counts(self, entry: CoverageEntry, reader: FieldReader) -> JsonObject:
        """Three counts that exclude each other; the rest is unconfirmed."""
        filters: JsonObject = {}
        for position, field in enumerate(entry.fields):
            present = reader.has(field)
            filters[f"{position}.{self._PRESENT}"] = present
            if field.need is FieldNeed.REQUIRED:
                continue
            gap: list[JsonObject] = []
            if field.expected_with:
                listed = CoverageField(
                    title="", paths=(field.expected_with,), nested=True
                )
                gap = [reader.has(listed)]
                filters[f"{position}.{self._MISSING}"] = {
                    "bool": {"filter": gap, "must_not": [present]}
                }
            filters[f"{position}.{self._NONE}"] = {
                "bool": {"filter": [reader.checked(field)], "must_not": [present, *gap]}
            }
        return {"filters": {"filters": filters}}

    def _fields(
        self, entry: CoverageEntry, records: int, found: dict[str, Any]
    ) -> list[FieldCoverage]:
        buckets = found[self._FIELDS]["buckets"]

        def value(position: int, name: str) -> int:
            return int(buckets.get(f"{position}.{name}", {}).get("doc_count", 0))

        result: list[FieldCoverage] = []
        for position, field in enumerate(entry.fields):
            present = value(position, self._PRESENT)
            none = value(position, self._NONE)
            missing = (
                records - present
                if field.need is FieldNeed.REQUIRED
                else value(position, self._MISSING)
            )
            result.append(
                FieldCoverage(
                    title=field.title,
                    required=field.need is FieldNeed.REQUIRED,
                    present=present,
                    none_at_source=none,
                    missing=missing,
                    unconfirmed=records - present - none - missing,
                )
            )
        return result


class CoverageService:
    """Measures every index, and keeps the result for a few minutes."""

    def __init__(
        self,
        client: Elasticsearch,
        catalog: CoverageCatalog,
        settings: CoverageSettings,
        clock: Callable[[], datetime],
    ) -> None:
        self._client = client
        self._catalog = catalog
        self._settings = settings
        self._clock = clock
        self._counter = IndexCoverageCounter(client, settings)
        self._lock = Lock()
        self._latest: tuple[datetime, DataCoverageResponse] | None = None

    def report(self) -> DataCoverageResponse:
        with self._lock:
            now = self._clock()
            if self._latest is not None:
                measured_at, kept = self._latest
                if (now - measured_at).total_seconds() < self._settings.keep_seconds:
                    return kept
            result = DataCoverageResponse(
                generated_at=now.isoformat(),
                indexes=[self.measure(entry) for entry in self._catalog.entries]
                + self._others(),
            )
            # A failed index should be tried again on the next visit.
            if all(item.state is not CoverageState.FAILED for item in result.indexes):
                self._latest = (now, result)
            return result

    def measure(self, entry: CoverageEntry) -> IndexCoverage:
        try:
            return self._counter.count(entry)
        except (ApiError, TransportError, ValueError) as exc:
            return IndexCoverage(
                index=entry.index, title=entry.title, state=CoverageState.FAILED,
                error=type(exc).__name__,
            )

    def _others(self) -> list[IndexCoverage]:
        """Indexes nobody described: shown with their size, never as empty or complete."""
        described = {entry.index for entry in self._catalog.entries}
        settings = self._client.indices.get_settings(index=self._settings.index_pattern)
        return [
            self._other(name, int(body["settings"]["index"]["creation_date"]))
            for name, body in sorted(settings.body.items())
            if name not in described
        ]

    def _other(self, name: str, created_ms: int) -> IndexCoverage:
        created = datetime.fromtimestamp(created_ms / 1000, UTC).isoformat()
        try:
            records = int(self._client.count(index=name)["count"])
        except (ApiError, TransportError) as exc:
            return IndexCoverage(
                index=name, title=name, state=CoverageState.FAILED,
                created_at=created, error=type(exc).__name__,
            )
        return IndexCoverage(
            index=name, title=name, state=CoverageState.NOT_MEASURED,
            records=records, created_at=created,
        )
