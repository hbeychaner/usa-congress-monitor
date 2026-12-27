"""Communications keep one id per chamber, Congress, type and number."""

from typing import Any

import pytest
from pydantic import ValidationError

from cdm.models.communications import (
    HouseCommunication,
    HouseCommunicationListItem,
    SenateCommunication,
    SenateCommunicationListItem,
)

type CommunicationModel = (
    type[HouseCommunication | HouseCommunicationListItem | SenateCommunication | SenateCommunicationListItem]
)

CHAMBERS = [
    (HouseCommunicationListItem, HouseCommunication, "House", "house_communications"),
    (SenateCommunicationListItem, SenateCommunication, "Senate", "senate_communications"),
]


def _record(chamber: str, code: str = "EC") -> dict[str, Any]:
    return {
        "chamber": chamber,
        "communicationType": {"code": code, "name": "Communication"},
        "congress": 118,
        "number": 552,
    }


@pytest.mark.parametrize(("listed", "detail", "chamber", "prefix"), CHAMBERS)
def test_list_and_detail_share_one_id(
    listed: CommunicationModel, detail: CommunicationModel, chamber: str, prefix: str
) -> None:
    record = _record(chamber)

    assert listed.model_validate(record).id == f"{prefix}:118:{chamber}:ec:552"
    assert detail.model_validate(record).id == f"{prefix}:118:{chamber}:ec:552"


@pytest.mark.parametrize(("listed", "detail", "chamber", "prefix"), CHAMBERS)
def test_types_with_the_same_number_stay_apart(
    listed: CommunicationModel, detail: CommunicationModel, chamber: str, prefix: str
) -> None:
    for model in (listed, detail):
        ids = {model.model_validate(_record(chamber, code)).id for code in ("EC", "POM")}
        assert ids == {f"{prefix}:118:{chamber}:ec:552", f"{prefix}:118:{chamber}:pom:552"}


@pytest.mark.parametrize("missing", ["communicationType", "congress", "number"])
def test_a_record_without_its_identity_is_rejected(missing: str) -> None:
    record = _record("Senate")
    del record[missing]

    with pytest.raises(ValidationError, match="needs a Congress, a type and a number"):
        SenateCommunication.model_validate(record)


def test_senate_detail_keeps_its_content() -> None:
    detail = SenateCommunication.model_validate(
        {
            **_record("Senate"),
            "abstract": "A communication from the Secretary of the Treasury",
            "committees": [{"name": "Banking Committee", "systemCode": "ssbk00"}],
            "congressionalRecordDate": "2025-06-03",
        }
    )

    assert detail.abstract == "A communication from the Secretary of the Treasury"
    assert detail.recipient == "Banking Committee"
    assert detail.congressional_record_date is not None
