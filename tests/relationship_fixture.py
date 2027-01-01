"""Records and expected answers for the relationship questions of issue #26."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from cdm.ingest.vote_classes import VoteClass
from cdm.ingest.voteview import Position

MemberCounts = dict[str, int]
PATH = Path(__file__).parent / "fixtures" / "relationship_questions.json"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BillRecord(_Model):
    id: str
    sponsor_bioguide_ids: list[str]
    cosponsor_bioguide_ids: list[str]


class VoteRecord(_Model):
    id: str
    legislation_id: str
    question: str
    vote_class: VoteClass
    yea_ids: list[str]
    nay_ids: list[str]
    present_ids: list[str]
    not_voting_ids: list[str]


class AmendmentRecord(_Model):
    id: str
    amended_bill_id: str
    sponsor_bioguide_ids: list[str]


class TopicRecord(_Model):
    model_version: str
    topic_id: int
    bill_ids: list[str]


class SponsorAnswer(_Model):
    sponsored: MemberCounts
    cosponsored: MemberCounts


class BillSponsorAnswer(SponsorAnswer):
    bill_ids: list[str]


class PairAnswer(_Model):
    members: tuple[str, str]
    sponsored_together: int
    votes_shared: int
    votes_agreed: int


class ExpectedAnswers(_Model):
    sponsors_of_bills: BillSponsorAnswer
    sponsors_of_topic: SponsorAnswer
    voters_on_topic: dict[Position, MemberCounts]
    amenders_of_topic: MemberCounts
    pairs: list[PairAnswer]


def count(groups: Iterable[list[str]]) -> MemberCounts:
    return dict(Counter(member for group in groups for member in group))


class RelationshipFixture(_Model):
    members: list[str]
    topic: TopicRecord
    bills: list[BillRecord]
    votes: list[VoteRecord]
    amendments: list[AmendmentRecord]
    expected: ExpectedAnswers

    @classmethod
    def load(cls) -> RelationshipFixture:
        return cls.model_validate_json(PATH.read_text())

    def sponsors(self, bill_ids: list[str]) -> SponsorAnswer:
        bills = [bill for bill in self.bills if bill.id in bill_ids]
        return SponsorAnswer(
            sponsored=count(bill.sponsor_bioguide_ids for bill in bills),
            cosponsored=count(bill.cosponsor_bioguide_ids for bill in bills),
        )

    def voters(self, bill_ids: list[str]) -> dict[Position, MemberCounts]:
        votes = [
            vote for vote in self.votes
            if vote.legislation_id in bill_ids and vote.vote_class.shows_support
        ]
        return {
            Position.YEA: count(vote.yea_ids for vote in votes),
            Position.NAY: count(vote.nay_ids for vote in votes),
            Position.PRESENT: count(vote.present_ids for vote in votes),
            Position.NOT_VOTING: count(vote.not_voting_ids for vote in votes),
        }

    def amenders(self, bill_ids: list[str]) -> MemberCounts:
        return count(
            amendment.sponsor_bioguide_ids
            for amendment in self.amendments
            if amendment.amended_bill_id in bill_ids
        )

    def pair(self, members: tuple[str, str]) -> PairAnswer:
        both = set(members)
        # Every class counts here: voting alike says something about the members, not a bill.
        cast = [
            vote for vote in self.votes if both <= {*vote.yea_ids, *vote.nay_ids}
        ]
        return PairAnswer(
            members=members,
            sponsored_together=sum(
                both <= {*bill.sponsor_bioguide_ids, *bill.cosponsor_bioguide_ids}
                for bill in self.bills
            ),
            votes_shared=len(cast),
            votes_agreed=sum(
                both <= set(vote.yea_ids) or both <= set(vote.nay_ids) for vote in cast
            ),
        )
