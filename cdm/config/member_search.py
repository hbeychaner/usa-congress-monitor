"""How a search text is matched with members."""

from pydantic import BaseModel, ConfigDict, Field


class MemberSearchConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    # Written before a name, but not part of it.
    titles: frozenset[str] = frozenset(
        {"congressman", "congresswoman", "rep", "representative", "sen", "senator"}
    )
    # A shorter word is too ambiguous to be the start of a party name.
    party_prefix: int = Field(default=4, gt=0)
    exact_boost: float = Field(default=8.0, gt=0)
    state_boost: float = Field(default=4.0, gt=0)
