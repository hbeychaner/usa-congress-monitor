# workers source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/workers/__init__.py

[Source](../../../cdm/workers/__init__.py)

No declarations in this module.


## cdm/workers/analytics_runner.py

[Source](../../../cdm/workers/analytics_runner.py)

- class: [`AnalysisCancelled(Exception)`](../../../cdm/workers/analytics_runner.py#L23)
- class: [`AnalyticsJobRunner()`](../../../cdm/workers/analytics_runner.py#L27)
- function: [`AnalyticsJobRunner.__init__(self, store: JobStore, training: Callable[[TopicTrainingOptions, Callable[[AnalysisProgress], None]], TopicTrainingJob], graph: Callable[[Callable[[AnalysisProgress], None]], GraphBuildJob], perspectives: Callable[[PerspectiveRequest, Callable[[AnalysisProgress], None]], PerspectiveBuildJob], cleanup: Callable[[str], None], dispatcher: JobDispatcher, defer_seconds: int) -> None`](../../../cdm/workers/analytics_runner.py#L28)
- function: [`AnalyticsJobRunner.run(self, job_id: str) -> JobResult`](../../../cdm/workers/analytics_runner.py#L51)
- function: [`AnalyticsJobRunner.run.report(update: AnalysisProgress) -> None`](../../../cdm/workers/analytics_runner.py#L69)

## cdm/workers/analytics_tasks.py

[Source](../../../cdm/workers/analytics_tasks.py)

- function: [`_container() -> WorkerContainer`](../../../cdm/workers/analytics_tasks.py#L14)
- function: [`run_analytics_job(self: object, job_id: str) -> JsonObject`](../../../cdm/workers/analytics_tasks.py#L24)

## cdm/workers/app_factory.py

[Source](../../../cdm/workers/app_factory.py)

- class: [`_EntryOptions(TypedDict)`](../../../cdm/workers/app_factory.py#L15)
- field: [`_EntryOptions.expires: float`](../../../cdm/workers/app_factory.py#L16)
- class: [`_BeatEntry(TypedDict)`](../../../cdm/workers/app_factory.py#L19)
- field: [`_BeatEntry.task: str`](../../../cdm/workers/app_factory.py#L20)
- field: [`_BeatEntry.schedule: crontab`](../../../cdm/workers/app_factory.py#L21)
- field: [`_BeatEntry.options: _EntryOptions`](../../../cdm/workers/app_factory.py#L22)
- class: [`CeleryAppFactory()`](../../../cdm/workers/app_factory.py#L25)
- function: [`CeleryAppFactory.__init__(self, queues: QueueConfig, scheduler: SchedulerConfig) -> None`](../../../cdm/workers/app_factory.py#L29)
- function: [`CeleryAppFactory.build(self, *, load_tasks: bool) -> Celery`](../../../cdm/workers/app_factory.py#L33)
- function: [`CeleryAppFactory._routes(self) -> dict[str, dict[str, str]]`](../../../cdm/workers/app_factory.py#L54)
- function: [`CeleryAppFactory._beat_schedule(self) -> dict[str, _BeatEntry]`](../../../cdm/workers/app_factory.py#L70)
- function: [`CeleryAppFactory._crontab(at: CronTime) -> crontab`](../../../cdm/workers/app_factory.py#L81)

## cdm/workers/backup_runner.py

[Source](../../../cdm/workers/backup_runner.py)

- class: [`BackupJobs()`](../../../cdm/workers/backup_runner.py#L16)
- function: [`BackupJobs.__init__(self, submitter: JobSubmitter) -> None`](../../../cdm/workers/backup_runner.py#L17)
- function: [`BackupJobs.submit(self, day: date, origin: BackupOrigin) -> JobRow`](../../../cdm/workers/backup_runner.py#L20)
- class: [`BackupRunner()`](../../../cdm/workers/backup_runner.py#L25)
- function: [`BackupRunner.__init__(self, store: JobStore, service: Callable[[], BackupService]) -> None`](../../../cdm/workers/backup_runner.py#L26)
- function: [`BackupRunner.run(self, job_id: str) -> JobResult`](../../../cdm/workers/backup_runner.py#L31)

## cdm/workers/beat.py

[Source](../../../cdm/workers/beat.py)

No declarations in this module.


## cdm/workers/celery_app.py

[Source](../../../cdm/workers/celery_app.py)

No declarations in this module.


## cdm/workers/dispatch.py

[Source](../../../cdm/workers/dispatch.py)

- class: [`TaskName(StrEnum)`](../../../cdm/workers/dispatch.py#L16)
- class: [`TaskModule(StrEnum)`](../../../cdm/workers/dispatch.py#L28)
- class: [`JobDispatcher()`](../../../cdm/workers/dispatch.py#L32)
- function: [`JobDispatcher.__init__(self, app: Celery, queues: QueueConfig) -> None`](../../../cdm/workers/dispatch.py#L35)
- function: [`JobDispatcher.dispatch(self, kind: str, job_id: str, *, countdown: int \| None=None) -> None`](../../../cdm/workers/dispatch.py#L73)
- class: [`JobSubmitter()`](../../../cdm/workers/dispatch.py#L88)
- function: [`JobSubmitter.__init__(self, store: JobStore, dispatcher: JobDispatcher) -> None`](../../../cdm/workers/dispatch.py#L91)
- function: [`JobSubmitter.job_id(kind: str, payload: JsonObject) -> str`](../../../cdm/workers/dispatch.py#L96)
- function: [`JobSubmitter.find(self, kind: str, payload: JsonObject) -> JobRow \| None`](../../../cdm/workers/dispatch.py#L101)
- function: [`JobSubmitter.exists(self, kind: str, payload: JsonObject) -> bool`](../../../cdm/workers/dispatch.py#L108)
- function: [`JobSubmitter.submit(self, kind: str, payload: JsonObject, *, dispatch_existing: bool=True, dispatch: bool=True) -> JobRow`](../../../cdm/workers/dispatch.py#L111)
- field: [`JobSubmitter.submit.existing: JobRow \| None`](../../../cdm/workers/dispatch.py#L120)

## cdm/workers/failures.py

[Source](../../../cdm/workers/failures.py)

- class: [`FailureClassifier()`](../../../cdm/workers/failures.py#L14)
- function: [`FailureClassifier.is_transient(self, exc: BaseException) -> bool`](../../../cdm/workers/failures.py#L77)
- function: [`FailureClassifier.is_retryable_error(self, error: str \| None) -> bool`](../../../cdm/workers/failures.py#L99)

## cdm/workers/govinfo_runner.py

[Source](../../../cdm/workers/govinfo_runner.py)

- class: [`GovInfoCollection(StrEnum)`](../../../cdm/workers/govinfo_runner.py#L55)
- class: [`GovInfoRecordParser(Protocol)`](../../../cdm/workers/govinfo_runner.py#L61)
- function: [`GovInfoRecordParser.parse(self, xml: bytes \| str, package: GovInfoPackage) -> JsonObject`](../../../cdm/workers/govinfo_runner.py#L62)
- class: [`GovInfoCollectionSpec()`](../../../cdm/workers/govinfo_runner.py#L65)
- function: [`GovInfoCollectionSpec.__init__(self, parser: GovInfoRecordParser, resource: str, parser_version: str) -> None`](../../../cdm/workers/govinfo_runner.py#L68)
- class: [`SourceEvidence()`](../../../cdm/workers/govinfo_runner.py#L77)
- field: [`SourceEvidence.artifact_hash: str`](../../../cdm/workers/govinfo_runner.py#L80)
- field: [`SourceEvidence.check: SourceCheck`](../../../cdm/workers/govinfo_runner.py#L81)
- function: [`SourceEvidence.checked_at(self) -> str \| None`](../../../cdm/workers/govinfo_runner.py#L84)
- class: [`ZipOutcome()`](../../../cdm/workers/govinfo_runner.py#L90)
- field: [`ZipOutcome.index_jobs: list[str]`](../../../cdm/workers/govinfo_runner.py#L91)
- field: [`ZipOutcome.rejected: list[str]`](../../../cdm/workers/govinfo_runner.py#L92)
- class: [`GovInfoPackageRunner()`](../../../cdm/workers/govinfo_runner.py#L95)
- function: [`GovInfoPackageRunner.__init__(self, store: JobStore, redis_client: Redis, submitter: JobSubmitter, dispatcher: JobDispatcher, redis_config: RedisConfig, session: GovInfoHttpSession \| requests.Session, rate_limiter: TokenBucket, batch_records: int) -> None`](../../../cdm/workers/govinfo_runner.py#L101)
- function: [`GovInfoPackageRunner.run(self, job_id: str) -> JobResult`](../../../cdm/workers/govinfo_runner.py#L132)
- function: [`GovInfoPackageRunner._refresh(self, job: JobRow, payload: GovInfoPackagePayload, package: GovInfoPackage, spec: GovInfoCollectionSpec) -> JobResult`](../../../cdm/workers/govinfo_runner.py#L201)
- function: [`GovInfoPackageRunner._refresh.mark(files: list[ZipXmlFile]) -> None`](../../../cdm/workers/govinfo_runner.py#L224)
- function: [`GovInfoPackageRunner._index_zip(self, job: JobRow, payload: GovInfoPackagePayload, package: GovInfoPackage, spec: GovInfoCollectionSpec, evidence: SourceEvidence, files: Iterable[ZipXmlFile], on_queued: Callable[[list[ZipXmlFile]], None] \| None=None) -> ZipOutcome`](../../../cdm/workers/govinfo_runner.py#L236)
- field: [`GovInfoPackageRunner._index_zip.records: list[tuple[str, JsonObject]]`](../../../cdm/workers/govinfo_runner.py#L248)
- field: [`GovInfoPackageRunner._index_zip.parsed: list[ZipXmlFile]`](../../../cdm/workers/govinfo_runner.py#L249)
- function: [`GovInfoPackageRunner._index_zip.flush() -> None`](../../../cdm/workers/govinfo_runner.py#L251)
- function: [`GovInfoPackageRunner._evidence(cls, manifest: GovInfoManifestStore, package: GovInfoPackage, artifact: Path) -> SourceEvidence`](../../../cdm/workers/govinfo_runner.py#L284)
- function: [`GovInfoPackageRunner._source_check(manifest: GovInfoManifestStore, package: GovInfoPackage) -> SourceCheck`](../../../cdm/workers/govinfo_runner.py#L293)
- function: [`GovInfoPackageRunner._entry_package(package: GovInfoPackage, entry: Path) -> GovInfoPackage`](../../../cdm/workers/govinfo_runner.py#L304)
- function: [`GovInfoPackageRunner._complete(self, job_id: str, package: GovInfoPackage, spec: GovInfoCollectionSpec, outcome: ZipOutcome) -> JobResult`](../../../cdm/workers/govinfo_runner.py#L312)
- function: [`GovInfoPackageRunner._dispatch_index(self, index_jobs: list[str]) -> None`](../../../cdm/workers/govinfo_runner.py#L330)
- function: [`GovInfoPackageRunner._queue_index(self, job: JobRow, payload: GovInfoPackagePayload, spec: GovInfoCollectionSpec, records: list[tuple[str, JsonObject]], evidence: SourceEvidence, *, part: int \| None=None) -> str`](../../../cdm/workers/govinfo_runner.py#L338)
- function: [`GovInfoPackageRunner._parse_one_record(self, spec: GovInfoCollectionSpec, xml_bytes: bytes, package: GovInfoPackage, evidence: SourceEvidence) -> JsonObject`](../../../cdm/workers/govinfo_runner.py#L392)
- class: [`GovInfoBatchRunner()`](../../../cdm/workers/govinfo_runner.py#L419)
- function: [`GovInfoBatchRunner.__init__(self, store: JobStore, dispatcher: JobDispatcher) -> None`](../../../cdm/workers/govinfo_runner.py#L422)
- function: [`GovInfoBatchRunner.run(self, batch_id: str) -> JobResult`](../../../cdm/workers/govinfo_runner.py#L426)
- class: [`ReconciliationRunner()`](../../../cdm/workers/govinfo_runner.py#L437)
- function: [`ReconciliationRunner.__init__(self, store: JobStore, client: Elasticsearch) -> None`](../../../cdm/workers/govinfo_runner.py#L440)
- function: [`ReconciliationRunner.run(self, job_id: str) -> JobResult`](../../../cdm/workers/govinfo_runner.py#L444)

## cdm/workers/heartbeat.py

[Source](../../../cdm/workers/heartbeat.py)

- class: [`JobHeartbeat()`](../../../cdm/workers/heartbeat.py#L15)
- function: [`JobHeartbeat.__init__(self, store: JobStore, interval_seconds: float) -> None`](../../../cdm/workers/heartbeat.py#L18)
- function: [`JobHeartbeat.watch(self, job_id: str) -> Iterator[None]`](../../../cdm/workers/heartbeat.py#L23)
- function: [`JobHeartbeat._beat(self, job_id: str, stop: threading.Event) -> None`](../../../cdm/workers/heartbeat.py#L35)

## cdm/workers/index_runner.py

[Source](../../../cdm/workers/index_runner.py)

- class: [`ArchiveReplayer()`](../../../cdm/workers/index_runner.py#L22)
- function: [`ArchiveReplayer.__init__(self, client: Elasticsearch) -> None`](../../../cdm/workers/index_runner.py#L25)
- function: [`ArchiveReplayer.replay(self, payload: IndexPayload) -> int`](../../../cdm/workers/index_runner.py#L28)
- class: [`IndexJobRunner()`](../../../cdm/workers/index_runner.py#L56)
- function: [`IndexJobRunner.__init__(self, store: JobStore, redis_client: Redis, client: Elasticsearch, indexing: IndexingConfig, default_group: str) -> None`](../../../cdm/workers/index_runner.py#L57)
- function: [`IndexJobRunner.run(self, job_id: str) -> JobResult`](../../../cdm/workers/index_runner.py#L76)
- function: [`IndexJobRunner._claim_batch(self, job_id: str, payload: IndexPayload) -> list[JobRow]`](../../../cdm/workers/index_runner.py#L98)
- function: [`IndexJobRunner._claim_batch.accept(other: JobRow) -> bool`](../../../cdm/workers/index_runner.py#L103)
- function: [`IndexJobRunner._is_small(self, payload: IndexPayload) -> bool`](../../../cdm/workers/index_runner.py#L118)
- function: [`IndexJobRunner._index_archive(self, payload: IndexPayload) -> IndexOutcome`](../../../cdm/workers/index_runner.py#L121)
- function: [`IndexJobRunner._prepare_target(self, payload: IndexPayload) -> str \| None`](../../../cdm/workers/index_runner.py#L136)
- function: [`IndexJobRunner._index(self, payload: IndexPayload, jobs: dict[str, IndexPayload]) -> dict[str, IndexOutcome \| Exception]`](../../../cdm/workers/index_runner.py#L149)
- function: [`IndexJobRunner._finalize(self, job_id: str, jobs: dict[str, IndexPayload], outcomes: dict[str, IndexOutcome \| Exception]) -> JobResult`](../../../cdm/workers/index_runner.py#L160)
- field: [`IndexJobRunner._finalize.own_error: Exception \| None`](../../../cdm/workers/index_runner.py#L166)
- field: [`IndexJobRunner._finalize.own_result: IndexOutcome \| None`](../../../cdm/workers/index_runner.py#L167)
- function: [`IndexJobRunner._check_complete(self, payload: IndexPayload, outcome: IndexOutcome) -> None`](../../../cdm/workers/index_runner.py#L186)

## cdm/workers/ingest_runner.py

[Source](../../../cdm/workers/ingest_runner.py)

- class: [`IngestSession()`](../../../cdm/workers/ingest_runner.py#L44)
- function: [`IngestSession.__init__(self, job_id: str, store: JobStore, redis_client: Redis, redis_config: RedisConfig, archive: JsonlRecordArchive, quarantine: SQLiteQuarantineArchive, library: LatestRecordArchive \| None=None, flush_every: int=100, on_flush: Callable[[str, int], str \| None] \| None=None) -> None`](../../../cdm/workers/ingest_runner.py#L50)
- function: [`IngestSession.archive_record(self, resource: str, record: JsonObject) -> None`](../../../cdm/workers/ingest_runner.py#L76)
- function: [`IngestSession.publish_record(self, resource: str, record: JsonObject) -> None`](../../../cdm/workers/ingest_runner.py#L81)
- function: [`IngestSession.flush_resource(self, resource: str) -> None`](../../../cdm/workers/ingest_runner.py#L91)
- function: [`IngestSession.flush_all(self) -> None`](../../../cdm/workers/ingest_runner.py#L101)
- function: [`IngestSession.update_progress(self, resource: str, stage: CoverageStage, values: dict[str, int \| str \| None]) -> None`](../../../cdm/workers/ingest_runner.py#L105)
- function: [`IngestSession.quarantine_validation_failure(self, resource: str, record: JsonObject, error: str, source_url: str \| None) -> None`](../../../cdm/workers/ingest_runner.py#L117)
- class: [`IngestJobRunner()`](../../../cdm/workers/ingest_runner.py#L134)
- function: [`IngestJobRunner.__init__(self, store: JobStore, redis_client: Redis, submitter: JobSubmitter, redis_config: RedisConfig, congress_api: CongressApiConfig, bill_states: IndexedBillStateReader, changed_records: ChangedRecordSelector, library: RecordLibrary, rate_limiter: TokenBucket, partial_index_every: int, dispatcher: JobDispatcher, queues: QueueConfig) -> None`](../../../cdm/workers/ingest_runner.py#L138)
- function: [`IngestJobRunner.should_queue_index_job(cls, resource: str) -> bool`](../../../cdm/workers/ingest_runner.py#L167)
- function: [`IngestJobRunner.run(self, job_id: str) -> JobResult`](../../../cdm/workers/ingest_runner.py#L170)
- function: [`IngestJobRunner._require_stored_results(self, job_id: str) -> None`](../../../cdm/workers/ingest_runner.py#L217)
- function: [`IngestJobRunner._check_complete(self, payload: IngestPayload, results: list[ResourceResult]) -> None`](../../../cdm/workers/ingest_runner.py#L229)
- function: [`IngestJobRunner._check_selected(payload: IngestPayload, results: list[ResourceResult]) -> None`](../../../cdm/workers/ingest_runner.py#L253)
- function: [`IngestJobRunner._library_archive(self, payload: IngestPayload) -> LatestRecordArchive \| None`](../../../cdm/workers/ingest_runner.py#L264)
- function: [`IngestJobRunner._item_filter(self, payload: IngestPayload) -> ItemFilter \| None`](../../../cdm/workers/ingest_runner.py#L272)
- function: [`IngestJobRunner._run_pipeline(self, payload: IngestPayload, job_outdir: Path, session: IngestSession) -> list[ResourceResult]`](../../../cdm/workers/ingest_runner.py#L284)
- function: [`IngestJobRunner._queue_index_jobs(self, job_id: str, payload: IngestPayload, job_outdir: Path, results: list[ResourceResult], session: IngestSession) -> list[str]`](../../../cdm/workers/ingest_runner.py#L328)
- function: [`IngestJobRunner._flush_index(self, job_id: str, payload: IngestPayload, job_outdir: Path, resource: str, attempt: int, part: int) -> str \| None`](../../../cdm/workers/ingest_runner.py#L352)
- function: [`IngestJobRunner._submit_index(self, job_id: str, payload: IngestPayload, job_outdir: Path, resource: str, expected_count: int \| None, *, attempt: int \| None=None, part: int \| None=None) -> str`](../../../cdm/workers/ingest_runner.py#L367)

## cdm/workers/maintenance.py

[Source](../../../cdm/workers/maintenance.py)

- class: [`QueueDepthProbe()`](../../../cdm/workers/maintenance.py#L26)
- function: [`QueueDepthProbe.__init__(self, app: Celery) -> None`](../../../cdm/workers/maintenance.py#L29)
- function: [`QueueDepthProbe.depth(self, queue: str) -> int \| None`](../../../cdm/workers/maintenance.py#L32)
- class: [`ActiveJobProbe()`](../../../cdm/workers/maintenance.py#L45)
- function: [`ActiveJobProbe.__init__(self, app: Celery, timeout_seconds: float=5.0) -> None`](../../../cdm/workers/maintenance.py#L48)
- function: [`ActiveJobProbe.job_ids(self) -> set[str]`](../../../cdm/workers/maintenance.py#L52)
- class: [`RecoveryResult(BaseModel)`](../../../cdm/workers/maintenance.py#L67)
- field: [`RecoveryResult.recovered: list[str]`](../../../cdm/workers/maintenance.py#L68)
- field: [`RecoveryResult.superseded: list[str] \| None`](../../../cdm/workers/maintenance.py#L69)
- field: [`RecoveryResult.skipped: str \| None`](../../../cdm/workers/maintenance.py#L70)
- class: [`JobRecoveryService()`](../../../cdm/workers/maintenance.py#L73)
- function: [`JobRecoveryService.__init__(self, store: JobStore, redis_client: Redis, dispatcher: JobDispatcher, probe: QueueDepthProbe, classifier: FailureClassifier, queues: QueueConfig, active_jobs: ActiveJobProbe) -> None`](../../../cdm/workers/maintenance.py#L114)
- function: [`JobRecoveryService.index_redispatch_budget(self) -> int`](../../../cdm/workers/maintenance.py#L132)
- function: [`JobRecoveryService.recover(self) -> RecoveryResult`](../../../cdm/workers/maintenance.py#L138)
- function: [`JobRecoveryService._may_resume(self, job: JobRow) -> bool`](../../../cdm/workers/maintenance.py#L160)
- function: [`JobRecoveryService._cancel_superseded(self, candidates: list[JobRow]) -> list[str]`](../../../cdm/workers/maintenance.py#L172)
- field: [`JobRecoveryService._cancel_superseded.superseded: list[str]`](../../../cdm/workers/maintenance.py#L174)
- function: [`JobRecoveryService._candidates(self) -> list[JobRow]`](../../../cdm/workers/maintenance.py#L184)
- function: [`JobRecoveryService._stale_active(self, now: datetime) -> list[JobRow]`](../../../cdm/workers/maintenance.py#L212)
- function: [`JobRecoveryService._failed_candidates(self) -> list[JobRow]`](../../../cdm/workers/maintenance.py#L223)
- function: [`JobRecoveryService._batched_package_ids(self) -> set[str]`](../../../cdm/workers/maintenance.py#L239)
- field: [`JobRecoveryService._batched_package_ids.ids: set[str]`](../../../cdm/workers/maintenance.py#L240)
- function: [`JobRecoveryService._requeue(self, candidates: list[JobRow]) -> list[str]`](../../../cdm/workers/maintenance.py#L248)
- field: [`JobRecoveryService._requeue.recovered: list[str]`](../../../cdm/workers/maintenance.py#L250)
- field: [`JobRecoveryService._requeue.seen: set[str]`](../../../cdm/workers/maintenance.py#L251)
- class: [`RetentionResult(BaseModel)`](../../../cdm/workers/maintenance.py#L278)
- field: [`RetentionResult.pruned_jobs: int`](../../../cdm/workers/maintenance.py#L279)
- field: [`RetentionResult.streams_deleted: int`](../../../cdm/workers/maintenance.py#L280)
- field: [`RetentionResult.archives_deleted: int`](../../../cdm/workers/maintenance.py#L281)
- field: [`RetentionResult.orphan_archives_deleted: int`](../../../cdm/workers/maintenance.py#L282)
- field: [`RetentionResult.orphan_bytes_freed: int`](../../../cdm/workers/maintenance.py#L283)
- field: [`RetentionResult.vacuumed: bool`](../../../cdm/workers/maintenance.py#L284)
- field: [`RetentionResult.protected: list[str]`](../../../cdm/workers/maintenance.py#L285)
- class: [`RetentionService()`](../../../cdm/workers/maintenance.py#L288)
- function: [`RetentionService.__init__(self, store: JobStore, redis_client: Redis, ledger: LedgerConfig, govinfo: GovInfoConfig, data_root: Path=Path('data')) -> None`](../../../cdm/workers/maintenance.py#L303)
- function: [`RetentionService.stream_source_job_id(cls, stream_name: str) -> str \| None`](../../../cdm/workers/maintenance.py#L318)
- function: [`RetentionService.run(self) -> RetentionResult`](../../../cdm/workers/maintenance.py#L326)
- function: [`RetentionService.release_streams(self) -> int`](../../../cdm/workers/maintenance.py#L354)
- function: [`RetentionService._protected_job_ids(self) -> set[str]`](../../../cdm/workers/maintenance.py#L369)
- field: [`RetentionService._protected_job_ids.protected: set[str]`](../../../cdm/workers/maintenance.py#L370)
- function: [`RetentionService._delete_streams(self, protected: set[str], pruned_ids: set[str]) -> int`](../../../cdm/workers/maintenance.py#L377)
- function: [`RetentionService._exists(self, job_id: str) -> bool`](../../../cdm/workers/maintenance.py#L405)
- function: [`RetentionService._delete_archives(self, pruned: list[PrunedJob]) -> int`](../../../cdm/workers/maintenance.py#L412)
- class: [`GovInfoRefreshScheduler()`](../../../cdm/workers/maintenance.py#L430)
- function: [`GovInfoRefreshScheduler.__init__(self, submitter: JobSubmitter, discovery: GovInfoDiscovery) -> None`](../../../cdm/workers/maintenance.py#L435)
- function: [`GovInfoRefreshScheduler.run(self, now: datetime) -> tuple[list[int], list[str]]`](../../../cdm/workers/maintenance.py#L443)
- field: [`GovInfoRefreshScheduler.run.queued: list[str]`](../../../cdm/workers/maintenance.py#L446)

## cdm/workers/operations.py

[Source](../../../cdm/workers/operations.py)

- class: [`OperationsContainer(Container)`](../../../cdm/workers/operations.py#L81)
- function: [`OperationsContainer.elastic_client(self) -> Elasticsearch`](../../../cdm/workers/operations.py#L85)
- function: [`OperationsContainer.analytics_cleanup(self) -> AnalyticsCleanup`](../../../cdm/workers/operations.py#L92)
- function: [`OperationsContainer.enqueue_analytics_cleanup(self, parent_job_id: str) -> None`](../../../cdm/workers/operations.py#L101)
- function: [`OperationsContainer.redis_client(self) -> Redis`](../../../cdm/workers/operations.py#L111)
- function: [`OperationsContainer.job_heartbeat(self) -> JobHeartbeat`](../../../cdm/workers/operations.py#L115)
- function: [`OperationsContainer.failure_classifier(self) -> FailureClassifier`](../../../cdm/workers/operations.py#L119)
- function: [`OperationsContainer.task_retrier(self) -> TaskRetrier`](../../../cdm/workers/operations.py#L123)
- function: [`OperationsContainer.govinfo_session(self) -> requests.Session`](../../../cdm/workers/operations.py#L127)
- function: [`OperationsContainer.govinfo_rate_limiter(self) -> TokenBucket`](../../../cdm/workers/operations.py#L131)
- function: [`OperationsContainer.congress_rate_limiter(self) -> TokenBucket`](../../../cdm/workers/operations.py#L135)
- function: [`OperationsContainer.bill_state_reader(self) -> IndexedBillStateReader`](../../../cdm/workers/operations.py#L142)
- function: [`OperationsContainer.changed_record_selector(self) -> ChangedRecordSelector`](../../../cdm/workers/operations.py#L146)
- function: [`OperationsContainer.record_library(self) -> RecordLibrary`](../../../cdm/workers/operations.py#L154)
- function: [`OperationsContainer.ingest_runner(self) -> IngestJobRunner`](../../../cdm/workers/operations.py#L158)
- function: [`OperationsContainer.govinfo_package_runner(self) -> GovInfoPackageRunner`](../../../cdm/workers/operations.py#L168)
- function: [`OperationsContainer.govinfo_batch_runner(self) -> GovInfoBatchRunner`](../../../cdm/workers/operations.py#L177)
- function: [`OperationsContainer.reconciliation_runner(self) -> ReconciliationRunner`](../../../cdm/workers/operations.py#L181)
- function: [`OperationsContainer.index_runner(self) -> IndexJobRunner`](../../../cdm/workers/operations.py#L185)
- function: [`OperationsContainer.vote_ingestor(self) -> VoteIngestor`](../../../cdm/workers/operations.py#L192)
- function: [`OperationsContainer.vote_refresh_runner(self) -> VoteRefreshRunner`](../../../cdm/workers/operations.py#L200)
- function: [`OperationsContainer.page_session(self) -> requests.Session`](../../../cdm/workers/operations.py#L204)
- function: [`OperationsContainer.bill_text_loader(self, submit: Callable[[IndexPayload], None]) -> BillTextLoader`](../../../cdm/workers/operations.py#L211)
- function: [`OperationsContainer.backup_destination(self) -> BackupDestination`](../../../cdm/workers/operations.py#L222)
- function: [`OperationsContainer.index_restorer(self) -> IndexRestorer`](../../../cdm/workers/operations.py#L228)
- function: [`OperationsContainer.backup_service(self) -> BackupService`](../../../cdm/workers/operations.py#L232)
- function: [`OperationsContainer.backup_jobs(self) -> BackupJobs`](../../../cdm/workers/operations.py#L247)
- function: [`OperationsContainer.backup_runner(self) -> BackupRunner`](../../../cdm/workers/operations.py#L251)
- function: [`OperationsContainer.source_refresh_scheduler(self) -> SourceRefreshScheduler`](../../../cdm/workers/operations.py#L255)
- function: [`OperationsContainer.queue_depth_probe(self) -> QueueDepthProbe`](../../../cdm/workers/operations.py#L270)
- function: [`OperationsContainer.active_job_probe(self) -> ActiveJobProbe`](../../../cdm/workers/operations.py#L274)
- function: [`OperationsContainer.recovery_service(self) -> JobRecoveryService`](../../../cdm/workers/operations.py#L278)
- function: [`OperationsContainer.retention_service(self) -> RetentionService`](../../../cdm/workers/operations.py#L286)
- function: [`OperationsContainer.govinfo_refresh_scheduler(self) -> GovInfoRefreshScheduler`](../../../cdm/workers/operations.py#L292)

## cdm/workers/planners.py

[Source](../../../cdm/workers/planners.py)

- function: [`_iso_utc(moment: datetime) -> str`](../../../cdm/workers/planners.py#L34)
- function: [`_parse_utc(value: str) -> datetime`](../../../cdm/workers/planners.py#L38)
- class: [`DailyIngestPlanner()`](../../../cdm/workers/planners.py#L43)
- function: [`DailyIngestPlanner.payloads(self, today: date) -> list[IngestPayload]`](../../../cdm/workers/planners.py#L52)
- function: [`DailyIngestPlanner._payload(self, resource: str, congress: int, today: date) -> IngestPayload`](../../../cdm/workers/planners.py#L66)
- class: [`VoteRefreshPlanner()`](../../../cdm/workers/planners.py#L82)
- function: [`VoteRefreshPlanner.payloads(self, today: date) -> list[VoteRefreshPayload]`](../../../cdm/workers/planners.py#L83)
- class: [`BillRepairPlanner()`](../../../cdm/workers/planners.py#L96)
- function: [`BillRepairPlanner.payload(self, congress: int, bill_ids: Sequence[str], requested_at: datetime) -> IngestPayload`](../../../cdm/workers/planners.py#L99)
- class: [`CoverageGapPlanner()`](../../../cdm/workers/planners.py#L123)
- function: [`CoverageGapPlanner.__init__(self, store: JobStore, ledger: LedgerConfig) -> None`](../../../cdm/workers/planners.py#L137)
- function: [`CoverageGapPlanner.holes(self, intervals: list[tuple[datetime, datetime]], lookback_start: datetime, current: datetime) -> list[tuple[datetime, datetime]]`](../../../cdm/workers/planners.py#L141)
- field: [`CoverageGapPlanner.holes.holes: list[tuple[datetime, datetime]]`](../../../cdm/workers/planners.py#L161)
- function: [`CoverageGapPlanner.chunk(self, start: datetime, end: datetime) -> list[tuple[datetime, datetime]]`](../../../cdm/workers/planners.py#L171)
- field: [`CoverageGapPlanner.chunk.chunks: list[tuple[datetime, datetime]]`](../../../cdm/workers/planners.py#L172)
- function: [`CoverageGapPlanner.payloads(self, now: datetime \| None=None) -> list[IngestPayload]`](../../../cdm/workers/planners.py#L179)
- field: [`CoverageGapPlanner.payloads.payloads: list[IngestPayload]`](../../../cdm/workers/planners.py#L184)
- function: [`CoverageGapPlanner._intervals(rows: list[CoverageRow]) -> list[tuple[datetime, datetime]]`](../../../cdm/workers/planners.py#L213)
- class: [`StaticRefreshPlanner()`](../../../cdm/workers/planners.py#L226)
- function: [`StaticRefreshPlanner.__init__(self, sources: SourceCatalog) -> None`](../../../cdm/workers/planners.py#L235)
- function: [`StaticRefreshPlanner.payloads(self, today: date, group: WeeklyGroup) -> list[IngestPayload]`](../../../cdm/workers/planners.py#L238)
- function: [`StaticRefreshPlanner._source_payloads(self, resource: Resource, week: str, today: date) -> list[IngestPayload]`](../../../cdm/workers/planners.py#L247)
- class: [`DetailBackfillPlanner()`](../../../cdm/workers/planners.py#L283)
- function: [`DetailBackfillPlanner.__init__(self, sources: SourceCatalog) -> None`](../../../cdm/workers/planners.py#L286)
- function: [`DetailBackfillPlanner.payloads(self, today: date) -> list[IngestPayload]`](../../../cdm/workers/planners.py#L289)
- class: [`UncheckedBillPlanner()`](../../../cdm/workers/planners.py#L315)
- function: [`UncheckedBillPlanner.__init__(self, bills: Callable[[], UncheckedBillReader]) -> None`](../../../cdm/workers/planners.py#L321)
- function: [`UncheckedBillPlanner.payloads(self, today: date) -> Iterator[IngestPayload]`](../../../cdm/workers/planners.py#L324)

## cdm/workers/results.py

[Source](../../../cdm/workers/results.py)

- class: [`JobResult(BaseModel)`](../../../cdm/workers/results.py#L15)
- field: [`JobResult.job_id: str \| None`](../../../cdm/workers/results.py#L20)
- field: [`JobResult.skipped: bool \| None`](../../../cdm/workers/results.py#L21)
- field: [`JobResult.status: str \| None`](../../../cdm/workers/results.py#L22)
- field: [`JobResult.cancelled: bool \| None`](../../../cdm/workers/results.py#L23)
- field: [`JobResult.deferred: bool \| None`](../../../cdm/workers/results.py#L24)
- field: [`JobResult.index_jobs: list[str] \| None`](../../../cdm/workers/results.py#L25)
- field: [`JobResult.resource: str \| None`](../../../cdm/workers/results.py#L26)
- field: [`JobResult.packages_dispatched: list[str] \| None`](../../../cdm/workers/results.py#L27)
- field: [`JobResult.batched_jobs: int \| None`](../../../cdm/workers/results.py#L28)
- field: [`JobResult.roll_calls: int \| None`](../../../cdm/workers/results.py#L29)
- class: [`RetryableTask(Protocol)`](../../../cdm/workers/results.py#L32)
- class: [`RetryableTask._Request(Protocol)`](../../../cdm/workers/results.py#L35)
- field: [`RetryableTask._Request.retries: int`](../../../cdm/workers/results.py#L36)
- field: [`RetryableTask.request: _Request`](../../../cdm/workers/results.py#L38)
- function: [`RetryableTask.retry(self, *, exc: BaseException, countdown: int, max_retries: int) -> BaseException`](../../../cdm/workers/results.py#L40)
- class: [`TaskRetrier()`](../../../cdm/workers/results.py#L49)
- function: [`TaskRetrier.__init__(self, store: JobStore, queues: QueueConfig, classifier: FailureClassifier) -> None`](../../../cdm/workers/results.py#L52)
- function: [`TaskRetrier.handle(self, task: RetryableTask, job_id: str, exc: Exception) -> NoReturn`](../../../cdm/workers/results.py#L62)
- class: [`SkippedClaim()`](../../../cdm/workers/results.py#L83)
- function: [`SkippedClaim.__init__(self, store: JobStore) -> None`](../../../cdm/workers/results.py#L86)
- function: [`SkippedClaim.result(self, job_id: str) -> JobResult`](../../../cdm/workers/results.py#L89)

## cdm/workers/runtime.py

[Source](../../../cdm/workers/runtime.py)

- class: [`WorkerContainer(OperationsContainer)`](../../../cdm/workers/runtime.py#L50)
- function: [`WorkerContainer.graph_repair_capture(self) -> GraphRepairCapture`](../../../cdm/workers/runtime.py#L54)
- function: [`WorkerContainer.graph_repair_rehearsal(self, url: str) -> GraphRepairRehearsal`](../../../cdm/workers/runtime.py#L57)
- function: [`WorkerContainer.graph_source_repair(self, staging_url: str \| None=None) -> LiveGraphRepair`](../../../cdm/workers/runtime.py#L60)
- function: [`WorkerContainer.voting_graph_promotion(self) -> VotingGraphPromotion`](../../../cdm/workers/runtime.py#L69)
- function: [`WorkerContainer.topic_training_job(self, options: TopicTrainingOptions, report: Callable[[AnalysisProgress], None]) -> TopicTrainingJob`](../../../cdm/workers/runtime.py#L72)
- function: [`WorkerContainer.graph_build_job(self, report: Callable[[AnalysisProgress], None]) -> GraphBuildJob`](../../../cdm/workers/runtime.py#L113)
- function: [`WorkerContainer.perspective_build_job(self, request: PerspectiveRequest, report: Callable[[AnalysisProgress], None]) -> PerspectiveBuildJob`](../../../cdm/workers/runtime.py#L124)
- function: [`WorkerContainer.topic_model_reader(self) -> TopicModelReader`](../../../cdm/workers/runtime.py#L136)
- function: [`WorkerContainer.metasubject_override_store(self) -> MetasubjectOverrideStore`](../../../cdm/workers/runtime.py#L144)
- function: [`WorkerContainer.metasubject_repository(self) -> MetasubjectRepository`](../../../cdm/workers/runtime.py#L150)
- function: [`WorkerContainer.congress_corpus_reader(self) -> CongressCorpusReader`](../../../cdm/workers/runtime.py#L158)
- function: [`WorkerContainer.boilerplate_learner(self) -> BoilerplateLearner`](../../../cdm/workers/runtime.py#L169)
- function: [`WorkerContainer.perspective_builder(self, *, use_llm: bool, lexicon: BoilerplateLexicon) -> PerspectiveBuilder`](../../../cdm/workers/runtime.py#L176)
- function: [`WorkerContainer.perspective_runner(self, *, use_llm: bool) -> PerspectiveRunner`](../../../cdm/workers/runtime.py#L191)
- function: [`WorkerContainer.analytics_runner(self) -> AnalyticsJobRunner`](../../../cdm/workers/runtime.py#L201)

## cdm/workers/source_refresh.py

[Source](../../../cdm/workers/source_refresh.py)

- class: [`_GroupProgress(BaseModel)`](../../../cdm/workers/source_refresh.py#L25)
- field: [`_GroupProgress.group: WeeklyGroup`](../../../cdm/workers/source_refresh.py#L28)
- field: [`_GroupProgress.payloads: list[IngestPayload]`](../../../cdm/workers/source_refresh.py#L29)
- field: [`_GroupProgress.statuses: list[JobStatus \| None]`](../../../cdm/workers/source_refresh.py#L30)
- field: [`_GroupProgress.last_started: str`](../../../cdm/workers/source_refresh.py#L31)
- function: [`_GroupProgress.settled(self) -> bool`](../../../cdm/workers/source_refresh.py#L37)
- function: [`_GroupProgress.active(self) -> bool`](../../../cdm/workers/source_refresh.py#L41)
- class: [`SourceRefreshScheduler()`](../../../cdm/workers/source_refresh.py#L45)
- function: [`SourceRefreshScheduler.__init__(self, store: JobStore, submitter: JobSubmitter, sources: SourceCatalog, daily: DailyIngestPlanner, gaps: CoverageGapPlanner, weekly: StaticRefreshPlanner, votes: VoteRefreshPlanner, older_details: DetailBackfillPlanner, unchecked_bills: UncheckedBillPlanner) -> None`](../../../cdm/workers/source_refresh.py#L50)
- function: [`SourceRefreshScheduler.submit_daily(self, today: date) -> list[str]`](../../../cdm/workers/source_refresh.py#L72)
- function: [`SourceRefreshScheduler.submit_gaps(self, now: datetime) -> list[str]`](../../../cdm/workers/source_refresh.py#L75)
- function: [`SourceRefreshScheduler.submit_votes(self, today: date) -> list[str]`](../../../cdm/workers/source_refresh.py#L83)
- function: [`SourceRefreshScheduler.submit_weekly_group(self, today: date) -> list[str]`](../../../cdm/workers/source_refresh.py#L89)
- function: [`SourceRefreshScheduler.submit_older_details(self, today: date) -> list[str]`](../../../cdm/workers/source_refresh.py#L106)
- function: [`SourceRefreshScheduler._progress(self, group: WeeklyGroup, today: date, history: RefreshHistory) -> _GroupProgress`](../../../cdm/workers/source_refresh.py#L120)
- function: [`SourceRefreshScheduler._submit(self, payload: IngestPayload) -> JobRow`](../../../cdm/workers/source_refresh.py#L142)

## cdm/workers/tasks.py

[Source](../../../cdm/workers/tasks.py)

- function: [`_container() -> OperationsContainer`](../../../cdm/workers/tasks.py#L30)
- function: [`warm_store(sender: WorkController \| None=None, **_: object) -> None`](../../../cdm/workers/tasks.py#L35)
- function: [`_execute(task: object, job_id: str, run: Callable[[str], JobResult], container: OperationsContainer \| None=None) -> JsonObject`](../../../cdm/workers/tasks.py#L58)
- function: [`_retry(task: object, job_id: str, exc: Exception, container: OperationsContainer \| None=None) -> NoReturn`](../../../cdm/workers/tasks.py#L70)
- function: [`run_ingest_job(self: object, job_id: str) -> JsonObject`](../../../cdm/workers/tasks.py#L85)
- function: [`run_analytics_cleanup(self: object, job_id: str) -> JsonObject`](../../../cdm/workers/tasks.py#L90)
- function: [`run_govinfo_bulk_job(self: object, job_id: str) -> JsonObject`](../../../cdm/workers/tasks.py#L96)
- function: [`run_govinfo_bulk_batch(self: object, batch_id: str) -> JsonObject`](../../../cdm/workers/tasks.py#L102)
- function: [`run_index_job(self: object, job_id: str) -> JsonObject`](../../../cdm/workers/tasks.py#L108)
- function: [`run_reconciliation_job(self: object, job_id: str) -> JsonObject`](../../../cdm/workers/tasks.py#L113)
- function: [`run_vote_refresh_job(self: object, job_id: str) -> JsonObject`](../../../cdm/workers/tasks.py#L119)
- function: [`run_backup_job(self: object, job_id: str) -> JsonObject`](../../../cdm/workers/tasks.py#L130)
- function: [`_queued(job_ids: list[str]) -> JsonObject`](../../../cdm/workers/tasks.py#L135)
- function: [`schedule_daily_ingest() -> JsonObject`](../../../cdm/workers/tasks.py#L140)
- function: [`schedule_coverage_gaps() -> JsonObject`](../../../cdm/workers/tasks.py#L147)
- function: [`schedule_static_refresh() -> JsonObject`](../../../cdm/workers/tasks.py#L154)
- function: [`schedule_vote_refresh() -> JsonObject`](../../../cdm/workers/tasks.py#L161)
- function: [`schedule_govinfo_refresh() -> JsonObject`](../../../cdm/workers/tasks.py#L168)
- function: [`schedule_analytics_rebuild() -> JsonObject`](../../../cdm/workers/tasks.py#L175)
- function: [`schedule_backup() -> JsonObject`](../../../cdm/workers/tasks.py#L188)
- function: [`schedule_detail_backfill() -> JsonObject`](../../../cdm/workers/tasks.py#L195)
- function: [`recover_failed_ingest_jobs() -> JsonObject`](../../../cdm/workers/tasks.py#L202)
- function: [`release_finished_streams() -> JsonObject`](../../../cdm/workers/tasks.py#L209)
- function: [`trim_logs() -> JsonObject`](../../../cdm/workers/tasks.py#L215)
- function: [`run_retention_maintenance() -> JsonObject`](../../../cdm/workers/tasks.py#L222)

## cdm/workers/vote_runner.py

[Source](../../../cdm/workers/vote_runner.py)

- class: [`VoteRefreshOutcome(StrEnum)`](../../../cdm/workers/vote_runner.py#L13)
- class: [`VoteRefreshRunner()`](../../../cdm/workers/vote_runner.py#L18)
- function: [`VoteRefreshRunner.__init__(self, store: JobStore, ingestor: VoteIngestor) -> None`](../../../cdm/workers/vote_runner.py#L19)
- function: [`VoteRefreshRunner.run(self, job_id: str) -> JobResult`](../../../cdm/workers/vote_runner.py#L23)
