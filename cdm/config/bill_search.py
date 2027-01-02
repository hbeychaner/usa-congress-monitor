"""Order and limits of bill text matching."""

from enum import IntEnum

from pydantic import BaseModel, ConfigDict, Field


class MatchTier(IntEnum):
    """Kinds of match, best last; a better kind always ranks above a lesser one."""

    SIMILAR = 0
    MISSPELLED = 1
    BODY_WORDS = 2
    BODY_PHRASE = 3
    LABEL = 4
    TITLE_WORDS = 5
    NUMBER = 6
    TITLE_PHRASE = 7


class BillSearchConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    # Far above any relevance score, so that scores only order bills within a tier.
    tier_step: int = Field(default=1000, gt=0)
    # Many bills share the name of a well-known law; the law itself comes first.
    enacted_bonus: float = Field(default=20.0, ge=0)
    enacted_first: frozenset[MatchTier] = frozenset(
        {MatchTier.TITLE_PHRASE, MatchTier.TITLE_WORDS, MatchTier.MISSPELLED}
    )
    # Below this many matches, near matches are added after them.
    few_matches: int = Field(default=5, ge=1)
    # Values listed for each filter; the number of further values is reported.
    counted_values: int = Field(default=10, ge=1)
    first_congress: int = Field(default=1, gt=0)
    last_congress: int = Field(default=150, gt=0)
    similar_words: str = "3<75%"
    fuzzy_prefix: int = Field(default=1, ge=0)
