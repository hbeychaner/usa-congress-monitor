"""Reads the cosponsors and actions of amendments from BILLSTATUS files."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterator
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from cdm.contracts.hydration import BillDetailKind
from cdm.ingest.billstatus_details import (
    BillStatusAction,
    BillStatusEntry,
    BillStatusTag,
    XmlElement,
)
from cdm.models.identity import AmendmentIdentity
from cdm.utils.json_types import JsonObject


class AmendmentTag(StrEnum):
    AMENDMENTS = "amendments"
    AMENDMENT = "amendment"
    BIOGUIDE_ID = "bioguideId"
    COSPONSORS = "cosponsors"
    FIRST_NAME = "firstName"
    FULL_NAME = "fullName"
    IS_ORIGINAL = "isOriginalCosponsor"
    LAST_NAME = "lastName"
    MIDDLE_NAME = "middleName"
    NUMBER = "number"
    PARTY = "party"
    SPONSORSHIP_DATE = "sponsorshipDate"
    STATE = "state"
    WITHDRAWN_DATE = "sponsorshipWithdrawnDate"


class AmendmentCosponsor(BillStatusEntry):
    bioguide_id: str | None = None
    full_name: str | None = None
    first_name: str | None = None
    middle_name: str | None = None
    last_name: str | None = None
    party: str | None = None
    state: str | None = None
    sponsorship_date: str | None = None
    sponsorship_withdrawn_date: str | None = None
    is_original_cosponsor: bool | None = None

    @classmethod
    def read(cls, element: XmlElement) -> AmendmentCosponsor:
        return cls.model_validate(
            {
                "bioguide_id": element.text(AmendmentTag.BIOGUIDE_ID),
                "full_name": element.text(AmendmentTag.FULL_NAME),
                "first_name": element.text(AmendmentTag.FIRST_NAME),
                "middle_name": element.text(AmendmentTag.MIDDLE_NAME),
                "last_name": element.text(AmendmentTag.LAST_NAME),
                "party": element.text(AmendmentTag.PARTY),
                "state": element.text(AmendmentTag.STATE),
                "sponsorship_date": element.text(AmendmentTag.SPONSORSHIP_DATE),
                "sponsorship_withdrawn_date": element.text(AmendmentTag.WITHDRAWN_DATE),
                "is_original_cosponsor": element.text(AmendmentTag.IS_ORIGINAL),
            }
        )


class AmendmentDetails(BaseModel):
    """Only what the lists of the API leave out; the rest stays as the API gave it."""

    id: str
    congress: int
    type: str
    number: int
    cosponsors: list[AmendmentCosponsor]
    actions: list[BillStatusAction]
    checked_details: tuple[
        Literal[BillDetailKind.ACTIONS], Literal[BillDetailKind.COSPONSORS]
    ] = (BillDetailKind.ACTIONS, BillDetailKind.COSPONSORS)

    def to_record(self) -> JsonObject:
        return {
            **self.model_dump(mode="json", exclude={"actions", "cosponsors"}),
            "actions": [action.to_record() for action in self.actions],
            "cosponsors": [
                person.model_dump(mode="json", exclude_none=True)
                for person in self.cosponsors
            ],
        }


class BillStatusAmendments:
    """The amendments listed in the file of the bill they change."""

    def __init__(self, xml: bytes | str) -> None:
        self._root = ET.fromstring(xml)

    def records(self) -> list[JsonObject]:
        """One record per amendment, as a file can list the same one twice."""
        found = {details.id: details for details in self._details()}
        return [details.to_record() for details in found.values()]

    def _details(self) -> Iterator[AmendmentDetails]:
        bill = next(XmlElement(self._root).children(BillStatusTag.BILL), None)
        if bill is None:
            return
        for container in bill.children(AmendmentTag.AMENDMENTS):
            for element in container.children(AmendmentTag.AMENDMENT):
                identity = AmendmentIdentity.model_validate(
                    {
                        "congress": element.text(BillStatusTag.CONGRESS),
                        "type": element.text(BillStatusTag.TYPE),
                        "number": element.text(AmendmentTag.NUMBER),
                    }
                )
                yield AmendmentDetails.model_validate(
                    {
                        "id": identity.id,
                        "congress": identity.congress,
                        "type": identity.type,
                        "number": identity.number,
                        "cosponsors": [
                            AmendmentCosponsor.read(person)
                            for group in element.children(AmendmentTag.COSPONSORS)
                            for person in group.children(BillStatusTag.ITEM)
                        ],
                        "actions": list(self._actions(element)),
                    }
                )

    @staticmethod
    def _actions(amendment: XmlElement) -> Iterator[BillStatusAction]:
        # Unlike those of a bill, these are wrapped in a second element of the same name.
        for group in amendment.children(BillStatusTag.ACTIONS):
            for inner in group.children(BillStatusTag.ACTIONS):
                for item in inner.children(BillStatusTag.ITEM):
                    yield BillStatusAction.read(item)
