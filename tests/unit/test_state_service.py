"""Which members a state page lists for a Congress."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from elastic_transport import (
    ApiResponseMeta,
    HttpHeaders,
    NodeConfig,
    ObjectApiResponse,
)
from elasticsearch import Elasticsearch

from cdm.backend.services.state_service import StateService
from cdm.contracts.api import ChamberTimeline
from cdm.utils.json_types import JsonObject


def _senator(bioguide_id: str, start: int, end: int | None) -> JsonObject:
    return {
        "bioguide_id": bioguide_id, "name": bioguide_id, "state": "Ohio", "party_name": "Independent",
        "terms": {"item": [{"chamber": "Senate", "start_year": start, "end_year": end}]},
    }


def _service(now: datetime, *members: JsonObject) -> StateService:
    client = MagicMock(spec=Elasticsearch)
    node = NodeConfig("http", "localhost", 9200)
    client.search.return_value = ObjectApiResponse(
        meta=ApiResponseMeta(200, "1.1", HttpHeaders(), 0.0, node),
        body={
            "timed_out": False, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0},
            "hits": {"total": {"value": len(members), "relation": "eq"},
                     "hits": [{"_source": member} for member in members]},
        },
    )
    return StateService(client, lambda: now)


def _by_congress(chamber: ChamberTimeline) -> dict[int, set[str]]:
    return {group.congress: {member.bioguide_id for member in group.members} for group in chamber.groups}


@pytest.mark.parametrize(("day", "newest"), [(2, 119), (3, 120)])
def test_members_who_left_in_january_are_not_in_the_next_congress(day: int, newest: int) -> None:
    service = _service(
        datetime(2027, 1, day, 12, tzinfo=UTC), _senator("LEFT", 2007, 2025), _senator("SEATED", 2025, None),
    )
    senate = _by_congress(service.get_timeline("OH", 118, None).senate)
    assert senate[118] == {"LEFT"}
    assert senate[119] == {"SEATED"}
    assert max(senate) == newest
