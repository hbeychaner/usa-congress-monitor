"""Composition root for ingestion, indexing and maintenance workers."""

from collections.abc import Callable
from datetime import UTC, datetime
from functools import cached_property, partial
from pathlib import Path

import requests
from elasticsearch import Elasticsearch
from redis import Redis
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

from cdm.backup.destination import BackupDestination, RcloneDestination
from cdm.backup.exporters import IndexExporter, LedgerExporter, TreeArchiver
from cdm.backup.models import BackupError
from cdm.backup.payload import SecretGuard
from cdm.backup.restore import IndexRestorer
from cdm.backup.retention import RetentionPolicy
from cdm.backup.service import BackupService, RevisionReader
from cdm.config.app_config import ENV_FILES, REPO_ROOT
from cdm.config.sources import SourceCatalog
from cdm.container import Container
from cdm.data_collection.client import get_client
from cdm.graph.store import GraphStore
from cdm.ingest.bill_text_pages import (
    BillTextList,
    BillTextLoader,
    BillTextPageDownloader,
    BillTextPageParser,
    StoredBillText,
)
from cdm.ingest.changed_records import (
    ChangedRecordSelector,
    IndexedMarkerReader,
    RecheckSchedule,
)
from cdm.ingest.govinfo import GovInfoDiscovery
from cdm.ingest.missing_details import (
    DETAIL_TARGETS,
    DetailTarget,
    MissingDetailLoader,
    MissingDetailReader,
)
from cdm.ingest.motion_texts import BillActionMotionTexts
from cdm.ingest.record_library import RecordLibrary
from cdm.ingest.stale_bills import IndexedBillStateReader
from cdm.ingest.unchecked_bills import UncheckedBillReader
from cdm.ingest.vote_classes import VoteClassifier
from cdm.ingest.voteview import VoteIngestor, VoteviewClient
from cdm.jobs.payloads import IndexPayload
from cdm.jobs.store import JobKind
from cdm.store.client import ElasticClientFactory
from cdm.store.index_manager import IndexManager
from cdm.store.opensearch import bulk_upsert, read_alias
from cdm.topics.cleanup import AnalyticsCleanup, CleanupRequest
from cdm.utils.rate_limiter import SharedTokenBucket, TokenBucket
from cdm.workers.backup_runner import BackupJobs, BackupRunner
from cdm.workers.celery_app import celery_app
from cdm.workers.failures import FailureClassifier
from cdm.workers.govinfo_runner import (
    GovInfoBatchRunner,
    GovInfoPackageRunner,
    ReconciliationRunner,
)
from cdm.workers.heartbeat import JobHeartbeat
from cdm.workers.index_runner import IndexJobRunner
from cdm.workers.ingest_runner import IngestJobRunner
from cdm.workers.maintenance import (
    ActiveJobProbe,
    GovInfoRefreshScheduler,
    JobRecoveryService,
    QueueDepthProbe,
    RetentionService,
)
from cdm.workers.missing_details_runner import MissingDetailsRunner
from cdm.workers.planners import (
    INGEST_CONCURRENCY,
    CoverageGapPlanner,
    DailyIngestPlanner,
    DetailBackfillPlanner,
    MissingDetailPlanner,
    StaticRefreshPlanner,
    UncheckedBillPlanner,
    VoteRefreshPlanner,
)
from cdm.workers.results import TaskRetrier
from cdm.workers.source_refresh import SourceRefreshScheduler
from cdm.workers.vote_runner import VoteRefreshRunner


class OperationsContainer(Container):
    """Builds operational services without importing analytics implementations."""

    @cached_property
    def elastic_client(self) -> Elasticsearch:
        config = self.config.elastic
        return ElasticClientFactory(config).create(
            request_timeout=config.es_worker_timeout_seconds
        )

    @cached_property
    def analytics_cleanup(self) -> AnalyticsCleanup:
        return AnalyticsCleanup(
            self.elastic_client, self.topic_publications, GraphStore(self.elastic_client),
            self.perspective_repository, self.retirement_reporter, self.job_store,
            requests.Session(), self.config.analytics_retention,
            self.config.elastic.embeddings_index, self.job_dispatcher,
            self.config.queue.analytics_defer_seconds,
        )

    def enqueue_analytics_cleanup(self, parent_job_id: str) -> None:
        self.job_submitter.submit(
            JobKind.ANALYTICS_CLEANUP,
            CleanupRequest(
                request_id=parent_job_id, parent_job_id=parent_job_id,
            ).model_dump(mode="json"),
            dispatch_existing=False,
        )

    @cached_property
    def redis_client(self) -> Redis:
        return Redis.from_url(self.config.redis.redis_url)

    @cached_property
    def job_heartbeat(self) -> JobHeartbeat:
        return JobHeartbeat(self.job_store, self.config.queue.job_heartbeat_seconds)

    @cached_property
    def failure_classifier(self) -> FailureClassifier:
        return FailureClassifier()

    @cached_property
    def task_retrier(self) -> TaskRetrier:
        return TaskRetrier(self.job_store, self.config.queue, self.failure_classifier)

    @cached_property
    def govinfo_session(self) -> requests.Session:
        return requests.Session()

    @cached_property
    def govinfo_rate_limiter(self) -> TokenBucket:
        return TokenBucket(rate_per_hour=self.config.govinfo.govinfo_rate_limit_per_hour)

    @cached_property
    def congress_rate_limiter(self) -> TokenBucket:
        return SharedTokenBucket(
            self.redis_client, self.config.congress_api.ingest_rate_limit_key,
            rate=self.config.congress_api.request_rate,
        )

    @cached_property
    def bill_state_reader(self) -> IndexedBillStateReader:
        return IndexedBillStateReader(self.elastic_client, read_alias("bill"))

    @cached_property
    def changed_record_selector(self) -> ChangedRecordSelector:
        return ChangedRecordSelector(
            IndexedMarkerReader(self.elastic_client),
            RecheckSchedule(self.config.congress_api.detail_recheck_weeks),
            partial(datetime.now, UTC),
        )

    @cached_property
    def record_library(self) -> RecordLibrary:
        return RecordLibrary(self.config.ledger.record_library_root)

    @cached_property
    def ingest_runner(self) -> IngestJobRunner:
        return IngestJobRunner(
            self.job_store, self.redis_client, self.job_submitter,
            self.config.redis, self.config.congress_api, self.bill_state_reader,
            self.changed_record_selector, self.record_library, self.congress_rate_limiter,
            self.config.indexing.ingest_partial_index_every,
            self.job_dispatcher, self.config.queue,
        )

    @cached_property
    def govinfo_package_runner(self) -> GovInfoPackageRunner:
        return GovInfoPackageRunner(
            self.job_store, self.redis_client, self.job_submitter,
            self.job_dispatcher, self.config.redis, self.govinfo_session,
            self.govinfo_rate_limiter,
            self.config.govinfo.govinfo_index_batch_records,
        )

    @cached_property
    def govinfo_batch_runner(self) -> GovInfoBatchRunner:
        return GovInfoBatchRunner(self.job_store, self.job_dispatcher)

    @cached_property
    def reconciliation_runner(self) -> ReconciliationRunner:
        return ReconciliationRunner(self.job_store, self.elastic_client)

    @cached_property
    def index_runner(self) -> IndexJobRunner:
        return IndexJobRunner(
            self.job_store, self.redis_client, self.elastic_client,
            self.config.indexing, self.config.redis.redis_consumer_group,
        )

    @cached_property
    def vote_ingestor(self) -> VoteIngestor:
        return VoteIngestor(
            self.elastic_client,
            VoteviewClient(self.config.voteview.voteview_cache_dir),
            VoteClassifier(BillActionMotionTexts(self.elastic_client)),
        )

    @cached_property
    def vote_refresh_runner(self) -> VoteRefreshRunner:
        return VoteRefreshRunner(self.job_store, self.vote_ingestor)

    def missing_detail_loader(self, target: DetailTarget) -> MissingDetailLoader:
        return MissingDetailLoader(
            target,
            MissingDetailReader(self.elastic_client, target),
            partial(
                get_client, self.config.congress_api.congress_api_key,
                rate_limiter=self.congress_rate_limiter,
            ),
            partial(bulk_upsert, self.elastic_client, target.resource),
            self.record_library.archive(target.library),
            INGEST_CONCURRENCY,
        )

    @cached_property
    def missing_details_runner(self) -> MissingDetailsRunner:
        return MissingDetailsRunner(
            self.job_store,
            {
                target.resource: self.missing_detail_loader(target)
                for target in DETAIL_TARGETS
            },
            IndexManager(self.elastic_client), self.config.queue.ingest_max_failed_share,
        )

    @cached_property
    def page_session(self) -> requests.Session:
        """Retries short outages, so one busy moment does not lose a page."""
        session = requests.Session()
        retry = Retry(total=5, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504))
        session.mount("https://", HTTPAdapter(max_retries=retry))
        return session

    def bill_text_loader(self, submit: Callable[[IndexPayload], None]) -> BillTextLoader:
        config = self.config.bill_text_pages
        return BillTextLoader(
            BillTextList(self.page_session, config), StoredBillText(self.elastic_client),
            BillTextPageDownloader(
                self.page_session, TokenBucket(config.bill_text_per_hour), config
            ),
            BillTextPageParser(), config, submit,
        )

    @cached_property
    def backup_destination(self) -> BackupDestination:
        if not self.config.backup.backup_remote:
            raise BackupError("BACKUP_REMOTE is not set; see the operations runbook")
        return RcloneDestination(self.config.backup)

    @cached_property
    def index_restorer(self) -> IndexRestorer:
        return IndexRestorer(self.elastic_client)

    @cached_property
    def backup_service(self) -> BackupService:
        config = self.config.backup
        return BackupService(
            config, self.backup_destination,
            (
                IndexExporter(self.elastic_client, config),
                TreeArchiver(config, self.job_store),
                LedgerExporter(Path(self.config.ledger.job_db_path)),
            ),
            self.index_restorer, RetentionPolicy(config),
            SecretGuard.from_env_files(ENV_FILES), RevisionReader(REPO_ROOT),
            lambda: str(self.elastic_client.info()["version"]["number"]),
        )

    @cached_property
    def backup_jobs(self) -> BackupJobs:
        return BackupJobs(self.job_submitter)

    @cached_property
    def backup_runner(self) -> BackupRunner:
        return BackupRunner(self.job_store, lambda: self.backup_service)

    @cached_property
    def source_refresh_scheduler(self) -> SourceRefreshScheduler:
        sources = SourceCatalog()
        return SourceRefreshScheduler(
            self.job_store,
            self.job_submitter,
            sources,
            DailyIngestPlanner(),
            CoverageGapPlanner(self.job_store, self.config.ledger),
            StaticRefreshPlanner(sources),
            VoteRefreshPlanner(),
            DetailBackfillPlanner(sources),
            UncheckedBillPlanner(lambda: UncheckedBillReader(self.elastic_client)),
            MissingDetailPlanner(lambda: [
                MissingDetailReader(self.elastic_client, target)
                for target in DETAIL_TARGETS
            ]),
        )

    @cached_property
    def queue_depth_probe(self) -> QueueDepthProbe:
        return QueueDepthProbe(celery_app)

    @cached_property
    def active_job_probe(self) -> ActiveJobProbe:
        return ActiveJobProbe(celery_app)

    @cached_property
    def recovery_service(self) -> JobRecoveryService:
        return JobRecoveryService(
            self.job_store, self.redis_client, self.job_dispatcher,
            self.queue_depth_probe, self.failure_classifier,
            self.config.queue, self.active_job_probe,
        )

    @cached_property
    def retention_service(self) -> RetentionService:
        return RetentionService(
            self.job_store, self.redis_client, self.config.ledger, self.config.govinfo,
        )

    @cached_property
    def govinfo_refresh_scheduler(self) -> GovInfoRefreshScheduler:
        return GovInfoRefreshScheduler(self.job_submitter, GovInfoDiscovery())
