"""Cross-entity search over members, states and bills."""

from __future__ import annotations

from elasticsearch import Elasticsearch
from pydantic import BaseModel

from cdm.backend.services.bill_search import BillSearch
from cdm.backend.services.state_service import StateService
from cdm.config.query_reads import QueryReadConfig, SearchKind
from cdm.contracts.api import SearchResponse, SearchResultItem
from cdm.contracts.bill_filters import SearchQuery
from cdm.data_collection.id_utils import IdPrefix
from cdm.store.client import SearchCompletion
from cdm.store.opensearch import read_alias
from cdm.utils.json_types import JsonObject

# The order in which the groups are listed.
_GROUPS = (SearchKind.STATE, SearchKind.MEMBER, SearchKind.BILL)


class SearchPage(BaseModel):
    """One page of results of one type, and how many match in all."""

    items: list[SearchResultItem]
    total: int


class SearchService:
    def __init__(
        self,
        client: Elasticsearch,
        states: StateService,
        bills: BillSearch,
        reads: QueryReadConfig,
    ) -> None:
        self._client = client
        self._states = states
        self._bills = bills
        self._reads = reads

    def search(self, query: SearchQuery) -> SearchResponse:
        offset = self._reads.offset(query.page, query.limit)
        kinds = self._reads.selected(query.types, SearchKind)
        text = query.q.strip()
        pages: dict[SearchKind, SearchPage] = {}
        for kind in sorted(kinds, key=_GROUPS.index) if text else ():
            match kind:
                case SearchKind.STATE:
                    pages[kind] = self._state_results(text, query.limit, offset)
                case SearchKind.MEMBER:
                    pages[kind] = self._member_results(text, query.limit, offset)
                case SearchKind.BILL:
                    pages[kind] = self._bill_results(text, query)
        return SearchResponse(
            query=query.q,
            types=[kind.value for kind in kinds],
            limit=query.limit,
            page=query.page,
            totals={kind: page.total for kind, page in pages.items()},
            results=[item for page in pages.values() for item in page.items],
        )

    def search_members(self, query: str, limit: int) -> list[SearchResultItem]:
        self._reads.text(query, "q")
        return self._member_results(query, limit, self._reads.offset(1, limit)).items

    def _member_results(self, query: str, limit: int, offset: int) -> SearchPage:
        body = self._member_query(query, limit, offset)
        body["_source"] = list(self._reads.member_search_fields)
        response = self._client.search(
            index=read_alias("member"),
            body=body,
            allow_partial_search_results=False,
        )
        SearchCompletion.model_validate(response.body).require_complete()
        hits = response.get("hits", {}).get("hits", [])
        items: list[SearchResultItem] = []
        for hit in hits:
            source = hit.get("_source", {})
            raw_id = str(
                source.get("bioguide_id") or source.get("id") or hit.get("_id", "")
            )
            bioguide_id = self._normalize_member_id(raw_id)
            if not bioguide_id:
                continue
            subtitle_parts = [
                source.get("party_name") or source.get("party"),
                source.get("state_code") or source.get("state"),
            ]
            subtitle = " - ".join(part for part in subtitle_parts if part)
            items.append(
                SearchResultItem(
                    id=str(bioguide_id),
                    result_type="member",
                    title=str(
                        source.get("full_name")
                        or source.get("name")
                        or source.get("direct_order_name")
                        or bioguide_id
                    ),
                    subtitle=subtitle or None,
                )
            )
        return SearchPage(items=items, total=response["hits"]["total"]["value"])

    def _bill_results(self, text: str, query: SearchQuery) -> SearchPage:
        found = self._bills.run(
            text, query, query.sort, self._reads.bill_search_fields,
            page=query.page, limit=query.limit,
        )
        items: list[SearchResultItem] = []
        for hit in found.hits:
            source, bill_id = hit.source, hit.id
            congress = source.get("congress")
            bill_type = str(source.get("type") or "").upper()
            number = source.get("number")
            subtitle = " ".join(str(part) for part in (bill_type, number) if part)
            if congress:
                subtitle = f"Congress {congress}" + (
                    f" - {subtitle}" if subtitle else ""
                )
            items.append(
                SearchResultItem(
                    id=bill_id,
                    result_type="bill",
                    title=str(source.get("title") or bill_id),
                    subtitle=subtitle or None,
                )
            )
        return SearchPage(items=items, total=found.total.value)

    def _state_results(self, text: str, limit: int, offset: int) -> SearchPage:
        needle = text.lower()
        found = [
            SearchResultItem(
                id=state.code, result_type="state", title=state.name, subtitle=state.code
            )
            for state in self._states.list_states()
            if needle in state.name.lower() or needle in state.code.lower()
        ]
        return SearchPage(items=found[offset : offset + limit], total=len(found))

    @staticmethod
    def _normalize_member_id(raw_id: str) -> str:
        if raw_id.startswith(f"{IdPrefix.PERSON}:"):
            return raw_id.split(":", 1)[1]
        return raw_id

    @staticmethod
    def _member_query(query: str, size: int, offset: int) -> JsonObject:
        should: list[JsonObject] = [
            {"term": {"bioguide_id": {"value": query.upper(), "boost": 6}}},
            {"term": {"state_code": {"value": query.upper(), "boost": 4}}},
            {"match_phrase_prefix": {"name": {"query": query, "boost": 4}}},
            {"match_phrase_prefix": {"full_name": {"query": query, "boost": 4}}},
            {
                "match_phrase_prefix": {
                    "direct_order_name": {"query": query, "boost": 4}
                }
            },
            {
                "multi_match": {
                    "query": query,
                    "fields": [
                        "name^3",
                        "full_name^3",
                        "direct_order_name^3",
                        "inverted_order_name^2",
                        "first_name^2",
                        "last_name^2",
                        "party_name^1.5",
                        "party^1.5",
                        "state^1.5",
                    ],
                    "fuzziness": "AUTO",
                }
            },
            {"term": {"state": {"value": query.upper(), "boost": 2}}},
        ]
        return {
            "from": offset,
            "size": size,
            "track_total_hits": True,
            "query": {"bool": {"should": should, "minimum_should_match": 1}},
            "sort": ["_score", {"id": "asc"}],
        }
