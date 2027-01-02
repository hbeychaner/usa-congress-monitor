# scripts source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## scripts/backups.py

[Source](../../../scripts/backups.py)

- class: [`BackupCommands()`](../../../scripts/backups.py#L25)
- function: [`BackupCommands.__init__(self, container: OperationsContainer) -> None`](../../../scripts/backups.py#L26)
- function: [`BackupCommands.list(self) -> None`](../../../scripts/backups.py#L29)
- function: [`BackupCommands.create(self) -> None`](../../../scripts/backups.py#L36)
- function: [`BackupCommands.verify(self, folder: str) -> None`](../../../scripts/backups.py#L42)
- function: [`BackupCommands.restore(self, folder: str, wanted: list[str], prefix: str) -> None`](../../../scripts/backups.py#L46)
- function: [`BackupCommands.download(self, folder: str, target: Path) -> None`](../../../scripts/backups.py#L65)
- function: [`BackupCommands._reader(self, folder: str) -> BackupReader`](../../../scripts/backups.py#L70)
- function: [`main() -> int`](../../../scripts/backups.py#L74)

## scripts/bootstrap_env.py

[Source](../../../scripts/bootstrap_env.py)

- class: [`Command(StrEnum)`](../../../scripts/bootstrap_env.py#L21)
- class: [`EnvFile()`](../../../scripts/bootstrap_env.py#L26)
- function: [`EnvFile.__init__(self, path: Path) -> None`](../../../scripts/bootstrap_env.py#L29)
- function: [`EnvFile.get(self, key: str) -> str`](../../../scripts/bootstrap_env.py#L33)
- function: [`EnvFile.set(self, key: str, value: str) -> None`](../../../scripts/bootstrap_env.py#L40)
- function: [`EnvFile.save(self) -> None`](../../../scripts/bootstrap_env.py#L47)
- class: [`EnvBootstrapper()`](../../../scripts/bootstrap_env.py#L51)
- function: [`EnvBootstrapper.init(self) -> None`](../../../scripts/bootstrap_env.py#L56)
- function: [`EnvBootstrapper.create_api_key(self) -> None`](../../../scripts/bootstrap_env.py#L68)
- function: [`main() -> int`](../../../scripts/bootstrap_env.py#L85)

## scripts/build_member_graph.py

[Source](../../../scripts/build_member_graph.py)

- function: [`main() -> None`](../../../scripts/build_member_graph.py#L11)

## scripts/build_perspectives.py

[Source](../../../scripts/build_perspectives.py)

- function: [`parse_args() -> PerspectiveRequest`](../../../scripts/build_perspectives.py#L12)
- function: [`main() -> None`](../../../scripts/build_perspectives.py#L32)

## scripts/check_stack_capacity.py

[Source](../../../scripts/check_stack_capacity.py)

- function: [`main() -> int`](../../../scripts/check_stack_capacity.py#L18)

## scripts/create_indices.py

[Source](../../../scripts/create_indices.py)

- function: [`_load_env_defaults() -> dict`](../../../scripts/create_indices.py#L63)
- function: [`_make_client(url: str, user: str, password: str, api_key: str \| None=None)`](../../../scripts/create_indices.py#L73)
- function: [`_print_status(rows: list[dict]) -> None`](../../../scripts/create_indices.py#L86)
- function: [`_print_audit(audit: dict) -> None`](../../../scripts/create_indices.py#L97)
- function: [`main() -> None`](../../../scripts/create_indices.py#L115)

## scripts/ensure_ollama.py

[Source](../../../scripts/ensure_ollama.py)

- class: [`OllamaCommand()`](../../../scripts/ensure_ollama.py#L18)
- function: [`OllamaCommand.run(self) -> None`](../../../scripts/ensure_ollama.py#L19)

## scripts/export_openapi.py

[Source](../../../scripts/export_openapi.py)

- class: [`OpenAPIExporter()`](../../../scripts/export_openapi.py#L10)
- function: [`OpenAPIExporter.__init__(self, application: FastAPI) -> None`](../../../scripts/export_openapi.py#L11)
- function: [`OpenAPIExporter.render(self) -> str`](../../../scripts/export_openapi.py#L14)
- function: [`main() -> None`](../../../scripts/export_openapi.py#L18)

## scripts/ingest_district_boundaries.py

[Source](../../../scripts/ingest_district_boundaries.py)

- function: [`main() -> None`](../../../scripts/ingest_district_boundaries.py#L36)

## scripts/ingest_votes.py

[Source](../../../scripts/ingest_votes.py)

- function: [`main() -> None`](../../../scripts/ingest_votes.py#L30)

## scripts/load_amendment_details.py

[Source](../../../scripts/load_amendment_details.py)

- function: [`main() -> None`](../../../scripts/load_amendment_details.py#L21)

## scripts/load_bill_text.py

[Source](../../../scripts/load_bill_text.py)

- class: [`IndexNow()`](../../../scripts/load_bill_text.py#L22)
- function: [`IndexNow.__init__(self, container: OperationsContainer, *, queue: bool) -> None`](../../../scripts/load_bill_text.py#L25)
- function: [`IndexNow.__call__(self, payload: IndexPayload) -> None`](../../../scripts/load_bill_text.py#L29)
- function: [`main() -> None`](../../../scripts/load_bill_text.py#L38)

## scripts/preview_analytics_retirement.py

[Source](../../../scripts/preview_analytics_retirement.py)

- function: [`main() -> None`](../../../scripts/preview_analytics_retirement.py#L19)

## scripts/promote_voting_graph.py

[Source](../../../scripts/promote_voting_graph.py)

- class: [`Operation(StrEnum)`](../../../scripts/promote_voting_graph.py#L13)
- class: [`Options(BaseModel)`](../../../scripts/promote_voting_graph.py#L20)
- field: [`Options.operation: Operation`](../../../scripts/promote_voting_graph.py#L21)
- field: [`Options.bundle: Path`](../../../scripts/promote_voting_graph.py#L22)
- field: [`Options.repair_evidence: Path`](../../../scripts/promote_voting_graph.py#L23)
- field: [`Options.output: Path`](../../../scripts/promote_voting_graph.py#L24)
- field: [`Options.candidate: Path \| None`](../../../scripts/promote_voting_graph.py#L25)
- field: [`Options.browser_report: Path \| None`](../../../scripts/promote_voting_graph.py#L26)
- class: [`VotingPromotionCommand()`](../../../scripts/promote_voting_graph.py#L29)
- function: [`VotingPromotionCommand.run(self) -> None`](../../../scripts/promote_voting_graph.py#L30)

## scripts/queue_full_ingest.py

[Source](../../../scripts/queue_full_ingest.py)

- function: [`_date(value: str) -> date`](../../../scripts/queue_full_ingest.py#L25)
- function: [`parse_args() -> argparse.Namespace`](../../../scripts/queue_full_ingest.py#L29)
- function: [`_config(args: argparse.Namespace) -> FullIngestConfig`](../../../scripts/queue_full_ingest.py#L62)
- function: [`_print_job(job: FullIngestJob) -> None`](../../../scripts/queue_full_ingest.py#L77)
- function: [`main() -> None`](../../../scripts/queue_full_ingest.py#L81)

## scripts/queue_govinfo_bulk.py

[Source](../../../scripts/queue_govinfo_bulk.py)

- function: [`main() -> None`](../../../scripts/queue_govinfo_bulk.py#L20)

## scripts/reconcile_govinfo_bulk.py

[Source](../../../scripts/reconcile_govinfo_bulk.py)

- function: [`main() -> None`](../../../scripts/reconcile_govinfo_bulk.py#L14)

## scripts/refresh_long_lemmas.py

[Source](../../../scripts/refresh_long_lemmas.py)

- function: [`main() -> None`](../../../scripts/refresh_long_lemmas.py#L22)

## scripts/remove_print_marks.py

[Source](../../../scripts/remove_print_marks.py)

- function: [`main() -> None`](../../../scripts/remove_print_marks.py#L22)

## scripts/repair_amendment_links.py

[Source](../../../scripts/repair_amendment_links.py)

- function: [`main() -> None`](../../../scripts/repair_amendment_links.py#L19)

## scripts/repair_bill_lists.py

[Source](../../../scripts/repair_bill_lists.py)

- function: [`main() -> None`](../../../scripts/repair_bill_lists.py#L22)

## scripts/repair_bills.py

[Source](../../../scripts/repair_bills.py)

- class: [`BillReference()`](../../../scripts/repair_bills.py#L20)
- function: [`BillReference.canonical_id(cls, congress: int, name: str) -> str`](../../../scripts/repair_bills.py#L26)
- function: [`main() -> None`](../../../scripts/repair_bills.py#L33)

## scripts/repair_graph_sources.py

[Source](../../../scripts/repair_graph_sources.py)

- class: [`Operation(StrEnum)`](../../../scripts/repair_graph_sources.py#L13)
- class: [`Options(BaseModel)`](../../../scripts/repair_graph_sources.py#L19)
- field: [`Options.operation: Operation`](../../../scripts/repair_graph_sources.py#L20)
- field: [`Options.bundle: Path`](../../../scripts/repair_graph_sources.py#L21)
- field: [`Options.evidence: Path`](../../../scripts/repair_graph_sources.py#L22)
- field: [`Options.rehearsal: Path \| None`](../../../scripts/repair_graph_sources.py#L23)
- field: [`Options.staging_url: str \| None`](../../../scripts/repair_graph_sources.py#L24)
- class: [`SourceRepairCommand()`](../../../scripts/repair_graph_sources.py#L27)
- function: [`SourceRepairCommand.run(self) -> None`](../../../scripts/repair_graph_sources.py#L28)

## scripts/report_coverage.py

[Source](../../../scripts/report_coverage.py)

- class: [`CoverageTable()`](../../../scripts/report_coverage.py#L22)
- function: [`CoverageTable.__init__(self, congress: int \| None) -> None`](../../../scripts/report_coverage.py#L27)
- function: [`CoverageTable.render(self, item: IndexCoverage) -> str`](../../../scripts/report_coverage.py#L30)
- function: [`CoverageTable._row(field: FieldCoverage) -> str`](../../../scripts/report_coverage.py#L52)
- function: [`main() -> None`](../../../scripts/report_coverage.py#L59)

## scripts/report_govinfo_coverage.py

[Source](../../../scripts/report_govinfo_coverage.py)

- function: [`main() -> None`](../../../scripts/report_govinfo_coverage.py#L19)

## scripts/set_metasubject_override.py

[Source](../../../scripts/set_metasubject_override.py)

- function: [`main() -> None`](../../../scripts/set_metasubject_override.py#L15)

## scripts/stage_graph_repair.py

[Source](../../../scripts/stage_graph_repair.py)

- class: [`Operation(StrEnum)`](../../../scripts/stage_graph_repair.py#L14)
- class: [`Options(BaseModel)`](../../../scripts/stage_graph_repair.py#L20)
- field: [`Options.operation: Operation`](../../../scripts/stage_graph_repair.py#L21)
- field: [`Options.bundle: Path`](../../../scripts/stage_graph_repair.py#L22)
- field: [`Options.output: Path \| None`](../../../scripts/stage_graph_repair.py#L23)
- field: [`Options.staging_url: str \| None`](../../../scripts/stage_graph_repair.py#L24)
- class: [`GraphRepairCommand()`](../../../scripts/stage_graph_repair.py#L27)
- function: [`GraphRepairCommand.run(self) -> None`](../../../scripts/stage_graph_repair.py#L28)

## scripts/submit_ingest.py

[Source](../../../scripts/submit_ingest.py)

- function: [`parse_args() -> argparse.Namespace`](../../../scripts/submit_ingest.py#L16)
- function: [`main() -> None`](../../../scripts/submit_ingest.py#L55)

## scripts/train_topic_model.py

[Source](../../../scripts/train_topic_model.py)

- function: [`parse_args(argv: Sequence[str] \| None=None) -> TopicTrainingOptions`](../../../scripts/train_topic_model.py#L22)
- function: [`main() -> None`](../../../scripts/train_topic_model.py#L48)
