"""The written answers to the relationship questions follow from their records."""

from __future__ import annotations

from cdm.ingest.vote_classes import VoteClassifier
from tests.relationship_fixture import RelationshipFixture, SponsorAnswer

FIXTURE = RelationshipFixture.load()
TOPIC_BILLS = FIXTURE.topic.bill_ids


def test_vote_classes_follow_the_rules() -> None:
    for vote in FIXTURE.votes:
        assert VoteClassifier.of_question(vote.question) is vote.vote_class


def test_who_sponsored_these_bills() -> None:
    expected = FIXTURE.expected.sponsors_of_bills
    assert FIXTURE.sponsors(expected.bill_ids) == SponsorAnswer(
        sponsored=expected.sponsored, cosponsored=expected.cosponsored
    )


def test_who_sponsors_bills_on_a_topic() -> None:
    assert FIXTURE.sponsors(TOPIC_BILLS) == FIXTURE.expected.sponsors_of_topic


def test_who_voted_for_bills_on_a_topic() -> None:
    assert FIXTURE.voters(TOPIC_BILLS) == FIXTURE.expected.voters_on_topic


def test_who_amends_bills_on_a_topic() -> None:
    assert FIXTURE.amenders(TOPIC_BILLS) == FIXTURE.expected.amenders_of_topic


def test_which_members_act_together() -> None:
    for pair in FIXTURE.expected.pairs:
        assert FIXTURE.pair(pair.members) == pair
