"""Selection and merging of missing details against a real Elasticsearch."""

import os
from collections.abc import Iterator
from unittest.mock import Mock
from uuid import uuid4

import pytest
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from cdm.config.bill_lists import BillListPolicy
from cdm.contracts.hydration import BillDetailKind
from cdm.ingest import bill_details
from cdm.ingest.archive import LatestRecordArchive
from cdm.ingest.bill_details import BillDetailLoader, MissingDetailReader
from cdm.store.bill_merge import BillMerger
from cdm.store.bill_writer import BillWriter
from cdm.store.index_manager import load_definitions
from cdm.utils.json_types import JsonObject

REFERENCE = {"count": 1, "url": "https://api.congress.gov/v3/x"}


def bill(identity: str, **fields: object) -> JsonObject:
    return {
        "id": identity, "source_type": "bill", "congress": int(identity.split(":")[1]),
        "title": "Act", "hydration_status": "complete", **fields,
    }


BILLS = [
    bill("bill:100:hr:1", committees=REFERENCE, subjects={"legislative_subjects": []}),
    bill("bill:100:hr:2", checked_details=["committees"]),
    bill("bill:101:hr:1", committees=REFERENCE),
    bill("bill:101:hr:2", checked_details=["committees", "subjects"]),
    bill("bill:95:hr:1", hydration_status="unknown"),
    bill("bill:110:hr:1", source_metadata=[{"source": "govinfo:billstatus"}]),
    bill("bill:119:hr:1"),
]


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Iterator[Elasticsearch]:
    url = os.environ.get("QUERY_READS_TEST_URL")
    if not url:
        pytest.skip("Set QUERY_READS_TEST_URL to an isolated Elasticsearch server")
    client = Elasticsearch(url, request_timeout=30)
    index = f"bill-details-test-{uuid4().hex}"
    client.indices.create(
        index=index, mappings=load_definitions()["legislation"]["mappings"]
    )
    bulk(
        client, ({"_index": index, "_id": b["id"], "_source": b} for b in BILLS),
        refresh="wait_for",
    )
    monkeypatch.setattr(bill_details, "read_alias", lambda _: index)
    monkeypatch.setattr(bill_details, "write_alias", lambda _: index)
    yield client
    client.indices.delete(index=index)
    client.close()


def test_each_bill_is_completed_once(server: Elasticsearch) -> None:
    reader = MissingDetailReader(server)
    pages = list(reader.before(119, 2))
    assert pages == [["bill:101:hr:1", "bill:100:hr:1"], ["bill:100:hr:2"]]
    assert reader.needs(["bill:100:hr:2", "bill:101:hr:2", "bill:1:hr:1"]) == {
        "bill:100:hr:2": [BillDetailKind.SUBJECTS]
    }

    def reply(endpoint: str) -> JsonObject:
        if endpoint.endswith("committees"):
            return {"committees": [{"name": "Finance", "systemCode": "ssfi00"}]}
        return {"subjects": {"legislativeSubjects": [{"name": "Tariff"}]}}

    client = Mock()
    client.get_json.side_effect = reply
    loader = BillDetailLoader(
        reader, lambda: client, BillWriter(server, BillMerger(BillListPolicy())),
        Mock(spec=LatestRecordArchive), 2,
    )
    for page in pages:
        assert loader.load(page).failed == 0
    index = bill_details.read_alias("bill")
    server.indices.refresh(index=index)
    assert list(reader.before(119, 2)) == []
    found = server.get(index=index, id="bill:100:hr:1")["_source"]
    assert found["committees"][0]["system_code"] == "ssfi00"
    assert found["title"] == "Act"
    # Its committees were already checked, so they were not asked for.
    assert "committees" not in server.get(index=index, id="bill:100:hr:2")["_source"]
