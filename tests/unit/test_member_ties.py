"""The records behind two members are those that the published graph counted."""

from unittest.mock import Mock

import pytest
from elasticsearch import Elasticsearch

from cdm.backend.errors import AnalysisNotBuiltError, EntityNotFoundError
from cdm.backend.services.member_service import MemberService
from cdm.backend.services.member_ties import MemberTieService
from cdm.config.query_reads import QueryReadConfig
from cdm.contracts.api import MemberSummary
from cdm.contracts.relationships import LinkRole, MemberTie
from cdm.graph.models import GraphVersionPointer, Signal
from cdm.graph.store import GraphStore


def _member(key: str) -> MemberSummary:
    return MemberSummary(bioguide_id=key, display_name=key, party="Other", state="Ohio")


@pytest.fixture
def client() -> Mock:
    client = Mock(spec=Elasticsearch)
    client.search.return_value = Mock(body={
        "timed_out": False, "_shards": {"failed": 0},
        "hits": {"total": {"value": 1}, "hits": [{
            "_source": {"id": "rollcall:1", "question": "On Passage", "date": "2024-02-01"},
            "matched_queries": ["1"],
        }]},
    })
    return client


@pytest.fixture
def graph() -> Mock:
    graph = Mock(spec=GraphStore)
    graph.active_pointer.return_value = GraphVersionPointer(
        signal=Signal.VOTING, graph_version="one", congresses=[113, 119]
    )
    return graph


@pytest.fixture
def ties(client: Mock, graph: Mock) -> MemberTieService:
    members = Mock(spec=MemberService)
    members.get_summaries.side_effect = lambda keys: {
        key: _member(key) for key in keys if key != "gone"
    }
    return MemberTieService(client, graph, members, QueryReadConfig())


def test_a_record_says_how_each_member_voted(ties: MemberTieService, client: Mock) -> None:
    found = ties.records("A", "B", MemberTie.OPPOSED, page=2, limit=10)
    assert (found.records[0].member_role, found.records[0].other_role) == (
        LinkRole.NAY, LinkRole.YEA,
    )
    assert found.congresses is not None and found.congresses.first == 113
    sent = client.search.call_args.kwargs
    assert sent["from_"] == 10
    assert {"terms": {"congress": [113, 119]}} in sent["query"]["bool"]["filter"]


def test_a_sponsor_is_not_also_a_cosponsor(ties: MemberTieService, client: Mock) -> None:
    client.search.return_value.body["hits"]["hits"] = []
    ties.records("A", "B", MemberTie.SPONSORED, page=1, limit=10)
    clause = client.search.call_args.kwargs["query"]["bool"]["filter"][0]["bool"]["should"][0]
    assert clause["bool"]["must_not"] == [{"term": {"sponsor_bioguide_ids": "B"}}]


def test_unknown_members_and_a_missing_graph_differ(
    ties: MemberTieService, graph: Mock
) -> None:
    with pytest.raises(EntityNotFoundError):
        ties.records("A", "gone", MemberTie.AGREED, page=1, limit=10)
    graph.active_pointer.return_value = None
    with pytest.raises(AnalysisNotBuiltError):
        ties.records("A", "B", MemberTie.AGREED, page=1, limit=10)
