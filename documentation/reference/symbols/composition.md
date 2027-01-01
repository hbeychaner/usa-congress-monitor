# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L67)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L74)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L78)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L82)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L86)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L90)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L94)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L98)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L107)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L111)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L114)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L131)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L137)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L145)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L151)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L159)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L167)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L171)
- function: [`Container.bill_finder(self) -> BillFinder`](../../../cdm/container.py#L180)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L187)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L191)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L195)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L199)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L206)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L210)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L219)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L225)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L229)
- function: [`Container.coverage_catalog(self) -> CoverageCatalog`](../../../cdm/container.py#L235)
- function: [`Container.coverage_service(self) -> CoverageService`](../../../cdm/container.py#L239)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L246)
- function: [`Container.backup_status_service(self) -> BackupStatusService`](../../../cdm/container.py#L252)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L258)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L267)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L271)
- function: [`Container.relationship_service(self) -> RelationshipService`](../../../cdm/container.py#L281)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L297)
