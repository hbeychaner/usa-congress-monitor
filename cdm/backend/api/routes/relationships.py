"""Who sponsored, voted for or amended a set of bills, and the records behind it."""

from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import Field

from cdm.backend.dependencies import RelationshipServiceDep
from cdm.backend.services.bill_scope_resolver import RelationshipQuery
from cdm.backend.services.relationship_service import AMENDERS, SPONSORS, VOTERS
from cdm.contracts.api import VotePosition
from cdm.contracts.relationships import (
    LinkRole,
    RankedMembersResponse,
    RelationshipRecordsResponse,
    SponsorRole,
)
from cdm.graph.models import PartyGroup
from cdm.ingest.vote_classes import VoteClass

router = APIRouter(prefix="/relationships", tags=["relationships"])


class RankQuery(RelationshipQuery):
    party: set[PartyGroup] = Field(default_factory=set)
    limit: int = Field(default=25, ge=1, le=100)


class RecordsQuery(RelationshipQuery):
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=25, ge=1, le=100)


class SponsorRankQuery(RankQuery):
    ranked_by: SponsorRole = SponsorRole.SPONSORED


class VoterRankQuery(RankQuery):
    ranked_by: VotePosition = VotePosition.YEA
    vote_class: VoteClass = VoteClass.PASSAGE


class SponsorRecordsQuery(RecordsQuery):
    role: SponsorRole = SponsorRole.SPONSORED


class VoterRecordsQuery(RecordsQuery):
    role: VotePosition = VotePosition.YEA
    vote_class: VoteClass = VoteClass.PASSAGE


@router.get("/sponsors")
def sponsors(
    service: RelationshipServiceDep, query: Annotated[SponsorRankQuery, Query()]
) -> RankedMembersResponse:
    """Members ranked by the bills they sponsored or cosponsored."""
    return service.rank(
        SPONSORS, query, LinkRole(query.ranked_by),
        parties=query.party, limit=query.limit,
    )


@router.get("/voters")
def voters(
    service: RelationshipServiceDep, query: Annotated[VoterRankQuery, Query()]
) -> RankedMembersResponse:
    """Members ranked by their votes; only final passage counts unless asked otherwise."""
    return service.rank(
        VOTERS, query, LinkRole(query.ranked_by),
        parties=query.party, limit=query.limit, vote_class=query.vote_class,
    )


@router.get("/amenders")
def amenders(
    service: RelationshipServiceDep, query: Annotated[RankQuery, Query()]
) -> RankedMembersResponse:
    """Members ranked by the amendments they offered."""
    return service.rank(
        AMENDERS, query, LinkRole.AMENDED, parties=query.party, limit=query.limit
    )


@router.get("/sponsors/{bioguide_id}")
def sponsored_records(
    bioguide_id: str,
    service: RelationshipServiceDep,
    query: Annotated[SponsorRecordsQuery, Query()],
) -> RelationshipRecordsResponse:
    """The bills behind one member's count."""
    return service.records(
        SPONSORS, query, bioguide_id, LinkRole(query.role),
        page=query.page, limit=query.limit,
    )


@router.get("/voters/{bioguide_id}")
def voted_records(
    bioguide_id: str,
    service: RelationshipServiceDep,
    query: Annotated[VoterRecordsQuery, Query()],
) -> RelationshipRecordsResponse:
    """The roll calls behind one member's count."""
    return service.records(
        VOTERS, query, bioguide_id, LinkRole(query.role),
        page=query.page, limit=query.limit, vote_class=query.vote_class,
    )


@router.get("/amenders/{bioguide_id}")
def amended_records(
    bioguide_id: str,
    service: RelationshipServiceDep,
    query: Annotated[RecordsQuery, Query()],
) -> RelationshipRecordsResponse:
    """The amendments behind one member's count."""
    return service.records(
        AMENDERS, query, bioguide_id, LinkRole.AMENDED,
        page=query.page, limit=query.limit,
    )
