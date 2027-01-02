# backend source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/backend/__init__.py

[Source](../../../cdm/backend/__init__.py)

No declarations in this module.


## cdm/backend/api/__init__.py

[Source](../../../cdm/backend/api/__init__.py)

No declarations in this module.


## cdm/backend/api/router.py

[Source](../../../cdm/backend/api/router.py)

No declarations in this module.


## cdm/backend/api/routes/__init__.py

[Source](../../../cdm/backend/api/routes/__init__.py)

No declarations in this module.


## cdm/backend/api/routes/admin.py

[Source](../../../cdm/backend/api/routes/admin.py)

- function: [`_start(jobs: AnalyticsJobs, request: AnalysisRequest, schema: type[Status]) -> Status`](../../../cdm/backend/api/routes/admin.py#L36)
- function: [`cancel_analytics(job_id: str, jobs: AnalyticsJobsDep) -> AnalysisSubmission`](../../../cdm/backend/api/routes/admin.py#L49)
- function: [`topic_training_status(jobs: AnalyticsJobsDep) -> TopicTrainingStatus`](../../../cdm/backend/api/routes/admin.py#L59)
- function: [`topic_training_start(jobs: AnalyticsJobsDep) -> TopicTrainingStatus`](../../../cdm/backend/api/routes/admin.py#L64)
- function: [`member_graph_status(jobs: AnalyticsJobsDep) -> GraphBuildStatus`](../../../cdm/backend/api/routes/admin.py#L69)
- function: [`member_graph_build(jobs: AnalyticsJobsDep) -> GraphBuildStatus`](../../../cdm/backend/api/routes/admin.py#L74)
- function: [`perspectives_status(jobs: AnalyticsJobsDep) -> GraphBuildStatus`](../../../cdm/backend/api/routes/admin.py#L79)
- function: [`perspectives_build(jobs: AnalyticsJobsDep) -> GraphBuildStatus`](../../../cdm/backend/api/routes/admin.py#L84)
- function: [`ingest_progress(service: AdminServiceDep) -> IngestProgressResponse`](../../../cdm/backend/api/routes/admin.py#L89)
- function: [`ingest_snapshot(service: AdminServiceDep) -> AdminIngestSnapshot`](../../../cdm/backend/api/routes/admin.py#L94)
- function: [`system_status(service: AdminServiceDep) -> SystemStatusResponse`](../../../cdm/backend/api/routes/admin.py#L99)
- function: [`source_freshness(service: SourceFreshnessServiceDep) -> SourceFreshnessResponse`](../../../cdm/backend/api/routes/admin.py#L104)
- function: [`backup_status(service: BackupStatusServiceDep) -> BackupStatusResponse`](../../../cdm/backend/api/routes/admin.py#L109)
- function: [`data_coverage(service: CoverageServiceDep) -> DataCoverageResponse`](../../../cdm/backend/api/routes/admin.py#L114)

## cdm/backend/api/routes/bills.py

[Source](../../../cdm/backend/api/routes/bills.py)

- function: [`recent_bills(service: BillServiceDep, query: Annotated[BillListQuery, Query()]) -> BillsResponse`](../../../cdm/backend/api/routes/bills.py#L33)
- function: [`scan_bills(service: BillServiceDep, query: Annotated[BillScanQuery, Query()]) -> BillScanResponse`](../../../cdm/backend/api/routes/bills.py#L43)
- function: [`export_bills(service: BillExportServiceDep, query: Annotated[BillExportQuery, Query()]) -> FileStream`](../../../cdm/backend/api/routes/bills.py#L54)
- function: [`bill_counts(service: BillCountServiceDep, query: Annotated[BillCountsQuery, Query()]) -> BillCountsResponse`](../../../cdm/backend/api/routes/bills.py#L63)
- function: [`bill_chart(service: BillChartServiceDep, query: Annotated[BillChartQuery, Query()]) -> BillChartResponse`](../../../cdm/backend/api/routes/bills.py#L71)
- function: [`bill_detail(bill_id: str, service: BillServiceDep) -> BillDetailResponse`](../../../cdm/backend/api/routes/bills.py#L83)
- function: [`bill_votes(bill_id: str, service: VoteServiceDep) -> BillVotesResponse`](../../../cdm/backend/api/routes/bills.py#L88)
- function: [`bill_topics(bill_id: str, service: TopicServiceDep) -> BillTopicsResponse`](../../../cdm/backend/api/routes/bills.py#L93)
- function: [`similar_bills(bill_id: str, service: SimilarBillServiceDep, limit: int=Query(default=10, ge=1, le=50)) -> SimilarBillsResponse`](../../../cdm/backend/api/routes/bills.py#L98)

## cdm/backend/api/routes/committees.py

[Source](../../../cdm/backend/api/routes/committees.py)

- function: [`committee_detail(system_code: str, service: CommitteeServiceDep, limit: int=Query(default=50, ge=10, le=100), page: int=Query(default=1, ge=1)) -> CommitteeDetailResponse`](../../../cdm/backend/api/routes/committees.py#L10)

## cdm/backend/api/routes/graph.py

[Source](../../../cdm/backend/api/routes/graph.py)

- function: [`neighborhood(service: NeighborhoodServiceDep, member: Annotated[list[str], Query(min_length=1, max_length=5)], collaboration_weight: float=Query(default=1.0, ge=0, le=1), voting_weight: float=Query(default=0.6, ge=0, le=1), topic_weight: float=Query(default=0.3, ge=0, le=1), congress: int \| None=Query(default=None, ge=1), limit: int=Query(default=15, ge=1, le=50), party: Annotated[list[PartyGroup] \| None, Query()]=None, chamber: Chamber \| None=None, include_topics: bool=False, topics_per_member: int=Query(default=3, ge=1, le=8), include_subjects: bool=False, subjects_per_member: int=Query(default=3, ge=1, le=8), include_metasubjects: bool=False, metasubjects_per_member: int=Query(default=3, ge=1, le=8)) -> NeighborhoodResponse`](../../../cdm/backend/api/routes/graph.py#L17)
- function: [`topic_neighborhood(service: TopicNeighborhoodServiceDep, kind: CenterKind, key: str, collaboration_weight: float=Query(default=1.0, ge=0, le=1), voting_weight: float=Query(default=0.6, ge=0, le=1), topic_weight: float=Query(default=0.3, ge=0, le=1), congress: int \| None=Query(default=None, ge=1), limit: int=Query(default=15, ge=1, le=50), party: Annotated[list[PartyGroup] \| None, Query()]=None, chamber: Chamber \| None=None) -> NeighborhoodResponse`](../../../cdm/backend/api/routes/graph.py#L57)

## cdm/backend/api/routes/members.py

[Source](../../../cdm/backend/api/routes/members.py)

- function: [`get_members(service: MemberServiceDep, query: str \| None=Query(default=None, max_length=200), state: str \| None=Query(default=None, max_length=200), chamber: str \| None=Query(default=None, max_length=200), party: str \| None=Query(default=None, max_length=200), page: int=Query(default=1, ge=1), limit: int=Query(default=50, ge=10, le=100)) -> MembersResponse`](../../../cdm/backend/api/routes/members.py#L26)
- function: [`get_member(bioguide_id: str, service: MemberServiceDep) -> MemberProfileResponse`](../../../cdm/backend/api/routes/members.py#L43)
- function: [`get_member_activity(bioguide_id: str, service: MemberServiceDep, types: str \| None=Query(default=None, max_length=200, description='Comma-separated document types: bill,amendment'), page: int=Query(default=1, ge=1), limit: int=Query(default=25, ge=5, le=100)) -> MemberActivityResponse`](../../../cdm/backend/api/routes/members.py#L48)
- function: [`member_topics(bioguide_id: str, service: TopicServiceDep) -> MemberTopicsResponse`](../../../cdm/backend/api/routes/members.py#L63)
- function: [`similar_members(bioguide_id: str, graph: GraphServiceDep, signal: Annotated[Signal, Query()]=Signal.COLLABORATION, congress: int \| None=Query(default=None, ge=1), limit: int=Query(default=10, ge=1, le=50)) -> SimilarMembersResponse`](../../../cdm/backend/api/routes/members.py#L68)
- function: [`member_ties(bioguide_id: str, other_id: str, service: MemberTieServiceDep, tie: Annotated[MemberTie, Query()], page: int=Query(default=1, ge=1), limit: int=Query(default=25, ge=1, le=100)) -> MemberTieResponse`](../../../cdm/backend/api/routes/members.py#L83)

## cdm/backend/api/routes/parties.py

[Source](../../../cdm/backend/api/routes/parties.py)

- function: [`parties(service: PartyServiceDep, congress: int \| None=None) -> PartiesResponse`](../../../cdm/backend/api/routes/parties.py#L10)
- function: [`party_topic(topic_id: int, congress: int, service: PartyServiceDep) -> PartyTopicResponse`](../../../cdm/backend/api/routes/parties.py#L15)

## cdm/backend/api/routes/relationships.py

[Source](../../../cdm/backend/api/routes/relationships.py)

- class: [`RankQuery(RelationshipQuery)`](../../../cdm/backend/api/routes/relationships.py#L24)
- field: [`RankQuery.party: set[PartyGroup]`](../../../cdm/backend/api/routes/relationships.py#L25)
- field: [`RankQuery.limit: int`](../../../cdm/backend/api/routes/relationships.py#L26)
- class: [`RecordsQuery(RelationshipQuery)`](../../../cdm/backend/api/routes/relationships.py#L29)
- field: [`RecordsQuery.page: int`](../../../cdm/backend/api/routes/relationships.py#L30)
- field: [`RecordsQuery.limit: int`](../../../cdm/backend/api/routes/relationships.py#L31)
- class: [`SponsorRankQuery(RankQuery)`](../../../cdm/backend/api/routes/relationships.py#L34)
- field: [`SponsorRankQuery.ranked_by: SponsorRole`](../../../cdm/backend/api/routes/relationships.py#L35)
- class: [`VoterRankQuery(RankQuery)`](../../../cdm/backend/api/routes/relationships.py#L38)
- field: [`VoterRankQuery.ranked_by: VotePosition`](../../../cdm/backend/api/routes/relationships.py#L39)
- field: [`VoterRankQuery.vote_class: VoteClass`](../../../cdm/backend/api/routes/relationships.py#L40)
- class: [`SponsorRecordsQuery(RecordsQuery)`](../../../cdm/backend/api/routes/relationships.py#L43)
- field: [`SponsorRecordsQuery.role: SponsorRole`](../../../cdm/backend/api/routes/relationships.py#L44)
- class: [`VoterRecordsQuery(RecordsQuery)`](../../../cdm/backend/api/routes/relationships.py#L47)
- field: [`VoterRecordsQuery.role: VotePosition`](../../../cdm/backend/api/routes/relationships.py#L48)
- field: [`VoterRecordsQuery.vote_class: VoteClass`](../../../cdm/backend/api/routes/relationships.py#L49)
- function: [`sponsors(service: RelationshipServiceDep, query: Annotated[SponsorRankQuery, Query()]) -> RankedMembersResponse`](../../../cdm/backend/api/routes/relationships.py#L53)
- function: [`voters(service: RelationshipServiceDep, query: Annotated[VoterRankQuery, Query()]) -> RankedMembersResponse`](../../../cdm/backend/api/routes/relationships.py#L64)
- function: [`amenders(service: RelationshipServiceDep, query: Annotated[RankQuery, Query()]) -> RankedMembersResponse`](../../../cdm/backend/api/routes/relationships.py#L75)
- function: [`sponsored_records(bioguide_id: str, service: RelationshipServiceDep, query: Annotated[SponsorRecordsQuery, Query()]) -> RelationshipRecordsResponse`](../../../cdm/backend/api/routes/relationships.py#L85)
- function: [`voted_records(bioguide_id: str, service: RelationshipServiceDep, query: Annotated[VoterRecordsQuery, Query()]) -> RelationshipRecordsResponse`](../../../cdm/backend/api/routes/relationships.py#L98)
- function: [`amended_records(bioguide_id: str, service: RelationshipServiceDep, query: Annotated[RecordsQuery, Query()]) -> RelationshipRecordsResponse`](../../../cdm/backend/api/routes/relationships.py#L111)

## cdm/backend/api/routes/search.py

[Source](../../../cdm/backend/api/routes/search.py)

- function: [`search(service: SearchServiceDep, query: Annotated[SearchQuery, Query()]) -> SearchResponse`](../../../cdm/backend/api/routes/search.py#L13)

## cdm/backend/api/routes/states.py

[Source](../../../cdm/backend/api/routes/states.py)

- function: [`get_states(service: StateServiceDep) -> list[StateSummary]`](../../../cdm/backend/api/routes/states.py#L14)
- function: [`get_timeline(state_code: str, service: StateServiceDep, from_congress: int \| None=Query(default=None), to_congress: int \| None=Query(default=None)) -> StateTimelineResponse`](../../../cdm/backend/api/routes/states.py#L19)
- function: [`get_districts(state_code: str, service: StateServiceDep) -> DistrictFeatureCollection`](../../../cdm/backend/api/routes/states.py#L29)

## cdm/backend/api/routes/subjects.py

[Source](../../../cdm/backend/api/routes/subjects.py)

- function: [`subjects_list(service: SubjectServiceDep, congress: int \| None=Query(default=None, ge=1, le=200), size: int=Query(default=100, ge=10, le=500)) -> SubjectsResponse`](../../../cdm/backend/api/routes/subjects.py#L10)
- function: [`policy_area_trends(service: SubjectServiceDep, size: int=Query(default=10, ge=1, le=32), start_year: int \| None=Query(default=None, ge=1900, le=2100)) -> PolicyAreaTrendsResponse`](../../../cdm/backend/api/routes/subjects.py#L19)

## cdm/backend/api/routes/topics.py

[Source](../../../cdm/backend/api/routes/topics.py)

- function: [`topics_list(service: TopicServiceDep) -> TopicsResponse`](../../../cdm/backend/api/routes/topics.py#L17)
- function: [`topic_trends(service: TopicServiceDep, size: int=8) -> TopicTrendsResponse`](../../../cdm/backend/api/routes/topics.py#L22)
- function: [`metasubjects_list(service: TopicServiceDep) -> MetasubjectsResponse`](../../../cdm/backend/api/routes/topics.py#L27)
- function: [`metasubject_trends(service: TopicServiceDep) -> MetasubjectTrendsResponse`](../../../cdm/backend/api/routes/topics.py#L32)
- function: [`metasubject_detail(metasubject_id: int, service: TopicServiceDep) -> MetasubjectDetailResponse`](../../../cdm/backend/api/routes/topics.py#L37)
- function: [`topic_detail(topic_id: int, service: TopicServiceDep, bills: int=20) -> TopicDetailResponse`](../../../cdm/backend/api/routes/topics.py#L47)

## cdm/backend/api/routes/votes.py

[Source](../../../cdm/backend/api/routes/votes.py)

- function: [`recent_votes(service: VoteServiceDep, limit: Annotated[int, Query(ge=1, le=50)]=10) -> RecentVotesResponse`](../../../cdm/backend/api/routes/votes.py#L12)
- function: [`vote_breakdown(vote_id: str, service: VoteBreakdownServiceDep) -> VoteBreakdownResponse`](../../../cdm/backend/api/routes/votes.py#L20)

## cdm/backend/app.py

[Source](../../../cdm/backend/app.py)

- function: [`health() -> HealthResponse`](../../../cdm/backend/app.py#L54)
- function: [`readiness(container: ContainerDep) -> ReadinessResponse`](../../../cdm/backend/app.py#L59)

## cdm/backend/dependencies.py

[Source](../../../cdm/backend/dependencies.py)

- function: [`get_container() -> Container`](../../../cdm/backend/dependencies.py#L39)
- function: [`get_analytics_jobs(container: ContainerDep) -> AnalyticsJobs`](../../../cdm/backend/dependencies.py#L46)
- function: [`get_similar_bill_service(container: ContainerDep) -> SimilarBillService`](../../../cdm/backend/dependencies.py#L53)
- function: [`get_committee_service(container: ContainerDep) -> CommitteeService`](../../../cdm/backend/dependencies.py#L57)
- function: [`get_bill_count_service(container: ContainerDep) -> BillCountService`](../../../cdm/backend/dependencies.py#L61)
- function: [`get_bill_chart_service(container: ContainerDep) -> BillChartService`](../../../cdm/backend/dependencies.py#L65)
- function: [`get_bill_export_service(container: ContainerDep) -> BillExportService`](../../../cdm/backend/dependencies.py#L69)
- function: [`get_member_tie_service(container: ContainerDep) -> MemberTieService`](../../../cdm/backend/dependencies.py#L73)
- function: [`get_bill_service(container: ContainerDep) -> BillService`](../../../cdm/backend/dependencies.py#L77)
- function: [`get_vote_service(container: ContainerDep) -> VoteService`](../../../cdm/backend/dependencies.py#L81)
- function: [`get_vote_breakdown_service(container: ContainerDep) -> VoteBreakdownService`](../../../cdm/backend/dependencies.py#L85)
- function: [`get_state_service(container: ContainerDep) -> StateService`](../../../cdm/backend/dependencies.py#L89)
- function: [`get_search_service(container: ContainerDep) -> SearchService`](../../../cdm/backend/dependencies.py#L93)
- function: [`get_subject_service(container: ContainerDep) -> SubjectService`](../../../cdm/backend/dependencies.py#L97)
- function: [`get_admin_service(container: ContainerDep) -> AdminService`](../../../cdm/backend/dependencies.py#L101)
- function: [`get_source_freshness_service(container: ContainerDep) -> SourceFreshnessService`](../../../cdm/backend/dependencies.py#L105)
- function: [`get_coverage_service(container: ContainerDep) -> CoverageService`](../../../cdm/backend/dependencies.py#L109)
- function: [`get_backup_status_service(container: ContainerDep) -> BackupStatusService`](../../../cdm/backend/dependencies.py#L113)
- function: [`get_topic_service(container: ContainerDep) -> TopicService`](../../../cdm/backend/dependencies.py#L117)
- function: [`get_member_service(container: ContainerDep) -> MemberService`](../../../cdm/backend/dependencies.py#L121)
- function: [`get_graph_service(container: ContainerDep) -> GraphService`](../../../cdm/backend/dependencies.py#L125)
- function: [`get_neighborhood_service(container: ContainerDep) -> NeighborhoodService`](../../../cdm/backend/dependencies.py#L129)
- function: [`get_topic_neighborhood_service(container: ContainerDep) -> TopicNeighborhoodService`](../../../cdm/backend/dependencies.py#L133)
- function: [`get_party_service(container: ContainerDep) -> PartyService`](../../../cdm/backend/dependencies.py#L137)
- function: [`get_relationship_service(container: ContainerDep) -> RelationshipService`](../../../cdm/backend/dependencies.py#L141)

## cdm/backend/errors.py

[Source](../../../cdm/backend/errors.py)

- class: [`EntityNotFoundError(ValueError)`](../../../cdm/backend/errors.py#L17)
- class: [`AnalysisNotBuiltError(RuntimeError)`](../../../cdm/backend/errors.py#L21)
- class: [`APIErrorHandlers()`](../../../cdm/backend/errors.py#L25)
- async function: [`APIErrorHandlers.invalid_query(request: Request, exc: Exception) -> JSONResponse`](../../../cdm/backend/errors.py#L27)
- async function: [`APIErrorHandlers.expired(_request: Request, exc: Exception) -> JSONResponse`](../../../cdm/backend/errors.py#L44)
- async function: [`APIErrorHandlers.missing(_request: Request, exc: Exception) -> JSONResponse`](../../../cdm/backend/errors.py#L51)
- async function: [`APIErrorHandlers.not_built(_request: Request, exc: Exception) -> JSONResponse`](../../../cdm/backend/errors.py#L60)
- async function: [`APIErrorHandlers.unavailable(_request: Request, exc: Exception) -> JSONResponse`](../../../cdm/backend/errors.py#L69)

## cdm/backend/services/__init__.py

[Source](../../../cdm/backend/services/__init__.py)

No declarations in this module.


## cdm/backend/services/admin_service.py

[Source](../../../cdm/backend/services/admin_service.py)

- class: [`_ActiveJob()`](../../../cdm/backend/services/admin_service.py#L69)
- field: [`_ActiveJob.job_id: str`](../../../cdm/backend/services/admin_service.py#L70)
- field: [`_ActiveJob.status: str`](../../../cdm/backend/services/admin_service.py#L71)
- field: [`_ActiveJob.resource: str`](../../../cdm/backend/services/admin_service.py#L72)
- field: [`_ActiveJob.congress: int \| None`](../../../cdm/backend/services/admin_service.py#L73)
- field: [`_ActiveJob.outdir: Path`](../../../cdm/backend/services/admin_service.py#L74)
- field: [`_ActiveJob.from_date: str \| None`](../../../cdm/backend/services/admin_service.py#L75)
- field: [`_ActiveJob.to_date: str \| None`](../../../cdm/backend/services/admin_service.py#L76)
- field: [`_ActiveJob.fetch_items: bool`](../../../cdm/backend/services/admin_service.py#L77)
- field: [`_ActiveJob.refresh_stale: bool`](../../../cdm/backend/services/admin_service.py#L78)
- field: [`_ActiveJob.started_at: datetime \| None`](../../../cdm/backend/services/admin_service.py#L79)
- function: [`_parse_timestamp(value: str \| None) -> datetime \| None`](../../../cdm/backend/services/admin_service.py#L82)
- function: [`_rate_and_eta(job: _ActiveJob, hydrated: int, remaining: int) -> tuple[int, str \| None]`](../../../cdm/backend/services/admin_service.py#L92)
- function: [`_load_active_ingest_jobs(conn: Connection) -> list[_ActiveJob]`](../../../cdm/backend/services/admin_service.py#L107)
- field: [`_load_active_ingest_jobs.jobs: list[_ActiveJob]`](../../../cdm/backend/services/admin_service.py#L128)
- function: [`_count_rows(db_path: Path, statement) -> int`](../../../cdm/backend/services/admin_service.py#L157)
- function: [`_hydrated_count(job: _ActiveJob) -> int`](../../../cdm/backend/services/admin_service.py#L166)
- function: [`_cached_list_count(job: _ActiveJob) -> int`](../../../cdm/backend/services/admin_service.py#L176)
- function: [`_latest_progress_at(conn: Connection, job: _ActiveJob) -> str \| None`](../../../cdm/backend/services/admin_service.py#L181)
- function: [`_refresh_counts(conn: Connection, job: _ActiveJob) -> tuple[int, int] \| None`](../../../cdm/backend/services/admin_service.py#L190)
- function: [`_job_activity(status: str, last_progress_at: str \| None) -> str`](../../../cdm/backend/services/admin_service.py#L208)
- function: [`_backfill_progress(conn: Connection) -> BackfillProgress \| None`](../../../cdm/backend/services/admin_service.py#L225)
- field: [`_backfill_progress.eta: str \| None`](../../../cdm/backend/services/admin_service.py#L258)
- function: [`_job_status_counts(conn: Connection, kind: str) -> JobStatusCounts`](../../../cdm/backend/services/admin_service.py#L273)
- function: [`_govinfo_coverage(conn: Connection) -> GovInfoCoverage`](../../../cdm/backend/services/admin_service.py#L286)
- class: [`AdminService()`](../../../cdm/backend/services/admin_service.py#L309)
- function: [`AdminService.__init__(self, client: Elasticsearch, config: AppConfig, engine: Engine, catalog: CoverageCatalog) -> None`](../../../cdm/backend/services/admin_service.py#L312)
- function: [`AdminService.get_ingest_progress(self) -> IngestProgressResponse`](../../../cdm/backend/services/admin_service.py#L324)
- field: [`AdminService.get_ingest_progress.jobs: list[IngestProgressJob]`](../../../cdm/backend/services/admin_service.py#L329)
- field: [`AdminService.get_ingest_progress.job_activities: list[str]`](../../../cdm/backend/services/admin_service.py#L333)
- field: [`AdminService.get_ingest_progress.latest_progress_at: str \| None`](../../../cdm/backend/services/admin_service.py#L334)
- function: [`AdminService._staging_status(self) -> StagingStatus`](../../../cdm/backend/services/admin_service.py#L410)
- function: [`AdminService.get_admin_ingest_snapshot(self) -> AdminIngestSnapshot`](../../../cdm/backend/services/admin_service.py#L423)
- function: [`AdminService.get_system_status(self) -> SystemStatusResponse`](../../../cdm/backend/services/admin_service.py#L448)
- field: [`AdminService.get_system_status.indices: list[IndexStatus]`](../../../cdm/backend/services/admin_service.py#L458)

## cdm/backend/services/bill_chart.py

[Source](../../../cdm/backend/services/bill_chart.py)

- class: [`ChartPeriods()`](../../../cdm/backend/services/bill_chart.py#L36)
- function: [`ChartPeriods.__init__(self, first_congress: int, until: dt.date) -> None`](../../../cdm/backend/services/bill_chart.py#L39)
- function: [`ChartPeriods.state(self, by: ChartDimension, value: str) -> PeriodState \| None`](../../../cdm/backend/services/bill_chart.py#L43)
- function: [`ChartPeriods.start_before(self, by: ChartDimension, values: list[str], congress: int) -> bool`](../../../cdm/backend/services/bill_chart.py#L51)
- function: [`ChartPeriods._end(by: ChartDimension, value: str) -> dt.date`](../../../cdm/backend/services/bill_chart.py#L57)
- class: [`CountedValues()`](../../../cdm/backend/services/bill_chart.py#L64)
- function: [`CountedValues.__init__(self, counter: ValueCounter, counts: Counter[str], shown: list[str], total: int, with_value: int \| None) -> None`](../../../cdm/backend/services/bill_chart.py#L67)
- function: [`CountedValues.clauses(self) -> JsonObject`](../../../cdm/backend/services/bill_chart.py#L85)
- class: [`BillChartService()`](../../../cdm/backend/services/bill_chart.py#L89)
- field: [`BillChartService._TOTAL: ClassVar[str]`](../../../cdm/backend/services/bill_chart.py#L90)
- field: [`BillChartService._ANY: ClassVar[str]`](../../../cdm/backend/services/bill_chart.py#L91)
- field: [`BillChartService._CELLS: ClassVar[str]`](../../../cdm/backend/services/bill_chart.py#L92)
- function: [`BillChartService.__init__(self, aggregator: BillAggregator, finder: BillFinder, compiler: BillFilterCompiler, counters: FilterCounters, freshness: SourceFreshnessService, reads: QueryReadConfig, now: Callable[[], dt.datetime]=lambda: dt.datetime.now(dt.UTC)) -> None`](../../../cdm/backend/services/bill_chart.py#L94)
- function: [`BillChartService.chart(self, query: BillChartQuery) -> BillChartResponse`](../../../cdm/backend/services/bill_chart.py#L107)
- function: [`BillChartService._values(self, counters: list[ValueCounter]) -> JsonObject`](../../../cdm/backend/services/bill_chart.py#L141)
- field: [`BillChartService._values.aggregations: JsonObject`](../../../cdm/backend/services/bill_chart.py#L142)
- function: [`BillChartService._shown(self, counter: ValueCounter, found: dict[str, FilterAggregation], limit: int, *, period: bool=False) -> CountedValues`](../../../cdm/backend/services/bill_chart.py#L150)
- function: [`BillChartService._cells(self, matching: list[JsonObject], groups: CountedValues, parts: CountedValues) -> dict[str, list[int]]`](../../../cdm/backend/services/bill_chart.py#L167)
- field: [`BillChartService._cells.by_part: JsonObject`](../../../cdm/backend/services/bill_chart.py#L172)
- field: [`BillChartService._cells.by_group: JsonObject`](../../../cdm/backend/services/bill_chart.py#L173)
- function: [`BillChartService._named(found: BucketList) -> dict[str, Bucket]`](../../../cdm/backend/services/bill_chart.py#L188)
- function: [`BillChartService._periods(self) -> ChartPeriods`](../../../cdm/backend/services/bill_chart.py#L193)

## cdm/backend/services/bill_counters.py

[Source](../../../cdm/backend/services/bill_counters.py)

- class: [`Bucket(BaseModel)`](../../../cdm/backend/services/bill_counters.py#L26)
- field: [`Bucket.key: str \| int`](../../../cdm/backend/services/bill_counters.py#L27)
- field: [`Bucket.doc_count: int`](../../../cdm/backend/services/bill_counters.py#L28)
- field: [`Bucket.bills: Bucket \| None`](../../../cdm/backend/services/bill_counters.py#L29)
- field: [`Bucket.values: BucketList \| None`](../../../cdm/backend/services/bill_counters.py#L30)
- class: [`BucketList(BaseModel)`](../../../cdm/backend/services/bill_counters.py#L33)
- field: [`BucketList.buckets: list[Bucket] \| dict[str, Bucket]`](../../../cdm/backend/services/bill_counters.py#L34)
- class: [`FilterAggregation(BaseModel)`](../../../cdm/backend/services/bill_counters.py#L37)
- field: [`FilterAggregation.doc_count: int`](../../../cdm/backend/services/bill_counters.py#L40)
- field: [`FilterAggregation.values: BucketList`](../../../cdm/backend/services/bill_counters.py#L41)
- field: [`FilterAggregation.nested: FilterAggregation \| None`](../../../cdm/backend/services/bill_counters.py#L42)
- class: [`CountsResponse(BaseModel)`](../../../cdm/backend/services/bill_counters.py#L45)
- field: [`CountsResponse.aggregations: dict[str, FilterAggregation]`](../../../cdm/backend/services/bill_counters.py#L46)
- class: [`ValueCounter(ABC)`](../../../cdm/backend/services/bill_counters.py#L49)
- field: [`ValueCounter.MOST_VALUES: ClassVar[int]`](../../../cdm/backend/services/bill_counters.py#L52)
- function: [`ValueCounter.__init__(self, name: BillFilterName) -> None`](../../../cdm/backend/services/bill_counters.py#L54)
- function: [`ValueCounter.aggregations(self) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L58)
- function: [`ValueCounter.clause(self, value: str) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L61)
- function: [`ValueCounter.any_value(self) -> JsonObject \| None`](../../../cdm/backend/services/bill_counters.py#L64)
- function: [`ValueCounter.read(self, found: FilterAggregation) -> Counter[str]`](../../../cdm/backend/services/bill_counters.py#L68)
- field: [`ValueCounter.read.counts: Counter[str]`](../../../cdm/backend/services/bill_counters.py#L74)
- function: [`ValueCounter.order(self, counts: Counter[str]) -> list[str]`](../../../cdm/backend/services/bill_counters.py#L79)
- function: [`ValueCounter.labels(self, values: Iterable[str]) -> Mapping[str, str]`](../../../cdm/backend/services/bill_counters.py#L82)
- class: [`TermsCounter(ValueCounter)`](../../../cdm/backend/services/bill_counters.py#L86)
- function: [`TermsCounter.__init__(self, name: BillFilterName, field: str) -> None`](../../../cdm/backend/services/bill_counters.py#L87)
- function: [`TermsCounter.aggregations(self) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L91)
- function: [`TermsCounter.clause(self, value: str) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L94)
- class: [`CongressCounter(TermsCounter)`](../../../cdm/backend/services/bill_counters.py#L98)
- function: [`CongressCounter.order(self, counts: Counter[str]) -> list[str]`](../../../cdm/backend/services/bill_counters.py#L99)
- class: [`BillTypeCounter(TermsCounter)`](../../../cdm/backend/services/bill_counters.py#L103)
- function: [`BillTypeCounter.read(self, found: FilterAggregation) -> Counter[str]`](../../../cdm/backend/services/bill_counters.py#L104)
- field: [`BillTypeCounter.read.counts: Counter[str]`](../../../cdm/backend/services/bill_counters.py#L105)
- function: [`BillTypeCounter.clause(self, value: str) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L111)
- class: [`YearCounter(ValueCounter)`](../../../cdm/backend/services/bill_counters.py#L115)
- field: [`YearCounter._FIELD: ClassVar[str]`](../../../cdm/backend/services/bill_counters.py#L116)
- function: [`YearCounter.__init__(self) -> None`](../../../cdm/backend/services/bill_counters.py#L118)
- function: [`YearCounter.aggregations(self) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L121)
- function: [`YearCounter.clause(self, value: str) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L127)
- class: [`ClauseCounter(ValueCounter)`](../../../cdm/backend/services/bill_counters.py#L131)
- function: [`ClauseCounter.__init__(self, name: BillFilterName, clauses: Mapping[str, JsonObject], labels: Mapping[str, str]) -> None`](../../../cdm/backend/services/bill_counters.py#L134)
- function: [`ClauseCounter.aggregations(self) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L142)
- function: [`ClauseCounter.clause(self, value: str) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L145)
- function: [`ClauseCounter.labels(self, values: Iterable[str]) -> Mapping[str, str]`](../../../cdm/backend/services/bill_counters.py#L148)
- class: [`PartyCounter(ClauseCounter)`](../../../cdm/backend/services/bill_counters.py#L152)
- function: [`PartyCounter.__init__(self) -> None`](../../../cdm/backend/services/bill_counters.py#L153)
- function: [`PartyCounter.any_value(self) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L160)
- class: [`CommitteeCounter(ValueCounter)`](../../../cdm/backend/services/bill_counters.py#L165)
- field: [`CommitteeCounter._CHAMBERS: ClassVar[dict[str, str]]`](../../../cdm/backend/services/bill_counters.py#L166)
- field: [`CommitteeCounter._FIELD: ClassVar[str]`](../../../cdm/backend/services/bill_counters.py#L167)
- function: [`CommitteeCounter.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backend/services/bill_counters.py#L169)
- function: [`CommitteeCounter.aggregations(self) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L173)
- field: [`CommitteeCounter.aggregations.values: JsonObject`](../../../cdm/backend/services/bill_counters.py#L175)
- function: [`CommitteeCounter.clause(self, value: str) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L181)
- function: [`CommitteeCounter.any_value(self) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L184)
- function: [`CommitteeCounter.read(self, found: FilterAggregation) -> Counter[str]`](../../../cdm/backend/services/bill_counters.py#L187)
- function: [`CommitteeCounter.labels(self, values: Iterable[str]) -> Mapping[str, str]`](../../../cdm/backend/services/bill_counters.py#L190)
- function: [`CommitteeCounter._label(self, code: str, name: str \| None) -> str`](../../../cdm/backend/services/bill_counters.py#L195)
- class: [`TopicCounters()`](../../../cdm/backend/services/bill_counters.py#L200)
- function: [`TopicCounters.__init__(self, topics: TopicService, assigned: AssignedBillReader) -> None`](../../../cdm/backend/services/bill_counters.py#L203)
- function: [`TopicCounters.current(self) -> list[ValueCounter]`](../../../cdm/backend/services/bill_counters.py#L208)
- function: [`TopicCounters._build(self, version: str) -> list[ValueCounter]`](../../../cdm/backend/services/bill_counters.py#L218)
- field: [`TopicCounters._build.by_topic: defaultdict[str, list[str]]`](../../../cdm/backend/services/bill_counters.py#L227)
- field: [`TopicCounters._build.by_group: defaultdict[str, list[str]]`](../../../cdm/backend/services/bill_counters.py#L228)
- function: [`TopicCounters._counter(name: BillFilterName, bills: Mapping[str, list[str]], labels: Mapping[str, str]) -> ValueCounter`](../../../cdm/backend/services/bill_counters.py#L238)
- field: [`TopicCounters._counter.clauses: dict[str, JsonObject]`](../../../cdm/backend/services/bill_counters.py#L241)
- class: [`FilterCounters()`](../../../cdm/backend/services/bill_counters.py#L247)
- field: [`FilterCounters.TOPICS: ClassVar[tuple[BillFilterName, ...]]`](../../../cdm/backend/services/bill_counters.py#L250)
- function: [`FilterCounters.__init__(self, client: Elasticsearch, topics: TopicCounters) -> None`](../../../cdm/backend/services/bill_counters.py#L254)
- function: [`FilterCounters.topics(self) -> list[ValueCounter]`](../../../cdm/backend/services/bill_counters.py#L266)
- function: [`FilterCounters.of(self, name: BillFilterName) -> ValueCounter`](../../../cdm/backend/services/bill_counters.py#L269)
- class: [`BillAggregator()`](../../../cdm/backend/services/bill_counters.py#L276)
- function: [`BillAggregator.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backend/services/bill_counters.py#L279)
- function: [`BillAggregator.run(self, matching: list[JsonObject], aggregations: JsonObject) -> dict[str, FilterAggregation]`](../../../cdm/backend/services/bill_counters.py#L282)
- function: [`BillAggregator.limited(clauses: Iterable[JsonObject], aggregations: JsonObject) -> JsonObject`](../../../cdm/backend/services/bill_counters.py#L297)
- field: [`BillAggregator.limited.limited: JsonObject`](../../../cdm/backend/services/bill_counters.py#L298)

## cdm/backend/services/bill_counts.py

[Source](../../../cdm/backend/services/bill_counts.py)

- class: [`BillCountService()`](../../../cdm/backend/services/bill_counts.py#L21)
- field: [`BillCountService._TOTAL: ClassVar[str]`](../../../cdm/backend/services/bill_counts.py#L22)
- function: [`BillCountService.__init__(self, aggregator: BillAggregator, finder: BillFinder, compiler: BillFilterCompiler, counters: FilterCounters, reads: QueryReadConfig, listed_values: int) -> None`](../../../cdm/backend/services/bill_counts.py#L24)
- function: [`BillCountService.count(self, query: BillCountsQuery) -> BillCountsResponse`](../../../cdm/backend/services/bill_counts.py#L35)
- function: [`BillCountService._listed(self, counter: ValueCounter, found: FilterAggregation, query: BillCountsQuery) -> FilterCounts`](../../../cdm/backend/services/bill_counts.py#L76)

## cdm/backend/services/bill_export.py

[Source](../../../cdm/backend/services/bill_export.py)

- class: [`ExportWriter(ABC)`](../../../cdm/backend/services/bill_export.py#L31)
- field: [`ExportWriter.media_type: ClassVar[str]`](../../../cdm/backend/services/bill_export.py#L32)
- function: [`ExportWriter.__init__(self, heading: ExportHeading) -> None`](../../../cdm/backend/services/bill_export.py#L34)
- function: [`ExportWriter.start(self) -> str`](../../../cdm/backend/services/bill_export.py#L38)
- function: [`ExportWriter.rows(self, bills: list[ExportedBill]) -> str`](../../../cdm/backend/services/bill_export.py#L41)
- function: [`ExportWriter.end(self, ending: ExportEnding) -> str`](../../../cdm/backend/services/bill_export.py#L44)
- class: [`JsonLinesWriter(ExportWriter)`](../../../cdm/backend/services/bill_export.py#L47)
- function: [`JsonLinesWriter.start(self) -> str`](../../../cdm/backend/services/bill_export.py#L50)
- function: [`JsonLinesWriter.rows(self, bills: list[ExportedBill]) -> str`](../../../cdm/backend/services/bill_export.py#L53)
- function: [`JsonLinesWriter.end(self, ending: ExportEnding) -> str`](../../../cdm/backend/services/bill_export.py#L56)
- function: [`JsonLinesWriter._line(value: JsonObject) -> str`](../../../cdm/backend/services/bill_export.py#L60)
- class: [`CsvWriter(ExportWriter)`](../../../cdm/backend/services/bill_export.py#L64)
- field: [`CsvWriter._BYTE_ORDER_MARK: ClassVar[str]`](../../../cdm/backend/services/bill_export.py#L66)
- field: [`CsvWriter._FORMULA_STARTS: ClassVar[tuple[str, ...]]`](../../../cdm/backend/services/bill_export.py#L67)
- function: [`CsvWriter.start(self) -> str`](../../../cdm/backend/services/bill_export.py#L69)
- function: [`CsvWriter.rows(self, bills: list[ExportedBill]) -> str`](../../../cdm/backend/services/bill_export.py#L72)
- function: [`CsvWriter.end(self, ending: ExportEnding) -> str`](../../../cdm/backend/services/bill_export.py#L77)
- function: [`CsvWriter._cell(cls, value: object) -> str`](../../../cdm/backend/services/bill_export.py#L82)
- function: [`CsvWriter._lines(rows: list[list[str]]) -> str`](../../../cdm/backend/services/bill_export.py#L90)
- class: [`Sponsor(BaseModel)`](../../../cdm/backend/services/bill_export.py#L96)
- field: [`Sponsor.full_name: str \| None`](../../../cdm/backend/services/bill_export.py#L97)
- field: [`Sponsor.bioguide_id: str \| None`](../../../cdm/backend/services/bill_export.py#L98)
- field: [`Sponsor.party: str \| None`](../../../cdm/backend/services/bill_export.py#L99)
- field: [`Sponsor.state: str \| None`](../../../cdm/backend/services/bill_export.py#L100)
- class: [`ExportFile(BaseModel)`](../../../cdm/backend/services/bill_export.py#L103)
- field: [`ExportFile.name: str`](../../../cdm/backend/services/bill_export.py#L104)
- field: [`ExportFile.media_type: str`](../../../cdm/backend/services/bill_export.py#L105)
- class: [`BillExportService()`](../../../cdm/backend/services/bill_export.py#L108)
- field: [`BillExportService._PAGE: ClassVar[int]`](../../../cdm/backend/services/bill_export.py#L109)
- field: [`BillExportService._WRITERS: ClassVar[dict[ExportFormat, type[ExportWriter]]]`](../../../cdm/backend/services/bill_export.py#L110)
- field: [`BillExportService._FIELDS: ClassVar[tuple[str, ...]]`](../../../cdm/backend/services/bill_export.py#L113)
- function: [`BillExportService.__init__(self, search: BillSearch, scan: BillScan, freshness: SourceFreshnessService, row_limit: int, now: Callable[[], dt.datetime]=lambda: dt.datetime.now(dt.UTC)) -> None`](../../../cdm/backend/services/bill_export.py#L119)
- function: [`BillExportService.export(self, query: BillExportQuery) -> tuple[ExportFile, Generator[str]]`](../../../cdm/backend/services/bill_export.py#L129)
- function: [`BillExportService._parts(self, writer: ExportWriter, first: BillScanPage, rest: Generator[BillScanPage]) -> Generator[str]`](../../../cdm/backend/services/bill_export.py#L156)
- function: [`BillExportService._row(cls, hit: BillHit) -> ExportedBill`](../../../cdm/backend/services/bill_export.py#L175)
- function: [`BillExportService._day(value: str \| None) -> str \| None`](../../../cdm/backend/services/bill_export.py#L204)
- function: [`BillExportService._names(cls, value: object, field: str) -> list[str]`](../../../cdm/backend/services/bill_export.py#L209)
- function: [`BillExportService._entries(value: object) -> list[JsonObject]`](../../../cdm/backend/services/bill_export.py#L213)

## cdm/backend/services/bill_scope_resolver.py

[Source](../../../cdm/backend/services/bill_scope_resolver.py)

- class: [`RelationshipQuery(BaseModel)`](../../../cdm/backend/services/bill_scope_resolver.py#L30)
- field: [`RelationshipQuery.bill: list[BillId]`](../../../cdm/backend/services/bill_scope_resolver.py#L35)
- field: [`RelationshipQuery.topic: int \| None`](../../../cdm/backend/services/bill_scope_resolver.py#L36)
- field: [`RelationshipQuery.metasubject: int \| None`](../../../cdm/backend/services/bill_scope_resolver.py#L37)
- field: [`RelationshipQuery.subject: str \| None`](../../../cdm/backend/services/bill_scope_resolver.py#L38)
- field: [`RelationshipQuery.congress: int \| None`](../../../cdm/backend/services/bill_scope_resolver.py#L39)
- field: [`RelationshipQuery.start_date: dt.date \| None`](../../../cdm/backend/services/bill_scope_resolver.py#L40)
- field: [`RelationshipQuery.end_date: dt.date \| None`](../../../cdm/backend/services/bill_scope_resolver.py#L41)
- field: [`RelationshipQuery.chamber: Chamber \| None`](../../../cdm/backend/services/bill_scope_resolver.py#L42)
- function: [`RelationshipQuery._one_scope(self) -> Self`](../../../cdm/backend/services/bill_scope_resolver.py#L45)
- class: [`ResolvedScope(BaseModel)`](../../../cdm/backend/services/bill_scope_resolver.py#L57)
- field: [`ResolvedScope.scope: RelationshipScope`](../../../cdm/backend/services/bill_scope_resolver.py#L58)
- field: [`ResolvedScope.bill_ids: list[str]`](../../../cdm/backend/services/bill_scope_resolver.py#L59)
- class: [`BillScopeResolver()`](../../../cdm/backend/services/bill_scope_resolver.py#L62)
- function: [`BillScopeResolver.__init__(self, client: Elasticsearch, topics: TopicService, assigned: AssignedBillReader) -> None`](../../../cdm/backend/services/bill_scope_resolver.py#L65)
- function: [`BillScopeResolver.resolve(self, query: RelationshipQuery) -> ResolvedScope`](../../../cdm/backend/services/bill_scope_resolver.py#L72)
- function: [`BillScopeResolver._listed(self, bill_ids: list[str], congress: int \| None) -> ResolvedScope`](../../../cdm/backend/services/bill_scope_resolver.py#L88)
- function: [`BillScopeResolver._subject(self, subject: str, congress: int \| None) -> ResolvedScope`](../../../cdm/backend/services/bill_scope_resolver.py#L102)
- field: [`BillScopeResolver._subject.matches: JsonObject`](../../../cdm/backend/services/bill_scope_resolver.py#L103)
- field: [`BillScopeResolver._subject.in_congress: list[JsonObject]`](../../../cdm/backend/services/bill_scope_resolver.py#L108)
- function: [`BillScopeResolver._topic(self, topic_id: int, congress: int \| None) -> ResolvedScope`](../../../cdm/backend/services/bill_scope_resolver.py#L122)
- function: [`BillScopeResolver._metasubject(self, group_id: int, congress: int \| None) -> ResolvedScope`](../../../cdm/backend/services/bill_scope_resolver.py#L132)
- function: [`BillScopeResolver._assignment(self, kind: BillScopeKind, field: AssignmentField, number: int, label: str, version: str, congress: int \| None) -> ResolvedScope`](../../../cdm/backend/services/bill_scope_resolver.py#L142)
- function: [`BillScopeResolver._model_version(self) -> str`](../../../cdm/backend/services/bill_scope_resolver.py#L157)
- function: [`BillScopeResolver._of_congress(bill_ids: list[str], congress: int \| None) -> list[str]`](../../../cdm/backend/services/bill_scope_resolver.py#L164)
- function: [`BillScopeResolver._scan(self, filters: list[JsonObject]) -> list[str]`](../../../cdm/backend/services/bill_scope_resolver.py#L169)
- function: [`BillScopeResolver._exists(self, matches: JsonObject) -> bool`](../../../cdm/backend/services/bill_scope_resolver.py#L183)

## cdm/backend/services/bill_search.py

[Source](../../../cdm/backend/services/bill_search.py)

- class: [`BillFilterCompiler()`](../../../cdm/backend/services/bill_search.py#L24)
- field: [`BillFilterCompiler.PARTY_FIELD: ClassVar[str]`](../../../cdm/backend/services/bill_search.py#L27)
- field: [`BillFilterCompiler._PARTY_CODES: ClassVar[dict[PartyGroup, str]]`](../../../cdm/backend/services/bill_search.py#L28)
- function: [`BillFilterCompiler.__init__(self, votes: BillVoteIndex, scopes: BillScopeResolver) -> None`](../../../cdm/backend/services/bill_search.py#L32)
- function: [`BillFilterCompiler.compile(self, filters: BillFilters) -> list[JsonObject]`](../../../cdm/backend/services/bill_search.py#L36)
- function: [`BillFilterCompiler.by_filter(self, filters: BillFilters) -> dict[BillFilterName, JsonObject]`](../../../cdm/backend/services/bill_search.py#L39)
- field: [`BillFilterCompiler.by_filter.compiled: dict[BillFilterName, JsonObject]`](../../../cdm/backend/services/bill_search.py#L47)
- function: [`BillFilterCompiler._listed(self, filters: BillFilters) -> Iterator[tuple[BillFilterName, list[str]]]`](../../../cdm/backend/services/bill_search.py#L69)
- function: [`BillFilterCompiler.party(cls, party: PartyGroup) -> JsonObject`](../../../cdm/backend/services/bill_search.py#L83)
- function: [`BillFilterCompiler._subject(subject: str) -> JsonObject`](../../../cdm/backend/services/bill_search.py#L95)
- function: [`BillFilterCompiler._introduced(filters: BillFilters) -> JsonObject`](../../../cdm/backend/services/bill_search.py#L112)
- function: [`BillFilterCompiler._enacted(enacted: bool) -> JsonObject`](../../../cdm/backend/services/bill_search.py#L123)
- field: [`BillFilterCompiler._enacted.law: JsonObject`](../../../cdm/backend/services/bill_search.py#L124)
- class: [`BillSearch()`](../../../cdm/backend/services/bill_search.py#L130)
- function: [`BillSearch.__init__(self, finder: BillFinder, compiler: BillFilterCompiler, reads: QueryReadConfig) -> None`](../../../cdm/backend/services/bill_search.py#L133)
- function: [`BillSearch.run(self, text: str \| None, filters: BillFilters, sort: BillSort \| None, fields: Sequence[str], *, page: int, limit: int) -> BillHits`](../../../cdm/backend/services/bill_search.py#L140)
- function: [`BillSearch.complete(self, text: str \| None, filters: BillFilters, sort: BillSort \| None, cursor: BillCursor \| None=None) -> OrderedBillQuery`](../../../cdm/backend/services/bill_search.py#L157)
- function: [`BillSearch._checked(self, text: str \| None, sort: BillSort \| None) -> tuple[str, BillSort]`](../../../cdm/backend/services/bill_search.py#L167)

## cdm/backend/services/bill_service.py

[Source](../../../cdm/backend/services/bill_service.py)

- class: [`BillService()`](../../../cdm/backend/services/bill_service.py#L32)
- function: [`BillService.__init__(self, client: Elasticsearch, search: BillSearch, vote_index: BillVoteIndex, reads: QueryReadConfig, scan: BillScan) -> None`](../../../cdm/backend/services/bill_service.py#L35)
- function: [`BillService.list_bills(self, query: BillListQuery) -> BillsResponse`](../../../cdm/backend/services/bill_service.py#L49)
- function: [`BillService.scan(self, query: BillScanQuery) -> BillScanResponse`](../../../cdm/backend/services/bill_service.py#L63)
- function: [`BillService.get(self, bill_id: str) -> BillDetailResponse`](../../../cdm/backend/services/bill_service.py#L76)
- field: [`BillService.get.source: dict[str, Any]`](../../../cdm/backend/services/bill_service.py#L85)
- function: [`BillService._summaries(self, hits: Sequence[BillHit]) -> list[BillSummary]`](../../../cdm/backend/services/bill_service.py#L135)
- field: [`BillService._summaries.vote_counts: dict[str, int]`](../../../cdm/backend/services/bill_service.py#L137)
- function: [`BillService._summary(hit: BillHit) -> BillSummary`](../../../cdm/backend/services/bill_service.py#L145)
- function: [`BillService._relationship_counts(self, source: dict[str, Any]) -> dict[str, int]`](../../../cdm/backend/services/bill_service.py#L159)
- field: [`BillService._relationship_counts.counts: dict[str, int]`](../../../cdm/backend/services/bill_service.py#L160)
- function: [`BillService._dict_list(source: dict[str, Any], field: str) -> list[dict[str, Any]]`](../../../cdm/backend/services/bill_service.py#L170)

## cdm/backend/services/bill_vote_index.py

[Source](../../../cdm/backend/services/bill_vote_index.py)

- class: [`LegislationType(StrEnum)`](../../../cdm/backend/services/bill_vote_index.py#L17)
- class: [`BillKey(BaseModel)`](../../../cdm/backend/services/bill_vote_index.py#L28)
- field: [`BillKey.congress: int`](../../../cdm/backend/services/bill_vote_index.py#L33)
- field: [`BillKey.legislation_type: LegislationType`](../../../cdm/backend/services/bill_vote_index.py#L34)
- field: [`BillKey.number: int`](../../../cdm/backend/services/bill_vote_index.py#L35)
- function: [`BillKey.parse(cls, bill_id: str) -> BillKey \| None`](../../../cdm/backend/services/bill_vote_index.py#L38)
- function: [`BillKey.bill_id(self) -> str`](../../../cdm/backend/services/bill_vote_index.py#L56)
- function: [`BillKey.house_vote_filter(self) -> JsonObject`](../../../cdm/backend/services/bill_vote_index.py#L62)
- class: [`VoteSource(StrEnum)`](../../../cdm/backend/services/bill_vote_index.py#L74)
- class: [`VoteBucket(BaseModel)`](../../../cdm/backend/services/bill_vote_index.py#L79)
- field: [`VoteBucket.key: str \| tuple[int, str, int \| str]`](../../../cdm/backend/services/bill_vote_index.py#L80)
- field: [`VoteBucket.doc_count: int`](../../../cdm/backend/services/bill_vote_index.py#L81)
- function: [`VoteBucket.bill_id(self) -> str \| None`](../../../cdm/backend/services/bill_vote_index.py#L84)
- class: [`VoteBuckets(BaseModel)`](../../../cdm/backend/services/bill_vote_index.py#L94)
- field: [`VoteBuckets.buckets: list[VoteBucket]`](../../../cdm/backend/services/bill_vote_index.py#L95)
- field: [`VoteBuckets.sum_other_doc_count: int`](../../../cdm/backend/services/bill_vote_index.py#L96)
- field: [`VoteBuckets.doc_count_error_upper_bound: int`](../../../cdm/backend/services/bill_vote_index.py#L97)
- class: [`BillVoteIndex()`](../../../cdm/backend/services/bill_vote_index.py#L100)
- function: [`BillVoteIndex.__init__(self, client: Elasticsearch, reads: QueryReadConfig \| None=None) -> None`](../../../cdm/backend/services/bill_vote_index.py#L103)
- function: [`BillVoteIndex._buckets(self, source: VoteSource, query: JsonObject, size: int) -> list[VoteBucket]`](../../../cdm/backend/services/bill_vote_index.py#L109)
- field: [`BillVoteIndex._buckets.aggregation: JsonObject`](../../../cdm/backend/services/bill_vote_index.py#L112)
- function: [`BillVoteIndex.bill_ids(self, congress: int \| None=None) -> list[str]`](../../../cdm/backend/services/bill_vote_index.py#L150)
- field: [`BillVoteIndex.bill_ids.congress_filter: list[JsonObject]`](../../../cdm/backend/services/bill_vote_index.py#L152)
- field: [`BillVoteIndex.bill_ids.ids: set[str]`](../../../cdm/backend/services/bill_vote_index.py#L155)
- function: [`BillVoteIndex.counts(self, bill_ids: list[str]) -> dict[str, int]`](../../../cdm/backend/services/bill_vote_index.py#L171)
- field: [`BillVoteIndex.counts.counts: dict[str, int]`](../../../cdm/backend/services/bill_vote_index.py#L177)
- field: [`BillVoteIndex.counts.query: JsonObject`](../../../cdm/backend/services/bill_vote_index.py#L179)

## cdm/backend/services/committee_service.py

[Source](../../../cdm/backend/services/committee_service.py)

- class: [`CommitteeService()`](../../../cdm/backend/services/committee_service.py#L19)
- function: [`CommitteeService.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backend/services/committee_service.py#L20)
- function: [`CommitteeService.referred_to(system_code: str) -> JsonObject`](../../../cdm/backend/services/committee_service.py#L24)
- function: [`CommitteeService.names(self, system_codes: list[str]) -> dict[str, str]`](../../../cdm/backend/services/committee_service.py#L40)
- function: [`CommitteeService.detail(self, system_code: str, page: int, limit: int) -> CommitteeDetailResponse`](../../../cdm/backend/services/committee_service.py#L52)
- field: [`CommitteeService.detail.chamber: str \| None`](../../../cdm/backend/services/committee_service.py#L68)
- field: [`CommitteeService.detail.committee_type: str \| None`](../../../cdm/backend/services/committee_service.py#L69)
- field: [`CommitteeService.detail.bills: list[CommitteeBill]`](../../../cdm/backend/services/committee_service.py#L70)
- field: [`CommitteeService.detail.source: dict[str, Any]`](../../../cdm/backend/services/committee_service.py#L72)
- function: [`CommitteeService._entry(self, committees: list[dict[str, Any]], system_code: str) -> dict[str, Any] \| None`](../../../cdm/backend/services/committee_service.py#L108)

## cdm/backend/services/graph_service.py

[Source](../../../cdm/backend/services/graph_service.py)

- class: [`GraphReadSnapshot(BaseModel)`](../../../cdm/backend/services/graph_service.py#L25)
- field: [`GraphReadSnapshot.pointers: dict[Signal, GraphVersionPointer \| None]`](../../../cdm/backend/services/graph_service.py#L26)
- field: [`GraphReadSnapshot.topic_model_version: str \| None`](../../../cdm/backend/services/graph_service.py#L27)
- function: [`GraphReadSnapshot.versions(self) -> dict[Signal, str]`](../../../cdm/backend/services/graph_service.py#L30)
- function: [`GraphReadSnapshot.analysis(self, with_results: set[Signal], congress: int \| None=None) -> dict[Signal, AnalysisStatus]`](../../../cdm/backend/services/graph_service.py#L37)
- field: [`GraphReadSnapshot.analysis.statuses: dict[Signal, AnalysisStatus]`](../../../cdm/backend/services/graph_service.py#L40)
- class: [`GraphService()`](../../../cdm/backend/services/graph_service.py#L78)
- function: [`GraphService.__init__(self, store: GraphStore, members: MemberService, publications: TopicPublicationStore, reads: QueryReadConfig \| None=None) -> None`](../../../cdm/backend/services/graph_service.py#L81)
- function: [`GraphService.snapshot(self, signals: list[Signal], *, include_topics: bool=False) -> GraphReadSnapshot`](../../../cdm/backend/services/graph_service.py#L94)
- function: [`GraphService.edges(self, version: str, signal: Signal, members: list[str], congress: int \| None, size: int, neighbors: list[str] \| None=None) -> list[MemberEdge]`](../../../cdm/backend/services/graph_service.py#L107)
- field: [`GraphService.edges.filters: list[JsonObject]`](../../../cdm/backend/services/graph_service.py#L117)
- field: [`GraphService.edges.sort: JsonObject`](../../../cdm/backend/services/graph_service.py#L126)
- field: [`GraphService.edges.congress_filter: JsonObject`](../../../cdm/backend/services/graph_service.py#L128)
- function: [`GraphService.score(edge: MemberEdge, congress: int \| None) -> float`](../../../cdm/backend/services/graph_service.py#L157)
- function: [`GraphService.similar(self, bioguide_id: str, signal: Signal, congress: int \| None, limit: int) -> SimilarMembersResponse`](../../../cdm/backend/services/graph_service.py#L165)
- function: [`GraphService._similar_member(self, member: MemberSummary, edge: MemberEdge, congress: int \| None) -> SimilarMember`](../../../cdm/backend/services/graph_service.py#L200)
- field: [`GraphService._similar_member.selected: list[CongressEdgeStats]`](../../../cdm/backend/services/graph_service.py#L203)

## cdm/backend/services/member_metasubject_overlay.py

[Source](../../../cdm/backend/services/member_metasubject_overlay.py)

- class: [`MetasubjectOverlay()`](../../../cdm/backend/services/member_metasubject_overlay.py#L13)
- function: [`MetasubjectOverlay.__init__(self, nodes: list[GraphMetasubjectNode], links: list[GraphMetasubjectLink]) -> None`](../../../cdm/backend/services/member_metasubject_overlay.py#L14)
- class: [`MemberMetasubjectOverlayBuilder()`](../../../cdm/backend/services/member_metasubject_overlay.py#L21)
- function: [`MemberMetasubjectOverlayBuilder.__init__(self, bills: SponsoredBillReader, topics: TopicService) -> None`](../../../cdm/backend/services/member_metasubject_overlay.py#L22)
- function: [`MemberMetasubjectOverlayBuilder.build(self, member_ids: list[str], congress: int \| None, per_member: int, version: str \| None) -> MetasubjectOverlay`](../../../cdm/backend/services/member_metasubject_overlay.py#L26)
- field: [`MemberMetasubjectOverlayBuilder.build.links: list[GraphMetasubjectLink]`](../../../cdm/backend/services/member_metasubject_overlay.py#L38)

## cdm/backend/services/member_service.py

[Source](../../../cdm/backend/services/member_service.py)

- function: [`_terms(source: dict[str, Any]) -> list[dict[str, Any]]`](../../../cdm/backend/services/member_service.py#L27)
- function: [`_expand_terms(source: dict[str, Any]) -> list[MemberTerm]`](../../../cdm/backend/services/member_service.py#L34)
- field: [`_expand_terms.rows: list[MemberTerm]`](../../../cdm/backend/services/member_service.py#L38)
- function: [`_current_term(source: dict[str, Any]) -> dict[str, Any]`](../../../cdm/backend/services/member_service.py#L73)
- function: [`_member_summary(source: dict[str, Any], fallback_id: str='') -> MemberSummary`](../../../cdm/backend/services/member_service.py#L86)
- function: [`_member_detail(source: dict[str, Any], fallback_id: str='') -> MemberDetail`](../../../cdm/backend/services/member_service.py#L104)
- function: [`_member_link_query(bioguide_id: str, extra_filters: list[dict[str, Any]]) -> dict[str, Any]`](../../../cdm/backend/services/member_service.py#L130)
- function: [`_activity_type(source: dict[str, Any], bioguide_id: str) -> str`](../../../cdm/backend/services/member_service.py#L151)
- function: [`_bill_activity_item(source: dict[str, Any], bioguide_id: str) -> MemberActivityItem`](../../../cdm/backend/services/member_service.py#L159)
- function: [`_amendment_activity_item(source: dict[str, Any], bioguide_id: str) -> MemberActivityItem`](../../../cdm/backend/services/member_service.py#L173)
- class: [`ActivityCount(BaseModel)`](../../../cdm/backend/services/member_service.py#L194)
- field: [`ActivityCount.doc_count: int`](../../../cdm/backend/services/member_service.py#L195)
- class: [`ActivityTotals(BaseModel)`](../../../cdm/backend/services/member_service.py#L198)
- field: [`ActivityTotals.counts: dict[ActivityKind, ActivityCount]`](../../../cdm/backend/services/member_service.py#L199)
- class: [`MemberService()`](../../../cdm/backend/services/member_service.py#L204)
- function: [`MemberService.__init__(self, client: Elasticsearch, search: SearchService, reads: QueryReadConfig \| None=None) -> None`](../../../cdm/backend/services/member_service.py#L205)
- function: [`MemberService.list_members(self, query: str \| None, state: str \| None, chamber: str \| None, party: str \| None, page: int, limit: int) -> MembersResponse`](../../../cdm/backend/services/member_service.py#L215)
- field: [`MemberService.list_members.filters: list[dict[str, Any]]`](../../../cdm/backend/services/member_service.py#L233)
- field: [`MemberService.list_members.query_body: dict[str, Any]`](../../../cdm/backend/services/member_service.py#L251)
- field: [`MemberService.list_members.text_should: list[dict[str, Any]]`](../../../cdm/backend/services/member_service.py#L253)
- function: [`MemberService.get_profile(self, bioguide_id: str) -> MemberProfileResponse`](../../../cdm/backend/services/member_service.py#L299)
- function: [`MemberService.list_activity(self, bioguide_id: str, types: str \| None=None, page: int=1, limit: int=25) -> MemberActivityResponse`](../../../cdm/backend/services/member_service.py#L337)
- field: [`MemberService.list_activity.items: list[MemberActivityItem]`](../../../cdm/backend/services/member_service.py#L405)
- function: [`MemberService.get_summaries(self, bioguide_ids: list[str]) -> dict[str, MemberSummary]`](../../../cdm/backend/services/member_service.py#L429)
- field: [`MemberService.get_summaries.summaries: dict[str, MemberSummary]`](../../../cdm/backend/services/member_service.py#L437)
- function: [`MemberService._richness(hit: dict[str, Any]) -> int`](../../../cdm/backend/services/member_service.py#L445)
- function: [`MemberService._recent_activity(self, bioguide_id: str, limit: int=20) -> list[ActivityItem]`](../../../cdm/backend/services/member_service.py#L459)
- field: [`MemberService._recent_activity.activity: list[ActivityItem]`](../../../cdm/backend/services/member_service.py#L484)

## cdm/backend/services/member_subject_overlay.py

[Source](../../../cdm/backend/services/member_subject_overlay.py)

- class: [`SubjectBucket(BaseModel)`](../../../cdm/backend/services/member_subject_overlay.py#L20)
- field: [`SubjectBucket.key: str`](../../../cdm/backend/services/member_subject_overlay.py#L21)
- field: [`SubjectBucket.doc_count: int`](../../../cdm/backend/services/member_subject_overlay.py#L22)
- class: [`SubjectNames(BaseModel)`](../../../cdm/backend/services/member_subject_overlay.py#L25)
- field: [`SubjectNames.buckets: list[SubjectBucket]`](../../../cdm/backend/services/member_subject_overlay.py#L26)
- class: [`MemberSubjects(BaseModel)`](../../../cdm/backend/services/member_subject_overlay.py#L29)
- field: [`MemberSubjects.names: SubjectNames`](../../../cdm/backend/services/member_subject_overlay.py#L30)
- class: [`MemberBucket(BaseModel)`](../../../cdm/backend/services/member_subject_overlay.py#L33)
- field: [`MemberBucket.key: str`](../../../cdm/backend/services/member_subject_overlay.py#L34)
- field: [`MemberBucket.subjects: MemberSubjects`](../../../cdm/backend/services/member_subject_overlay.py#L35)
- class: [`MemberBuckets(BaseModel)`](../../../cdm/backend/services/member_subject_overlay.py#L38)
- field: [`MemberBuckets.buckets: list[MemberBucket]`](../../../cdm/backend/services/member_subject_overlay.py#L39)
- class: [`OverlayAggregations(BaseModel)`](../../../cdm/backend/services/member_subject_overlay.py#L42)
- field: [`OverlayAggregations.members: MemberBuckets`](../../../cdm/backend/services/member_subject_overlay.py#L43)
- class: [`OverlayResponse(BaseModel)`](../../../cdm/backend/services/member_subject_overlay.py#L46)
- field: [`OverlayResponse.aggregations: OverlayAggregations`](../../../cdm/backend/services/member_subject_overlay.py#L47)
- class: [`SubjectOverlay()`](../../../cdm/backend/services/member_subject_overlay.py#L50)
- function: [`SubjectOverlay.__init__(self, nodes: list[GraphSubjectNode], links: list[GraphSubjectLink]) -> None`](../../../cdm/backend/services/member_subject_overlay.py#L51)
- class: [`MemberSubjectOverlayBuilder()`](../../../cdm/backend/services/member_subject_overlay.py#L56)
- function: [`MemberSubjectOverlayBuilder.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backend/services/member_subject_overlay.py#L57)
- function: [`MemberSubjectOverlayBuilder._search(self, member_ids: list[str], congress: int \| None) -> OverlayResponse`](../../../cdm/backend/services/member_subject_overlay.py#L60)
- field: [`MemberSubjectOverlayBuilder._search.filters: list[JsonObject]`](../../../cdm/backend/services/member_subject_overlay.py#L61)
- function: [`MemberSubjectOverlayBuilder.build(self, member_ids: list[str], congress: int \| None, per_member: int) -> SubjectOverlay`](../../../cdm/backend/services/member_subject_overlay.py#L87)
- field: [`MemberSubjectOverlayBuilder.build.links: list[GraphSubjectLink]`](../../../cdm/backend/services/member_subject_overlay.py#L91)

## cdm/backend/services/member_ties.py

[Source](../../../cdm/backend/services/member_ties.py)

- class: [`TieRule(BaseModel)`](../../../cdm/backend/services/member_ties.py#L34)
- field: [`TieRule.signal: Signal`](../../../cdm/backend/services/member_ties.py#L37)
- field: [`TieRule.source: RelationshipSource`](../../../cdm/backend/services/member_ties.py#L38)
- field: [`TieRule.roles: tuple[tuple[LinkRole, LinkRole], ...]`](../../../cdm/backend/services/member_ties.py#L39)
- function: [`TieRule.clauses(self, member: str, other: str) -> list[JsonObject]`](../../../cdm/backend/services/member_ties.py#L41)
- class: [`_TieHit(BaseModel)`](../../../cdm/backend/services/member_ties.py#L60)
- field: [`_TieHit.source: StoredRecord`](../../../cdm/backend/services/member_ties.py#L61)
- field: [`_TieHit.matched_queries: list[str]`](../../../cdm/backend/services/member_ties.py#L62)
- class: [`_Total(BaseModel)`](../../../cdm/backend/services/member_ties.py#L65)
- field: [`_Total.value: int`](../../../cdm/backend/services/member_ties.py#L66)
- class: [`_TieHits(BaseModel)`](../../../cdm/backend/services/member_ties.py#L69)
- field: [`_TieHits.total: _Total`](../../../cdm/backend/services/member_ties.py#L70)
- field: [`_TieHits.hits: list[_TieHit]`](../../../cdm/backend/services/member_ties.py#L71)
- class: [`MemberTieService()`](../../../cdm/backend/services/member_ties.py#L74)
- field: [`MemberTieService._RULES: ClassVar[dict[MemberTie, TieRule]]`](../../../cdm/backend/services/member_ties.py#L77)
- function: [`MemberTieService.__init__(self, client: Elasticsearch, graph: GraphStore, members: MemberService, reads: QueryReadConfig) -> None`](../../../cdm/backend/services/member_ties.py#L96)
- function: [`MemberTieService.records(self, bioguide_id: str, other_id: str, tie: MemberTie, *, page: int, limit: int) -> MemberTieResponse`](../../../cdm/backend/services/member_ties.py#L105)
- field: [`MemberTieService.records.filters: list[JsonObject]`](../../../cdm/backend/services/member_ties.py#L118)
- function: [`MemberTieService._record(hit: _TieHit, rule: TieRule) -> TieRecord`](../../../cdm/backend/services/member_ties.py#L147)

## cdm/backend/services/member_topic_overlay.py

[Source](../../../cdm/backend/services/member_topic_overlay.py)

- class: [`TopicOverlay()`](../../../cdm/backend/services/member_topic_overlay.py#L14)
- function: [`TopicOverlay.__init__(self, nodes: list[GraphTopicNode], links: list[GraphTopicLink]) -> None`](../../../cdm/backend/services/member_topic_overlay.py#L15)
- class: [`MemberTopicOverlayBuilder()`](../../../cdm/backend/services/member_topic_overlay.py#L22)
- function: [`MemberTopicOverlayBuilder.__init__(self, bills: SponsoredBillReader, topics: TopicService) -> None`](../../../cdm/backend/services/member_topic_overlay.py#L23)
- function: [`MemberTopicOverlayBuilder.build(self, member_ids: list[str], congress: int \| None, per_member: int, version: str \| None) -> TopicOverlay`](../../../cdm/backend/services/member_topic_overlay.py#L27)
- field: [`MemberTopicOverlayBuilder.build.links: list[GraphTopicLink]`](../../../cdm/backend/services/member_topic_overlay.py#L39)

## cdm/backend/services/neighborhood_service.py

[Source](../../../cdm/backend/services/neighborhood_service.py)

- class: [`NeighborhoodQuery(BaseModel)`](../../../cdm/backend/services/neighborhood_service.py#L33)
- field: [`NeighborhoodQuery.seeds: list[str]`](../../../cdm/backend/services/neighborhood_service.py#L34)
- field: [`NeighborhoodQuery.weights: dict[Signal, float]`](../../../cdm/backend/services/neighborhood_service.py#L35)
- field: [`NeighborhoodQuery.congress: int \| None`](../../../cdm/backend/services/neighborhood_service.py#L36)
- field: [`NeighborhoodQuery.limit: int`](../../../cdm/backend/services/neighborhood_service.py#L37)
- field: [`NeighborhoodQuery.parties: set[PartyGroup]`](../../../cdm/backend/services/neighborhood_service.py#L38)
- field: [`NeighborhoodQuery.chamber: Chamber \| None`](../../../cdm/backend/services/neighborhood_service.py#L39)
- field: [`NeighborhoodQuery.include_topics: bool`](../../../cdm/backend/services/neighborhood_service.py#L40)
- field: [`NeighborhoodQuery.topics_per_member: int`](../../../cdm/backend/services/neighborhood_service.py#L41)
- field: [`NeighborhoodQuery.include_subjects: bool`](../../../cdm/backend/services/neighborhood_service.py#L42)
- field: [`NeighborhoodQuery.subjects_per_member: int`](../../../cdm/backend/services/neighborhood_service.py#L43)
- field: [`NeighborhoodQuery.include_metasubjects: bool`](../../../cdm/backend/services/neighborhood_service.py#L44)
- field: [`NeighborhoodQuery.metasubjects_per_member: int`](../../../cdm/backend/services/neighborhood_service.py#L45)
- function: [`NeighborhoodQuery.signals(self) -> list[Signal]`](../../../cdm/backend/services/neighborhood_service.py#L48)
- class: [`SignalScaler()`](../../../cdm/backend/services/neighborhood_service.py#L52)
- function: [`SignalScaler.__init__(self) -> None`](../../../cdm/backend/services/neighborhood_service.py#L55)
- function: [`SignalScaler.fit(self, signal: Signal, scores: list[float]) -> None`](../../../cdm/backend/services/neighborhood_service.py#L58)
- function: [`SignalScaler.apply(self, signal: Signal, score: float) -> float`](../../../cdm/backend/services/neighborhood_service.py#L62)
- class: [`NeighborhoodService()`](../../../cdm/backend/services/neighborhood_service.py#L72)
- function: [`NeighborhoodService.__init__(self, graph: GraphService, members: MemberService, topic_overlay: MemberTopicOverlayBuilder, subject_overlay: MemberSubjectOverlayBuilder, metasubject_overlay: MemberMetasubjectOverlayBuilder) -> None`](../../../cdm/backend/services/neighborhood_service.py#L73)
- function: [`NeighborhoodService._key(first: str, second: str) -> PairKey`](../../../cdm/backend/services/neighborhood_service.py#L88)
- function: [`NeighborhoodService._chamber_of(member: MemberSummary) -> Chamber \| None`](../../../cdm/backend/services/neighborhood_service.py#L92)
- function: [`NeighborhoodService._allowed(self, member: MemberSummary, query: NeighborhoodQuery) -> bool`](../../../cdm/backend/services/neighborhood_service.py#L100)
- function: [`NeighborhoodService._collect(self, pairs: dict[PairKey, dict[Signal, float]], edges: list[MemberEdge], signal: Signal, scaler: SignalScaler, congress: int \| None, topics: dict[PairKey, list[str]]) -> None`](../../../cdm/backend/services/neighborhood_service.py#L105)
- function: [`NeighborhoodService._blend(signal_scores: dict[Signal, float], query: NeighborhoodQuery) -> float`](../../../cdm/backend/services/neighborhood_service.py#L122)
- function: [`NeighborhoodService.allowed_members(self, member_ids: list[str], query: NeighborhoodQuery) -> dict[str, MemberSummary]`](../../../cdm/backend/services/neighborhood_service.py#L134)
- function: [`NeighborhoodService.links_among(self, member_ids: list[str], query: NeighborhoodQuery, snapshot: GraphReadSnapshot) -> list[GraphLink]`](../../../cdm/backend/services/neighborhood_service.py#L145)
- field: [`NeighborhoodService.links_among.pairs: dict[PairKey, dict[Signal, float]]`](../../../cdm/backend/services/neighborhood_service.py#L156)
- field: [`NeighborhoodService.links_among.topics: dict[PairKey, list[str]]`](../../../cdm/backend/services/neighborhood_service.py#L157)
- function: [`NeighborhoodService.neighborhood(self, query: NeighborhoodQuery) -> NeighborhoodResponse`](../../../cdm/backend/services/neighborhood_service.py#L184)
- field: [`NeighborhoodService.neighborhood.seed_edges: dict[Signal, list[MemberEdge]]`](../../../cdm/backend/services/neighborhood_service.py#L201)
- field: [`NeighborhoodService.neighborhood.pairs: dict[PairKey, dict[Signal, float]]`](../../../cdm/backend/services/neighborhood_service.py#L215)
- field: [`NeighborhoodService.neighborhood.topics: dict[PairKey, list[str]]`](../../../cdm/backend/services/neighborhood_service.py#L216)
- field: [`NeighborhoodService.neighborhood.candidates: dict[str, dict[str, float]]`](../../../cdm/backend/services/neighborhood_service.py#L221)
- field: [`NeighborhoodService.neighborhood.kept: list[str]`](../../../cdm/backend/services/neighborhood_service.py#L232)

## cdm/backend/services/party_service.py

[Source](../../../cdm/backend/services/party_service.py)

- class: [`PartyService()`](../../../cdm/backend/services/party_service.py#L21)
- function: [`PartyService.__init__(self, repository: PerspectiveRepository, config: PerspectiveConfig, publications: TopicPublicationStore) -> None`](../../../cdm/backend/services/party_service.py#L22)
- function: [`PartyService.overview(self, congress: int \| None) -> PartiesResponse`](../../../cdm/backend/services/party_service.py#L32)
- function: [`PartyService._analysis(self, version: str \| None, has_results: bool) -> AnalysisStatus`](../../../cdm/backend/services/party_service.py#L58)
- function: [`PartyService.topic(self, congress: int, topic_id: int) -> PartyTopicResponse \| None`](../../../cdm/backend/services/party_service.py#L64)
- function: [`PartyService._ranking(self, party: PartyGroup, topics: list[TopicPerspectives]) -> PartyRanking`](../../../cdm/backend/services/party_service.py#L82)
- function: [`PartyService._party_bills(topic: TopicPerspectives, party: PartyGroup) -> int`](../../../cdm/backend/services/party_service.py#L117)
- function: [`PartyService._bilateral(topics: list[TopicPerspectives]) -> list[BilateralTopicEntry]`](../../../cdm/backend/services/party_service.py#L123)

## cdm/backend/services/relationship_service.py

[Source](../../../cdm/backend/services/relationship_service.py)

- class: [`RelationshipSource(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L40)
- field: [`RelationshipSource.question: RelationshipQuestion`](../../../cdm/backend/services/relationship_service.py#L45)
- field: [`RelationshipSource.resource: str`](../../../cdm/backend/services/relationship_service.py#L46)
- field: [`RelationshipSource.bill_field: str`](../../../cdm/backend/services/relationship_service.py#L47)
- field: [`RelationshipSource.date_field: str`](../../../cdm/backend/services/relationship_service.py#L48)
- field: [`RelationshipSource.roles: dict[LinkRole, str]`](../../../cdm/backend/services/relationship_service.py#L49)
- field: [`RelationshipSource.chamber_field: str`](../../../cdm/backend/services/relationship_service.py#L50)
- field: [`RelationshipSource.chambers: dict[Chamber, tuple[str, ...]]`](../../../cdm/backend/services/relationship_service.py#L51)
- field: [`RelationshipSource.fields: tuple[str, ...]`](../../../cdm/backend/services/relationship_service.py#L52)
- field: [`RelationshipSource.counts_bills: bool`](../../../cdm/backend/services/relationship_service.py#L53)
- function: [`RelationshipSource.filters(self, scope: ResolvedScope, query: RelationshipQuery) -> list[JsonObject]`](../../../cdm/backend/services/relationship_service.py#L55)
- field: [`RelationshipSource.filters.filters: list[JsonObject]`](../../../cdm/backend/services/relationship_service.py#L56)
- field: [`RelationshipSource.filters.dates: JsonObject`](../../../cdm/backend/services/relationship_service.py#L63)
- class: [`_Value(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L106)
- field: [`_Value.value: float \| None`](../../../cdm/backend/services/relationship_service.py#L107)
- class: [`_MemberBucket(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L110)
- field: [`_MemberBucket.key: str`](../../../cdm/backend/services/relationship_service.py#L111)
- field: [`_MemberBucket.doc_count: int`](../../../cdm/backend/services/relationship_service.py#L112)
- field: [`_MemberBucket.bills: _Value \| None`](../../../cdm/backend/services/relationship_service.py#L113)
- class: [`_MemberBuckets(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L116)
- field: [`_MemberBuckets.buckets: list[_MemberBucket]`](../../../cdm/backend/services/relationship_service.py#L117)
- field: [`_MemberBuckets.sum_other_doc_count: int`](../../../cdm/backend/services/relationship_service.py#L118)
- field: [`_MemberBuckets.doc_count_error_upper_bound: int`](../../../cdm/backend/services/relationship_service.py#L119)
- class: [`_Missing(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L122)
- field: [`_Missing.doc_count: int`](../../../cdm/backend/services/relationship_service.py#L123)
- class: [`_Counted(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L126)
- field: [`_Counted.doc_count: int`](../../../cdm/backend/services/relationship_service.py#L129)
- field: [`_Counted.first: _Value`](../../../cdm/backend/services/relationship_service.py#L130)
- field: [`_Counted.last: _Value`](../../../cdm/backend/services/relationship_service.py#L131)
- field: [`_Counted.without_member: _Missing`](../../../cdm/backend/services/relationship_service.py#L132)
- function: [`_Counted.role(self, role: LinkRole) -> list[_MemberBucket]`](../../../cdm/backend/services/relationship_service.py#L134)
- function: [`_Counted.congresses(self) -> CongressRange \| None`](../../../cdm/backend/services/relationship_service.py#L141)
- class: [`_ClassBucket(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L147)
- field: [`_ClassBucket.key: VoteClass`](../../../cdm/backend/services/relationship_service.py#L148)
- field: [`_ClassBucket.doc_count: int`](../../../cdm/backend/services/relationship_service.py#L149)
- class: [`_ClassBuckets(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L152)
- field: [`_ClassBuckets.buckets: list[_ClassBucket]`](../../../cdm/backend/services/relationship_service.py#L153)
- class: [`_Totals(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L156)
- field: [`_Totals.counted: _Counted`](../../../cdm/backend/services/relationship_service.py#L157)
- field: [`_Totals.classes: _ClassBuckets \| None`](../../../cdm/backend/services/relationship_service.py#L158)
- class: [`_ActionText(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L161)
- field: [`_ActionText.text: str \| None`](../../../cdm/backend/services/relationship_service.py#L162)
- class: [`StoredRecord(BaseModel)`](../../../cdm/backend/services/relationship_service.py#L165)
- field: [`StoredRecord.id: str`](../../../cdm/backend/services/relationship_service.py#L166)
- field: [`StoredRecord.congress: int \| None`](../../../cdm/backend/services/relationship_service.py#L167)
- field: [`StoredRecord.title: str \| None`](../../../cdm/backend/services/relationship_service.py#L168)
- field: [`StoredRecord.question: str \| None`](../../../cdm/backend/services/relationship_service.py#L169)
- field: [`StoredRecord.purpose: str \| None`](../../../cdm/backend/services/relationship_service.py#L170)
- field: [`StoredRecord.description: str \| None`](../../../cdm/backend/services/relationship_service.py#L171)
- field: [`StoredRecord.type: str \| None`](../../../cdm/backend/services/relationship_service.py#L172)
- field: [`StoredRecord.number: str \| int \| None`](../../../cdm/backend/services/relationship_service.py#L173)
- field: [`StoredRecord.introduced_date: str \| None`](../../../cdm/backend/services/relationship_service.py#L174)
- field: [`StoredRecord.submitted_date: str \| None`](../../../cdm/backend/services/relationship_service.py#L175)
- field: [`StoredRecord.date: str \| None`](../../../cdm/backend/services/relationship_service.py#L176)
- field: [`StoredRecord.legislation_id: str \| None`](../../../cdm/backend/services/relationship_service.py#L177)
- field: [`StoredRecord.amended_bill_id: str \| None`](../../../cdm/backend/services/relationship_service.py#L178)
- field: [`StoredRecord.vote_class: VoteClass \| None`](../../../cdm/backend/services/relationship_service.py#L179)
- field: [`StoredRecord.result: str \| None`](../../../cdm/backend/services/relationship_service.py#L180)
- field: [`StoredRecord.latest_action: _ActionText \| None`](../../../cdm/backend/services/relationship_service.py#L181)
- function: [`StoredRecord.to_record(self, question: RelationshipQuestion) -> RelationshipRecord`](../../../cdm/backend/services/relationship_service.py#L183)
- class: [`MemberPartyLookup()`](../../../cdm/backend/services/relationship_service.py#L200)
- function: [`MemberPartyLookup.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backend/services/relationship_service.py#L206)
- function: [`MemberPartyLookup.members_of(self, parties: set[PartyGroup]) -> set[str]`](../../../cdm/backend/services/relationship_service.py#L209)
- class: [`RelationshipService()`](../../../cdm/backend/services/relationship_service.py#L223)
- function: [`RelationshipService.__init__(self, client: Elasticsearch, scopes: BillScopeResolver, members: MemberService, parties: MemberPartyLookup, reads: QueryReadConfig) -> None`](../../../cdm/backend/services/relationship_service.py#L224)
- function: [`RelationshipService.rank(self, source: RelationshipSource, query: RelationshipQuery, ranked_by: LinkRole, *, parties: set[PartyGroup], limit: int, vote_class: VoteClass \| None=None) -> RankedMembersResponse`](../../../cdm/backend/services/relationship_service.py#L238)
- field: [`RelationshipService.rank.counts: dict[str, Counter[LinkRole]]`](../../../cdm/backend/services/relationship_service.py#L250)
- field: [`RelationshipService.rank.bills: dict[str, int]`](../../../cdm/backend/services/relationship_service.py#L251)
- function: [`RelationshipService.records(self, source: RelationshipSource, query: RelationshipQuery, bioguide_id: str, role: LinkRole, *, page: int, limit: int, vote_class: VoteClass \| None=None) -> RelationshipRecordsResponse`](../../../cdm/backend/services/relationship_service.py#L290)
- function: [`RelationshipService._totals(self, source: RelationshipSource, filters: list[JsonObject], vote_class: VoteClass \| None) -> _Totals`](../../../cdm/backend/services/relationship_service.py#L333)
- field: [`RelationshipService._totals.distinct_bills: JsonObject`](../../../cdm/backend/services/relationship_service.py#L339)
- field: [`RelationshipService._totals.members: JsonObject`](../../../cdm/backend/services/relationship_service.py#L343)
- field: [`RelationshipService._totals.has_member: list[JsonObject]`](../../../cdm/backend/services/relationship_service.py#L349)
- field: [`RelationshipService._totals.aggregations: dict[str, JsonObject]`](../../../cdm/backend/services/relationship_service.py#L352)
- function: [`RelationshipService._class_filter(vote_class: VoteClass \| None) -> list[JsonObject]`](../../../cdm/backend/services/relationship_service.py#L376)
- function: [`RelationshipService._unknown(bioguide_id: str) -> MemberSummary`](../../../cdm/backend/services/relationship_service.py#L380)

## cdm/backend/services/search_service.py

[Source](../../../cdm/backend/services/search_service.py)

- class: [`SearchPage(BaseModel)`](../../../cdm/backend/services/search_service.py#L24)
- field: [`SearchPage.items: list[SearchResultItem]`](../../../cdm/backend/services/search_service.py#L27)
- field: [`SearchPage.total: int`](../../../cdm/backend/services/search_service.py#L28)
- class: [`SearchService()`](../../../cdm/backend/services/search_service.py#L31)
- function: [`SearchService.__init__(self, client: Elasticsearch, states: StateService, bills: BillSearch, members: MemberQueryBuilder, reads: QueryReadConfig) -> None`](../../../cdm/backend/services/search_service.py#L32)
- function: [`SearchService.search(self, query: SearchQuery) -> SearchResponse`](../../../cdm/backend/services/search_service.py#L46)
- field: [`SearchService.search.pages: dict[SearchKind, SearchPage]`](../../../cdm/backend/services/search_service.py#L50)
- function: [`SearchService.search_members(self, query: str, limit: int) -> list[SearchResultItem]`](../../../cdm/backend/services/search_service.py#L68)
- function: [`SearchService._member_results(self, query: str, limit: int, offset: int) -> SearchPage`](../../../cdm/backend/services/search_service.py#L72)
- field: [`SearchService._member_results.body: JsonObject`](../../../cdm/backend/services/search_service.py#L73)
- field: [`SearchService._member_results.items: list[SearchResultItem]`](../../../cdm/backend/services/search_service.py#L88)
- function: [`SearchService._bill_results(self, text: str, query: SearchQuery) -> SearchPage`](../../../cdm/backend/services/search_service.py#L117)
- field: [`SearchService._bill_results.items: list[SearchResultItem]`](../../../cdm/backend/services/search_service.py#L122)
- function: [`SearchService._state_results(self, text: str, limit: int, offset: int) -> SearchPage`](../../../cdm/backend/services/search_service.py#L143)
- function: [`SearchService._normalize_member_id(raw_id: str) -> str`](../../../cdm/backend/services/search_service.py#L155)

## cdm/backend/services/similar_bill_service.py

[Source](../../../cdm/backend/services/similar_bill_service.py)

- class: [`SimilarBillService()`](../../../cdm/backend/services/similar_bill_service.py#L15)
- function: [`SimilarBillService.__init__(self, client: Elasticsearch, store: EmbeddingStore, publications: TopicPublicationStore) -> None`](../../../cdm/backend/services/similar_bill_service.py#L16)
- function: [`SimilarBillService.similar(self, bill_id: str, size: int) -> SimilarBillsResponse`](../../../cdm/backend/services/similar_bill_service.py#L26)

## cdm/backend/services/sponsored_bills.py

[Source](../../../cdm/backend/services/sponsored_bills.py)

- class: [`SponsoredBillReader()`](../../../cdm/backend/services/sponsored_bills.py#L15)
- function: [`SponsoredBillReader.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backend/services/sponsored_bills.py#L16)
- function: [`SponsoredBillReader.by_member(self, member_ids: list[str], congress: int \| None) -> dict[str, list[str]]`](../../../cdm/backend/services/sponsored_bills.py#L19)
- field: [`SponsoredBillReader.by_member.filters: list[JsonObject]`](../../../cdm/backend/services/sponsored_bills.py#L20)
- field: [`SponsoredBillReader.by_member.bills: dict[str, list[str]]`](../../../cdm/backend/services/sponsored_bills.py#L26)

## cdm/backend/services/state_service.py

[Source](../../../cdm/backend/services/state_service.py)

- class: [`StateService()`](../../../cdm/backend/services/state_service.py#L77)
- function: [`StateService.__init__(self, client: Elasticsearch, now: Callable[[], datetime]) -> None`](../../../cdm/backend/services/state_service.py#L78)
- function: [`StateService.list_states(self) -> list[StateSummary]`](../../../cdm/backend/services/state_service.py#L83)
- function: [`StateService.get_districts(self, state_code: str) -> dict[str, Any]`](../../../cdm/backend/services/state_service.py#L91)
- function: [`StateService.get_timeline(self, state_code: str, from_congress: int \| None, to_congress: int \| None) -> StateTimelineResponse`](../../../cdm/backend/services/state_service.py#L97)
- field: [`StateService.get_timeline.house_members: list[TimelineMember]`](../../../cdm/backend/services/state_service.py#L105)
- field: [`StateService.get_timeline.senate_members: list[TimelineMember]`](../../../cdm/backend/services/state_service.py#L106)
- field: [`StateService.get_timeline.seen_terms: set[tuple[str, str, int, int]]`](../../../cdm/backend/services/state_service.py#L107)
- function: [`StateService._member_records(self) -> list[dict[str, Any]]`](../../../cdm/backend/services/state_service.py#L182)
- function: [`StateService._fetch_districts(self, state_code: str) -> dict[str, Any]`](../../../cdm/backend/services/state_service.py#L191)
- function: [`StateService._group_members(members: list[TimelineMember], from_congress: int \| None, to_congress: int \| None) -> list[CongressGroup]`](../../../cdm/backend/services/state_service.py#L217)
- field: [`StateService._group_members.groups: dict[int, dict[str, TimelineMember]]`](../../../cdm/backend/services/state_service.py#L222)

## cdm/backend/services/subject_service.py

[Source](../../../cdm/backend/services/subject_service.py)

- class: [`SubjectService()`](../../../cdm/backend/services/subject_service.py#L30)
- function: [`SubjectService.__init__(self, client: Any) -> None`](../../../cdm/backend/services/subject_service.py#L31)
- function: [`SubjectService.list_subjects(self, congress: int \| None=None, size: int=100) -> SubjectsResponse`](../../../cdm/backend/services/subject_service.py#L34)
- field: [`SubjectService.list_subjects.filters: list[dict[str, Any]]`](../../../cdm/backend/services/subject_service.py#L38)
- function: [`SubjectService.list_policy_area_trends(self, *, size: int=10, start_year: int \| None=None) -> PolicyAreaTrendsResponse`](../../../cdm/backend/services/subject_service.py#L55)
- field: [`SubjectService.list_policy_area_trends.filters: list[dict[str, Any]]`](../../../cdm/backend/services/subject_service.py#L63)
- field: [`SubjectService.list_policy_area_trends.raw: dict[str, tuple[int, dict[int, int]]]`](../../../cdm/backend/services/subject_service.py#L97)
- field: [`SubjectService.list_policy_area_trends.years: set[int]`](../../../cdm/backend/services/subject_service.py#L98)
- field: [`SubjectService.list_policy_area_trends.counts: dict[int, int]`](../../../cdm/backend/services/subject_service.py#L100)
- function: [`SubjectService.member_subject_items(self, bioguide_id: str, size: int=25) -> tuple[list[TopicItem], list[TopicItem]]`](../../../cdm/backend/services/subject_service.py#L126)
- field: [`SubjectService.member_subject_items.filters: list[dict[str, Any]]`](../../../cdm/backend/services/subject_service.py#L130)
- function: [`SubjectService._aggregate(self, filters: list[dict[str, Any]], size: int) -> dict[str, Any] \| None`](../../../cdm/backend/services/subject_service.py#L148)
- function: [`SubjectService._buckets(response: dict[str, Any] \| None, *path: str) -> list[dict[str, Any]]`](../../../cdm/backend/services/subject_service.py#L177)
- field: [`SubjectService._buckets.node: Any`](../../../cdm/backend/services/subject_service.py#L180)
- function: [`SubjectService._weighted(buckets: list[dict[str, Any]]) -> list[TopicItem]`](../../../cdm/backend/services/subject_service.py#L186)

## cdm/backend/services/topic_neighborhood_service.py

[Source](../../../cdm/backend/services/topic_neighborhood_service.py)

- class: [`TopicNeighborhoodQuery(BaseModel)`](../../../cdm/backend/services/topic_neighborhood_service.py#L37)
- field: [`TopicNeighborhoodQuery.kind: CenterKind`](../../../cdm/backend/services/topic_neighborhood_service.py#L38)
- field: [`TopicNeighborhoodQuery.key: str`](../../../cdm/backend/services/topic_neighborhood_service.py#L39)
- field: [`TopicNeighborhoodQuery.neighborhood: NeighborhoodQuery`](../../../cdm/backend/services/topic_neighborhood_service.py#L40)
- class: [`TopicNeighborhoodService()`](../../../cdm/backend/services/topic_neighborhood_service.py#L43)
- function: [`TopicNeighborhoodService.__init__(self, neighborhoods: NeighborhoodService, topics: TopicService, assigned: AssignedBillReader, sponsors: TopicSponsorReader) -> None`](../../../cdm/backend/services/topic_neighborhood_service.py#L44)
- function: [`TopicNeighborhoodService._counts(self, query: TopicNeighborhoodQuery, version: str \| None) -> Counter[str]`](../../../cdm/backend/services/topic_neighborhood_service.py#L56)
- function: [`TopicNeighborhoodService._label(self, query: TopicNeighborhoodQuery, version: str \| None) -> str`](../../../cdm/backend/services/topic_neighborhood_service.py#L72)
- function: [`TopicNeighborhoodService.neighborhood(self, query: TopicNeighborhoodQuery) -> NeighborhoodResponse`](../../../cdm/backend/services/topic_neighborhood_service.py#L82)

## cdm/backend/services/topic_service.py

[Source](../../../cdm/backend/services/topic_service.py)

- function: [`_quarter(date: str) -> str`](../../../cdm/backend/services/topic_service.py#L48)
- class: [`TopicService()`](../../../cdm/backend/services/topic_service.py#L54)
- function: [`TopicService.__init__(self, client: Elasticsearch, analysis_index: str, subjects: SubjectService, publications: TopicPublicationStore \| None=None, read_config: TopicReadConfig \| None=None) -> None`](../../../cdm/backend/services/topic_service.py#L55)
- function: [`TopicService.latest_model_version(self) -> tuple[str \| None, str \| None]`](../../../cdm/backend/services/topic_service.py#L71)
- function: [`TopicService.topic_summaries(self, model_version: str) -> dict[int, TopicSummary]`](../../../cdm/backend/services/topic_service.py#L75)
- field: [`TopicService.topic_summaries.summaries: dict[int, TopicSummary]`](../../../cdm/backend/services/topic_service.py#L93)
- function: [`TopicService.member_assignments(self, bill_ids: list[str], model_version: str) -> list[tuple[str, int]]`](../../../cdm/backend/services/topic_service.py#L119)
- field: [`TopicService.member_assignments.pairs: list[tuple[str, int]]`](../../../cdm/backend/services/topic_service.py#L123)
- function: [`TopicService.member_metasubject_assignments(self, bill_ids: list[str], model_version: str) -> list[tuple[str, int]]`](../../../cdm/backend/services/topic_service.py#L148)
- field: [`TopicService.member_metasubject_assignments.pairs: list[tuple[str, int]]`](../../../cdm/backend/services/topic_service.py#L152)
- function: [`TopicService.list_metasubjects(self) -> MetasubjectsResponse`](../../../cdm/backend/services/topic_service.py#L177)
- function: [`TopicService.list_metasubject_trends(self) -> MetasubjectTrendsResponse`](../../../cdm/backend/services/topic_service.py#L193)
- function: [`TopicService.get_metasubject(self, metasubject_id: int) -> MetasubjectDetailResponse \| None`](../../../cdm/backend/services/topic_service.py#L218)
- function: [`TopicService.related_metasubjects(self, model_version: str, metasubject_id: int) -> list[RelatedMetasubject]`](../../../cdm/backend/services/topic_service.py#L244)
- function: [`TopicService._nearest(target_id: int, centroids: dict[int, np.ndarray], limit: int) -> list[tuple[int, float]]`](../../../cdm/backend/services/topic_service.py#L286)
- function: [`TopicService.related_topics(self, model_version: str, topic_id: int, summaries: dict[int, TopicSummary]) -> list[RelatedTopic]`](../../../cdm/backend/services/topic_service.py#L304)
- function: [`TopicService.list_topics(self) -> TopicsResponse`](../../../cdm/backend/services/topic_service.py#L342)
- function: [`TopicService.list_topic_trends(self, *, size: int=8) -> TopicTrendsResponse`](../../../cdm/backend/services/topic_service.py#L364)
- field: [`TopicService.list_topic_trends.points: dict[int, list[TopicTrendPoint]]`](../../../cdm/backend/services/topic_service.py#L397)
- function: [`TopicService.get_topic(self, topic_id: int, *, top_bills: int=20) -> TopicDetailResponse \| None`](../../../cdm/backend/services/topic_service.py#L425)
- function: [`TopicService.get_bill_topics(self, bill_id: str) -> BillTopicsResponse`](../../../cdm/backend/services/topic_service.py#L498)
- function: [`TopicService.get_member_topics(self, bioguide_id: str) -> MemberTopicsResponse`](../../../cdm/backend/services/topic_service.py#L544)
- function: [`TopicService.get_member_topics.label_of(topic_id: int) -> str`](../../../cdm/backend/services/topic_service.py#L571)
- field: [`TopicService.get_member_topics.totals: Counter[int]`](../../../cdm/backend/services/topic_service.py#L578)
- field: [`TopicService.get_member_topics.buckets: dict[tuple[str, int], int]`](../../../cdm/backend/services/topic_service.py#L589)
- function: [`TopicService._search(self, body: dict[str, Any]) -> dict[str, Any]`](../../../cdm/backend/services/topic_service.py#L615)
- function: [`TopicService._hits(response: dict[str, Any] \| None) -> list[dict[str, Any]]`](../../../cdm/backend/services/topic_service.py#L623)
- function: [`TopicService.metasubject_summaries(self, model_version: str) -> dict[int, MetasubjectSummary]`](../../../cdm/backend/services/topic_service.py#L628)
- function: [`TopicService._metasubject_points(self, model_version: str, metasubject_ids: list[int] \| None=None) -> dict[int, list[TopicTrendPoint]]`](../../../cdm/backend/services/topic_service.py#L662)
- field: [`TopicService._metasubject_points.filters: list[dict[str, Any]]`](../../../cdm/backend/services/topic_service.py#L665)
- field: [`TopicService._metasubject_points.points: dict[int, list[TopicTrendPoint]]`](../../../cdm/backend/services/topic_service.py#L678)
- function: [`TopicService._bill_titles(self, bill_ids: list[str]) -> dict[str, str]`](../../../cdm/backend/services/topic_service.py#L689)
- function: [`TopicService._member_bill_dates(self, bioguide_id: str) -> dict[str, str \| None]`](../../../cdm/backend/services/topic_service.py#L705)

## cdm/backend/services/topic_sponsors.py

[Source](../../../cdm/backend/services/topic_sponsors.py)

- class: [`CenterKind(StrEnum)`](../../../cdm/backend/services/topic_sponsors.py#L24)
- class: [`AssignmentField(StrEnum)`](../../../cdm/backend/services/topic_sponsors.py#L30)
- class: [`SponsorBucket(BaseModel)`](../../../cdm/backend/services/topic_sponsors.py#L35)
- field: [`SponsorBucket.key: str`](../../../cdm/backend/services/topic_sponsors.py#L36)
- field: [`SponsorBucket.doc_count: int`](../../../cdm/backend/services/topic_sponsors.py#L37)
- class: [`SponsorAggregation(BaseModel)`](../../../cdm/backend/services/topic_sponsors.py#L40)
- field: [`SponsorAggregation.buckets: list[SponsorBucket]`](../../../cdm/backend/services/topic_sponsors.py#L41)
- class: [`SponsorAggregations(BaseModel)`](../../../cdm/backend/services/topic_sponsors.py#L44)
- field: [`SponsorAggregations.sponsors: SponsorAggregation`](../../../cdm/backend/services/topic_sponsors.py#L45)
- class: [`SponsorResponse(BaseModel)`](../../../cdm/backend/services/topic_sponsors.py#L48)
- field: [`SponsorResponse.aggregations: SponsorAggregations`](../../../cdm/backend/services/topic_sponsors.py#L49)
- class: [`BillAssignment(BaseModel)`](../../../cdm/backend/services/topic_sponsors.py#L52)
- field: [`BillAssignment.bill_id: str`](../../../cdm/backend/services/topic_sponsors.py#L53)
- field: [`BillAssignment.topic_id: int`](../../../cdm/backend/services/topic_sponsors.py#L54)
- field: [`BillAssignment.metasubject_id: int \| None`](../../../cdm/backend/services/topic_sponsors.py#L55)
- class: [`AssignedBillReader()`](../../../cdm/backend/services/topic_sponsors.py#L58)
- function: [`AssignedBillReader.__init__(self, client: Elasticsearch, analysis_index: str) -> None`](../../../cdm/backend/services/topic_sponsors.py#L61)
- function: [`AssignedBillReader.read(self, field: AssignmentField, value: int, model_version: str) -> list[str]`](../../../cdm/backend/services/topic_sponsors.py#L65)
- function: [`AssignedBillReader.read_all(self, model_version: str) -> list[BillAssignment]`](../../../cdm/backend/services/topic_sponsors.py#L94)
- class: [`TopicSponsorReader()`](../../../cdm/backend/services/topic_sponsors.py#L122)
- function: [`TopicSponsorReader.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backend/services/topic_sponsors.py#L123)
- function: [`TopicSponsorReader._count(self, query: JsonObject) -> Counter[str]`](../../../cdm/backend/services/topic_sponsors.py#L126)
- function: [`TopicSponsorReader._filters(congress: int \| None) -> list[JsonObject]`](../../../cdm/backend/services/topic_sponsors.py#L142)
- field: [`TopicSponsorReader._filters.filters: list[JsonObject]`](../../../cdm/backend/services/topic_sponsors.py#L143)
- function: [`TopicSponsorReader.by_bill_ids(self, bill_ids: Iterable[str], congress: int \| None) -> Counter[str]`](../../../cdm/backend/services/topic_sponsors.py#L148)
- field: [`TopicSponsorReader.by_bill_ids.totals: Counter[str]`](../../../cdm/backend/services/topic_sponsors.py#L150)
- function: [`TopicSponsorReader.by_subject(self, subject: str, congress: int \| None) -> Counter[str]`](../../../cdm/backend/services/topic_sponsors.py#L157)

## cdm/backend/services/vote_breakdown_service.py

[Source](../../../cdm/backend/services/vote_breakdown_service.py)

- field: [`_POSITION_FIELDS: dict[VotePosition, str]`](../../../cdm/backend/services/vote_breakdown_service.py#L19)
- class: [`VoteBreakdownService()`](../../../cdm/backend/services/vote_breakdown_service.py#L37)
- function: [`VoteBreakdownService.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backend/services/vote_breakdown_service.py#L40)
- function: [`VoteBreakdownService.for_vote(self, vote_id: str) -> VoteBreakdownResponse \| None`](../../../cdm/backend/services/vote_breakdown_service.py#L43)
- field: [`VoteBreakdownService.for_vote.source: dict[str, Any]`](../../../cdm/backend/services/vote_breakdown_service.py#L48)
- field: [`VoteBreakdownService.for_vote.grouped: dict[PartyGroup, dict[VotePosition, list[VoteMember]]]`](../../../cdm/backend/services/vote_breakdown_service.py#L57)
- function: [`VoteBreakdownService._members(self, ids: list[str]) -> dict[str, tuple[PartyGroup, VoteMember]]`](../../../cdm/backend/services/vote_breakdown_service.py#L87)
- field: [`VoteBreakdownService._members.found: dict[str, tuple[PartyGroup, VoteMember]]`](../../../cdm/backend/services/vote_breakdown_service.py#L96)
- field: [`VoteBreakdownService._members.source: dict[str, Any]`](../../../cdm/backend/services/vote_breakdown_service.py#L98)

## cdm/backend/services/vote_service.py

[Source](../../../cdm/backend/services/vote_service.py)

- class: [`VoteService()`](../../../cdm/backend/services/vote_service.py#L53)
- function: [`VoteService.__init__(self, client: Elasticsearch) -> None`](../../../cdm/backend/services/vote_service.py#L56)
- function: [`VoteService.for_bill(self, bill_id: str, limit: int=100) -> BillVotesResponse`](../../../cdm/backend/services/vote_service.py#L59)
- field: [`VoteService.for_bill.merged: dict[_DedupeKey, VoteSummary]`](../../../cdm/backend/services/vote_service.py#L65)
- function: [`VoteService.recent(self, limit: int) -> RecentVotesResponse`](../../../cdm/backend/services/vote_service.py#L78)
- function: [`VoteService._recent_vote(cls, hit: dict[str, Any]) -> RecentVote`](../../../cdm/backend/services/vote_service.py#L92)
- field: [`VoteService._recent_vote.source: dict[str, Any]`](../../../cdm/backend/services/vote_service.py#L93)
- function: [`VoteService._dedupe_key(vote: VoteSummary) -> _DedupeKey`](../../../cdm/backend/services/vote_service.py#L103)
- function: [`VoteService._rollcall_votes(self, key: BillKey, limit: int) -> list[VoteSummary]`](../../../cdm/backend/services/vote_service.py#L106)
- function: [`VoteService._house_votes(self, key: BillKey, limit: int) -> list[VoteSummary]`](../../../cdm/backend/services/vote_service.py#L116)
- function: [`VoteService._rollcall_summary(hit: dict[str, Any]) -> VoteSummary`](../../../cdm/backend/services/vote_service.py#L126)
- field: [`VoteService._rollcall_summary.source: dict[str, Any]`](../../../cdm/backend/services/vote_service.py#L127)
- function: [`VoteService._house_summary(hit: dict[str, Any]) -> VoteSummary`](../../../cdm/backend/services/vote_service.py#L152)
- field: [`VoteService._house_summary.source: dict[str, Any]`](../../../cdm/backend/services/vote_service.py#L153)

## cdm/backend/streaming.py

[Source](../../../cdm/backend/streaming.py)

- class: [`FileStream(StreamingResponse)`](../../../cdm/backend/streaming.py#L11)
- function: [`FileStream.__init__(self, parts: Generator[str], *, name: str, media_type: str) -> None`](../../../cdm/backend/streaming.py#L12)
- async function: [`FileStream.__call__(self, scope: Scope, receive: Receive, send: Send) -> None`](../../../cdm/backend/streaming.py#L19)
