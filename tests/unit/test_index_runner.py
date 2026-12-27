from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from elasticsearch import Elasticsearch
from redis import Redis

from cdm.config.app_config import IndexingConfig
from cdm.ingest.archive import SQLiteRecordArchive
from cdm.ingest.redis_stream import StreamEntry
from cdm.jobs.payloads import IndexPayload
from cdm.jobs.store import JobKind, JobStore
from cdm.store.batch_indexing import IndexOutcome, StreamIndexer
from cdm.workers.index_runner import IndexJobRunner


class TestIndexDestinations:
    @pytest.mark.parametrize("target", ["congress-legislation-staging", "", "  "])
    def test_missing_explicit_target_fails_before_consuming_stream(
        self, tmp_path: Path, target: str
    ) -> None:
        store = JobStore(tmp_path / "jobs.sqlite3", repair=False)
        payload = IndexPayload(
            stream="source-stream",
            resource="bill",
            target_index=target,
        )
        first = store.create(JobKind.INDEX, "first", payload.to_json())
        second = store.create(JobKind.INDEX, "second", payload.to_json())
        unrelated = store.create(
            JobKind.INDEX,
            "unrelated",
            payload.model_copy(update={"target_index": "other-staging"}).to_json(),
        )
        client = Mock(spec=Elasticsearch, indices=Mock())
        client.indices.exists.return_value = False
        redis = Mock(spec=Redis)
        runner = IndexJobRunner(
            store, redis, client, IndexingConfig(), default_group="indexers"
        )

        with pytest.raises(ValueError, match="Explicit index target"):
            runner.run(first["id"])

        redis.assert_not_called()
        assert not redis.method_calls
        client.indices.create.assert_not_called()
        failed = store.get(second["id"])
        assert failed is not None
        assert failed["status"] == "failed"
        assert failed["last_error"] is not None
        assert "Explicit index target" in failed["last_error"]
        queued = store.get(unrelated["id"])
        assert queued is not None
        assert queued["status"] == "queued"

    @pytest.mark.parametrize("target", [None, "congress-legislation-staging"])
    def test_existing_destination_is_forwarded_unchanged(
        self, tmp_path: Path, target: str | None
    ) -> None:
        store = JobStore(tmp_path / "jobs.sqlite3", repair=False)
        payload = IndexPayload(
            stream="source-stream", resource="bill", target_index=target
        )
        job = store.create(JobKind.INDEX, "first", payload.to_json())
        client = Mock(spec=Elasticsearch, indices=Mock())
        client.indices.exists.return_value = True
        runner = IndexJobRunner(
            store, Mock(spec=Redis), client, IndexingConfig(), default_group="indexers"
        )
        outcome = IndexOutcome(
            stream=payload.stream,
            resource=payload.resource,
            indexed=1,
            batches=1,
            pending=0,
            stream_length=1,
        )
        with (
            patch.object(
                runner._indexer, "index", return_value={job["id"]: outcome}
            ) as index,
            patch("cdm.workers.index_runner.IndexManager") as manager,
        ):
            result = runner.run(job["id"])

        assert result.model_dump()["indexed"] == 1
        assert index.call_args.kwargs["target_index"] == target
        if target is None:
            manager.return_value.create.assert_called_once_with(
                "legislation", exists_ok=True
            )
        else:
            manager.assert_not_called()


class TestStreamFailures:
    @pytest.mark.parametrize("fail_first", [False, True])
    def test_large_stream_read_respects_bulk_bound_and_stops_on_failure(
        self, fail_first: bool
    ) -> None:
        redis = Mock(spec=Redis)
        redis.xpending.return_value = {"pending": 0}
        redis.xlen.return_value = 5
        redis.xack.return_value = 1
        indexer = StreamIndexer(
            redis, Mock(spec=Elasticsearch), batch_docs=2, default_group="indexers"
        )
        entries = [
            (
                f"{number}-0",
                StreamEntry(resource="bill", record={"id": f"bill:118:hr:{number}"}),
            )
            for number in range(1, 6)
        ]
        payload = IndexPayload(stream="source-stream", resource="bill", batch_size=500)
        with (
            patch(
                "cdm.store.batch_indexing.RedisRecordStream.read_batch",
                side_effect=[entries, []],
            ) as read,
            patch("cdm.store.batch_indexing.bulk_upsert") as bulk,
        ):
            if fail_first:
                bulk.side_effect = RuntimeError("write rejected")
            outcomes = indexer.index(
                {"job": payload}, resource="bill", target_index=None,
                replace=False, preserve_raw=False,
            )

        assert [len(call.args[2]) for call in bulk.call_args_list] == (
            [2] if fail_first else [2, 2, 1]
        )
        assert all(call.kwargs["count"] <= 2 for call in read.call_args_list)
        if fail_first:
            assert isinstance(outcomes["job"], RuntimeError)
            redis.xack.assert_not_called()
        else:
            outcome = outcomes["job"]
            assert isinstance(outcome, IndexOutcome)
            assert outcome.indexed == 5
            assert outcome.batches == 3
            assert [
                call.args[2:] for call in redis.xack.call_args_list
            ] == [("1-0", "2-0"), ("3-0", "4-0"), ("5-0",)]

    @pytest.mark.parametrize("destination_exists", [False, True])
    def test_failed_write_leaves_the_entire_batch_unacknowledged(
        self, destination_exists: bool
    ) -> None:
        client = Mock(spec=Elasticsearch, indices=Mock())
        client.indices.exists.return_value = destination_exists
        client.mget.return_value = Mock(body={"docs": []})
        redis = Mock(spec=Redis)
        indexer = StreamIndexer(redis, client, batch_docs=2, default_group="indexers")
        entries = [
            (
                f"{number}-0",
                StreamEntry(resource="bill", record={"id": f"bill:118:hr:{number}"}),
            )
            for number in (1, 2)
        ]
        payload = IndexPayload(
            stream="source-stream",
            resource="bill",
            target_index="congress-legislation-staging",
        )
        with (
            patch(
                "cdm.store.batch_indexing.RedisRecordStream.read_batch",
                side_effect=[entries, []],
            ),
            patch(
                "cdm.store.bill_writer.bulk",
                return_value=(1, [{"update": {"status": 400}}]),
            ) as bulk,
        ):
            outcomes = indexer.index(
                {"job": payload},
                resource=payload.resource,
                target_index=payload.target_index,
                replace=False,
                preserve_raw=False,
            )

        assert isinstance(
            outcomes["job"], RuntimeError if destination_exists else ValueError
        )
        redis.xack.assert_not_called()
        if destination_exists:
            bulk.assert_called_once()
        else:
            bulk.assert_not_called()


class TestReplayCompleteness:
    @pytest.mark.parametrize("replayed", [0, 1, 2])
    def test_archive_replay_is_a_complete_snapshot_not_additive_progress(
        self, tmp_path: Path, replayed: int
    ) -> None:
        store = JobStore(tmp_path / "jobs.sqlite3", repair=False)
        runner = IndexJobRunner(
            store,
            Mock(spec=Redis),
            Mock(spec=Elasticsearch),
            IndexingConfig(),
            default_group="indexers",
        )
        payload = IndexPayload(stream="overlapping", resource="bill", expected_count=2)
        outcome = IndexOutcome(
            stream=payload.stream,
            resource=payload.resource,
            indexed=1,
            batches=1,
            pending=0,
            stream_length=1,
        )
        with patch.object(runner._replayer, "replay", return_value=replayed):
            if replayed < 2:
                with pytest.raises(RuntimeError, match="expected at least 2"):
                    runner._check_complete(payload, outcome)
            else:
                runner._check_complete(payload, outcome)
        assert outcome.replayed_from_archive == replayed


class TestArchiveOnlyJobs:
    @staticmethod
    def job(store: JobStore, root: Path, name: str, records: int, expected: int) -> str:
        archive = SQLiteRecordArchive(root / name, 1)
        archive.write_many(
            "bill",
            [
                {"id": f"bill:119:hr:{number}", "congress": 119, "type": "hr"}
                for number in range(1, records + 1)
            ],
        )
        archive.engine.dispose()
        payload = IndexPayload(
            stream=f"unpublished-{name}", resource="bill", batch_size=500,
            expected_count=expected, archive_root=str(root / name), archive_only=True,
        )
        return store.create(JobKind.INDEX, name, payload.to_json())["id"]

    @staticmethod
    def runner(store: JobStore, redis: Mock) -> IndexJobRunner:
        client = Mock(spec=Elasticsearch, indices=Mock())
        client.indices.exists.return_value = True
        return IndexJobRunner(
            store, redis, client, IndexingConfig(index_batch_docs=2),
            default_group="indexers",
        )

    def test_records_come_from_the_archive_in_bounded_writes(
        self, tmp_path: Path
    ) -> None:
        store = JobStore(tmp_path / "jobs.sqlite3", repair=False)
        first = self.job(store, tmp_path, "first", 5, 5)
        other = self.job(store, tmp_path, "other", 1, 1)
        redis = Mock(spec=Redis)
        with patch("cdm.workers.index_runner.bulk_upsert") as write:
            result = self.runner(store, redis).run(first)
        assert [len(call.args[2]) for call in write.call_args_list] == [2, 2, 1]
        assert result.indexed == 5
        assert store.get(first)["status"] == "succeeded"
        assert store.get(other)["status"] == "queued"
        assert not redis.method_calls

    def test_an_incomplete_archive_does_not_succeed(self, tmp_path: Path) -> None:
        store = JobStore(tmp_path / "jobs.sqlite3", repair=False)
        job = self.job(store, tmp_path, "short", 1, 2)
        with (
            patch("cdm.workers.index_runner.bulk_upsert"),
            pytest.raises(RuntimeError, match="expected at least 2"),
        ):
            self.runner(store, Mock(spec=Redis)).run(job)
        assert store.get(job)["status"] != "succeeded"
