from typing import Annotated

from fastapi import APIRouter, Query

from cdm.backend.dependencies import SearchServiceDep
from cdm.contracts.api import SearchResponse
from cdm.contracts.bill_filters import SearchQuery

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=SearchResponse)
def search(
    service: SearchServiceDep, query: Annotated[SearchQuery, Query()]
) -> SearchResponse:
    """Members, states and bills that match a text; filters apply to the bills."""
    return service.search(query)
