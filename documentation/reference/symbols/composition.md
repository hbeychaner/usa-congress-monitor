# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L58)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L65)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L69)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L73)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L77)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L81)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L85)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L89)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L98)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L102)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L105)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L122)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L128)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L136)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L142)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L150)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L158)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L162)
- function: [`Container.bill_finder(self) -> BillFinder`](../../../cdm/container.py#L171)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L178)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L182)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L186)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L190)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L197)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L201)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L210)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L216)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L220)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L224)
- function: [`Container.backup_status_service(self) -> BackupStatusService`](../../../cdm/container.py#L230)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L236)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L245)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L249)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L259)
