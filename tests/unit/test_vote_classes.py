"""Which votes show support for a bill, and how unnamed motions are resolved."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from elasticsearch import Elasticsearch

from cdm.ingest.motion_texts import BillActionMotionTexts
from cdm.ingest.vote_classes import VoteClass, VoteClassifier
from cdm.ingest.voteview import Chamber, RollCallDocument

QUESTIONS: dict[str, list[str]] = json.loads(
    (Path(__file__).parents[1] / "fixtures" / "vote_questions.json").read_text()
)


@pytest.mark.parametrize(
    ("question", "expected"),
    [(question, VoteClass(kind)) for kind, group in QUESTIONS.items() for question in group],
)
def test_every_known_question_has_its_class(question: str, expected: VoteClass) -> None:
    assert VoteClassifier.of_question(question) is expected


def test_only_passage_shows_support() -> None:
    assert [kind for kind in VoteClass if kind.shows_support] == [VoteClass.PASSAGE]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Resolving differences -- Senate actions: Senate agreed to the House amendment to S. 139 by Yea-Nay Vote. 65 - 34.", VoteClass.PASSAGE),
        ("Senate receded from its amendment and concurred with an amendment (SA 1863) by Yea-Nay Vote. 51 - 48.", VoteClass.PASSAGE),
        ("Motion by Senator Lee to concur in the House amendment to H.R. 4366 with an amendment (SA 1623) was not agreed to.", VoteClass.AMENDMENT),
        ("Motion to waive all applicable budgetary discipline with respect to the measure (the motion to concur in the House amendment) agreed to in Senate.", VoteClass.PROCEDURE),
        ("Motion by Senator Casey to commit to Senate Committee on Finance with instructions rejected in Senate.", VoteClass.PROCEDURE),
        ("Senate disagreed to House amendment, agreed to request for conference.", VoteClass.PROCEDURE),
        ("Read twice.", VoteClass.UNCLEAR),
    ],
)
def test_action_texts(text: str, expected: VoteClass) -> None:
    assert VoteClassifier.of_action(text) is expected


def _motion(number: int, year: int, *, chamber: Chamber = Chamber.SENATE) -> RollCallDocument:
    return RollCallDocument.model_validate({
        "congress": 115, "chamber": chamber, "roll_number": year * 1000 + number,
        "clerk_roll_number": number, "date": f"{year}-02-01",
        "question": "On the Motion", "bill_number": "S139",
    })


def test_unnamed_motion_uses_the_action_with_its_number_and_year() -> None:
    client = MagicMock(spec=Elasticsearch)
    client.search.return_value = {"hits": {"hits": [{"_source": {
        "id": "bill:115:s:139",
        "actions": [
            {"action_date": "2017-02-01", "text": "Motion to waive X agreed to. Record Vote Number: 12."},
            {"action_date": "2018-02-01", "text": "Senate agreed to the House amendment. Record Vote Number: 12."},
            {"action_date": "2018-02-01", "text": "Record Vote Number: 12."},
            {"action_date": None, "text": None},
        ],
    }}]}}
    votes = [_motion(12, 2017), _motion(12, 2018), _motion(13, 2018)]
    VoteClassifier(BillActionMotionTexts(client)).classify(votes)
    assert [vote.vote_class for vote in votes] == [
        VoteClass.PROCEDURE, VoteClass.PASSAGE, VoteClass.UNCLEAR,
    ]
    assert votes[1].to_index_document()["vote_class"] == "passage"


def test_bills_are_read_only_for_unnamed_senate_motions() -> None:
    client = MagicMock(spec=Elasticsearch)
    named = _motion(1, 2018)
    named.question = "On the Cloture Motion"
    VoteClassifier(BillActionMotionTexts(client)).classify(
        [named, _motion(1, 2018, chamber=Chamber.HOUSE)]
    )
    client.search.assert_not_called()
