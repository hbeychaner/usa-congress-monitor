import json
from pathlib import Path
from typing import Any

import pytest
import requests

from cdm.data_collection.client import get_client
from cdm.ingest.runner import IngestRunner, Resource
from cdm.models.communications import SenateCommunication, SenateCommunicationListItem

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "senate_communication"
DETAIL = {
    "abstract": "A communication from the Secretary of the Treasury",
    "chamber": "Senate",
    "committees": [{"name": "Banking Committee", "systemCode": "ssbk00"}],
    "communicationType": {"code": "EC", "name": "Executive Communication"},
    "congress": 119,
    "congressionalRecordDate": "2025-06-03",
    "number": 1000,
    "sessionNumber": 1,
}


class ResponseStub:
    status_code = 200

    def __init__(self, body: Any) -> None:
        self.headers = {"content-type": "application/json"}
        self._body = body

    def json(self) -> Any:
        return self._body

    def raise_for_status(self) -> None:
        return None


@pytest.fixture
def runner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> IngestRunner:
    """Serve the listed records, then a detail for every item except number 3."""
    raw_list = json.loads((FIXTURES / "raw_list.json").read_text(encoding="utf-8"))
    listing = {"data": raw_list} if isinstance(raw_list, list) else raw_list
    client = get_client(api_key="test")
    numbers = iter(range(1, 21))

    def respond(url: str, *args: Any, **kwargs: Any) -> ResponseStub:
        if url.rstrip("/").endswith("senate-communication"):
            return ResponseStub(listing)
        number = next(numbers)
        if number == 3:
            raise requests.ConnectionError("network is unreachable")
        return ResponseStub({"senateCommunication": {**DETAIL, "number": number}})

    monkeypatch.setattr(client, "_request_with_backoff", respond)
    monkeypatch.setattr("cdm.ingest.runner.get_client", lambda **kwargs: client)
    return IngestRunner(
        outdir=tmp_path,
        resource=Resource.SENATE_COMMUNICATION,
        fetch_items=True,
        max_pages=1,
        max_items=20,
    )


def test_every_detail_is_saved_and_failures_are_counted(runner: IngestRunner) -> None:
    counts = runner.run()

    records = counts["records"]
    assert counts["item_count"] == len({record["id"] for record in records}) == 19
    assert counts["failed_count"] == 1
    assert all(record["abstract"] == DETAIL["abstract"] for record in records)


def test_detail_keeps_the_id_and_content_of_its_listed_record() -> None:
    listed = SenateCommunicationListItem.model_validate(
        {key: DETAIL[key] for key in ("chamber", "number", "congress", "communicationType")}
    )
    detail = SenateCommunication.model_validate(DETAIL)

    assert detail.build_id() == listed.build_id()
    assert detail.recipient == "Banking Committee"
    assert detail.congressional_record_date is not None
