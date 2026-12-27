from datetime import UTC, datetime
from types import SimpleNamespace

from cdm.config import get_config
from cdm.jobs.store import JobStatus
from cdm.workers.planners import CoverageGapPlanner


def _payloads(rows, now):
    planner = CoverageGapPlanner(FakeStore(rows), get_config().ledger)
    return [payload.to_json() for payload in planner.payloads(now)]


class FakeStore:
    def __init__(self, rows):
        self.rows = rows

    def coverage(self, resource):
        return [{"window_start": None, **row} for row in self.rows.get(resource, [])]


def test_coverage_gap_payloads_only_returns_stale_resources(monkeypatch):
    now = datetime(2026, 8, 25, 12, tzinfo=UTC)
    rows = {
            "treaty": [
                {
                    "status": JobStatus.SUCCEEDED.value,
                    "window_end": "2026-08-23T11:59:59Z",
                }
            ],
            "member": [
                {
                    "status": JobStatus.SUCCEEDED.value,
                    "window_end": "2026-08-25T01:00:00Z",
                }
            ],
        }
    monkeypatch.setattr(
        "cdm.workers.planners.date_windowed",
        lambda: [
            SimpleNamespace(
                resource=SimpleNamespace(value="treaty"), fetch_items_default=False
            ),
            SimpleNamespace(
                resource=SimpleNamespace(value="member"), fetch_items_default=False
            ),
        ],
    )

    payloads = _payloads(rows, now)

    assert payloads == [
        {
            "outdir": "data/daily",
            "resources": ["treaty"],
            "from_date": "2026-08-23T11:59:59Z",
            "to_date": "2026-08-25T12:00:00Z",
            "congress": 119,
            "fetch_items": False,
            "index": True,
            "concurrency": 4,
            "index_batch_size": 500,
            "mode": "coverage_gap",
        }
    ]


def test_coverage_gap_payloads_handle_mixed_naive_and_aware_window_ends(monkeypatch):
    now = datetime(2026, 8, 25, 12, tzinfo=UTC)
    rows = {
            "treaty": [
                {
                    "status": JobStatus.SUCCEEDED.value,
                    "window_end": "2026-08-20T00:00:00",
                },
                {
                    "status": JobStatus.SUCCEEDED.value,
                    "window_end": "2026-08-23T11:59:59Z",
                },
            ],
        }
    monkeypatch.setattr(
        "cdm.workers.planners.date_windowed",
        lambda: [
            SimpleNamespace(
                resource=SimpleNamespace(value="treaty"), fetch_items_default=False
            ),
        ],
    )

    payloads = _payloads(rows, now)

    assert len(payloads) == 1
    assert payloads[0]["from_date"] == "2026-08-23T11:59:59Z"


def test_coverage_gap_payloads_ignore_incomplete_windows(monkeypatch):
    now = datetime(2026, 8, 25, 12, tzinfo=UTC)
    rows = {
            "treaty": [
                {
                    "status": JobStatus.FAILED.value,
                    "window_end": "2026-08-20T00:00:00Z",
                }
            ]
        }
    monkeypatch.setattr(
        "cdm.workers.planners.date_windowed",
        lambda: [
            SimpleNamespace(
                resource=SimpleNamespace(value="treaty"), fetch_items_default=True
            )
        ],
    )

    assert _payloads(rows, now) == []


def test_pending_windows_are_not_replanned(monkeypatch):
    now = datetime(2026, 8, 25, 12, tzinfo=UTC)
    monkeypatch.setattr(
        "cdm.workers.planners.date_windowed",
        lambda: [
            SimpleNamespace(
                resource=SimpleNamespace(value="treaty"), fetch_items_default=False
            )
        ],
    )
    rows = {
        "treaty": [
            {"status": JobStatus.SUCCEEDED.value, "window_end": "2026-08-20T00:00:00Z"},
            {
                "status": JobStatus.QUEUED.value,
                "window_start": "2026-08-20T00:00:00Z",
                "window_end": "2026-08-25T06:00:00Z",
            },
        ]
    }

    assert _payloads(rows, now) == []
    rows["treaty"][1]["status"] = JobStatus.FAILED.value
    assert len(_payloads(rows, now)) == 1


def test_bills_are_left_to_the_govinfo_refresh():
    rows = {
        resource: [
            {"status": JobStatus.SUCCEEDED.value, "window_end": "2026-08-20T00:00:00Z"}
        ]
        for resource in ("bill", "treaty")
    }
    planned = {
        resource
        for payload in _payloads(rows, datetime(2026, 8, 25, tzinfo=UTC))
        for resource in payload["resources"]
    }
    assert planned == {"treaty"}
