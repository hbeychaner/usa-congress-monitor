"""Daily GovInfo ZIP refresh: scheduling, revalidation and changed-entry indexing."""

from __future__ import annotations

import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
from redis import Redis

from cdm.config.app_config import GovInfoConfig, LedgerConfig, RedisConfig
from cdm.ingest.archive import SQLiteRecordArchive
from cdm.ingest.govinfo import (
    GovInfoDiscovery,
    GovInfoDownloader,
    GovInfoDownloadError,
    GovInfoPackage,
    GovInfoParseError,
)
from cdm.jobs.payloads import IndexPayload
from cdm.jobs.store import JobKind, JobRow, JobStatus, JobStore
from cdm.utils.json_types import JsonObject
from cdm.utils.rate_limiter import TokenBucket
from cdm.workers.dispatch import JobDispatcher, JobSubmitter
from cdm.workers.govinfo_runner import GovInfoCollectionSpec, GovInfoPackageRunner
from cdm.workers.maintenance import GovInfoRefreshScheduler, RetentionService
from cdm.workers.results import JobResult

FIRST_DAY = datetime(2026, 12, 1, 5, tzinfo=UTC)


class StatusZip:
    """Builds BILLSTATUS ZIP bytes from bill numbers and titles."""

    @staticmethod
    def build(titles: dict[int, str]) -> bytes:
        buffer = BytesIO()
        with zipfile.ZipFile(buffer, "w") as handle:
            for number, title in titles.items():
                handle.writestr(
                    f"BILLSTATUS-119hr{number}.xml",
                    f"<billStatus><bill><title>{title}</title><actions/></bill></billStatus>",
                )
        return buffer.getvalue()


class Response:
    def __init__(self, status_code: int, content: bytes, version: str) -> None:
        self.status_code = status_code
        self.content = content
        self.headers = {"Last-Modified": version}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size: int) -> Iterator[bytes]:
        del chunk_size
        yield self.content


class Upstream:
    """Serves one ZIP and honors If-Modified-Since like govinfo.gov."""

    def __init__(self, content: bytes) -> None:
        self.statuses: list[int] = []
        self.version = 0
        self.publish(content)

    def publish(self, content: bytes) -> None:
        self.content = content
        self.version += 1

    def get(self, url: str, **kwargs: object) -> Response:
        headers = kwargs.get("headers")
        assert isinstance(headers, dict)
        version = f"version-{self.version}"
        unchanged = headers.get("If-Modified-Since") == version
        status = 304 if unchanged else 200
        self.statuses.append(status)
        return Response(status, b"" if unchanged else self.content, version)


class OneZipDiscovery(GovInfoDiscovery):
    def list_congress_packages(
        self, congress: int, **_: object
    ) -> list[GovInfoPackage]:
        return [self.collection_zip_package("BILLSTATUS", congress, "hr")]


class RefreshHarness:
    """Real ledger, archive and downloader; fake broker, Redis and HTTP."""

    def __init__(
        self, root: Path, upstream: Upstream, *, batch_records: int = 500
    ) -> None:
        self.root = root
        self.upstream = upstream
        self.store = JobStore(root / "jobs.sqlite3")
        self.dispatcher = Mock(spec=JobDispatcher)
        self.redis = Mock(spec=Redis)
        self.submitter = JobSubmitter(self.store, self.dispatcher)
        self.scheduler = GovInfoRefreshScheduler(self.submitter, OneZipDiscovery())
        self.scheduler.OUTDIR = str(root / "govinfo")
        self.runner = GovInfoPackageRunner(
            self.store, self.redis, self.submitter, self.dispatcher,
            RedisConfig(), upstream, Mock(spec=TokenBucket),
            batch_records,
        )

    def schedule(self, day: int) -> list[str]:
        return self.scheduler.run(FIRST_DAY + timedelta(days=day))[1]

    def refresh(self, day: int) -> JobResult:
        (job_id,) = self.schedule(day)
        return self.runner.run(job_id)

    def index_jobs(self) -> list[JobRow]:
        return self.store.jobs(JobKind.INDEX.value)

    def titles(self, result: JobResult) -> list[str]:
        assert result.index_jobs
        return self.job_titles(result.index_jobs[0])

    def job_titles(self, index_job: str) -> list[str]:
        payload = IndexPayload.model_validate(self.store.get(index_job)["payload"])
        assert payload.archive_root is not None
        archive = SQLiteRecordArchive(Path(payload.archive_root), 1, read_only=True)
        records = archive.records(payload.resource)
        archive.engine.dispose()
        assert payload.expected_count == len(records)
        return [str(record["title"]) for record in records]


@pytest.fixture
def harness(tmp_path: Path) -> RefreshHarness:
    return RefreshHarness(tmp_path, Upstream(StatusZip.build({1: "One", 2: "Two"})))


def test_every_day_queues_the_zip_once(harness: RefreshHarness) -> None:
    for day in range(3):
        queued = harness.schedule(day)
        assert len(queued) == 1
        harness.store.mark_running(queued[0])
        harness.store.mark_succeeded(queued[0])
        assert harness.schedule(day) == []


def test_unchanged_zip_is_revalidated_without_index_work(
    harness: RefreshHarness,
) -> None:
    assert harness.titles(harness.refresh(0)) == ["One", "Two"]
    result = harness.refresh(1)
    assert harness.upstream.statuses == [200, 304]
    assert result.index_jobs == []
    assert len(harness.index_jobs()) == 1


def test_only_changed_and_new_bills_are_indexed(harness: RefreshHarness) -> None:
    harness.refresh(0)
    harness.upstream.publish(StatusZip.build({1: "One", 2: "Two amended", 3: "Three"}))
    assert harness.titles(harness.refresh(1)) == ["Two amended", "Three"]


def test_republished_zip_with_same_bills_creates_no_index_job(
    harness: RefreshHarness,
) -> None:
    harness.refresh(0)
    harness.upstream.publish(StatusZip.build({2: "Two", 1: "One"}))
    assert harness.refresh(1).index_jobs == []
    assert harness.upstream.statuses == [200, 200]


def test_failure_before_index_job_is_durable_keeps_the_change(
    harness: RefreshHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    (job_id,) = harness.schedule(0)
    with monkeypatch.context() as patch:
        patch.setattr(
            harness.submitter, "submit", Mock(side_effect=ConnectionError("lost"))
        )
        with pytest.raises(ConnectionError):
            harness.runner.run(job_id)
    harness.store.mark_retrying(job_id, "lost")
    assert harness.titles(harness.runner.run(job_id)) == ["One", "Two"]
    assert harness.upstream.statuses == [200, 304]


def test_amendments_in_a_changed_bill_are_indexed_too(tmp_path: Path) -> None:
    amendment = (
        "</title><amendments><amendment><congress>119</congress><type>SAMDT</type>"
        "<number>5</number></amendment></amendments><title>"
    )
    harness = RefreshHarness(
        tmp_path, Upstream(StatusZip.build({1: f"One{amendment}", 2: f"Two{amendment}"}))
    )
    jobs = harness.refresh(0).index_jobs or []
    payloads = [
        IndexPayload.model_validate(harness.store.get(job)["payload"]) for job in jobs
    ]
    # Both bills list the same amendment, which is stored once.
    assert [(p.resource, p.expected_count, p.part) for p in payloads] == [
        ("bill", 2, 1), ("amendment", 1, 2),
    ]


def test_parser_upgrade_reindexes_an_unchanged_zip(
    harness: RefreshHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    harness.refresh(0)
    for spec in harness.runner._collections.values():
        monkeypatch.setattr(spec, "parser_version", "next")
    assert harness.titles(harness.refresh(1)) == ["One", "Two"]


def test_one_bad_bill_fails_visibly_without_blocking_the_rest(
    harness: RefreshHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = next(iter(harness.runner._collections.values()))
    parse = spec.parser.parse

    class PickyParser:
        broken = True

        def parse(self, xml: bytes | str, package: GovInfoPackage) -> JsonObject:
            if self.broken and package.package_id.endswith("hr2"):
                raise GovInfoParseError("bad bill")
            return parse(xml, package)

    parser = PickyParser()
    assert isinstance(spec, GovInfoCollectionSpec)
    monkeypatch.setattr(spec, "parser", parser)
    (job_id,) = harness.schedule(0)
    with pytest.raises(GovInfoParseError, match="BILLSTATUS-119hr2.xml"):
        harness.runner.run(job_id)
    (index_job,) = harness.index_jobs()
    assert harness.titles(JobResult(index_jobs=[index_job["id"]])) == ["One"]
    parser.broken = False
    assert harness.titles(harness.refresh(1)) == ["Two"]


def test_succeeded_refresh_is_not_run_twice(harness: RefreshHarness) -> None:
    (job_id,) = harness.schedule(0)
    harness.runner.run(job_id)
    assert harness.store.get(job_id)["status"] == JobStatus.SUCCEEDED
    assert harness.runner.run(job_id).skipped is True


def test_missing_artifact_is_downloaded_in_full(tmp_path: Path) -> None:
    upstream = Upstream(b"content")
    package = GovInfoDiscovery().collection_zip_package("BILLSTATUS", 119, "hr")
    GovInfoDownloader(tmp_path, session=upstream).download(package).unlink()
    restored = GovInfoDownloader(tmp_path, session=upstream).download(
        package, force=True
    )
    assert restored.read_bytes() == b"content"
    assert upstream.statuses == [200, 200]


def test_archive_accepts_a_full_house_sized_batch(tmp_path: Path) -> None:
    archive = SQLiteRecordArchive(tmp_path, 1)
    archive.write_many(
        "bill", [{"id": f"bill:119:hr:{number}"} for number in range(100_000)]
    )
    assert archive.contains("bill", "bill:119:hr:99999")
    archive.engine.dispose()


def test_missing_text_zip_does_not_fall_back_to_a_single_bill(tmp_path: Path) -> None:
    session = Mock()
    session.get.return_value = Response(404, b"", "")
    package = GovInfoDiscovery().collection_zip_package("BILLS", 119, "hr", session=1)

    with pytest.raises(GovInfoDownloadError):
        GovInfoDownloader(tmp_path, session=session).download(package)

    session.get.assert_called_once()


class TestBoundedBatches:
    @pytest.fixture
    def batched(self, tmp_path: Path) -> RefreshHarness:
        titles = {number: f"Bill {number}" for number in range(1, 6)}
        return RefreshHarness(
            tmp_path, Upstream(StatusZip.build(titles)), batch_records=2
        )

    def test_each_part_has_its_own_archive_and_count(
        self, batched: RefreshHarness
    ) -> None:
        result = batched.refresh(0)
        assert result.index_jobs is not None
        assert [batched.job_titles(job) for job in result.index_jobs] == [
            ["Bill 1", "Bill 2"], ["Bill 3", "Bill 4"], ["Bill 5"],
        ]
        payloads = [
            IndexPayload.model_validate(batched.store.get(job)["payload"])
            for job in result.index_jobs
        ]
        assert [payload.part for payload in payloads] == [1, 2, 3]
        assert all(payload.archive_only for payload in payloads)
        assert len({payload.stream for payload in payloads}) == 3
        assert not batched.redis.method_calls
        # Retention finds the owning job from the stream name.
        assert {
            RetentionService.stream_source_job_id(payload.stream)
            for payload in payloads
        } == {result.job_id}

    def test_interrupted_run_repeats_only_the_unfinished_parts(
        self, batched: RefreshHarness, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        submit = batched.submitter.submit
        failing = Mock(side_effect=[submit, ConnectionError("lost")])

        def interrupted(*args: object, **kwargs: object) -> JobRow:
            return failing()(*args, **kwargs)

        (job_id,) = batched.schedule(0)
        with monkeypatch.context() as patch:
            patch.setattr(batched.submitter, "submit", interrupted)
            with pytest.raises(ConnectionError):
                batched.runner.run(job_id)
        batched.store.mark_failed(job_id, "lost")
        batched.store.requeue(job_id)
        result = batched.runner.run(job_id)
        assert result.index_jobs is not None
        assert [batched.job_titles(job) for job in result.index_jobs] == [
            ["Bill 3", "Bill 4"], ["Bill 5"],
        ]
        streams = [job["payload"]["stream"] for job in batched.index_jobs()]
        assert len(streams) == len(set(streams)) == 3


class MissingZip:
    """govinfo.gov before the first files of a Congress or session exist."""

    def get(self, url: str, **_: object) -> requests.Response:
        response = requests.Response()
        response.status_code, response.url = 404, url
        return response


class TestNewCongress:
    def runner(self, root: Path) -> tuple[RefreshHarness, GovInfoPackageRunner]:
        harness = RefreshHarness(root, Upstream(b""))
        return harness, GovInfoPackageRunner(
            harness.store, harness.redis, harness.submitter, harness.dispatcher,
            RedisConfig(), MissingZip(), Mock(spec=TokenBucket), 500,
        )

    def test_unpublished_files_of_a_new_congress_are_not_failures(
        self, tmp_path: Path
    ) -> None:
        harness, runner = self.runner(tmp_path)
        congresses, jobs = harness.scheduler.run(datetime(2027, 1, 5, tzinfo=UTC))
        assert (congresses, len(jobs)) == ([120, 119], 2)
        assert runner.run(jobs[0]).status == GovInfoPackageRunner.NOT_PUBLISHED
        assert harness.store.get(jobs[0])["status"] == JobStatus.SUCCEEDED

    def test_a_missing_file_of_an_established_congress_fails(
        self, tmp_path: Path
    ) -> None:
        harness, runner = self.runner(tmp_path)
        (job_id,) = harness.schedule(0)
        with pytest.raises(GovInfoDownloadError):
            runner.run(job_id)


class TestStreamRelease:
    def test_only_settled_and_unprotected_streams_are_deleted(
        self, tmp_path: Path
    ) -> None:
        store = JobStore(tmp_path / "jobs.sqlite3")
        for name in ("done", "indexing", "running"):
            store.create(JobKind.GOVINFO_BULK.value, f"govinfo_bulk:{name}", {})
            store.mark_running(f"govinfo_bulk:{name}")
        store.mark_succeeded("govinfo_bulk:done")
        store.mark_succeeded("govinfo_bulk:indexing")
        streams = {
            name: f"congress:ingest:govinfo_bulk:{name}:bill.1.1"
            for name in ("done", "indexing", "running", "unknown")
        }
        store.create(
            JobKind.INDEX.value, "index:1",
            {"stream": streams["indexing"], "resource": "bill"},
        )
        redis_client = Mock(spec=Redis)
        redis_client.scan_iter.return_value = [
            name.encode() for name in streams.values()
        ]
        archive = tmp_path / "govinfo" / "govinfo_bulk:orphan"
        archive.mkdir(parents=True)
        service = RetentionService(
            store, redis_client, LedgerConfig(),
            GovInfoConfig(govinfo_archive_root=archive.parent), tmp_path,
        )
        assert service.release_streams() == 1
        redis_client.delete.assert_called_once_with(streams["done"].encode())
        assert archive.is_dir()
