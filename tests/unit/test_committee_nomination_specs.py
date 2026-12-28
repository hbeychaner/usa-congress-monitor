import pytest

from cdm.data_collection.client import CDGClient
from cdm.data_collection.endpoint_registry import get_spec
from cdm.models.other_models import BillListItem as _BillListItem
from cdm.models.other_models import (
    CommitteeListItem,
    CommitteeMeetingListItem,
    CommitteePrintListItem,
    CommitteeReportListItem,
    NominationListItem,
)
from cdm.models.other_models import NominationListItem as _NominationListItem


def test_committee_specs_registered():
    list_spec = get_spec("committee_list")
    item_spec = get_spec("committee_item")
    assert list_spec is not None
    assert item_spec is not None
    assert list_spec.response_model is CommitteeListItem


def test_committee_sub_specs():
    reports = get_spec("committee_reports")
    meetings = get_spec("committee_meetings")
    prints = get_spec("committee_prints")
    assert reports.response_model is CommitteeReportListItem
    assert meetings.response_model is CommitteeMeetingListItem
    assert prints.response_model is CommitteePrintListItem
    bills = get_spec("committee_bills")
    noms = get_spec("committee_nominations")
    assert bills.response_model is _BillListItem
    assert noms.response_model is _NominationListItem


def test_nomination_specs_registered():
    n_list = get_spec("nomination_list")
    n_item = get_spec("nomination_item")
    assert n_list is not None
    assert n_item is not None
    assert n_list.response_model is NominationListItem


@pytest.mark.parametrize("address", ["111/64-3", "111/1035"])
def test_nomination_details_come_from_the_listed_address(address: str) -> None:
    congress, number = address.split("/")
    url = f"https://api.congress.gov/v3/nomination/{address}"
    listed = NominationListItem.model_validate(
        {
            "congress": int(congress),
            "number": int(number.split("-")[0]),
            "url": f"{url}?format=json",
        }
    )
    spec = get_spec("nomination_item")
    client = CDGClient(api_key="test")
    params = client.resolve_runtime_params_from_record(
        spec, listed.model_dump(mode="json")
    )
    assert spec.render_path("https://api.congress.gov/v3", params) == url
