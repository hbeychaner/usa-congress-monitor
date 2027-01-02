# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L69)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L76)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L80)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L84)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L88)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L92)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L96)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L100)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L109)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L113)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L116)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L133)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L139)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L147)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L153)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L161)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L169)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L173)
- function: [`Container.bill_vote_index(self) -> BillVoteIndex`](../../../cdm/container.py#L180)
- function: [`Container.bill_scope_resolver(self) -> BillScopeResolver`](../../../cdm/container.py#L184)
- function: [`Container.bill_search(self) -> BillSearch`](../../../cdm/container.py#L192)
- function: [`Container.bill_finder(self) -> BillFinder`](../../../cdm/container.py#L200)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L207)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L211)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L215)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L219)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L226)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L230)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L239)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L245)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L249)
- function: [`Container.coverage_catalog(self) -> CoverageCatalog`](../../../cdm/container.py#L255)
- function: [`Container.coverage_service(self) -> CoverageService`](../../../cdm/container.py#L259)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L266)
- function: [`Container.backup_status_service(self) -> BackupStatusService`](../../../cdm/container.py#L272)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L278)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L287)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L291)
- function: [`Container.relationship_service(self) -> RelationshipService`](../../../cdm/container.py#L301)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L311)
