"""Composition root for API reads and durable job submission."""

from __future__ import annotations

from datetime import UTC, datetime
from functools import cached_property, partial

from elasticsearch import Elasticsearch
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from cdm.backend.services.admin_service import AdminService
from cdm.backend.services.bill_chart import BillChartService
from cdm.backend.services.bill_counters import (
    BillAggregator,
    FilterCounters,
    TopicCounters,
)
from cdm.backend.services.bill_counts import BillCountService
from cdm.backend.services.bill_export import BillExportService
from cdm.backend.services.bill_scope_resolver import BillScopeResolver
from cdm.backend.services.bill_search import BillFilterCompiler, BillSearch
from cdm.backend.services.bill_service import BillService
from cdm.backend.services.bill_vote_index import BillVoteIndex
from cdm.backend.services.committee_service import CommitteeService
from cdm.backend.services.graph_service import GraphService
from cdm.backend.services.member_metasubject_overlay import (
    MemberMetasubjectOverlayBuilder,
)
from cdm.backend.services.member_service import MemberService
from cdm.backend.services.member_subject_overlay import MemberSubjectOverlayBuilder
from cdm.backend.services.member_ties import MemberTieService
from cdm.backend.services.member_topic_overlay import MemberTopicOverlayBuilder
from cdm.backend.services.neighborhood_service import NeighborhoodService
from cdm.backend.services.party_service import PartyService
from cdm.backend.services.relationship_service import (
    MemberPartyLookup,
    RelationshipService,
)
from cdm.backend.services.search_service import SearchService
from cdm.backend.services.similar_bill_service import SimilarBillService
from cdm.backend.services.sponsored_bills import SponsoredBillReader
from cdm.backend.services.state_service import STATE_CODES, StateService
from cdm.backend.services.subject_service import SubjectService
from cdm.backend.services.topic_neighborhood_service import TopicNeighborhoodService
from cdm.backend.services.topic_service import TopicService
from cdm.backend.services.topic_sponsors import AssignedBillReader, TopicSponsorReader
from cdm.backend.services.vote_breakdown_service import VoteBreakdownService
from cdm.backend.services.vote_service import VoteService
from cdm.backup.status import BackupStatusService
from cdm.config import AppConfig
from cdm.config.bill_lists import BillListPolicy
from cdm.config.query_reads import QueryReadConfig
from cdm.config.sources import SourceCatalog
from cdm.coverage.catalog import CoverageCatalog
from cdm.coverage.service import CoverageService
from cdm.graph.store import GraphStore
from cdm.jobs.analytics import AnalyticsJobs
from cdm.jobs.freshness import SourceFreshnessService
from cdm.jobs.store import JobStore
from cdm.store.bill_merge import BillMerger
from cdm.store.bill_repair import BillListRepair
from cdm.store.bill_scan import BillScan
from cdm.store.bill_search import BillFinder, BillQueryBuilder
from cdm.store.bill_writer import BillWriter
from cdm.store.client import ElasticClientFactory
from cdm.store.embedding_store import EmbeddingStore
from cdm.store.member_search import MemberQueryBuilder
from cdm.store.perspective_repository import PerspectiveRepository
from cdm.store.topic_publication import TopicPublicationStore
from cdm.topics.retirement import RetirementReporter
from cdm.utils.lemmatize import try_lemmatize_query
from cdm.utils.ollama_client import OllamaClient
from cdm.utils.topic_labeler import TopicLabeler
from cdm.workers.celery_app import celery_app
from cdm.workers.dispatch import JobDispatcher, JobSubmitter


class Container:
    """Builds and caches shared collaborators from one ``AppConfig``.

    Tests and scripts construct a Container with their own config, or replace
    individual providers by assigning to the cached attribute.
    """

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    @cached_property
    def job_store(self) -> JobStore:
        return JobStore(self.config.ledger.job_db_path, repair=False)

    @cached_property
    def job_dispatcher(self) -> JobDispatcher:
        return JobDispatcher(celery_app, self.config.queue)

    @cached_property
    def job_submitter(self) -> JobSubmitter:
        return JobSubmitter(self.job_store, self.job_dispatcher)

    @cached_property
    def analytics_jobs(self) -> AnalyticsJobs:
        return AnalyticsJobs(self.job_store, self.job_dispatcher)

    @cached_property
    def elastic_client(self) -> Elasticsearch:
        return ElasticClientFactory(self.config.elastic).create()

    @cached_property
    def bill_list_repair(self) -> BillListRepair:
        policy = BillListPolicy()
        merger = BillMerger(policy)
        return BillListRepair(
            self.elastic_client, merger,
            BillWriter(self.elastic_client, merger), policy,
        )

    @cached_property
    def ollama_client(self) -> OllamaClient:
        return OllamaClient(self.config.ollama)

    @cached_property
    def topic_labeler(self) -> TopicLabeler:
        return TopicLabeler(self.ollama_client)

    def embedding_store(
        self,
        model: str | None = None,
        *,
        index: str | None = None,
    ) -> EmbeddingStore:
        model = model or self.config.embedding.embedding_model
        return EmbeddingStore(
            self.elastic_client,
            model,
            index=index
            if index is not None
            else EmbeddingStore.namespace(self.config.elastic.embeddings_index, model),
            batch_docs=self.config.embedding.embedding_batch_docs,
        )

    @cached_property
    def topic_publications(self) -> TopicPublicationStore:
        return TopicPublicationStore(
            self.elastic_client, self.config.elastic.analysis_index
        )

    @cached_property
    def retirement_reporter(self) -> RetirementReporter:
        return RetirementReporter(
            self.topic_publications,
            GraphStore(self.elastic_client),
            self.config.elastic.embeddings_index,
        )

    @cached_property
    def perspective_repository(self) -> PerspectiveRepository:
        return PerspectiveRepository(
            self.elastic_client, self.config.elastic.analysis_index
        )

    @cached_property
    def party_service(self) -> PartyService:
        return PartyService(
            self.perspective_repository,
            self.config.perspective,
            self.topic_publications,
        )

    @cached_property
    def similar_bill_service(self) -> SimilarBillService:
        return SimilarBillService(
            self.elastic_client,
            self.embedding_store(index=self.config.elastic.embeddings_index),
            self.topic_publications,
        )

    @cached_property
    def committee_service(self) -> CommitteeService:
        return CommitteeService(self.elastic_client)

    @cached_property
    def bill_service(self) -> BillService:
        return BillService(
            self.elastic_client, self.bill_search, self.bill_vote_index,
            self.config.query_reads, self.bill_scan,
        )

    @cached_property
    def bill_export_service(self) -> BillExportService:
        return BillExportService(
            self.bill_search, self.bill_scan, self.source_freshness_service,
            self.config.query_reads.export_row_limit,
        )

    @cached_property
    def bill_scan(self) -> BillScan:
        return BillScan(self.elastic_client, self.config.query_reads.cursor_keep_alive)

    @cached_property
    def bill_vote_index(self) -> BillVoteIndex:
        return BillVoteIndex(self.elastic_client, self.config.query_reads)

    @cached_property
    def bill_scope_resolver(self) -> BillScopeResolver:
        return BillScopeResolver(
            self.elastic_client,
            self.topic_service,
            AssignedBillReader(self.elastic_client, self.config.elastic.analysis_index),
        )

    @cached_property
    def bill_search(self) -> BillSearch:
        return BillSearch(
            self.bill_finder, self.bill_filter_compiler, self.config.query_reads
        )

    @cached_property
    def bill_filter_compiler(self) -> BillFilterCompiler:
        return BillFilterCompiler(self.bill_vote_index, self.bill_scope_resolver)

    @cached_property
    def bill_count_service(self) -> BillCountService:
        return BillCountService(
            self.bill_aggregator, self.bill_finder, self.bill_filter_compiler,
            self.filter_counters, self.config.query_reads,
            self.config.bill_search.counted_values,
        )

    @cached_property
    def bill_chart_service(self) -> BillChartService:
        return BillChartService(
            self.bill_aggregator, self.bill_finder, self.bill_filter_compiler,
            self.filter_counters, self.source_freshness_service, self.config.query_reads,
        )

    @cached_property
    def bill_aggregator(self) -> BillAggregator:
        return BillAggregator(self.elastic_client)

    @cached_property
    def filter_counters(self) -> FilterCounters:
        assigned = AssignedBillReader(
            self.elastic_client, self.config.elastic.analysis_index
        )
        return FilterCounters(
            self.elastic_client, TopicCounters(self.topic_service, assigned)
        )

    @cached_property
    def bill_finder(self) -> BillFinder:
        settings = self.config.bill_search
        return BillFinder(
            self.elastic_client, BillQueryBuilder(try_lemmatize_query, settings), settings
        )

    @cached_property
    def vote_service(self) -> VoteService:
        return VoteService(self.elastic_client)

    @cached_property
    def vote_breakdown_service(self) -> VoteBreakdownService:
        return VoteBreakdownService(self.elastic_client)

    @cached_property
    def state_service(self) -> StateService:
        return StateService(self.elastic_client, partial(datetime.now, UTC))

    @cached_property
    def search_service(self) -> SearchService:
        return SearchService(
            self.elastic_client, self.state_service, self.bill_search,
            MemberQueryBuilder(STATE_CODES), self.config.query_reads,
        )

    @cached_property
    def subject_service(self) -> SubjectService:
        return SubjectService(self.elastic_client)

    @cached_property
    def topic_service(self) -> TopicService:
        return TopicService(
            self.elastic_client,
            self.config.elastic.analysis_index,
            self.subject_service,
            self.topic_publications,
        )

    @cached_property
    def member_service(self) -> MemberService:
        return MemberService(
            self.elastic_client, self.search_service, self.config.query_reads
        )

    @cached_property
    def jobs_engine(self) -> Engine:
        return create_engine(f"sqlite:///{self.config.ledger.job_db_path}")

    @cached_property
    def admin_service(self) -> AdminService:
        return AdminService(
            self.elastic_client, self.config, self.jobs_engine, self.coverage_catalog
        )

    @cached_property
    def coverage_catalog(self) -> CoverageCatalog:
        return CoverageCatalog()

    @cached_property
    def coverage_service(self) -> CoverageService:
        return CoverageService(
            self.elastic_client, self.coverage_catalog, self.config.coverage,
            partial(datetime.now, UTC),
        )

    @cached_property
    def source_freshness_service(self) -> SourceFreshnessService:
        return SourceFreshnessService(
            self.job_store, SourceCatalog(), self.config.scheduler.catalog
        )

    @cached_property
    def backup_status_service(self) -> BackupStatusService:
        return BackupStatusService(
            self.job_store, self.config.scheduler.catalog, self.config.backup
        )

    @cached_property
    def graph_service(self) -> GraphService:
        return GraphService(
            GraphStore(self.elastic_client),
            self.member_service,
            self.topic_publications,
            self.config.query_reads,
        )

    @cached_property
    def sponsored_bills(self) -> SponsoredBillReader:
        return SponsoredBillReader(self.elastic_client)

    @cached_property
    def neighborhood_service(self) -> NeighborhoodService:
        return NeighborhoodService(
            self.graph_service,
            self.member_service,
            MemberTopicOverlayBuilder(self.sponsored_bills, self.topic_service),
            MemberSubjectOverlayBuilder(self.elastic_client),
            MemberMetasubjectOverlayBuilder(self.sponsored_bills, self.topic_service),
        )

    @cached_property
    def member_tie_service(self) -> MemberTieService:
        return MemberTieService(
            self.elastic_client, GraphStore(self.elastic_client),
            self.member_service, self.config.query_reads,
        )

    @cached_property
    def relationship_service(self) -> RelationshipService:
        return RelationshipService(
            self.elastic_client,
            self.bill_scope_resolver,
            self.member_service,
            MemberPartyLookup(self.elastic_client),
            QueryReadConfig(),
        )

    @cached_property
    def topic_neighborhood_service(self) -> TopicNeighborhoodService:
        return TopicNeighborhoodService(
            self.neighborhood_service,
            self.topic_service,
            AssignedBillReader(self.elastic_client, self.config.elastic.analysis_index),
            TopicSponsorReader(self.elastic_client),
        )
