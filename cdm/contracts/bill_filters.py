"""The filters and orders that every bill search accepts."""

from __future__ import annotations

import datetime as dt
from enum import StrEnum
from typing import Annotated, Self

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from cdm.graph.models import PartyGroup
from cdm.store.create_only import MeasureType


class OriginChamber(StrEnum):
    HOUSE = "House"
    SENATE = "Senate"


class BillSort(StrEnum):
    """Dates are ordered newest first."""

    RELEVANCE = "relevance"
    INTRODUCED = "introduced"
    LATEST_ACTION = "latest_action"
    UPDATED = "updated"


class BillFilterName(StrEnum):
    CONGRESS = "congress"
    CHAMBER = "chamber"
    BILL_TYPE = "bill_type"
    PARTY = "party"
    POLICY_AREA = "policy_area"
    COMMITTEE = "committee"
    TOPIC = "topic"
    METASUBJECT = "metasubject"
    SPONSOR = "sponsor"
    SUBJECT = "subject"
    INTRODUCED = "introduced"
    ENACTED = "enacted"
    HAS_VOTES = "has_votes"


def _lower(value: object) -> object:
    return value.strip().lower() if isinstance(value, str) else value


def _upper(value: object) -> object:
    return value.strip().upper() if isinstance(value, str) else value


class BillFilters(BaseModel):
    """Every given filter must match; unknown parameters are rejected, not ignored."""

    model_config = ConfigDict(extra="forbid")

    congress: int | None = Field(default=None, ge=1, le=200)
    bill_type: Annotated[MeasureType | None, BeforeValidator(_lower)] = None
    chamber: OriginChamber | None = Field(
        default=None, description="Chamber where the bill was introduced."
    )
    sponsor: Annotated[str | None, BeforeValidator(_upper)] = Field(
        default=None, pattern=r"^[A-Z]\d{6}$", description="Bioguide ID of the sponsor."
    )
    party: PartyGroup | None = Field(
        default=None, description="Party of the sponsor when the bill was introduced."
    )
    committee: Annotated[str | None, BeforeValidator(_lower)] = Field(
        default=None, pattern=r"^[a-z]{4}[a-z0-9]{2}$",
        description="System code of a committee or subcommittee, such as hsju00.",
    )
    policy_area: str | None = Field(default=None, max_length=200)
    subject: str | None = Field(
        default=None, max_length=200,
        description="A legislative subject or a policy area.",
    )
    topic: int | None = Field(default=None, ge=0)
    metasubject: int | None = Field(default=None, ge=0, description="A group of topics.")
    introduced_from: dt.date | None = None
    introduced_to: dt.date | None = None
    enacted: bool | None = Field(
        default=None, description="true: became law; false: did not."
    )
    has_votes: bool = False

    @model_validator(mode="before")
    @classmethod
    def _empty_means_any(cls, values: object) -> object:
        if not isinstance(values, dict):
            return values
        return {name: value for name, value in values.items() if value != ""}

    @model_validator(mode="after")
    def _ordered_dates(self) -> Self:
        if (
            self.introduced_from
            and self.introduced_to
            and self.introduced_from > self.introduced_to
        ):
            raise ValueError("introduced_from must not be after introduced_to.")
        return self


class BillCountsQuery(BillFilters):
    query: str | None = Field(default=None, max_length=200)


class BillListQuery(BillFilters):
    query: str | None = Field(default=None, max_length=200)
    sort: BillSort | None = Field(
        default=None, description="Default: relevance with a query, otherwise updated."
    )
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=50, ge=10, le=100)


class BillScanQuery(BillFilters):
    query: str | None = Field(default=None, max_length=200)
    sort: BillSort | None = Field(
        default=None, description="Default: relevance with a query, otherwise updated."
    )
    limit: int = Field(default=500, ge=1, le=1000)
    cursor: str | None = Field(
        default=None, max_length=8000,
        description="next_cursor of the previous page, with the same search.",
    )


class SearchQuery(BillFilters):
    """Filters and sort describe bills; members and states are matched by text only."""

    q: str = Field(min_length=1, max_length=200)
    types: str = Field(default="member,state,bill", max_length=200)
    sort: BillSort | None = Field(
        default=None, description="Order of the bills. Default: relevance."
    )
    page: int = Field(default=1, ge=1)
    limit: int = Field(
        default=20, ge=1, le=100,
        description="Maximum results per selected type; groups are not globally ranked.",
    )
