"""Typed readers for the action and title entries of a BILLSTATUS file."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterator
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from cdm.utils.json_types import JsonObject


class BillStatusTag(StrEnum):
    ACTIONS = "actions"
    ACTION_CODE = "actionCode"
    ACTION_DATE = "actionDate"
    ACTION_TIME = "actionTime"
    BILL = "bill"
    CHAMBER = "chamber"
    CHAMBER_NAME = "chamberName"
    CODE = "code"
    COMMITTEES = "committees"
    CONGRESS = "congress"
    DATE = "date"
    ITEM = "item"
    LATEST_ACTION = "latestAction"
    NAME = "name"
    RECORDED_VOTES = "recordedVotes"
    ROLL_NUMBER = "rollNumber"
    SESSION_NUMBER = "sessionNumber"
    SOURCE_SYSTEM = "sourceSystem"
    SYSTEM_CODE = "systemCode"
    TEXT = "text"
    TITLE = "title"
    TITLES = "titles"
    TITLE_TYPE = "titleType"
    TITLE_TYPE_CODE = "titleTypeCode"
    TYPE = "type"
    UPDATE_DATE = "updateDate"
    URL = "url"
    VERSION_CODE = "billTextVersionCode"
    VERSION_NAME = "billTextVersionName"


class XmlElement:
    """Reads direct children only, so nested records never leak into a parent."""

    def __init__(self, element: ET.Element) -> None:
        self._element = element

    def children(self, tag: StrEnum) -> Iterator[XmlElement]:
        for child in self._element:
            if child.tag.rsplit("}", 1)[-1] == tag:
                yield XmlElement(child)

    def entries(self, container: BillStatusTag) -> Iterator[XmlElement]:
        """Every element inside the direct children named *container*."""
        for element in self.children(container):
            for entry in element._element:
                yield XmlElement(entry)

    def text(self, tag: StrEnum) -> str | None:
        for child in self.children(tag):
            value = " ".join("".join(child._element.itertext()).split())
            if value:
                return value
        return None


class BillStatusEntry(BaseModel):
    """Base entry; absent values are left out of the stored record."""

    model_config = ConfigDict(frozen=True)

    def to_record(self) -> JsonObject:
        return self.model_dump(
            mode="json", exclude_none=True, exclude_defaults=True
        )


class ActionSource(BillStatusEntry):
    name: str | None = None
    code: int | None = None


class ActionCommittee(BillStatusEntry):
    name: str | None = None
    system_code: str | None = None


class ActionVote(BillStatusEntry):
    roll_number: int | None = None
    url: str | None = None
    chamber: str | None = None
    congress: int | None = None
    date: str | None = None
    session_number: int | None = None


class BillStatusAction(BillStatusEntry):
    action_date: str | None = None
    text: str | None = None
    type: str | None = None
    action_code: str | None = None
    action_time: str | None = None
    source_system: ActionSource | None = None
    committees: tuple[ActionCommittee, ...] = ()
    recorded_votes: tuple[ActionVote, ...] = ()

    @classmethod
    def read(cls, element: XmlElement) -> BillStatusAction:
        date = element.text(BillStatusTag.ACTION_DATE)
        time = element.text(BillStatusTag.ACTION_TIME)
        source = next(element.children(BillStatusTag.SOURCE_SYSTEM), None)
        return cls.model_validate(
            {
                "action_date": date,
                "text": element.text(BillStatusTag.TEXT),
                "type": element.text(BillStatusTag.TYPE),
                "action_code": element.text(BillStatusTag.ACTION_CODE),
                # The index stores a full timestamp; the file has only the time.
                "action_time": f"{date}T{time}" if date and time else None,
                "source_system": ActionSource.model_validate(
                    {
                        "name": source.text(BillStatusTag.NAME),
                        "code": source.text(BillStatusTag.CODE),
                    }
                )
                if source is not None
                else None,
                "committees": tuple(
                    ActionCommittee(
                        name=committee.text(BillStatusTag.NAME),
                        system_code=committee.text(BillStatusTag.SYSTEM_CODE),
                    )
                    for committee in element.entries(BillStatusTag.COMMITTEES)
                ),
                "recorded_votes": tuple(
                    ActionVote.model_validate(
                        {
                            "roll_number": vote.text(BillStatusTag.ROLL_NUMBER),
                            "url": vote.text(BillStatusTag.URL),
                            "chamber": vote.text(BillStatusTag.CHAMBER),
                            "congress": vote.text(BillStatusTag.CONGRESS),
                            "date": vote.text(BillStatusTag.DATE),
                            "session_number": vote.text(
                                BillStatusTag.SESSION_NUMBER
                            ),
                        }
                    )
                    for vote in element.entries(BillStatusTag.RECORDED_VOTES)
                ),
            }
        )


class BillStatusTitle(BillStatusEntry):
    type: str | None = None
    title: str | None = None
    chamber: str | None = None
    version_code: str | None = None
    title_type_code: int | None = None
    bill_text_version_name: str | None = None
    update_date: str | None = None

    @classmethod
    def read(cls, element: XmlElement) -> BillStatusTitle:
        return cls.model_validate(
            {
                "type": element.text(BillStatusTag.TITLE_TYPE),
                "title": element.text(BillStatusTag.TITLE),
                "chamber": element.text(BillStatusTag.CHAMBER_NAME),
                "version_code": element.text(BillStatusTag.VERSION_CODE),
                "title_type_code": element.text(BillStatusTag.TITLE_TYPE_CODE),
                "bill_text_version_name": element.text(BillStatusTag.VERSION_NAME),
                "update_date": element.text(BillStatusTag.UPDATE_DATE),
            }
        )


class BillStatusDetails:
    """Reads the entries that belong to the bill itself."""

    def __init__(self, bill: ET.Element) -> None:
        self._bill = XmlElement(bill)

    def actions(self) -> list[BillStatusAction]:
        actions = map(
            BillStatusAction.read, self._bill.entries(BillStatusTag.ACTIONS)
        )
        return [action for action in actions if action.action_date or action.text]

    def titles(self) -> list[BillStatusTitle]:
        titles = map(BillStatusTitle.read, self._bill.entries(BillStatusTag.TITLES))
        return [title for title in titles if title.title]
