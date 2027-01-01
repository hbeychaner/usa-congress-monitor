# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L61)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L68)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L72)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L76)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L80)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L84)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L88)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L92)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L101)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L105)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L108)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L125)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L131)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L139)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L145)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L153)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L161)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L165)
- function: [`Container.bill_finder(self) -> BillFinder`](../../../cdm/container.py#L174)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L181)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L185)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L189)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L193)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L200)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L204)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L213)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L219)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L223)
- function: [`Container.coverage_catalog(self) -> CoverageCatalog`](../../../cdm/container.py#L229)
- function: [`Container.coverage_service(self) -> CoverageService`](../../../cdm/container.py#L233)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L240)
- function: [`Container.backup_status_service(self) -> BackupStatusService`](../../../cdm/container.py#L246)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L252)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L261)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L265)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L275)
