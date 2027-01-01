"""Selection and merging of missing details against a real Elasticsearch."""

import os
from collections.abc import Iterator
from functools import partial
from unittest.mock import Mock
from uuid import uuid4

import pytest
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from cdm.contracts.hydration import BillDetailKind
from cdm.ingest import missing_details
from cdm.ingest.archive import LatestRecordArchive
from cdm.ingest.missing_details import (
    AmendmentDetailTarget,
    BillDetailTarget,
    DetailNeed,
    DetailTarget,
    MissingDetailLoader,
    MissingDetailReader,
)
from cdm.store import opensearch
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


AMENDMENTS = [
    {"id": "amendment:105:samdt:1", "congress": 105, "purpose": "To improve",
     "actions": REFERENCE, "cosponsors": REFERENCE},
    {"id": "amendment:97:samdt:2", "congress": 97, "actions": REFERENCE},
    {"id": "amendment:110:samdt:3", "congress": 110,
     "checked_details": ["actions", "cosponsors"]},
]


class SmallPages(BillDetailTarget):
    page_size = 2


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Iterator[Elasticsearch]:
    url = os.environ.get("QUERY_READS_TEST_URL")
    if not url:
        pytest.skip("Set QUERY_READS_TEST_URL to an isolated Elasticsearch server")
    client = Elasticsearch(url, request_timeout=30)
    suffix = uuid4().hex
    names = {
        "bill": f"bill-details-test-{suffix}",
        "amendment": f"amendment-details-test-{suffix}",
    }
    definitions = load_definitions()
    for resource, definition, records in (
        ("bill", "legislation", BILLS), ("amendment", "amendment", AMENDMENTS),
    ):
        client.indices.create(
            index=names[resource], mappings=definitions[definition]["mappings"]
        )
        bulk(
            client,
            ({"_index": names[resource], "_id": r["id"], "_source": r} for r in records),
            refresh="wait_for",
        )
    monkeypatch.setattr(missing_details, "read_alias", names.__getitem__)
    monkeypatch.setattr(opensearch, "write_alias", names.__getitem__)
    yield client
    for name in names.values():
        client.indices.delete(index=name)
    client.close()


def reply(endpoint: str) -> JsonObject:
    answers: dict[str, JsonObject] = {
        "committees": {"committees": [{"name": "Finance", "systemCode": "ssfi00"}]},
        "subjects": {"subjects": {"legislativeSubjects": [{"name": "Tariff"}]}},
        "actions": {"actions": [{"actionDate": "1998-03-04", "text": "Agreed to."}]},
        "cosponsors": {"cosponsors": [{
            "bioguideId": "B000243", "firstName": "MAX", "lastName": "BAUCUS",
            "fullName": "Sen. Baucus, Max [D-MT]", "party": "D", "state": "MT",
        }]},
    }
    return answers[endpoint.rsplit("/", 1)[1]]


class Completion:
    """Runs the loader over every page that the reader finds."""

    def __init__(self, server: Elasticsearch, target: DetailTarget) -> None:
        self._server = server
        self._target = target
        self.reader = MissingDetailReader(server, target)
        self.client = Mock()
        self.client.get_json.side_effect = reply
        self._loader = MissingDetailLoader(
            target, self.reader, lambda: self.client,
            partial(opensearch.bulk_upsert, server, target.resource),
            Mock(spec=LatestRecordArchive), 2,
        )

    def run(self) -> list[list[str]]:
        pages = list(self.reader.before(119))
        for page in pages:
            assert self._loader.load(page).failed == 0
        self._server.indices.refresh(
            index=missing_details.read_alias(self._target.resource)
        )
        return pages

    def stored(self, identity: str) -> JsonObject:
        index = missing_details.read_alias(self._target.resource)
        return self._server.get(index=index, id=identity)["_source"]


def test_each_bill_is_completed_once(server: Elasticsearch) -> None:
    completion = Completion(server, SmallPages())
    assert completion.reader.needs(["bill:100:hr:2", "bill:101:hr:2", "bill:1:hr:1"]) == [
        DetailNeed(
            id="bill:100:hr:2", request=[BillDetailKind.SUBJECTS],
            checked=[BillDetailKind.COMMITTEES],
        )
    ]
    assert completion.run() == [["bill:101:hr:1", "bill:100:hr:1"], ["bill:100:hr:2"]]
    assert completion.run() == []
    found = completion.stored("bill:100:hr:1")
    assert found["committees"][0]["system_code"] == "ssfi00"
    assert found["title"] == "Act"
    # Its committees were already checked, so they were not asked for.
    assert "committees" not in completion.stored("bill:100:hr:2")


def test_each_amendment_is_completed_once(server: Elasticsearch) -> None:
    completion = Completion(server, AmendmentDetailTarget())
    assert completion.run() == [["amendment:105:samdt:1", "amendment:97:samdt:2"]]
    assert completion.client.get_json.call_count == 3
    assert completion.run() == []
    found = completion.stored("amendment:105:samdt:1")
    assert found["cosponsor_bioguide_ids"] == ["B000243"]
    assert found["actions"][0]["text"] == "Agreed to."
    assert found["purpose"] == "To improve"
    assert "cosponsors" not in completion.stored("amendment:97:samdt:2")
