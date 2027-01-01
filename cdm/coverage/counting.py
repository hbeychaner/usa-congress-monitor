"""Two ways to ask Elasticsearch whether a record has a field."""

from __future__ import annotations

from typing import ClassVar, Protocol

from cdm.contracts.hydration import HydrationStatus
from cdm.coverage.catalog import CountMethod, CoverageEntry, CoverageField
from cdm.store.bill_scope import BillReadScope
from cdm.utils.json_types import JsonObject


class FieldReader(Protocol):
    """Builds the parts of a search that depend on how fields are read."""

    congress: str
    updated: str

    def runtime_fields(self) -> dict[str, JsonObject]: ...

    def scope(self) -> JsonObject:
        """Which documents of the index are records."""
        ...

    def checked(self, field: CoverageField) -> JsonObject:
        """Records whose source was asked for this field."""
        ...

    def has(self, field: CoverageField) -> JsonObject: ...


class IndexedFieldReader:
    """Uses the inverted index, because bills are too large to read one by one."""

    _CHECKED_SOURCE: ClassVar[str] = "govinfo:billstatus"

    def __init__(self, entry: CoverageEntry) -> None:
        self.congress = entry.congress or ""
        self.updated = entry.updated or ""

    def runtime_fields(self) -> dict[str, JsonObject]:
        return {}

    def scope(self) -> JsonObject:
        return BillReadScope.query()

    def checked(self, field: CoverageField) -> JsonObject:
        received: JsonObject = (
            {"term": {"checked_details": field.detail.value}}
            if field.detail is not None
            else {"term": {"hydration_status": HydrationStatus.COMPLETE.value}}
        )
        return {
            "bool": {
                "should": [
                    received,
                    {"term": {"source_metadata.source": self._CHECKED_SOURCE}},
                ]
            }
        }

    def has(self, field: CoverageField) -> JsonObject:
        if field.nested:
            return {"bool": {"should": [self._entries(path, field) for path in field.paths]}}
        return {
            "bool": {"should": [{"exists": {"field": path}} for path in field.paths]}
        }

    @staticmethod
    def _entries(path: str, field: CoverageField) -> JsonObject:
        # A count with a link is stored as an entry too, but it names nothing.
        named = [{"exists": {"field": f"{path}.{name}"}} for name in field.identified_by]
        query: JsonObject = {"bool": {"should": named}} if named else {"match_all": {}}
        return {"nested": {"path": path, "query": query}}


class StoredFieldReader:
    """Reads the stored records, because most of their fields are not indexed."""

    _PRESENT: ClassVar[str] = "coverage_present"
    _SCRIPT_PRESENT: ClassVar[str] = """
        for (String name : params.names) {
            def value = params._source[name];
            if (value == null) continue;
            if (value instanceof String && value.trim().isEmpty()) continue;
            if (value instanceof Collection && value.isEmpty()) continue;
            if (value instanceof Map && value.isEmpty()) continue;
            emit(name);
            if (value instanceof Collection) emit(name + params.list_suffix);
        }
    """
    _LIST_SUFFIX: ClassVar[str] = "[]"
    _CHECKED_DETAILS: ClassVar[str] = "checked_details"
    _SCRIPT_NUMBER: ClassVar[str] = """
        def value = params._source[params.name];
        if (value != null) emit(Long.parseLong(value.toString()));
    """
    _SCRIPT_DAY: ClassVar[str] = """
        def value = params._source[params.name];
        if (value != null && value.toString().length() >= 10)
            emit(LocalDate.parse(value.toString().substring(0, 10))
                .atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli());
    """

    def __init__(self, entry: CoverageEntry) -> None:
        self._entry = entry
        self.congress = "coverage_congress" if entry.congress else ""
        self.updated = "coverage_updated" if entry.updated else ""

    def runtime_fields(self) -> dict[str, JsonObject]:
        entry = self._entry
        names = {path for field in entry.fields for path in field.paths}
        fields: dict[str, JsonObject] = {
            self._PRESENT: self._field(
                "keyword", self._SCRIPT_PRESENT,
                {
                    "names": sorted(
                        names | set(entry.checked_by) | {self._CHECKED_DETAILS}
                    ),
                    "list_suffix": self._LIST_SUFFIX,
                },
            )
        }
        if entry.congress:
            fields[self.congress] = self._field(
                "long", self._SCRIPT_NUMBER, {"name": entry.congress}
            )
        if entry.updated:
            fields[self.updated] = self._field(
                "date", self._SCRIPT_DAY, {"name": entry.updated}
            )
        return fields

    def scope(self) -> JsonObject:
        return {"match_all": {}}

    def checked(self, field: CoverageField) -> JsonObject:
        if field.listed:
            return self._any((self._CHECKED_DETAILS,))
        return self._any(self._entry.checked_by)

    def has(self, field: CoverageField) -> JsonObject:
        if field.listed:
            return self._any(tuple(f"{path}{self._LIST_SUFFIX}" for path in field.paths))
        return self._any(field.paths)

    def _any(self, names: tuple[str, ...]) -> JsonObject:
        return {"terms": {self._PRESENT: list(names)}}

    @staticmethod
    def _field(kind: str, source: str, params: JsonObject) -> JsonObject:
        return {"type": kind, "script": {"source": source, "params": params}}


def reader_for(entry: CoverageEntry) -> FieldReader:
    if entry.method is CountMethod.INDEXED:
        return IndexedFieldReader(entry)
    return StoredFieldReader(entry)
