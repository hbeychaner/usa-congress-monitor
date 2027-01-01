"""What a roll call decided: the bill itself, a change to it, or only procedure."""

from __future__ import annotations

import re
from collections.abc import Iterable
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, ConfigDict


class VoteClass(StrEnum):
    # Final adoption, in whole or in parts; the only class that shows support for a bill.
    PASSAGE = "passage"
    AMENDMENT = "amendment"
    PROCEDURE = "procedure"
    NOMINATION = "nomination"
    # Known not to be about a bill, such as the election of the Speaker.
    OTHER = "other"
    # The source does not say what was decided.
    UNCLEAR = "unclear"

    @property
    def shows_support(self) -> bool:
        return self is VoteClass.PASSAGE


class VoteRule(BaseModel):
    model_config = ConfigDict(frozen=True)

    vote_class: VoteClass
    pattern: re.Pattern[str]


def _rule(vote_class: VoteClass, pattern: str) -> VoteRule:
    return VoteRule(vote_class=vote_class, pattern=re.compile(pattern, re.IGNORECASE))


# Comes first everywhere: a motion to table or waive often names what it is about.
_PROCEDURE = _rule(
    VoteClass.PROCEDURE,
    r"\b(table|waive|cloture|previous question|(re)?commit|refer|discharge|reconsider"
    r"|postpone|proceed|instruct|insist|adjourn|journal|ruling|point of order"
    r"|decision of the chair|attendance|committee rise|convening time|call of the house"
    r"|consideration of the|(go to|request a) conference|disagree(d)?|close meetings"
    r"|closing portions|strike words|third reading|lay before)\b",
)

_QUESTION_RULES = (
    _rule(VoteClass.NOMINATION, r"^on the nomination"),
    _rule(
        VoteClass.OTHER,
        r"election of the speaker|guilty|on (agreeing to )?the objection",
    ),
    _PROCEDURE,
    _rule(
        VoteClass.PASSAGE,
        r"\b(pass|passage|suspend the rules|concur|concurring|conference report"
        r"|overriding the veto)\b"
        r"|agreeing to .*\bresolution|agreeing to the senate amendment"
        r"|^on the ((joint|concurrent) )?resolution",
    ),
    _rule(VoteClass.AMENDMENT, r"\bamendments?\b|^on retaining"),
)

_ACTION_RULES = (
    _PROCEDURE,
    # One senator's own version of the bill, offered against the version at hand.
    _rule(
        VoteClass.AMENDMENT,
        r"^motion by senator .* to concur .* with (an )?amendment",
    ),
    _rule(
        VoteClass.PASSAGE,
        r"\bto concur\b|\bsenate (concurred|agreed|receded)\b",
    ),
)


class ClassifiableVote(Protocol):
    """The parts of a roll call that say what it decided."""

    vote_class: VoteClass

    @property
    def question(self) -> str | None: ...

    @property
    def motion_key(self) -> MotionKey | None: ...


class MotionKey(BaseModel):
    """Finds the bill action that reports a Senate vote; numbers restart every year."""

    model_config = ConfigDict(frozen=True)

    legislation_id: str
    year: int
    vote_number: int


class MotionTexts(Protocol):
    def read(self, keys: Iterable[MotionKey]) -> dict[MotionKey, str]: ...


class VoteClassifier:
    """Classifies votes by their question, or by the bill's own record of the motion."""

    _UNSPECIFIED = "on the motion"

    def __init__(self, motions: MotionTexts) -> None:
        self._motions = motions

    def classify(self, votes: Iterable[ClassifiableVote]) -> None:
        unspecified: dict[MotionKey, ClassifiableVote] = {}
        for vote in votes:
            question = (vote.question or "").strip()
            vote.vote_class = self.of_question(question)
            key = vote.motion_key
            if key is not None and question.lower() == self._UNSPECIFIED:
                unspecified[key] = vote
        if not unspecified:
            return
        for key, text in self._motions.read(unspecified).items():
            unspecified[key].vote_class = self.of_action(text)

    @staticmethod
    def of_question(question: str) -> VoteClass:
        return _first_match(_QUESTION_RULES, question)

    @staticmethod
    def of_action(text: str) -> VoteClass:
        return _first_match(_ACTION_RULES, text)


def _first_match(rules: tuple[VoteRule, ...], text: str) -> VoteClass:
    return next(
        (rule.vote_class for rule in rules if rule.pattern.search(text)),
        VoteClass.UNCLEAR,
    )
