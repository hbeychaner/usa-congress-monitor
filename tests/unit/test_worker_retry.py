from datetime import UTC, date, datetime, timedelta

import pytest
import redis
import requests
from kombu.exceptions import OperationalError as BrokerError

from cdm.contracts.hydration import FullTextDownloadError
from cdm.workers.failures import FailureClassifier
from cdm.workers.planners import BillRepairPlanner, DailyIngestPlanner

CLASSIFIER = FailureClassifier()
_is_transient = CLASSIFIER.is_transient
_is_retryable_error = CLASSIFIER.is_retryable_error


def _http_error(status_code: int) -> requests.HTTPError:
    response = requests.Response()
    response.status_code = status_code
    return requests.HTTPError(response=response)


def test_server_and_rate_limit_errors_are_transient():
    assert _is_transient(_http_error(429))
    assert _is_transient(_http_error(500))
    assert _is_transient(_http_error(503))


def test_client_errors_are_terminal():
    assert not _is_transient(_http_error(400))
    assert not _is_transient(ValueError("invalid model"))


def test_network_errors_are_transient():
    assert _is_transient(requests.Timeout("timed out"))
    assert _is_transient(requests.ConnectionError("disconnected"))
    assert _is_transient(
        requests.exceptions.ChunkedEncodingError("Response ended prematurely")
    )
    assert _is_transient(RuntimeError("database is locked"))


def test_recovery_only_targets_transient_error_messages():
    assert _is_retryable_error("server error: 500")
    assert _is_retryable_error("server error: 429")
    assert _is_retryable_error("Connection closed by server.")
    assert _is_retryable_error("Response ended prematurely")
    assert _is_retryable_error("sqlite3.OperationalError: database is locked")
    assert not _is_retryable_error("invalid model field")


def test_daily_payload_uses_overlapping_incremental_resources() -> None:
    payloads = [
        payload.to_json() for payload in DailyIngestPlanner().payloads(date(2025, 6, 15))
    ]
    resources = [payload["resources"] for payload in payloads]
    payload = payloads[0]

    assert payload["mode"] == "daily_incremental"
    assert ["bill"] not in resources
    assert ["amendment"] not in resources
    assert payload["from_date"] == "2025-06-13T00:00:00Z"
    assert payload["to_date"] == "2025-06-15T23:59:59Z"
    assert payload["congress"] == 119
    assert "item_resources" not in payload


class TestBillRepairPlanner:
    REQUESTED = datetime(2026, 12, 27, 9, tzinfo=UTC)

    def test_named_bills_are_fetched_whatever_their_indexed_state(self) -> None:
        payload = BillRepairPlanner().payload(
            119, ["bill:119:s:2", "bill:119:hr:1"], self.REQUESTED
        )
        assert payload.bill_ids == ["bill:119:hr:1", "bill:119:s:2"]
        assert not payload.refresh_stale
        assert payload.resources == payload.item_resources == ["bill"]
        assert payload.bill_text_optional and payload.index and payload.fetch_items

    def test_without_names_only_missing_or_outdated_bills_are_fetched(self) -> None:
        payload = BillRepairPlanner().payload(119, [], self.REQUESTED)
        assert payload.refresh_stale and payload.bill_ids is None

    def test_repeating_a_repair_creates_a_new_job(self) -> None:
        first, second = (
            BillRepairPlanner().payload(119, [], self.REQUESTED + timedelta(hours=hour))
            for hour in range(2)
        )
        assert first.to_json() != second.to_json()


class TestFullTextFailureClassification:
    @pytest.mark.parametrize(
        ("cause", "expected"),
        [
            (requests.ConnectionError("remote disconnected"), True),
            (requests.ReadTimeout("slow response"), True),
            (_http_error(429), True),
            (_http_error(503), True),
            (_http_error(404), False),
            (_http_error(400), False),
            (ValueError("invalid text"), False),
            (None, False),
        ],
    )
    def test_only_chained_transient_request_errors_retry(
        self, cause: BaseException | None, expected: bool
    ) -> None:
        error = FullTextDownloadError("Download failed")
        error.__cause__ = cause
        assert FailureClassifier().is_transient(error) is expected

    def test_untyped_runtime_wrapper_does_not_gain_network_retry(self) -> None:
        error = RuntimeError("Parsing failure")
        error.__cause__ = requests.ConnectionError("remote disconnected")
        assert not FailureClassifier().is_transient(error)


@pytest.mark.parametrize(
    "error",
    [
        redis.exceptions.ConnectionError(
            "Error 101 connecting to host.docker.internal:6379. Network is unreachable."
        ),
        redis.exceptions.TimeoutError("Timeout reading from socket"),
        BrokerError("[Errno 111] Connection refused"),
        ConnectionResetError("Connection reset by peer"),
    ],
)
def test_lost_queue_and_stream_connections_are_retried(error: Exception) -> None:
    assert CLASSIFIER.is_transient(error)


def test_recovery_recognises_a_redis_outage_in_the_ledger() -> None:
    assert _is_retryable_error(
        "Error 101 connecting to host.docker.internal:6379. Network is unreachable."
    )
