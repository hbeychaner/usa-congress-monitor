# coverage source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/coverage/__init__.py

[Source](../../../cdm/coverage/__init__.py)

No declarations in this module.


## cdm/coverage/catalog.py

[Source](../../../cdm/coverage/catalog.py)

- class: [`FieldNeed(StrEnum)`](../../../cdm/coverage/catalog.py#L13)
- class: [`CountMethod(StrEnum)`](../../../cdm/coverage/catalog.py#L18)
- class: [`CoverageField(BaseModel)`](../../../cdm/coverage/catalog.py#L25)
- field: [`CoverageField.title: str`](../../../cdm/coverage/catalog.py#L30)
- field: [`CoverageField.paths: tuple[str, ...]`](../../../cdm/coverage/catalog.py#L31)
- field: [`CoverageField.need: FieldNeed`](../../../cdm/coverage/catalog.py#L32)
- field: [`CoverageField.nested: bool`](../../../cdm/coverage/catalog.py#L33)
- field: [`CoverageField.listed: bool`](../../../cdm/coverage/catalog.py#L35)
- field: [`CoverageField.expected_with: str \| None`](../../../cdm/coverage/catalog.py#L37)
- field: [`CoverageField.identified_by: tuple[str, ...]`](../../../cdm/coverage/catalog.py#L39)
- field: [`CoverageField.detail: BillDetailKind \| None`](../../../cdm/coverage/catalog.py#L41)
- class: [`CoverageEntry(BaseModel)`](../../../cdm/coverage/catalog.py#L44)
- field: [`CoverageEntry.title: str`](../../../cdm/coverage/catalog.py#L47)
- field: [`CoverageEntry.resources: tuple[str, ...]`](../../../cdm/coverage/catalog.py#L49)
- field: [`CoverageEntry.fields: tuple[CoverageField, ...]`](../../../cdm/coverage/catalog.py#L50)
- field: [`CoverageEntry.method: CountMethod`](../../../cdm/coverage/catalog.py#L51)
- field: [`CoverageEntry.congress: str \| None`](../../../cdm/coverage/catalog.py#L52)
- field: [`CoverageEntry.updated: str \| None`](../../../cdm/coverage/catalog.py#L53)
- field: [`CoverageEntry.checked_by: tuple[str, ...]`](../../../cdm/coverage/catalog.py#L55)
- function: [`CoverageEntry.index(self) -> str`](../../../cdm/coverage/catalog.py#L58)
- function: [`_required(title: str, *paths: str, nested: bool=False) -> CoverageField`](../../../cdm/coverage/catalog.py#L62)
- function: [`_listed(title: str, path: str, need: FieldNeed) -> CoverageField`](../../../cdm/coverage/catalog.py#L68)
- function: [`_optional(title: str, *paths: str, nested: bool=False) -> CoverageField`](../../../cdm/coverage/catalog.py#L72)
- field: [`COVERAGE_ENTRIES: tuple[CoverageEntry, ...]`](../../../cdm/coverage/catalog.py#L76)
- class: [`CoverageCatalog()`](../../../cdm/coverage/catalog.py#L276)
- function: [`CoverageCatalog.__init__(self, entries: tuple[CoverageEntry, ...]=COVERAGE_ENTRIES) -> None`](../../../cdm/coverage/catalog.py#L277)
- function: [`CoverageCatalog.named(self, resource: str) -> CoverageEntry \| None`](../../../cdm/coverage/catalog.py#L280)

## cdm/coverage/counting.py

[Source](../../../cdm/coverage/counting.py)

- class: [`FieldReader(Protocol)`](../../../cdm/coverage/counting.py#L13)
- field: [`FieldReader.congress: str`](../../../cdm/coverage/counting.py#L16)
- field: [`FieldReader.updated: str`](../../../cdm/coverage/counting.py#L17)
- function: [`FieldReader.runtime_fields(self) -> dict[str, JsonObject]`](../../../cdm/coverage/counting.py#L19)
- function: [`FieldReader.scope(self) -> JsonObject`](../../../cdm/coverage/counting.py#L21)
- function: [`FieldReader.checked(self, field: CoverageField) -> JsonObject`](../../../cdm/coverage/counting.py#L25)
- function: [`FieldReader.has(self, field: CoverageField) -> JsonObject`](../../../cdm/coverage/counting.py#L29)
- class: [`IndexedFieldReader()`](../../../cdm/coverage/counting.py#L32)
- field: [`IndexedFieldReader._CHECKED_SOURCE: ClassVar[str]`](../../../cdm/coverage/counting.py#L35)
- function: [`IndexedFieldReader.__init__(self, entry: CoverageEntry) -> None`](../../../cdm/coverage/counting.py#L37)
- function: [`IndexedFieldReader.runtime_fields(self) -> dict[str, JsonObject]`](../../../cdm/coverage/counting.py#L41)
- function: [`IndexedFieldReader.scope(self) -> JsonObject`](../../../cdm/coverage/counting.py#L44)
- function: [`IndexedFieldReader.checked(self, field: CoverageField) -> JsonObject`](../../../cdm/coverage/counting.py#L47)
- field: [`IndexedFieldReader.checked.received: JsonObject`](../../../cdm/coverage/counting.py#L48)
- function: [`IndexedFieldReader.has(self, field: CoverageField) -> JsonObject`](../../../cdm/coverage/counting.py#L62)
- function: [`IndexedFieldReader._entries(path: str, field: CoverageField) -> JsonObject`](../../../cdm/coverage/counting.py#L70)
- field: [`IndexedFieldReader._entries.query: JsonObject`](../../../cdm/coverage/counting.py#L73)
- class: [`StoredFieldReader()`](../../../cdm/coverage/counting.py#L77)
- field: [`StoredFieldReader._PRESENT: ClassVar[str]`](../../../cdm/coverage/counting.py#L80)
- field: [`StoredFieldReader._SCRIPT_PRESENT: ClassVar[str]`](../../../cdm/coverage/counting.py#L81)
- field: [`StoredFieldReader._LIST_SUFFIX: ClassVar[str]`](../../../cdm/coverage/counting.py#L92)
- field: [`StoredFieldReader._CHECKED_DETAILS: ClassVar[str]`](../../../cdm/coverage/counting.py#L93)
- field: [`StoredFieldReader._SCRIPT_NUMBER: ClassVar[str]`](../../../cdm/coverage/counting.py#L94)
- field: [`StoredFieldReader._SCRIPT_DAY: ClassVar[str]`](../../../cdm/coverage/counting.py#L98)
- function: [`StoredFieldReader.__init__(self, entry: CoverageEntry) -> None`](../../../cdm/coverage/counting.py#L105)
- function: [`StoredFieldReader.runtime_fields(self) -> dict[str, JsonObject]`](../../../cdm/coverage/counting.py#L110)
- field: [`StoredFieldReader.runtime_fields.fields: dict[str, JsonObject]`](../../../cdm/coverage/counting.py#L113)
- function: [`StoredFieldReader.scope(self) -> JsonObject`](../../../cdm/coverage/counting.py#L134)
- function: [`StoredFieldReader.checked(self, field: CoverageField) -> JsonObject`](../../../cdm/coverage/counting.py#L137)
- function: [`StoredFieldReader.has(self, field: CoverageField) -> JsonObject`](../../../cdm/coverage/counting.py#L142)
- function: [`StoredFieldReader._any(self, names: tuple[str, ...]) -> JsonObject`](../../../cdm/coverage/counting.py#L147)
- function: [`StoredFieldReader._field(kind: str, source: str, params: JsonObject) -> JsonObject`](../../../cdm/coverage/counting.py#L151)
- function: [`reader_for(entry: CoverageEntry) -> FieldReader`](../../../cdm/coverage/counting.py#L155)

## cdm/coverage/service.py

[Source](../../../cdm/coverage/service.py)

- class: [`IndexCoverageCounter()`](../../../cdm/coverage/service.py#L32)
- field: [`IndexCoverageCounter._PRESENT: ClassVar[str]`](../../../cdm/coverage/service.py#L35)
- field: [`IndexCoverageCounter._MISSING: ClassVar[str]`](../../../cdm/coverage/service.py#L36)
- field: [`IndexCoverageCounter._NONE: ClassVar[str]`](../../../cdm/coverage/service.py#L37)
- field: [`IndexCoverageCounter._FIELDS: ClassVar[str]`](../../../cdm/coverage/service.py#L38)
- field: [`IndexCoverageCounter._BY_CONGRESS: ClassVar[str]`](../../../cdm/coverage/service.py#L39)
- field: [`IndexCoverageCounter._UPDATED: ClassVar[str]`](../../../cdm/coverage/service.py#L40)
- function: [`IndexCoverageCounter.__init__(self, client: Elasticsearch, settings: CoverageSettings) -> None`](../../../cdm/coverage/service.py#L42)
- function: [`IndexCoverageCounter.count(self, entry: CoverageEntry) -> IndexCoverage`](../../../cdm/coverage/service.py#L46)
- field: [`IndexCoverageCounter.count.aggregations: dict[str, JsonObject]`](../../../cdm/coverage/service.py#L49)
- function: [`IndexCoverageCounter._field_counts(self, entry: CoverageEntry, reader: FieldReader) -> JsonObject`](../../../cdm/coverage/service.py#L93)
- field: [`IndexCoverageCounter._field_counts.filters: JsonObject`](../../../cdm/coverage/service.py#L95)
- field: [`IndexCoverageCounter._field_counts.gap: list[JsonObject]`](../../../cdm/coverage/service.py#L101)
- function: [`IndexCoverageCounter._fields(self, entry: CoverageEntry, records: int, found: dict[str, Any]) -> list[FieldCoverage]`](../../../cdm/coverage/service.py#L115)
- function: [`IndexCoverageCounter._fields.value(position: int, name: str) -> int`](../../../cdm/coverage/service.py#L120)
- field: [`IndexCoverageCounter._fields.result: list[FieldCoverage]`](../../../cdm/coverage/service.py#L123)
- class: [`CoverageService()`](../../../cdm/coverage/service.py#L145)
- function: [`CoverageService.__init__(self, client: Elasticsearch, catalog: CoverageCatalog, settings: CoverageSettings, clock: Callable[[], datetime]) -> None`](../../../cdm/coverage/service.py#L148)
- function: [`CoverageService.report(self) -> DataCoverageResponse`](../../../cdm/coverage/service.py#L163)
- function: [`CoverageService.measure(self, entry: CoverageEntry) -> IndexCoverage`](../../../cdm/coverage/service.py#L180)
- function: [`CoverageService._others(self) -> list[IndexCoverage]`](../../../cdm/coverage/service.py#L189)
- function: [`CoverageService._other(self, name: str, created_ms: int) -> IndexCoverage`](../../../cdm/coverage/service.py#L199)
