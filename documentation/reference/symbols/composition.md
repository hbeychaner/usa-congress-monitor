# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L78)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L85)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L89)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L93)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L97)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L101)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L105)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L109)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L118)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L122)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L125)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L142)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L148)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L156)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L162)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L170)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L178)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L182)
- function: [`Container.bill_export_service(self) -> BillExportService`](../../../cdm/container.py#L189)
- function: [`Container.bill_scan(self) -> BillScan`](../../../cdm/container.py#L196)
- function: [`Container.bill_vote_index(self) -> BillVoteIndex`](../../../cdm/container.py#L200)
- function: [`Container.bill_scope_resolver(self) -> BillScopeResolver`](../../../cdm/container.py#L204)
- function: [`Container.bill_search(self) -> BillSearch`](../../../cdm/container.py#L212)
- function: [`Container.bill_filter_compiler(self) -> BillFilterCompiler`](../../../cdm/container.py#L218)
- function: [`Container.bill_count_service(self) -> BillCountService`](../../../cdm/container.py#L222)
- function: [`Container.bill_chart_service(self) -> BillChartService`](../../../cdm/container.py#L230)
- function: [`Container.bill_aggregator(self) -> BillAggregator`](../../../cdm/container.py#L237)
- function: [`Container.filter_counters(self) -> FilterCounters`](../../../cdm/container.py#L241)
- function: [`Container.bill_finder(self) -> BillFinder`](../../../cdm/container.py#L250)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L257)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L261)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L265)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L269)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L276)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L280)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L289)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L295)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L299)
- function: [`Container.coverage_catalog(self) -> CoverageCatalog`](../../../cdm/container.py#L305)
- function: [`Container.coverage_service(self) -> CoverageService`](../../../cdm/container.py#L309)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L316)
- function: [`Container.backup_status_service(self) -> BackupStatusService`](../../../cdm/container.py#L322)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L328)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L337)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L341)
- function: [`Container.relationship_service(self) -> RelationshipService`](../../../cdm/container.py#L351)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L361)
