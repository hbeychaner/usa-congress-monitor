"""Cursors are checked before use, and no point in time is left open."""

from unittest.mock import Mock

import httpx
import pytest
from elasticsearch import Elasticsearch, NotFoundError

from cdm.backend.app import app
from cdm.backend.dependencies import get_bill_service
from cdm.contracts.queries import QueryReadError
from cdm.store.bill_scan import BillCursor, BillScan, OrderedBillQuery
from tests.search_fixture import SearchServices

ALL = OrderedBillQuery(query={"match_all": {}}, sort=[{"id": "asc"}])


def _page(*ids: str) -> Mock:
    hits = [{"_id": item, "_source": {}, "sort": [None, 1.5, item]} for item in ids]
    return Mock(body={
        "timed_out": False, "_shards": {"failed": 0}, "pit_id": "renewed",
        "hits": {"total": {"value": 3}, "hits": hits},
    })


@pytest.fixture
def client() -> Mock:
    client = Mock(spec=Elasticsearch)
    client.options.return_value = client
    client.open_point_in_time.return_value = {"id": "opened"}
    client.search.side_effect = [_page("a", "b", "c"), _page("c")]
    return client


def test_every_bill_is_read_once_and_the_point_is_closed(client: Mock) -> None:
    pages = list(BillScan(client, "1m").pages(ALL, ["id"], 2))
    assert [hit.id for page in pages for hit in page.hits] == ["a", "b", "c"]
    assert [page.total for page in pages] == [3, 3]
    second = client.search.call_args.kwargs["body"]
    assert second["search_after"] == [None, 1.5, "b"] and second["pit"]["id"] == "renewed"
    client.close_point_in_time.assert_called_once_with(id="renewed")


def test_stopping_early_closes_the_point(client: Mock) -> None:
    pages = BillScan(client, "1m").pages(ALL, ["id"], 2)
    next(pages)
    pages.close()
    client.close_point_in_time.assert_called_once_with(id="renewed")


def test_a_failed_first_page_closes_the_point(client: Mock) -> None:
    client.search.side_effect = RuntimeError
    with pytest.raises(RuntimeError):
        BillScan(client, "1m").page(ALL, ["id"], 2)
    client.close_point_in_time.assert_called_once_with(id="opened")


def test_a_cursor_survives_the_address_and_notices_changes() -> None:
    cursor = BillCursor(point="p==", after=[None, 2.5, "bill:1:hr:1"], total=9, search="x")
    text = cursor.encode()
    assert BillCursor.decode(text) == cursor
    for damaged in (text[:-4], text[:20] + "A" + text[21:] + "x", "", "é", "abc"):
        with pytest.raises(QueryReadError):
            BillCursor.decode(damaged)


@pytest.mark.asyncio
async def test_errors_tell_the_caller_what_to_do(
    client: Mock, monkeypatch: pytest.MonkeyPatch
) -> None:
    services = SearchServices(client)
    monkeypatch.setitem(app.dependency_overrides, get_bill_service, lambda: services.bills)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as api:
        path = "/api/v1/bills/scan"
        first = await api.get(path, params={"limit": 2})
        assert first.status_code == 200 and len(first.json()["bills"]) == 2
        cursor = first.json()["next_cursor"]
        other = await api.get(path, params={"limit": 2, "cursor": cursor, "congress": 118})
        assert other.status_code == 422
        assert other.json()["detail"][0]["loc"] == ["query", "cursor"]
        client.search.side_effect = NotFoundError("gone", Mock(status=404), {})
        gone = await api.get(path, params={"limit": 2, "cursor": cursor})
        assert gone.status_code == 410 and "start again" in gone.json()["detail"]
