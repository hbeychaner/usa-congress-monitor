# composition source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/__init__.py

[Source](../../../cdm/__init__.py)

No declarations in this module.


## cdm/container.py

[Source](../../../cdm/container.py)

- class: [`Container()`](../../../cdm/container.py#L70)
- function: [`Container.__init__(self, config: AppConfig) -> None`](../../../cdm/container.py#L77)
- function: [`Container.job_store(self) -> JobStore`](../../../cdm/container.py#L81)
- function: [`Container.job_dispatcher(self) -> JobDispatcher`](../../../cdm/container.py#L85)
- function: [`Container.job_submitter(self) -> JobSubmitter`](../../../cdm/container.py#L89)
- function: [`Container.analytics_jobs(self) -> AnalyticsJobs`](../../../cdm/container.py#L93)
- function: [`Container.elastic_client(self) -> Elasticsearch`](../../../cdm/container.py#L97)
- function: [`Container.bill_list_repair(self) -> BillListRepair`](../../../cdm/container.py#L101)
- function: [`Container.ollama_client(self) -> OllamaClient`](../../../cdm/container.py#L110)
- function: [`Container.topic_labeler(self) -> TopicLabeler`](../../../cdm/container.py#L114)
- function: [`Container.embedding_store(self, model: str \| None=None, *, index: str \| None=None) -> EmbeddingStore`](../../../cdm/container.py#L117)
- function: [`Container.topic_publications(self) -> TopicPublicationStore`](../../../cdm/container.py#L134)
- function: [`Container.retirement_reporter(self) -> RetirementReporter`](../../../cdm/container.py#L140)
- function: [`Container.perspective_repository(self) -> PerspectiveRepository`](../../../cdm/container.py#L148)
- function: [`Container.party_service(self) -> PartyService`](../../../cdm/container.py#L154)
- function: [`Container.similar_bill_service(self) -> SimilarBillService`](../../../cdm/container.py#L162)
- function: [`Container.committee_service(self) -> CommitteeService`](../../../cdm/container.py#L170)
- function: [`Container.bill_service(self) -> BillService`](../../../cdm/container.py#L174)
- function: [`Container.bill_vote_index(self) -> BillVoteIndex`](../../../cdm/container.py#L181)
- function: [`Container.bill_scope_resolver(self) -> BillScopeResolver`](../../../cdm/container.py#L185)
- function: [`Container.bill_search(self) -> BillSearch`](../../../cdm/container.py#L193)
- function: [`Container.bill_filter_compiler(self) -> BillFilterCompiler`](../../../cdm/container.py#L199)
- function: [`Container.bill_count_service(self) -> BillCountService`](../../../cdm/container.py#L203)
- function: [`Container.bill_finder(self) -> BillFinder`](../../../cdm/container.py#L214)
- function: [`Container.vote_service(self) -> VoteService`](../../../cdm/container.py#L221)
- function: [`Container.vote_breakdown_service(self) -> VoteBreakdownService`](../../../cdm/container.py#L225)
- function: [`Container.state_service(self) -> StateService`](../../../cdm/container.py#L229)
- function: [`Container.search_service(self) -> SearchService`](../../../cdm/container.py#L233)
- function: [`Container.subject_service(self) -> SubjectService`](../../../cdm/container.py#L240)
- function: [`Container.topic_service(self) -> TopicService`](../../../cdm/container.py#L244)
- function: [`Container.member_service(self) -> MemberService`](../../../cdm/container.py#L253)
- function: [`Container.jobs_engine(self) -> Engine`](../../../cdm/container.py#L259)
- function: [`Container.admin_service(self) -> AdminService`](../../../cdm/container.py#L263)
- function: [`Container.coverage_catalog(self) -> CoverageCatalog`](../../../cdm/container.py#L269)
- function: [`Container.coverage_service(self) -> CoverageService`](../../../cdm/container.py#L273)
- function: [`Container.source_freshness_service(self) -> SourceFreshnessService`](../../../cdm/container.py#L280)
- function: [`Container.backup_status_service(self) -> BackupStatusService`](../../../cdm/container.py#L286)
- function: [`Container.graph_service(self) -> GraphService`](../../../cdm/container.py#L292)
- function: [`Container.sponsored_bills(self) -> SponsoredBillReader`](../../../cdm/container.py#L301)
- function: [`Container.neighborhood_service(self) -> NeighborhoodService`](../../../cdm/container.py#L305)
- function: [`Container.relationship_service(self) -> RelationshipService`](../../../cdm/container.py#L315)
- function: [`Container.topic_neighborhood_service(self) -> TopicNeighborhoodService`](../../../cdm/container.py#L325)
