from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from cdm.backend.dependencies import VoteBreakdownServiceDep, VoteServiceDep
from cdm.contracts.api import RecentVotesResponse, VoteBreakdownResponse

router = APIRouter(prefix="/votes", tags=["votes"])


@router.get("/recent", response_model=RecentVotesResponse)
def recent_votes(
    service: VoteServiceDep, limit: Annotated[int, Query(ge=1, le=50)] = 10
) -> RecentVotesResponse:
    """The newest roll-call votes of the House and the Senate."""
    return service.recent(limit)


@router.get("/{vote_id}/breakdown", response_model=VoteBreakdownResponse)
def vote_breakdown(
    vote_id: str, service: VoteBreakdownServiceDep
) -> VoteBreakdownResponse:
    result = service.for_vote(vote_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Roll call not found")
    return result
