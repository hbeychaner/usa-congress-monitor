"""Limits of the coverage report."""

from pydantic import BaseModel, ConfigDict, Field


class CoverageSettings(BaseModel):
    model_config = ConfigDict(frozen=True)

    index_pattern: str = "congress-*"
    keep_seconds: int = Field(default=600, gt=0)
    request_timeout: int = Field(default=60, gt=0)
    max_congresses: int = Field(default=200, gt=0)
