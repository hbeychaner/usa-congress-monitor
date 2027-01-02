"""How the bills of a search divide by the values of each filter."""

from __future__ import annotations

from pydantic import BaseModel, Field

from cdm.contracts.bill_filters import BillFilterName


class FilterValue(BaseModel):
    value: str = Field(description="What to give the filter to get these bills.")
    label: str
    bills: int = Field(ge=0)


class FilterCounts(BaseModel):
    """Counts apply every other filter, but not this one."""

    filter: BillFilterName
    values: list[FilterValue]
    left_out: int = Field(ge=0, description="Further values that are not listed.")


class BillCountsResponse(BaseModel):
    total: int = Field(ge=0, description="Bills that match the text and every filter.")
    filters: list[FilterCounts]
    unavailable: list[BillFilterName] = Field(
        description="Filters without counts, because no topic model is published."
    )
