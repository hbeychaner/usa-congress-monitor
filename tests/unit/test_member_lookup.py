"""Members are found by chamber and by their one stored id."""

from unittest.mock import MagicMock

from elasticsearch import Elasticsearch

from cdm.backend.services.member_service import MemberService
from cdm.backend.services.search_service import SearchService


def _service(client: MagicMock) -> MemberService:
    return MemberService(client, MagicMock(spec=SearchService))


def test_the_chamber_filter_matches_the_nested_terms() -> None:
    client = MagicMock(spec=Elasticsearch)
    client.search.side_effect = RuntimeError("stop after the query is built")
    try:
        _service(client).list_members(None, None, "house", None, 1, 10)
    except RuntimeError:
        pass
    query = client.search.call_args.kwargs["body"]["query"]
    assert query["bool"]["filter"] == [
        {
            "nested": {
                "path": "terms",
                "query": {"term": {"terms.chamber": "House of Representatives"}},
            }
        }
    ]


def test_summaries_read_the_stored_ids_and_prefer_the_natural_name() -> None:
    client = MagicMock(spec=Elasticsearch)
    source = {"bioguide_id": "S000364", "name": "Shimkus, John", "full_name": "John Shimkus"}
    client.mget.return_value = {"docs": [{"found": True, "_source": source}]}

    summaries = _service(client).get_summaries(["S000364"])

    assert client.mget.call_args.kwargs["ids"] == ["person:S000364"]
    assert summaries["S000364"].display_name == "John Shimkus"
