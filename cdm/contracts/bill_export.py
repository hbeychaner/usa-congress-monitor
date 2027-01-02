"""The rows of an exported result set, and what the file says about itself."""

from __future__ import annotations

import datetime as dt
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from cdm.contracts.bill_filters import BillFilters, BillSort


class ExportFormat(StrEnum):
    CSV = "csv"
    JSON_LINES = "jsonl"


class BillExportQuery(BillFilters):
    query: str | None = Field(default=None, max_length=200)
    sort: BillSort | None = Field(
        default=None, description="Default: relevance with a query, otherwise updated."
    )
    format: ExportFormat = ExportFormat.CSV


class ExportedBill(BaseModel):
    """One row; the field names are the columns."""

    model_config = ConfigDict(frozen=True)

    bill_id: str
    title: str
    congress: int | None = None
    bill_type: str | None = None
    number: str | None = None
    chamber: str | None = None
    introduced_date: str | None = None
    latest_action_date: str | None = None
    latest_action: str | None = None
    sponsor: str | None = None
    sponsor_id: str | None = None
    sponsor_party: str | None = None
    sponsor_state: str | None = None
    cosponsors: int = 0
    policy_area: str | None = None
    subjects: list[str] = Field(default_factory=list)
    committees: list[str] = Field(default_factory=list)
    public_law: str | None = None
    updated_at: str | None = None


class ExportHeading(BaseModel):
    """What was asked for, and how old the answer is."""

    search: str | None
    filters: dict[str, str]
    sort: BillSort | None
    exported_at: dt.datetime
    bills_refreshed_at: str | None = Field(
        description="Last successful refresh of the bills, if known."
    )
    matching_bills: int
    row_limit: int


class ExportEnding(BaseModel):
    """Written last; a file without it was interrupted."""

    rows: int
    cut_at_limit: bool
