# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L72)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L79)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L83)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L87)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L91)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L95)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L99)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L103)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L112)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L116)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L119)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L136)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L142)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L150)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L156)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L164)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L172)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L176)
- function: [`Container.bill_export_service(self) -> BillExportService`](../../../cdm/container.py#L183)
- function: [`Container.bill_scan(self) -> BillScan`](../../../cdm/container.py#L190)
- function: [`Container.bill_vote_index(self) -> BillVoteIndex`](../../../cdm/container.py#L194)
- function: [`Container.bill_scope_resolver(self) -> BillScopeResolver`](../../../cdm/container.py#L198)
- function: [`Container.bill_search(self) -> BillSearch`](../../../cdm/container.py#L206)
- function: [`Container.bill_filter_compiler(self) -> BillFilterCompiler`](../../../cdm/container.py#L212)
- function: [`Container.bill_count_service(self) -> BillCountService`](../../../cdm/container.py#L216)
- function: [`Container.bill_finder(self) -> BillFinder`](../../../cdm/container.py#L227)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L234)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L238)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L242)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L246)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L253)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L257)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L266)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L272)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L276)
- function: [`Container.coverage_catalog(self) -> CoverageCatalog`](../../../cdm/container.py#L282)
- function: [`Container.coverage_service(self) -> CoverageService`](../../../cdm/container.py#L286)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L293)
- function: [`Container.backup_status_service(self) -> BackupStatusService`](../../../cdm/container.py#L299)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L305)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L314)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L318)
- function: [`Container.relationship_service(self) -> RelationshipService`](../../../cdm/container.py#L328)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L338)
