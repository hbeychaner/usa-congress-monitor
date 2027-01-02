"""The relationship endpoints give the expected answers of issue #26 on real indexes."""

from __future__ import annotations

import os
from collections.abc import Iterator
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk
from fastapi.testclient import TestClient

from cdm.backend.app import app
from cdm.backend.dependencies import get_container
from cdm.backend.services.member_ties import MemberTieService
from cdm.backend.services.topic_service import TopicService
from cdm.config import AppConfig
from cdm.container import Container
from cdm.contracts.api import MetasubjectSummary, TopicSummary
from cdm.data_collection.id_utils import person_id
from cdm.graph.models import GraphVersionPointer
from cdm.graph.store import GraphStore
from cdm.store.index_manager import load_definitions
from cdm.store.indexer import to_document
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject
from tests.relationship_fixture import MemberCounts, PairAnswer, RelationshipFixture

FIXTURE = RelationshipFixture.load()
EXPECTED = FIXTURE.expected
SUBJECT = "Lakes and rivers"
GROUP = 3
PARTIES = {"A000001": "Democratic", "B000002": "Republican", "C000003": "Republican", "D000004": "Independent"}


class RelationshipIndexes:
    def __init__(self, server: Elasticsearch) -> None:
        self._server = server
        self._created: dict[str, str] = {}

    def create(self) -> None:
        definitions = load_definitions()
        mappings = {
            read_alias("bill"): definitions["legislation"]["mappings"],
            read_alias("rollcall"): definitions["rollcall"]["mappings"],
            read_alias("amendment"): definitions["amendment"]["mappings"],
            read_alias("member"): definitions["member"]["mappings"],
            AppConfig().elastic.analysis_index: {"properties": {
                "kind": {"type": "keyword"}, "model_version": {"type": "keyword"},
                "doc_id": {"type": "keyword"}, "topic_id": {"type": "integer"},
                "metasubject_id": {"type": "integer"},
            }},
        }
        for alias, mapping in mappings.items():
            if self._server.indices.exists(index=alias):
                raise RuntimeError("These tests need an empty, isolated cluster")
            index = f"relationship-test-{uuid4().hex}"
            self._server.indices.create(
                index=index, aliases={alias: {}}, mappings=mapping,
                settings={"number_of_shards": 2, "number_of_replicas": 0},
            )
            self._created[alias] = index

    def fill(self) -> None:
        bulk(self._server, self._documents())
        self._server.indices.refresh(index=list(self._created.values()))

    def remove(self) -> None:
        for index in self._created.values():
            self._server.indices.delete(index=index, ignore_unavailable=True)

    def _documents(self) -> Iterator[JsonObject]:
        for bill in FIXTURE.bills:
            _, congress, kind, _ = bill.id.split(":")
            topical = bill.id in FIXTURE.topic.bill_ids
            yield self._document(read_alias("bill"), bill.id, {
                **bill.model_dump(), "source_type": "bill", "congress": int(congress),
                "title": f"Title of {bill.id}", "introduced_date": "2023-02-01",
                "origin_chamber": "Senate" if kind == "s" else "House",
                "subjects": {"legislative_subjects": [{"name": SUBJECT}] if topical else []},
            })
        for day, vote in enumerate(FIXTURE.votes, start=1):
            yield self._document(read_alias("rollcall"), vote.id, {
                **vote.model_dump(mode="json"), "congress": 118, "chamber": "house",
                "date": f"2023-03-{day:02}", "result": "Passed",
            })
        for amendment in FIXTURE.amendments:
            # Written the way indexing writes them, from the stored records.
            yield self._document(read_alias("amendment"), amendment.id, to_document({
                "id": amendment.id, "congress": 118, "purpose": "To improve it.",
                "type": amendment.id.split(":")[2].upper(), "submitted_date": "2023-04-01",
                "amended_bill": {"id": amendment.amended_bill_id},
                "sponsors": [{"bioguide_id": key} for key in amendment.sponsor_bioguide_ids],
            }, "amendment"))
        for member in FIXTURE.members:
            identity = person_id(member)
            yield self._document(read_alias("member"), identity, {
                "id": identity, "bioguide_id": member, "name": f"Name {member}",
                "party_name": PARTIES[member], "state": "Ohio",
            })
        for bill_id in FIXTURE.topic.bill_ids:
            yield self._document(AppConfig().elastic.analysis_index, f"assignment:{bill_id}", {
                "kind": "assignment", "doc_id": bill_id,
                "model_version": FIXTURE.topic.model_version,
                "topic_id": FIXTURE.topic.topic_id, "metasubject_id": GROUP,
            })

    @staticmethod
    def _document(index: str, identity: str, source: JsonObject) -> JsonObject:
        return {"_index": index, "_id": identity, "_source": source}


@pytest.fixture(scope="module")
def server() -> Iterator[Elasticsearch]:
    url = os.environ.get("QUERY_READS_TEST_URL")
    if not url:
        pytest.skip("Set QUERY_READS_TEST_URL to an isolated Elasticsearch server")
    client = Elasticsearch(url, request_timeout=30)
    indexes = RelationshipIndexes(client)
    try:
        indexes.create()
        indexes.fill()
        yield client
    finally:
        indexes.remove()
        client.close()


@pytest.fixture
def topics() -> Mock:
    service = Mock(spec=TopicService)
    service.latest_model_version.return_value = (FIXTURE.topic.model_version, None)
    service.topic_summaries.return_value = {
        number: TopicSummary(topic_id=number, name="n", label="Lakes", size=2, top_words=[])
        for number in (FIXTURE.topic.topic_id, 8)
    }
    service.metasubject_summaries.return_value = {
        GROUP: MetasubjectSummary(metasubject_id=GROUP, name="Water", size=2)
    }
    return service


@pytest.fixture
def api(
    server: Elasticsearch, topics: Mock, monkeypatch: pytest.MonkeyPatch
) -> TestClient:
    container = Container(AppConfig())
    container.__dict__["elastic_client"] = server
    container.__dict__["topic_service"] = topics
    monkeypatch.setitem(app.dependency_overrides, get_container, lambda: container)
    return TestClient(app)


def ask(api: TestClient, path: str, **params: object) -> httpx.Response:
    return api.get(f"/api/v1/relationships/{path}", params=params)  # type: ignore[arg-type]


def counts(response: httpx.Response, role: str) -> MemberCounts:
    assert response.status_code == 200, response.text
    return {
        row["member"]["bioguide_id"]: row["counts"][role]
        for row in response.json()["members"]
        if row["counts"][role]
    }


SCOPES: list[dict[str, object]] = [
    {"topic": FIXTURE.topic.topic_id}, {"metasubject": GROUP},
    {"subject": SUBJECT}, {"bill": FIXTURE.topic.bill_ids},
]


def test_who_sponsored_these_bills(api: TestClient) -> None:
    expected = EXPECTED.sponsors_of_bills
    response = ask(api, "sponsors", bill=[*expected.bill_ids, "bill:118:hr:999"])
    assert counts(response, "sponsored") == expected.sponsored
    assert counts(response, "cosponsored") == expected.cosponsored
    assert response.json()["scope"]["unknown_bill_ids"] == ["bill:118:hr:999"]


@pytest.mark.parametrize("scope", SCOPES)
def test_questions_about_a_set_of_bills(
    api: TestClient, scope: dict[str, object]
) -> None:
    sponsors = ask(api, "sponsors", **scope)
    assert counts(sponsors, "sponsored") == EXPECTED.sponsors_of_topic.sponsored
    assert counts(sponsors, "cosponsored") == EXPECTED.sponsors_of_topic.cosponsored
    voters = ask(api, "voters", **scope)
    for position, expected in EXPECTED.voters_on_topic.items():
        assert counts(voters, position.value) == expected
    amenders = ask(api, "amenders", **scope)
    assert counts(amenders, "amended") == EXPECTED.amenders_of_topic
    assert amenders.json()["scope"]["bills"] == 2


def test_every_count_opens_its_records(api: TestClient) -> None:
    topic = FIXTURE.topic.topic_id
    for question in ("sponsors", "voters", "amenders"):
        for row in ask(api, question, topic=topic).json()["members"]:
            for role, count in row["counts"].items():
                filters = {} if question == "amenders" else {"role": role}
                found = ask(
                    api, f"{question}/{row['member']['bioguide_id']}", topic=topic, **filters
                ).json()
                assert found["total"] == count == len(found["records"])
                assert {item["bill_id"] for item in found["records"]} <= set(
                    FIXTURE.topic.bill_ids
                )


@pytest.fixture
def ties(api: TestClient) -> Mock:
    """A published graph of Congress 118; the ties themselves come from the indexes."""
    container = app.dependency_overrides[get_container]()
    graph = Mock(spec=GraphStore)
    graph.active_pointer.side_effect = lambda signal: GraphVersionPointer(
        signal=signal, graph_version="one", congresses=[118]
    )
    container.__dict__["member_tie_service"] = MemberTieService(
        container.elastic_client, graph, container.member_service, container.config.query_reads
    )
    return graph


def tie(api: TestClient, members: tuple[str, str], kind: str) -> JsonObject:
    response = api.get(f"/api/v1/members/{members[0]}/ties/{members[1]}", params={"tie": kind})
    assert response.status_code == 200, response.text
    found: JsonObject = response.json()
    assert found["total"] == len(found["records"])
    return found


@pytest.mark.usefixtures("ties")
@pytest.mark.parametrize("pair", EXPECTED.pairs, ids=lambda pair: "-".join(pair.members))
def test_ties_between_two_members(api: TestClient, pair: PairAnswer) -> None:
    agreed, opposed = (tie(api, pair.members, kind) for kind in ("agreed", "opposed"))
    assert agreed["total"] == pair.votes_agreed
    assert agreed["total"] + opposed["total"] == pair.votes_shared
    assert all(row["member_role"] == row["other_role"] for row in agreed["records"])
    assert all(row["member_role"] != row["other_role"] for row in opposed["records"])
    bills = {
        kind: {row["id"] for row in tie(api, pair.members, kind)["records"]}
        for kind in ("sponsored", "cosponsored")
    }
    first, second = pair.members
    assert bills["sponsored"] == {
        bill.id for bill in FIXTURE.bills
        if first in bill.sponsor_bioguide_ids and second in bill.cosponsor_bioguide_ids
    }
    assert bills["cosponsored"] == {
        bill.id for bill in FIXTURE.bills
        if second in bill.sponsor_bioguide_ids and first in bill.cosponsor_bioguide_ids
    }


def test_ties_cover_what_the_graph_covers(api: TestClient, ties: Mock) -> None:
    path = "/api/v1/members/A000001/ties/B000002"
    ties.active_pointer.side_effect = lambda signal: GraphVersionPointer(
        signal=signal, graph_version="one", congresses=[117]
    )
    earlier = api.get(path, params={"tie": "agreed"}).json()
    assert earlier["total"] == 0 and earlier["congresses"] == {"first": 117, "last": 117}
    ties.active_pointer.side_effect = None
    ties.active_pointer.return_value = None
    unbuilt = api.get(path, params={"tie": "agreed"})
    assert (unbuilt.status_code, unbuilt.json()["analysis_state"]) == (503, "not_built")
    unknown = api.get("/api/v1/members/A000001/ties/Z999999", params={"tie": "agreed"})
    assert unknown.status_code == 404
    assert api.get(path, params={"tie": "friends"}).status_code == 422


def test_votes_that_do_not_decide_a_bill_are_reported_but_not_counted(
    api: TestClient,
) -> None:
    body = ask(api, "voters", topic=FIXTURE.topic.topic_id).json()
    assert body["records"] == 2 and body["first_vote_congress"] == 113
    assert body["votes_by_class"] == {"passage": 2, "amendment": 1, "procedure": 1}
    assert body["congresses"] == {"first": 118, "last": 118}
    tabled = ask(
        api, "voters", bill="bill:118:hr:1", vote_class="procedure", ranked_by="nay"
    )
    assert counts(tabled, "nay") == {"A000001": 1, "B000002": 1}


def test_filters_and_cut_off_lists(api: TestClient) -> None:
    topic = FIXTURE.topic.topic_id
    republicans = ask(api, "sponsors", topic=topic, party="republican")
    assert counts(republicans, "sponsored") == {"C000003": 1}
    senate = ask(api, "sponsors", topic=topic, chamber="senate")
    assert counts(senate, "sponsored") == {"C000003": 1}
    assert counts(ask(api, "amenders", topic=topic, chamber="house"), "amended") == {"D000004": 2}
    late = ask(api, "voters", topic=topic, start_date="2023-03-02")
    assert counts(late, "yea") == {"A000001": 1, "B000002": 1, "C000003": 1}
    first = ask(api, "sponsors", topic=topic, limit=1).json()
    assert first["truncated"] and first["total_members"] == 3 and len(first["members"]) == 1


def test_unknown_empty_and_unbuilt_differ(api: TestClient, topics: Mock) -> None:
    assert ask(api, "sponsors", topic=99).status_code == 404
    assert ask(api, "sponsors", metasubject=99).status_code == 404
    assert ask(api, "sponsors", subject="Nonsense").status_code == 404
    empty = ask(api, "sponsors", topic=8)
    assert empty.status_code == 200 and empty.json()["members"] == []
    assert empty.json()["scope"]["analysis"]["state"] == "empty"
    earlier = ask(api, "sponsors", subject=SUBJECT, congress=100)
    assert earlier.status_code == 200 and earlier.json()["records"] == 0
    topics.latest_model_version.return_value = (None, None)
    unbuilt = ask(api, "sponsors", topic=FIXTURE.topic.topic_id)
    assert unbuilt.status_code == 503
    assert unbuilt.json()["analysis_state"] == "not_built"


@pytest.mark.parametrize(
    "params",
    [
        {}, {"topic": 1, "subject": "X"}, {"bill": "nonsense"}, {"topic": -1},
        {"topic": 7, "misspelled": 1}, {"topic": 7, "ranked_by": "yea"},
        {"topic": 7, "start_date": "2024-01-01", "end_date": "2023-01-01"},
    ],
)
def test_unusable_questions_are_rejected(
    api: TestClient, params: dict[str, object]
) -> None:
    assert ask(api, "sponsors", **params).status_code == 422
