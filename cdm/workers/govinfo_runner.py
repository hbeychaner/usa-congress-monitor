"""Runners for GovInfo package, batch, and reconciliation jobs."""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from enum import StrEnum
from pathlib import Path
from typing import Protocol

import requests
from elasticsearch import Elasticsearch
from kombu.exceptions import OperationalError
from redis import Redis

from cdm.config.app_config import RedisConfig
from cdm.contracts.hydration import HydrationAssessment
from cdm.ingest.archive import JsonlRecordArchive
from cdm.ingest.billstatus_amendments import BillStatusAmendments
from cdm.ingest.govinfo import (
    GovInfoBillsParser,
    GovInfoBillStatusParser,
    GovInfoBillSummaryParser,
    GovInfoDownloader,
    GovInfoDownloadError,
    GovInfoHttpSession,
    GovInfoManifestStore,
    GovInfoPackage,
    GovInfoParseError,
)
from cdm.ingest.govinfo_refresh import (
    GovInfoRefreshWorkspace,
    GovInfoZip,
    ZipXmlFile,
)
from cdm.ingest.reconciliation import replay_govinfo_archives
from cdm.ingest.redis_stream import RedisRecordStream
from cdm.ingest.source_contract import SnapshotEvidence, SourceCheck, SourceMetadata
from cdm.jobs.payloads import (
    GovInfoBatchPayload,
    GovInfoPackagePayload,
    IndexPayload,
    ReconcilePayload,
)
from cdm.jobs.store import JobKind, JobRow, JobStore
from cdm.utils.json_types import JsonObject
from cdm.utils.rate_limiter import TokenBucket
from cdm.workers.dispatch import JobDispatcher, JobSubmitter
from cdm.workers.results import JobResult, SkippedClaim

_LOGGER = logging.getLogger(__name__)


class GovInfoCollection(StrEnum):
    BILLSTATUS = "BILLSTATUS"
    BILLSUM = "BILLSUM"
    BILLS = "BILLS"


class GovInfoRecordParser(Protocol):
    def parse(self, xml: bytes | str, package: GovInfoPackage) -> JsonObject: ...


class GovInfoCollectionSpec:
    """How one GovInfo collection is parsed and which resource it feeds."""

    def __init__(
        self, parser: GovInfoRecordParser, resource: str, parser_version: str
    ) -> None:
        self.parser = parser
        self.resource = resource
        self.parser_version = parser_version


@dataclass(frozen=True)
class SourceEvidence:
    """What was fetched, when, and by which version of the parser."""

    artifact_hash: str
    check: SourceCheck

    @property
    def checked_at(self) -> str | None:
        fetched_at = self.check.fetched_at
        return fetched_at.isoformat() if fetched_at is not None else None


@dataclass
class ZipOutcome:
    index_jobs: list[str] = field(default_factory=list)
    rejected: list[str] = field(default_factory=list)


class GovInfoPackageRunner:
    """Download, normalize, archive, and queue one GovInfo package."""

    MAX_REPORTED_REJECTIONS = 5
    NOT_PUBLISHED = "not_published"
    _AMENDMENT = "amendment"

    def __init__(
        self,
        store: JobStore,
        redis_client: Redis,
        submitter: JobSubmitter,
        dispatcher: JobDispatcher,
        redis_config: RedisConfig,
        session: GovInfoHttpSession | requests.Session,
        rate_limiter: TokenBucket,
        batch_records: int,
    ) -> None:
        self._batch_records = batch_records
        self._store = store
        self._redis = redis_client
        self._submitter = submitter
        self._dispatcher = dispatcher
        self._redis_config = redis_config
        self._session = session
        self._rate_limiter = rate_limiter
        self._collections = {
            GovInfoCollection.BILLSTATUS: GovInfoCollectionSpec(
                GovInfoBillStatusParser(), "bill", "govinfo-billstatus-v5"
            ),
            GovInfoCollection.BILLSUM: GovInfoCollectionSpec(
                GovInfoBillSummaryParser(), "bill", "govinfo-billsum-v2"
            ),
            GovInfoCollection.BILLS: GovInfoCollectionSpec(
                GovInfoBillsParser(), "bill_text", "govinfo-bills-v1"
            ),
        }

    def run(self, job_id: str) -> JobResult:
        job = self._store.mark_running(job_id, update_windows=False)
        if job is None:
            return SkippedClaim(self._store).result(job_id)
        payload = GovInfoPackagePayload.model_validate(job["payload"])
        package = GovInfoPackage(
            package_id=payload.package_id,
            collection=payload.collection,
            congress=payload.congress,
            measure_type=payload.measure_type,
            url=payload.url,
            session=payload.session,
            version_code=payload.version_code,
        )
        try:
            spec = self._collections[GovInfoCollection(package.collection)]
        except ValueError:
            raise ValueError(
                f"Unsupported GovInfo collection: {package.collection}"
            ) from None
        if payload.refresh_date is not None:
            try:
                return self._refresh(job, payload, package, spec)
            except GovInfoDownloadError as exc:
                if not (exc.not_found and payload.may_be_unpublished):
                    raise
                self._store.mark_succeeded(job_id)
                return JobResult(job_id=job_id, status=self.NOT_PUBLISHED)
        outdir = Path(payload.outdir) / job_id
        manifest = GovInfoManifestStore(outdir / "govinfo.sqlite3")
        downloader = GovInfoDownloader(
            outdir,
            manifest_store=manifest,
            session=self._session,
            rate_limiter=self._rate_limiter,
        )
        artifact = downloader.download(package)
        evidence = self._evidence(manifest, package, artifact)
        if artifact.suffix.lower() == ".zip":
            outcome = self._index_zip(
                job, payload, package, spec, evidence, GovInfoZip(artifact).files()
            )
            if not outcome.index_jobs and not outcome.rejected:
                raise ValueError(
                    f"GovInfo ZIP package contains no XML entries: {package.package_id}"
                )
        else:
            record = self._parse_one_record(
                spec, artifact.read_bytes(), package, evidence
            )
            outcome = ZipOutcome(
                index_jobs=[
                    self._queue_index(
                        job, payload, spec, [(package.package_id, record)], evidence
                    )
                ]
            )
            self._dispatch_index(outcome.index_jobs)
        manifest.upsert(
            package,
            status="parsed",
            path=str(artifact),
            byte_count=artifact.stat().st_size,
            sha256=evidence.artifact_hash,
            parser_version=spec.parser_version,
            fetched_at=evidence.checked_at,
        )
        return self._complete(job_id, package, spec, outcome)

    def _refresh(
        self,
        job: JobRow,
        payload: GovInfoPackagePayload,
        package: GovInfoPackage,
        spec: GovInfoCollectionSpec,
    ) -> JobResult:
        """Revalidate a ZIP and queue only the bills that changed inside it."""
        with GovInfoRefreshWorkspace.exclusive(
            Path(payload.outdir), package.package_id
        ) as workspace:
            manifest = GovInfoManifestStore(workspace.manifest_path)
            try:
                artifact = GovInfoDownloader(
                    workspace.root,
                    manifest_store=manifest,
                    session=self._session,
                    rate_limiter=self._rate_limiter,
                ).download(package, force=True)
                evidence = self._evidence(manifest, package, artifact)
            finally:
                manifest.engine.dispose()

            def mark(files: list[ZipXmlFile]) -> None:
                workspace.mark_processed(
                    workspace.version(file, spec.parser_version) for file in files
                )

            outcome = self._index_zip(
                job, payload, package, spec, evidence,
                workspace.changed_entries(artifact, spec.parser_version),
                on_queued=mark,
            )
        return self._complete(job["id"], package, spec, outcome)

    def _index_zip(
        self,
        job: JobRow,
        payload: GovInfoPackagePayload,
        package: GovInfoPackage,
        spec: GovInfoCollectionSpec,
        evidence: SourceEvidence,
        files: Iterable[ZipXmlFile],
        on_queued: Callable[[list[ZipXmlFile]], None] | None = None,
    ) -> ZipOutcome:
        """Queue bounded index jobs, so memory never depends on the ZIP's size."""
        outcome = ZipOutcome()
        records: list[tuple[str, JsonObject]] = []
        # Keyed by identity, because two bills can list the same amendment.
        amendments: dict[str, JsonObject] = {}
        parsed: list[ZipXmlFile] = []
        # A rebuild writes bills to an index of its own, which holds no amendments.
        has_amendments = (
            package.collection == GovInfoCollection.BILLSTATUS
            and payload.target_index is None
        )

        def flush() -> None:
            if not records:
                return
            queued: list[str] = []
            for resource, batch in (
                (spec.resource, records), (self._AMENDMENT, list(amendments.items()))
            ):
                if batch:
                    queued.append(self._queue_index(
                        job, payload, spec, batch, evidence, resource=resource,
                        part=len(outcome.index_jobs) + len(queued) + 1,
                    ))
            outcome.index_jobs.extend(queued)
            # Marked only after the index job is durable, so a crash repeats work.
            if on_queued is not None:
                on_queued(parsed)
            self._dispatch_index(queued)
            records.clear()
            amendments.clear()
            parsed.clear()

        for file in files:
            entry_package = self._entry_package(package, Path(file.name))
            try:
                record = self._parse_one_record(
                    spec, file.content, entry_package, evidence
                )
            except (ValueError, ET.ParseError) as exc:
                _LOGGER.warning("Rejected %s: %s", file.name, exc)
                outcome.rejected.append(file.name)
                continue
            records.append((entry_package.package_id, record))
            if has_amendments:
                for amendment in BillStatusAmendments(file.content).records():
                    amendments[str(amendment["id"])] = amendment
            parsed.append(file)
            if len(records) >= self._batch_records:
                flush()
        flush()
        return outcome

    @classmethod
    def _evidence(
        cls, manifest: GovInfoManifestStore, package: GovInfoPackage, artifact: Path
    ) -> SourceEvidence:
        return SourceEvidence(
            artifact_hash=GovInfoDownloader._sha256(artifact),
            check=cls._source_check(manifest, package),
        )

    @staticmethod
    def _source_check(
        manifest: GovInfoManifestStore, package: GovInfoPackage
    ) -> SourceCheck:
        metadata = manifest.get(package)
        if metadata is None:
            raise RuntimeError(
                f"Missing durable source-fetch evidence: {package.package_id}"
            )
        return SourceCheck.model_validate(metadata)

    @staticmethod
    def _entry_package(package: GovInfoPackage, entry: Path) -> GovInfoPackage:
        """Describe one ZIP member by its canonical per-file identity and URL."""
        return replace(
            package,
            package_id=entry.stem,
            url=f"{package.url.rsplit('/', 1)[0]}/{entry.name}",
        )

    def _complete(
        self,
        job_id: str,
        package: GovInfoPackage,
        spec: GovInfoCollectionSpec,
        outcome: ZipOutcome,
    ) -> JobResult:
        if outcome.rejected:
            raise GovInfoParseError(
                f"{package.package_id}: {len(outcome.rejected)} files could not be "
                f"parsed; the others were queued: "
                f"{', '.join(outcome.rejected[:self.MAX_REPORTED_REJECTIONS])}"
            )
        self._store.mark_succeeded(job_id)
        return JobResult(
            job_id=job_id, index_jobs=outcome.index_jobs, resource=spec.resource
        )

    def _dispatch_index(self, index_jobs: list[str]) -> None:
        for index_job_id in index_jobs:
            try:
                self._dispatcher.dispatch(JobKind.INDEX, index_job_id)
            except (OperationalError, ConnectionError):
                # The durable index row remains queued for periodic recovery.
                pass

    def _queue_index(
        self,
        job: JobRow,
        payload: GovInfoPackagePayload,
        spec: GovInfoCollectionSpec,
        records: list[tuple[str, JsonObject]],
        evidence: SourceEvidence,
        *,
        part: int | None = None,
        resource: str | None = None,
    ) -> str:
        """Archive records, publish single packages, and create the index job."""
        resource = resource or spec.resource
        job_id, attempt = job["id"], int(job["attempts"])
        snapshot_root = Path(payload.outdir) / (
            f"{job_id}:{evidence.artifact_hash}:{spec.parser_version}"
            f":{evidence.checked_at}"
        )
        stream_name = RedisRecordStream.stream_name(job_id, resource)
        if part is not None:
            # Each part needs its own archive to verify its own count.
            snapshot_root /= f"attempt-{attempt}-part-{part}"
            stream_name = f"{stream_name}.{attempt}.{part}"
        archive = JsonlRecordArchive(snapshot_root, attempt)
        if part is not None:
            archive.write_many(resource, [record for _, record in records])
        else:
            stream = RedisRecordStream(
                self._redis, stream_name, maxlen=self._redis_config.redis_stream_maxlen
            )
            for record_id, record in records:
                archive.write(resource, record, record_id=record_id)
                stream.publish(resource, record)
        expected_count = len(records)
        index_payload = IndexPayload(
            stream=stream_name,
            resource=resource,
            batch_size=1 if expected_count <= 1 else min(500, expected_count),
            preserve_raw=True,
            consumer_group=self._redis_config.redis_consumer_group,
            expected_count=expected_count,
            archive_root=str(snapshot_root),
            target_index=payload.target_index,
            replace=payload.replace,
            # A re-parse must not collide with the previous run's succeeded index job.
            source_attempt=attempt,
        )
        if part is not None:
            # A full ZIP refresh would otherwise fill Redis with archived records.
            index_payload.part = part
            index_payload.archive_only = True
        index_job = self._submitter.submit(
            JobKind.INDEX, index_payload.to_json(), dispatch=False
        )
        return index_job["id"]

    def _parse_one_record(
        self,
        spec: GovInfoCollectionSpec,
        xml_bytes: bytes,
        package: GovInfoPackage,
        evidence: SourceEvidence,
    ) -> JsonObject:
        record = spec.parser.parse(xml_bytes, package)
        record["source_checked_at"] = evidence.checked_at
        provenance = SourceMetadata.model_validate(record["source_metadata"])
        provenance.sha256 = evidence.artifact_hash
        provenance.parser_version = spec.parser_version
        record["source_metadata"] = provenance.model_dump(
            mode="json", exclude_none=True
        )
        if spec.resource == "bill":
            record["hydration_assessment"] = HydrationAssessment(
                source=provenance.source,
                reason="GovInfo source evidence does not assess Congress API detail retrieval.",
            ).model_dump(mode="json")
        if "source_snapshot" in record:
            snapshot = SnapshotEvidence.model_validate(record["source_snapshot"])
            snapshot.checked_at = evidence.check.fetched_at
            record["source_snapshot"] = snapshot.model_dump(mode="json")
        return record


class GovInfoBatchRunner:
    """Fan out a durable batch into independently retryable package tasks."""

    def __init__(self, store: JobStore, dispatcher: JobDispatcher) -> None:
        self._store = store
        self._dispatcher = dispatcher

    def run(self, batch_id: str) -> JobResult:
        batch = self._store.mark_running(batch_id)
        if batch is None:
            return SkippedClaim(self._store).result(batch_id)
        payload = GovInfoBatchPayload.model_validate(batch["payload"])
        for package_job_id in payload.job_ids:
            self._dispatcher.dispatch(JobKind.GOVINFO_BULK, package_job_id)
        self._store.mark_succeeded(batch_id)
        return JobResult(job_id=batch_id, packages_dispatched=payload.job_ids)


class ReconciliationRunner:
    """Replay archived GovInfo records into a validated staging index."""

    def __init__(self, store: JobStore, client: Elasticsearch) -> None:
        self._store = store
        self._client = client

    def run(self, job_id: str) -> JobResult:
        job = self._store.mark_running(job_id)
        if job is None:
            return SkippedClaim(self._store).result(job_id)
        payload = ReconcilePayload.model_validate(job["payload"])
        result = replay_govinfo_archives(
            Path(payload.archive_root),
            self._client,
            target_index=payload.target_index,
            report_path=Path(payload.report_path),
            preserve_raw=payload.preserve_raw,
        )
        response = JobResult.model_validate({"job_id": job_id, **result})
        self._store.mark_succeeded(job_id)
        return response
