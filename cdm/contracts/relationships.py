"""Who sponsored, voted for or amended a set of bills."""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field, computed_field

from cdm.contracts.analysis import AnalysisStatus
from cdm.contracts.api import MemberSummary
from cdm.contracts.base import ResponseModel
from cdm.contracts.queries import WindowedResponse
from cdm.ingest.vote_classes import VoteClass


class RelationshipQuestion(StrEnum):
    SPONSORS = "sponsors"
    VOTERS = "voters"
    AMENDERS = "amenders"


class SponsorRole(StrEnum):
    SPONSORED = "sponsored"
    COSPONSORED = "cosponsored"


class LinkRole(StrEnum):
    """How a member is tied to a bill, roll call or amendment."""

    SPONSORED = "sponsored"
    COSPONSORED = "cosponsored"
    YEA = "yea"
    NAY = "nay"
    PRESENT = "present"
    NOT_VOTING = "not_voting"
    AMENDED = "amended"


class BillScopeKind(StrEnum):
    BILLS = "bills"
    TOPIC = "topic"
    METASUBJECT = "metasubject"
    SUBJECT = "subject"


class RelationshipScope(ResponseModel):
    """The bills a question was asked about."""

    kind: BillScopeKind
    key: str | None = None
    label: str | None = None
    bills: int
    unknown_bill_ids: list[str] = Field(default_factory=list)
    # Names the topic model; absent for bill lists and CRS subjects.
    analysis: AnalysisStatus | None = None


class CongressRange(ResponseModel):
    first: int
    last: int

    @classmethod
    def of(cls, congresses: list[int] | None) -> CongressRange | None:
        return cls(first=min(congresses), last=max(congresses)) if congresses else None


class RankedMember(ResponseModel):
    member: MemberSummary
    counts: dict[LinkRole, int]
    # Different bills behind the counts; only reported for amendments.
    bills: int | None = None


class RankedMembersResponse(ResponseModel):
    question: RelationshipQuestion
    scope: RelationshipScope
    ranked_by: LinkRole
    # Bills, roll calls or amendments that were counted.
    records: int
    records_without_member: int
    congresses: CongressRange | None = None
    # Also lists the classes that were not counted.
    votes_by_class: dict[VoteClass, int] | None = None
    # Earlier roll calls are not stored, so their absence means nothing.
    first_vote_congress: int | None = None
    first_amendment_congress: int | None = None
    total_members: int
    members: list[RankedMember]

    @computed_field
    @property
    def truncated(self) -> bool:
        return self.total_members > len(self.members)


class RelationshipRecord(ResponseModel):
    id: str
    title: str
    congress: int | None = None
    date: str | None = None
    bill_id: str | None = None
    vote_class: VoteClass | None = None
    # The latest known outcome, in the words of the source.
    outcome: str | None = None


class RelationshipRecordsResponse(WindowedResponse):
    question: RelationshipQuestion
    scope: RelationshipScope
    bioguide_id: str
    member: MemberSummary
    role: LinkRole
    records: list[RelationshipRecord]


class MemberTie(StrEnum):
    """What two members did alike or together, seen from the first one."""

    AGREED = "agreed"
    OPPOSED = "opposed"
    SPONSORED = "sponsored"
    COSPONSORED = "cosponsored"


class TieRecord(RelationshipRecord):
    member_role: LinkRole
    other_role: LinkRole


class MemberTieResponse(WindowedResponse):
    member: MemberSummary
    other: MemberSummary
    tie: MemberTie
    # The same as in the published analysis; earlier records are not counted.
    congresses: CongressRange | None
    records: list[TieRecord]
