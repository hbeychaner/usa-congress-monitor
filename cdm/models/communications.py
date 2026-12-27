"""Communication-related models (House/Senate communications and requirements)."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import ClassVar, Self

from pydantic import BaseModel, Field, HttpUrl, model_validator

from cdm.models.shared import EntityBase
from cdm.models.taxonomy import RecordTypeBase, Subject

logger = logging.getLogger(__name__)


class CommunicationTypeInfo(BaseModel):
    """Communication type code and display name."""

    code: str
    name: str


class _NumberedCommunication(EntityBase):
    """Identity shared by the listed and the detailed form of a communication."""

    id_prefix: ClassVar[str]

    congress: int | None = None
    number: int | None = None
    chamber: str | None = None
    communication_type: CommunicationTypeInfo | None = Field(
        default=None, alias="communicationType"
    )

    def build_id(self) -> str:
        """Include the type, because each type is numbered from 1."""
        if self.congress is None or self.number is None or not self.communication_type:
            raise ValueError("a communication needs a Congress, a type and a number")
        code = self.communication_type.code.lower()
        return f"{self.id_prefix}:{self.congress}:{self.chamber}:{code}:{self.number}"

    @model_validator(mode="after")
    def _assign_id(self) -> Self:
        self.id = self.build_id()
        return self


class _ChamberCommunication(_NumberedCommunication):
    """Detailed communication fields that both chambers publish."""

    api_path: ClassVar[str]

    type: str | None = None
    abstract: str | None = Field(default=None, alias="abstract")
    committees: list[dict] | None = Field(default=None, alias="committees")
    congressional_record_date: datetime | None = Field(
        default=None, alias="congressionalRecordDate"
    )
    is_rulemaking: bool | None = Field(default=None, alias="isRulemaking")
    report_nature: str | None = Field(default=None, alias="reportNature")
    session_number: int | None = Field(default=None, alias="sessionNumber")
    date: datetime | None = None
    url: HttpUrl | None = None
    subject: Subject | None = None
    sender: str | None = None
    recipient: str | None = None

    @model_validator(mode="before")
    def _populate_type_from_comm_type(cls, values: dict):
        ct = values.get("communicationType")
        if (not values.get("type")) and isinstance(ct, dict):
            values["type"] = ct.get("name") or ct.get("code")
        return values

    @model_validator(mode="before")
    def _normalize_communication(cls, values: dict):
        abstract = values.get("abstract")
        if abstract and not values.get("subject"):
            subj = {"name": abstract}
            if values.get("congressionalRecordDate"):
                subj["update_date"] = values.get("congressionalRecordDate")
            values["subject"] = subj

        if not values.get("date"):
            values["date"] = values.get("updateDate") or values.get(
                "congressionalRecordDate"
            )

        if values.get("congressionalRecordDate") and not values.get(
            "congressional_record_date"
        ):
            values["congressional_record_date"] = values.get("congressionalRecordDate")

        if not values.get("sender"):
            so = values.get("submittingOfficial") or values.get("submittingAgency")
            if so:
                values["sender"] = so

        if not values.get("recipient"):
            comms = values.get("committees")
            if (
                isinstance(comms, list)
                and comms
                and isinstance(comms[0], dict)
                and comms[0].get("name")
            ):
                values["recipient"] = comms[0].get("name")

        if isinstance(values.get("committees"), list):
            for c in values["committees"]:
                if isinstance(c, dict):
                    if c.get("systemCode") and not c.get("system_code"):
                        c["system_code"] = c["systemCode"]
                    if c.get("system_code") and not c.get("systemCode"):
                        c["systemCode"] = c["system_code"]

        if not values.get("url"):
            congress = values.get("congress")
            number = values.get("number")
            ct = values.get("communicationType")
            comm_type = (ct.get("code") or ct.get("name")) if isinstance(ct, dict) else None
            if congress is not None and number is not None and comm_type:
                values["url"] = (
                    f"https://api.congress.gov/v3/{cls.api_path}/{congress}/{str(comm_type).lower()}/{number}?format=json"
                )

        for camel, snake in (
            ("updateDate", "update_date"),
            ("sessionNumber", "session_number"),
            ("reportNature", "report_nature"),
        ):
            if values.get(camel) and not values.get(snake):
                values[snake] = values.get(camel)

        ir = values.get("isRulemaking")
        if ir is not None and values.get("is_rulemaking") is None:
            if isinstance(ir, bool):
                values["is_rulemaking"] = ir
            elif isinstance(ir, str):
                values["is_rulemaking"] = ir.lower() in ("true", "1", "yes")

        return values


class HouseCommunication(_ChamberCommunication):
    """House communication record with sender, recipient, and subject."""

    id_prefix = "house_communications"
    api_path = "house-communication"


class SenateCommunication(_ChamberCommunication):
    """Senate communication record with sender, recipient, and subject."""

    id_prefix = "senate_communications"
    api_path = "senate-communication"


class HouseRequirement(EntityBase):
    """House requirement record describing a required submission or report."""

    type: str
    description: str | None = None
    date: datetime | None = None
    url: HttpUrl | None = None


class HouseCommunicationListItem(_NumberedCommunication, RecordTypeBase):
    """List-level House communication entry."""

    id_prefix = "house_communications"
    recordType: str = "congress-house-communications"
    url: HttpUrl | None = None
    update_date: datetime | None = Field(default=None, alias="updateDate")


class SenateCommunicationListItem(_NumberedCommunication, RecordTypeBase):
    """List-level Senate communication entry."""

    id_prefix = "senate_communications"
    recordType: str = "congress-senate-communications"
    url: HttpUrl | None = None
    update_date: datetime | None = Field(default=None, alias="updateDate")


class HouseRequirementListItem(EntityBase, RecordTypeBase):
    """List-level House requirement entry."""

    recordType: str = "congress-house-requirements"
    number: int
    update_date: datetime | None = Field(default=None, alias="updateDate")
    url: HttpUrl | None = None


__all__ = [
    "CommunicationTypeInfo",
    "HouseCommunication",
    "HouseCommunicationListItem",
    "HouseRequirement",
    "HouseRequirementListItem",
    "SenateCommunication",
    "SenateCommunicationListItem",
]
