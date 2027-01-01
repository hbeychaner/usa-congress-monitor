# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L56)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L63)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L67)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L71)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L75)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L79)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L83)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L87)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L96)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L100)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L103)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L120)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L126)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L134)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L140)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L148)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L156)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L160)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L168)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L172)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L176)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L180)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L186)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L190)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L199)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L205)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L209)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L213)
- function: [`Container.backup_status_service(self) -> BackupStatusService`](../../../cdm/container.py#L219)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L225)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L234)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L238)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L248)
