"""Filters mean the same, and fail the same way, wherever bills are searched."""

from unittest.mock import Mock

import httpx
import pytest
from elasticsearch import Elasticsearch

from cdm.backend.app import app
from cdm.backend.dependencies import get_bill_service, get_search_service
from cdm.contracts.bill_filters import BillFilters, BillSort
from cdm.utils.json_types import JsonObject
from tests.search_fixture import SearchServices

BILLS = "/api/v1/bills/recent"
SEARCH = "/api/v1/search"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    client = Mock(spec=Elasticsearch)
    client.search.return_value = Mock(body={
        "timed_out": False, "_shards": {"failed": 0},
        "hits": {"total": {"value": 9}, "hits": []},
    })
    services = SearchServices(client)
    monkeypatch.setitem(app.dependency_overrides, get_bill_service, lambda: services.bills)
    monkeypatch.setitem(
        app.dependency_overrides, get_search_service, lambda: services.search
    )
    return client


async def get(path: str, **params: str) -> httpx.Response:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as api:
        return await api.get(path, params=params)


def sent(client: Mock) -> JsonObject:
    body: JsonObject = client.search.call_args.kwargs["body"]
    return {name: value for name, value in body.items() if name != "_source"}


@pytest.mark.asyncio
@pytest.mark.parametrize("params", [
    {},
    {"sort": "introduced", "page": "3"},
    {"congress": "118", "chamber": "Senate", "party": "other", "enacted": "true"},
    {"committee": "HSJU00", "sponsor": "s000033", "bill_type": "HJRES"},
    {"introduced_from": "2001-01-01", "introduced_to": "2002-01-01", "subject": "Taxation"},
])
async def test_both_endpoints_send_the_same_search(
    client: Mock, params: dict[str, str]
) -> None:
    assert (await get(BILLS, query="tax relief", limit="20", **params)).status_code == 200
    listed = sent(client)
    found = await get(SEARCH, q="tax relief", types="bill", limit="20", **params)
    assert found.status_code == 200 and found.json()["totals"] == {"bill": 9}
    assert sent(client) == listed


@pytest.mark.asyncio
@pytest.mark.parametrize(("name", "value"), [
    ("congress", "abc"), ("congress", "0"), ("chamber", "Both"), ("bill_type", "hx"),
    ("sponsor", "Sanders"), ("party", "green"), ("committee", "Judiciary"),
    ("topic", "-1"), ("introduced_from", "2001"), ("enacted", "maybe"),
    ("sort", "oldest"), ("page", "0"), ("congres", "118"),
])
@pytest.mark.parametrize("path", [BILLS, SEARCH])
async def test_invalid_and_unknown_parameters_are_named(
    client: Mock, path: str, name: str, value: str
) -> None:
    text = {"q": "tax"} if path == SEARCH else {}
    response = await get(path, **text, **{name: value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", name]
    client.search.assert_not_called()


@pytest.mark.asyncio
async def test_contradicting_parameters_are_explained(client: Mock) -> None:
    dates = await get(BILLS, introduced_from="2002-01-01", introduced_to="2001-01-01")
    assert dates.status_code == 422
    assert "introduced_from must not be after" in dates.json()["detail"][0]["msg"]
    unsortable = await get(BILLS, sort="relevance")
    assert unsortable.status_code == 422
    assert unsortable.json()["detail"][0]["loc"] == ["query", "sort"]
    client.search.assert_not_called()


@pytest.mark.asyncio
async def test_links_made_before_the_new_filters_still_work(client: Mock) -> None:
    response = await get(
        BILLS, query="", congress="119", bill_type="HR", chamber="House", subject="",
        has_votes="false", page="1", limit="50",
    )
    assert response.status_code == 200
    filters = str(sent(client)["query"])
    assert "subjects" not in filters and "['hr', 'HR']" in filters
    assert sent(client)["sort"][0] == {
        "update_date": {"order": "desc", "missing": "_last"}
    }


def test_no_filter_is_applied_unless_asked_for() -> None:
    assert BillFilters().model_dump(exclude_defaults=True) == {}
    assert len({sort.value for sort in BillSort}) == 4
