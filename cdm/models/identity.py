"""One id form per resource, shared by its listed and its detailed records.

Ids are built only from values that never change, so every refresh of a record
replaces the stored one.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from enum import StrEnum
from typing import ClassVar, Self

from pydantic import Field, model_validator

from cdm.models.shared import EntityBase
from cdm.models.validators import normalize_committee_chamber


class RecordPrefix(StrEnum):
    """First segment of a record id."""

    AMENDMENT = "amendment"
    BOUND_RECORD = "bound-congressional-record"
    COMMITTEE = "committee"
    COMMITTEE_MEETING = "committee-meeting"
    COMMITTEE_PRINT = "committee-print"
    COMMITTEE_REPORT = "committee-report"
    HEARING = "hearing"
    NOMINATION = "nomination"
    TREATY = "treaty"


class IdentifiedRecord(EntityBase):
    """A record whose id always follows from its own fields."""

    id_prefix: ClassVar[RecordPrefix]

    def id_parts(self) -> tuple[str | int | None, ...]:
        """Values that identify the record within its resource."""
        raise NotImplementedError

    def build_id(self) -> str:
        """Join the identifying values; a missing one makes the record invalid."""
        parts = self.id_parts()
        if any(part is None or part == "" for part in parts):
            raise ValueError(f"a {self.id_prefix} record lacks an identifying field")
        return ":".join([self.id_prefix, *(str(part).lower() for part in parts)])

    @model_validator(mode="after")
    def _assign_id(self) -> Self:
        self.id = self.build_id()
        return self

    @classmethod
    def from_details(cls, details: Sequence[Self], listed: EntityBase) -> Self:
        """Choose the detail that belongs to ``listed`` from one API response."""
        matching = [detail for detail in details if detail.id == listed.id]
        # Some reports are published twice, once without their content.
        return max(
            matching or details[:1],
            key=lambda detail: len(detail.model_dump(exclude_none=True)),
        )


class AmendmentIdentity(IdentifiedRecord):
    """Congress, type and number."""

    id_prefix = RecordPrefix.AMENDMENT

    congress: int | None = None
    type: str | None = None
    number: int | None = None

    def id_parts(self) -> tuple[str | int | None, ...]:
        return self.congress, self.type, self.number


class CommitteeReportIdentity(IdentifiedRecord):
    """Congress, type, number, part and edition; all of them share one URL."""

    id_prefix = RecordPrefix.COMMITTEE_REPORT
    # Only the citation tells an errata edition from the report it corrects.
    errata_edition: ClassVar[str] = "errata"

    congress: int | None = None
    type: str | None = None
    number: int | None = None
    part: int | None = None
    citation: str | None = None

    def id_parts(self) -> tuple[str | int | None, ...]:
        parts = (self.congress, self.type, self.number, self.part or 1)
        is_errata = (self.citation or "").lower().endswith(self.errata_edition)
        return (*parts, self.errata_edition) if is_errata else parts


class TreatyIdentity(IdentifiedRecord):
    """Congress that received the treaty, number and, for divided treaties, suffix."""

    id_prefix = RecordPrefix.TREATY

    congress_received: int | None = Field(default=None, alias="congressReceived")
    number: int | None = None
    suffix: str | None = None

    def id_parts(self) -> tuple[str | int | None, ...]:
        parts = (self.congress_received, self.number)
        return (*parts, self.suffix) if self.suffix else parts


class NominationIdentity(IdentifiedRecord):
    """Congress, number and part."""

    id_prefix = RecordPrefix.NOMINATION

    congress: int
    number: int
    part_number: int | str | None = Field(default=None, alias="partNumber")

    def id_parts(self) -> tuple[str | int | None, ...]:
        parts = (self.congress, self.number)
        return parts if self.part_number is None else (*parts, f"part{self.part_number}")


class CommitteeIdentity(IdentifiedRecord):
    """System code; the chamber is written differently in lists and details."""

    id_prefix = RecordPrefix.COMMITTEE

    system_code: str | None = Field(default=None, alias="systemCode")

    def id_parts(self) -> tuple[str | int | None, ...]:
        return (self.system_code,)


class _ChamberRecordIdentity(IdentifiedRecord):
    congress: int | None = None
    chamber: str | None = None

    def _chamber_part(self) -> str | None:
        return normalize_committee_chamber(self.chamber)


class CommitteeMeetingIdentity(_ChamberRecordIdentity):
    """Congress, chamber and event."""

    id_prefix = RecordPrefix.COMMITTEE_MEETING

    event_id: int | None = Field(default=None, alias="eventId")

    def id_parts(self) -> tuple[str | int | None, ...]:
        return self.congress, self._chamber_part(), self.event_id


class JacketIdentity(_ChamberRecordIdentity):
    """Congress, chamber and the Government Publishing Office jacket number."""

    jacket_number: int | None = Field(default=None, alias="jacketNumber")

    def id_parts(self) -> tuple[str | int | None, ...]:
        return self.congress, self._chamber_part(), self.jacket_number


class BoundRecordIdentity(IdentifiedRecord):
    """Day of the bound Congressional Record; its page covers every section."""

    id_prefix = RecordPrefix.BOUND_RECORD

    date: datetime | None = None

    def id_parts(self) -> tuple[str | int | None, ...]:
        if self.date is None:
            return (None,)
        return self.date.year, self.date.month, self.date.day


__all__ = [
    "AmendmentIdentity",
    "BoundRecordIdentity",
    "CommitteeIdentity",
    "CommitteeMeetingIdentity",
    "CommitteeReportIdentity",
    "IdentifiedRecord",
    "JacketIdentity",
    "NominationIdentity",
    "RecordPrefix",
    "TreatyIdentity",
]
