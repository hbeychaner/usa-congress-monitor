"""Committee and hearing related list models."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field, HttpUrl

from cdm.models.identity import (
    CommitteeIdentity,
    CommitteeMeetingIdentity,
    CommitteeReportIdentity,
    JacketIdentity,
    RecordPrefix,
)
from cdm.models.taxonomy import RecordTypeBase


class CommitteeListItem(CommitteeIdentity, RecordTypeBase):
    """List-level committee entry with system code and metadata."""

    recordType: str = "congress-committees"
    url: HttpUrl | None = None
    name: str | None = None
    chamber: str | None = None
    committee_type_code: str | None = Field(default=None, alias="committeeTypeCode")
    update_date: datetime | None = Field(default=None, alias="updateDate")
    # The detailed record holds the full entries; do not replace them.
    subcommittees: list[dict] | None = Field(default=None, exclude=True)


class CommitteeReportListItem(CommitteeReportIdentity, RecordTypeBase):
    """List-level committee report entry with citation metadata."""

    recordType: str = "congress-committee-reports"
    citation: str | None = None
    cmte_rpt_id: int | None = Field(default=None, alias="cmte_rpt_id")
    url: HttpUrl | None = None
    update_date: datetime | None = Field(default=None, alias="updateDate")
    chamber: str | None = None


class CommitteePrintListItem(JacketIdentity, RecordTypeBase):
    """List-level committee print entry."""

    id_prefix = RecordPrefix.COMMITTEE_PRINT
    recordType: str = "congress-committee-prints"
    url: HttpUrl | None = None
    update_date: datetime | None = Field(default=None, alias="updateDate")


class CommitteeMeetingListItem(CommitteeMeetingIdentity, RecordTypeBase):
    """List-level committee meeting entry."""

    recordType: str = "congress-committee-meetings"
    url: HttpUrl | None = None
    update_date: datetime | None = Field(default=None, alias="updateDate")


class HearingListItem(JacketIdentity, RecordTypeBase):
    """List-level hearing entry with jacket number and metadata."""

    id_prefix = RecordPrefix.HEARING
    recordType: str = "congress-hearings"
    update_date: datetime | None = Field(default=None, alias="updateDate")
    number: int | None = None
    part: int | None = None
    url: HttpUrl | None = None


__all__ = [
    "CommitteeListItem",
    "CommitteeMeetingListItem",
    "CommitteePrintListItem",
    "CommitteeReportListItem",
    "HearingListItem",
]
