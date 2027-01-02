# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L71)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L78)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L82)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L86)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L90)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L94)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L98)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L102)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L111)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L115)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L118)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L135)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L141)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L149)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L155)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L163)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L171)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L175)
- function: [`Container.bill_scan(self) -> BillScan`](../../../cdm/container.py#L182)
- function: [`Container.bill_vote_index(self) -> BillVoteIndex`](../../../cdm/container.py#L186)
- function: [`Container.bill_scope_resolver(self) -> BillScopeResolver`](../../../cdm/container.py#L190)
- function: [`Container.bill_search(self) -> BillSearch`](../../../cdm/container.py#L198)
- function: [`Container.bill_filter_compiler(self) -> BillFilterCompiler`](../../../cdm/container.py#L204)
- function: [`Container.bill_count_service(self) -> BillCountService`](../../../cdm/container.py#L208)
- function: [`Container.bill_finder(self) -> BillFinder`](../../../cdm/container.py#L219)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L226)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L230)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L234)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L238)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L245)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L249)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L258)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L264)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L268)
- function: [`Container.coverage_catalog(self) -> CoverageCatalog`](../../../cdm/container.py#L274)
- function: [`Container.coverage_service(self) -> CoverageService`](../../../cdm/container.py#L278)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L285)
- function: [`Container.backup_status_service(self) -> BackupStatusService`](../../../cdm/container.py#L291)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L297)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L306)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L310)
- function: [`Container.relationship_service(self) -> RelationshipService`](../../../cdm/container.py#L320)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L330)
