"""How fast a rate-limited source may be used."""

from pydantic import BaseModel, ConfigDict


class RequestRate(BaseModel):
    """A fixed rate, or a share of the hourly allowance the source states."""

    model_config = ConfigDict(frozen=True)

    # Used until the source has stated its allowance.
    initial_per_hour: float = 4800.0
    fixed_per_hour: float | None = None
    share: float = 0.8
