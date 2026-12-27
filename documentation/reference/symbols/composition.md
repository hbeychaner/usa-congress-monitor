# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L55)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L62)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L66)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L70)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L74)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L78)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L82)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L86)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L95)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L99)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L102)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L119)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L125)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L133)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L139)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L147)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L155)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L159)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L167)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L171)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L175)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L179)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L185)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L189)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L198)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L204)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L208)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L212)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L218)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L227)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L231)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L241)
