"""How many bills of a search fall into each group of a chart."""

from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, Field, model_validator

from cdm.contracts.bill_filters import BillFilterName, BillFilters


class ChartDimension(StrEnum):
    YEAR = "year"
    CONGRESS = "congress"
    CHAMBER = "chamber"
    BILL_TYPE = "bill_type"
    PARTY = "party"
    POLICY_AREA = "policy_area"
    COMMITTEE = "committee"
    TOPIC = "topic"
    METASUBJECT = "metasubject"

    @property
    def filter(self) -> BillFilterName:
        return BillFilterName.INTRODUCED if self is ChartDimension.YEAR else BillFilterName(self)

    @property
    def is_period(self) -> bool:
        return self in (ChartDimension.YEAR, ChartDimension.CONGRESS)


class PeriodState(StrEnum):
    COMPLETE = "complete"
    RUNNING = "running"
    BEFORE_RECORDS = "before_records"


class BillChartQuery(BillFilters):
    query: str | None = Field(default=None, max_length=200)
    by: ChartDimension = Field(description="One group per value; year is that of introduction.")
    split: ChartDimension | None = Field(
        default=None, description="Divides each group further; not by year or Congress."
    )

    @model_validator(mode="after")
    def _divides_further(self) -> Self:
        if self.split and (self.split.is_period or self.split is self.by):
            raise ValueError("split must differ from by and cannot be year or congress.")
        return self


class ChartPart(BaseModel):
    value: str
    label: str


class ChartGroup(BaseModel):
    value: str = Field(description="What to give the filter to get these bills.")
    label: str
    bills: int = Field(ge=0)
    parts: list[int] = Field(description="Bills of each of the listed parts, in their order.")
    period: PeriodState | None = Field(description="Only for years and Congresses.")


class ChartCoverage(BaseModel):
    """What the listed values leave out."""

    without_value: int = Field(ge=0, description="Bills that have no value.")
    left_out: int = Field(ge=0, description="Further values that are not listed.")
    left_out_bills: int | None = Field(
        description="Their bills; empty where some bills have several values."
    )
    several_values: bool = Field(description="Some bills count for more than one value.")


class BillChartResponse(BaseModel):
    total: int = Field(ge=0, description="Bills that match the text and every filter.")
    by: ChartDimension
    split: ChartDimension | None
    groups: list[ChartGroup]
    parts: list[ChartPart]
    groups_coverage: ChartCoverage
    parts_coverage: ChartCoverage | None
    records_from: int = Field(description="The first year with complete records.")
    full_text_from: int | None = Field(
        description="Given when words were searched and the chart shows earlier periods: "
        "older bills have no full text, so fewer of them are found."
    )
