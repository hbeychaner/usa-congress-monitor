# backup source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/backup/__init__.py

[Source](../../../cdm/backup/__init__.py)

No declarations in this module.


## cdm/backup/destination.py

[Source](../../../cdm/backup/destination.py)

- class: [`DestinationError(BackupError)`](../../../cdm/backup/destination.py#L17)
- class: [`StoredFile(BaseModel)`](../../../cdm/backup/destination.py#L21)
- field: [`StoredFile.path: str`](../../../cdm/backup/destination.py#L24)
- field: [`StoredFile.bytes: int`](../../../cdm/backup/destination.py#L25)
- field: [`StoredFile.hashes: dict[str, str]`](../../../cdm/backup/destination.py#L26)
- function: [`StoredFile.sha256(self) -> str \| None`](../../../cdm/backup/destination.py#L29)
- class: [`BackupDestination(Protocol)`](../../../cdm/backup/destination.py#L33)
- function: [`BackupDestination.folders(self) -> list[str]`](../../../cdm/backup/destination.py#L34)
- function: [`BackupDestination.upload(self, source: Path, folder: str) -> None`](../../../cdm/backup/destination.py#L36)
- function: [`BackupDestination.files(self, folder: str) -> list[StoredFile]`](../../../cdm/backup/destination.py#L38)
- function: [`BackupDestination.read(self, folder: str, path: str) -> bytes \| None`](../../../cdm/backup/destination.py#L40)
- function: [`BackupDestination.open(self, folder: str, path: str) -> AbstractContextManager[BinaryIO]`](../../../cdm/backup/destination.py#L42)
- function: [`BackupDestination.download(self, folder: str, target: Path) -> None`](../../../cdm/backup/destination.py#L44)
- function: [`BackupDestination.delete(self, folder: str) -> None`](../../../cdm/backup/destination.py#L46)
- class: [`RcloneDestination()`](../../../cdm/backup/destination.py#L49)
- function: [`RcloneDestination.__init__(self, config: BackupConfig) -> None`](../../../cdm/backup/destination.py#L55)
- function: [`RcloneDestination.folders(self) -> list[str]`](../../../cdm/backup/destination.py#L60)
- function: [`RcloneDestination.upload(self, source: Path, folder: str) -> None`](../../../cdm/backup/destination.py#L64)
- function: [`RcloneDestination.files(self, folder: str) -> list[StoredFile]`](../../../cdm/backup/destination.py#L71)
- function: [`RcloneDestination.read(self, folder: str, path: str) -> bytes \| None`](../../../cdm/backup/destination.py#L78)
- function: [`RcloneDestination.open(self, folder: str, path: str) -> Iterator[BinaryIO]`](../../../cdm/backup/destination.py#L84)
- function: [`RcloneDestination.download(self, folder: str, target: Path) -> None`](../../../cdm/backup/destination.py#L98)
- function: [`RcloneDestination.delete(self, folder: str) -> None`](../../../cdm/backup/destination.py#L104)
- function: [`RcloneDestination._names(self, folder: str) -> list[str]`](../../../cdm/backup/destination.py#L108)
- function: [`RcloneDestination._path(self, *parts: str) -> str`](../../../cdm/backup/destination.py#L111)
- function: [`RcloneDestination._run(self, *arguments: str) -> bytes`](../../../cdm/backup/destination.py#L116)

## cdm/backup/exporters.py

[Source](../../../cdm/backup/exporters.py)

- class: [`BackupExporter(Protocol)`](../../../cdm/backup/exporters.py#L31)
- function: [`BackupExporter.export(self, payload: BackupPayload) -> None`](../../../cdm/backup/exporters.py#L32)
- class: [`IndexExporter()`](../../../cdm/backup/exporters.py#L35)
- function: [`IndexExporter.__init__(self, client: Elasticsearch, config: BackupConfig) -> None`](../../../cdm/backup/exporters.py#L40)
- function: [`IndexExporter.export(self, payload: BackupPayload) -> None`](../../../cdm/backup/exporters.py#L44)
- function: [`IndexExporter._pages(self, index: str) -> Iterator[list[JsonObject]]`](../../../cdm/backup/exporters.py#L56)
- field: [`IndexExporter._pages.after: list[str \| int \| float \| bool \| None] \| None`](../../../cdm/backup/exporters.py#L59)
- function: [`IndexExporter._next_size(self, hits: list[JsonObject]) -> int`](../../../cdm/backup/exporters.py#L81)
- function: [`IndexExporter._line(hit: JsonObject) -> bytes`](../../../cdm/backup/exporters.py#L88)
- class: [`TreeArchiver()`](../../../cdm/backup/exporters.py#L95)
- function: [`TreeArchiver.__init__(self, config: BackupConfig, store: JobStore) -> None`](../../../cdm/backup/exporters.py#L103)
- function: [`TreeArchiver.export(self, payload: BackupPayload) -> None`](../../../cdm/backup/exporters.py#L107)
- function: [`TreeArchiver._documents(self) -> Iterator[Path]`](../../../cdm/backup/exporters.py#L126)
- function: [`TreeArchiver._running_jobs(self) -> set[str]`](../../../cdm/backup/exporters.py#L136)
- function: [`TreeArchiver._files(self, root: Path, pattern: str='*') -> Iterator[Path]`](../../../cdm/backup/exporters.py#L143)
- function: [`TreeArchiver._pack(self, payload: BackupPayload, name: str, base: Path, paths: Iterator[Path]) -> None`](../../../cdm/backup/exporters.py#L150)
- function: [`TreeArchiver._read(self, path: Path, modified: float) -> bytes`](../../../cdm/backup/exporters.py#L171)
- class: [`SqliteCopier()`](../../../cdm/backup/exporters.py#L180)
- function: [`SqliteCopier.copy(self, source: Path, target: Path) -> None`](../../../cdm/backup/exporters.py#L183)
- class: [`LedgerExporter()`](../../../cdm/backup/exporters.py#L194)
- function: [`LedgerExporter.__init__(self, ledger: Path) -> None`](../../../cdm/backup/exporters.py#L200)
- function: [`LedgerExporter.export(self, payload: BackupPayload) -> None`](../../../cdm/backup/exporters.py#L203)

## cdm/backup/models.py

[Source](../../../cdm/backup/models.py)

- class: [`BackupOrigin(StrEnum)`](../../../cdm/backup/models.py#L15)
- class: [`BackupFile(StrEnum)`](../../../cdm/backup/models.py#L20)
- class: [`BackupFolder(StrEnum)`](../../../cdm/backup/models.py#L25)
- class: [`BackupSuffix(StrEnum)`](../../../cdm/backup/models.py#L30)
- class: [`BackupError(RuntimeError)`](../../../cdm/backup/models.py#L36)
- class: [`BackupName(BaseModel)`](../../../cdm/backup/models.py#L40)
- field: [`BackupName.AUTOMATIC_PREFIX: ClassVar[str]`](../../../cdm/backup/models.py#L45)
- field: [`BackupName.STAMP: ClassVar[str]`](../../../cdm/backup/models.py#L46)
- field: [`BackupName.PATTERN: ClassVar[re.Pattern[str]]`](../../../cdm/backup/models.py#L47)
- field: [`BackupName.created: datetime`](../../../cdm/backup/models.py#L49)
- field: [`BackupName.origin: BackupOrigin`](../../../cdm/backup/models.py#L50)
- function: [`BackupName.__str__(self) -> str`](../../../cdm/backup/models.py#L52)
- function: [`BackupName.parse(cls, folder: str) -> Self \| None`](../../../cdm/backup/models.py#L57)
- class: [`ArtifactRecord(BaseModel)`](../../../cdm/backup/models.py#L67)
- field: [`ArtifactRecord.path: str`](../../../cdm/backup/models.py#L68)
- field: [`ArtifactRecord.bytes: int`](../../../cdm/backup/models.py#L69)
- field: [`ArtifactRecord.sha256: str`](../../../cdm/backup/models.py#L70)
- field: [`ArtifactRecord.records: int \| None`](../../../cdm/backup/models.py#L71)
- class: [`BackupManifest(BaseModel)`](../../../cdm/backup/models.py#L74)
- field: [`BackupManifest.schema_version: int`](../../../cdm/backup/models.py#L75)
- field: [`BackupManifest.created_at: datetime`](../../../cdm/backup/models.py#L76)
- field: [`BackupManifest.source_commit: str \| None`](../../../cdm/backup/models.py#L77)
- field: [`BackupManifest.elasticsearch_version: str \| None`](../../../cdm/backup/models.py#L78)
- field: [`BackupManifest.exclusions: list[str]`](../../../cdm/backup/models.py#L79)
- field: [`BackupManifest.artifacts: list[ArtifactRecord]`](../../../cdm/backup/models.py#L80)
- function: [`BackupManifest.total_bytes(self) -> int`](../../../cdm/backup/models.py#L83)
- class: [`RestoredSample(BaseModel)`](../../../cdm/backup/models.py#L87)
- field: [`RestoredSample.index: str`](../../../cdm/backup/models.py#L88)
- field: [`RestoredSample.records: int`](../../../cdm/backup/models.py#L89)
- class: [`BackupVerification(BaseModel)`](../../../cdm/backup/models.py#L92)
- field: [`BackupVerification.verified_at: datetime`](../../../cdm/backup/models.py#L95)
- field: [`BackupVerification.manifest_sha256: str`](../../../cdm/backup/models.py#L96)
- field: [`BackupVerification.files: int`](../../../cdm/backup/models.py#L98)
- field: [`BackupVerification.bytes: int`](../../../cdm/backup/models.py#L99)
- field: [`BackupVerification.restored: list[RestoredSample]`](../../../cdm/backup/models.py#L100)
- class: [`IndexDocument(BaseModel)`](../../../cdm/backup/models.py#L103)
- field: [`IndexDocument.id: str`](../../../cdm/backup/models.py#L108)
- field: [`IndexDocument.source: JsonObject`](../../../cdm/backup/models.py#L109)
- class: [`IndexMetadata(BaseModel)`](../../../cdm/backup/models.py#L112)
- field: [`IndexMetadata.aliases: dict[str, JsonObject]`](../../../cdm/backup/models.py#L113)
- field: [`IndexMetadata.mappings: JsonObject`](../../../cdm/backup/models.py#L114)
- field: [`IndexMetadata.settings: JsonObject`](../../../cdm/backup/models.py#L115)

## cdm/backup/payload.py

[Source](../../../cdm/backup/payload.py)

- class: [`SecretGuard()`](../../../cdm/backup/payload.py#L17)
- function: [`SecretGuard.__init__(self, secrets: Iterable[tuple[str, str]]) -> None`](../../../cdm/backup/payload.py#L23)
- function: [`SecretGuard.from_env_files(cls, paths: Iterable[Path]) -> SecretGuard`](../../../cdm/backup/payload.py#L31)
- function: [`SecretGuard.check(self, data: bytes, where: str) -> None`](../../../cdm/backup/payload.py#L39)
- class: [`_HashingFile()`](../../../cdm/backup/payload.py#L45)
- function: [`_HashingFile.__init__(self, file: BinaryIO) -> None`](../../../cdm/backup/payload.py#L46)
- function: [`_HashingFile.write(self, data: bytes) -> int`](../../../cdm/backup/payload.py#L51)
- function: [`_HashingFile.flush(self) -> None`](../../../cdm/backup/payload.py#L56)
- function: [`_HashingFile.sha256(self) -> str`](../../../cdm/backup/payload.py#L60)
- class: [`PayloadFile()`](../../../cdm/backup/payload.py#L64)
- function: [`PayloadFile.__init__(self, stream: BinaryIO \| gzip.GzipFile, guard: SecretGuard) -> None`](../../../cdm/backup/payload.py#L67)
- function: [`PayloadFile.write(self, data: bytes, where: str, *, records: int=0) -> None`](../../../cdm/backup/payload.py#L72)
- function: [`PayloadFile.stream(self) -> BinaryIO \| gzip.GzipFile`](../../../cdm/backup/payload.py#L78)
- function: [`PayloadFile.check(self, data: bytes, where: str) -> None`](../../../cdm/backup/payload.py#L82)
- class: [`BackupPayload()`](../../../cdm/backup/payload.py#L86)
- function: [`BackupPayload.__init__(self, root: Path, guard: SecretGuard, compression: int) -> None`](../../../cdm/backup/payload.py#L89)
- function: [`BackupPayload.file(self, path: str, *, count: bool=True) -> Iterator[PayloadFile]`](../../../cdm/backup/payload.py#L97)

## cdm/backup/restore.py

[Source](../../../cdm/backup/restore.py)

- class: [`BackupReader()`](../../../cdm/backup/restore.py#L30)
- function: [`BackupReader.__init__(self, destination: BackupDestination, folder: str) -> None`](../../../cdm/backup/restore.py#L33)
- function: [`BackupReader.manifest(self) -> tuple[BackupManifest, str]`](../../../cdm/backup/restore.py#L37)
- function: [`BackupReader.verification(self) -> BackupVerification \| None`](../../../cdm/backup/restore.py#L44)
- function: [`BackupReader.verify(self, *, manifest_sha256: str \| None=None) -> BackupManifest`](../../../cdm/backup/restore.py#L48)
- function: [`BackupReader.metadata(self, index: str) -> IndexMetadata`](../../../cdm/backup/restore.py#L69)
- function: [`BackupReader.documents(self, path: str) -> Generator[IndexDocument]`](../../../cdm/backup/restore.py#L77)
- function: [`BackupReader.indices(manifest: BackupManifest) -> dict[str, list[str]]`](../../../cdm/backup/restore.py#L86)
- field: [`BackupReader.indices.found: dict[str, list[str]]`](../../../cdm/backup/restore.py#L88)
- class: [`IndexRestorer()`](../../../cdm/backup/restore.py#L97)
- function: [`IndexRestorer.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backup/restore.py#L106)
- function: [`IndexRestorer.create(self, target: str, metadata: IndexMetadata, *, aliases: bool=False) -> None`](../../../cdm/backup/restore.py#L109)
- field: [`IndexRestorer.create.kept: JsonObject`](../../../cdm/backup/restore.py#L117)
- function: [`IndexRestorer.load(self, target: str, documents: Iterable[IndexDocument]) -> int`](../../../cdm/backup/restore.py#L127)
- function: [`IndexRestorer.check_sample(self, reader: BackupReader, index: str, path: str, count: int) -> RestoredSample`](../../../cdm/backup/restore.py#L139)
- function: [`IndexRestorer._compare(self, target: str, index: str, batch: tuple[IndexDocument, ...]) -> None`](../../../cdm/backup/restore.py#L155)

## cdm/backup/retention.py

[Source](../../../cdm/backup/retention.py)

- class: [`StoredBackup(BaseModel)`](../../../cdm/backup/retention.py#L11)
- field: [`StoredBackup.name: BackupName`](../../../cdm/backup/retention.py#L12)
- field: [`StoredBackup.verified: bool`](../../../cdm/backup/retention.py#L13)
- class: [`RetentionPolicy()`](../../../cdm/backup/retention.py#L16)
- function: [`RetentionPolicy.__init__(self, config: BackupConfig) -> None`](../../../cdm/backup/retention.py#L19)
- function: [`RetentionPolicy.expired(self, backups: list[StoredBackup]) -> list[BackupName]`](../../../cdm/backup/retention.py#L23)

## cdm/backup/service.py

[Source](../../../cdm/backup/service.py)

- class: [`BackupSummary(BaseModel)`](../../../cdm/backup/service.py#L30)
- field: [`BackupSummary.folder: str`](../../../cdm/backup/service.py#L33)
- field: [`BackupSummary.verified_at: datetime`](../../../cdm/backup/service.py#L34)
- field: [`BackupSummary.files: int`](../../../cdm/backup/service.py#L35)
- field: [`BackupSummary.bytes: int`](../../../cdm/backup/service.py#L36)
- field: [`BackupSummary.deleted: list[str]`](../../../cdm/backup/service.py#L37)
- class: [`RevisionReader()`](../../../cdm/backup/service.py#L40)
- function: [`RevisionReader.__init__(self, repository: Path) -> None`](../../../cdm/backup/service.py#L43)
- function: [`RevisionReader.commit(self) -> str \| None`](../../../cdm/backup/service.py#L46)
- class: [`BackupService()`](../../../cdm/backup/service.py#L63)
- function: [`BackupService.__init__(self, config: BackupConfig, destination: BackupDestination, exporters: Sequence[BackupExporter], restorer: IndexRestorer, retention: RetentionPolicy, guard: SecretGuard, revision: RevisionReader, search_version: Callable[[], str]) -> None`](../../../cdm/backup/service.py#L69)
- function: [`BackupService.create(self, origin: BackupOrigin) -> BackupSummary`](../../../cdm/backup/service.py#L89)
- function: [`BackupService._export(self, root: Path) -> str`](../../../cdm/backup/service.py#L118)
- function: [`BackupService._restore_samples(self, reader: BackupReader, manifest: BackupManifest) -> list[RestoredSample]`](../../../cdm/backup/service.py#L132)
- function: [`BackupService.stored(self) -> list[StoredBackup]`](../../../cdm/backup/service.py#L142)
- function: [`BackupService._expire(self) -> list[str]`](../../../cdm/backup/service.py#L153)
- function: [`BackupService._require_space(self, root: Path) -> None`](../../../cdm/backup/service.py#L159)

## cdm/backup/status.py

[Source](../../../cdm/backup/status.py)

- class: [`BackupStatusService()`](../../../cdm/backup/status.py#L14)
- function: [`BackupStatusService.__init__(self, store: JobStore, schedules: ScheduleCatalog, config: BackupConfig) -> None`](../../../cdm/backup/status.py#L15)
- function: [`BackupStatusService.report(self, now: datetime) -> BackupStatusResponse`](../../../cdm/backup/status.py#L22)
- function: [`BackupStatusService._state(self, age: timedelta \| None) -> FreshnessState`](../../../cdm/backup/status.py#L49)
