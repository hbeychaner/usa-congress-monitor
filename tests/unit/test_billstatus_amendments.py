"""Amendments get their cosponsors and actions from the file of the bill they change."""

from __future__ import annotations

import zipfile
from pathlib import Path
from unittest.mock import Mock

import pytest
from elasticsearch import Elasticsearch

from cdm.ingest.billstatus_amendments import BillStatusAmendments
from cdm.ingest.stored_amendments import StoredAmendmentLoader
from cdm.store.indexer import to_document
from cdm.utils.json_types import JsonObject

PERSON = """<item><bioguideId>{0}</bioguideId><fullName>Sen. {0}</fullName>
  <party>D</party><state>NY</state><identifiers><bioguideId>{0}</bioguideId></identifiers>
  <sponsorshipDate>2005-06-23</sponsorshipDate>{1}
  <isOriginalCosponsor>True</isOriginalCosponsor></item>"""
WITHDRAWN = "<sponsorshipWithdrawnDate>2005-07-01</sponsorshipWithdrawnDate>"
AMENDMENT = f"""<amendment><number>990</number><congress>109</congress><type>SAMDT</type>
  <sponsors>{PERSON.format("K000352", "")}</sponsors>
  <cosponsors><count>1</count>{PERSON.format("L000504", "")}{PERSON.format("S000148", WITHDRAWN)}
  </cosponsors>
  <amendedBill><congress>109</congress><type>HR</type><number>6</number></amendedBill>
  <actions><count>1</count><actions><item><actionDate>2005-06-23</actionDate>
    <text>Agreed to in Senate.</text><type>Floor</type></item></actions></actions>
</amendment>"""
ALONE = "<amendment><number>7</number><congress>109</congress><type>HAMDT</type></amendment>"
XML = f"""<billStatus><bill><number>6</number><congress>109</congress><type>HR</type>
  <actions><item><actionDate>2005-04-18</actionDate><text>Introduced</text></item></actions>
  <amendments>{AMENDMENT}{ALONE}{AMENDMENT}</amendments></bill></billStatus>"""


def test_each_amendment_is_read_once_with_its_own_people_and_actions() -> None:
    offered, alone = BillStatusAmendments(XML).records()
    assert offered["id"] == "amendment:109:samdt:990"
    assert [person["bioguide_id"] for person in offered["cosponsors"]] == ["L000504", "S000148"]
    assert offered["actions"] == [
        {"action_date": "2005-06-23", "text": "Agreed to in Senate.", "type": "Floor"}
    ]
    assert offered["checked_details"] == ["actions", "cosponsors"]
    assert alone["id"] == "amendment:109:hamdt:7"
    assert alone["cosponsors"] == alone["actions"] == []
    assert BillStatusAmendments("<billStatus><bill/></billStatus>").records() == []


def test_only_active_cosponsors_are_searchable() -> None:
    document = to_document(BillStatusAmendments(XML).records()[0], "amendment")
    assert document["cosponsor_bioguide_ids"] == ["L000504"]
    # The file is read for two details only, so the stored sponsor is left alone.
    assert "sponsors" not in document and "sponsor_bioguide_ids" not in document


def test_a_later_api_refresh_does_not_replace_the_lists_by_links() -> None:
    link: JsonObject = {"count": 2, "url": "https://api.congress.gov/v3/x"}
    document = to_document(
        {
            "id": "amendment:109:samdt:990", "type": "SAMDT",
            "cosponsors": link, "actions": link, "text_versions": link,
        },
        "amendment",
    )
    assert not {"cosponsors", "actions", "cosponsor_bioguide_ids"} & set(document)
    assert document["text_versions"] == link


@pytest.mark.parametrize("write", [False, True])
def test_stored_files_update_only_known_amendments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, write: bool
) -> None:
    folder = tmp_path / "refresh/BILLSTATUS-109-hr/BILLSTATUS"
    folder.mkdir(parents=True)
    with zipfile.ZipFile(folder / "BILLSTATUS-109-hr.zip", "w") as archive:
        archive.writestr("BILLSTATUS-109hr6.xml", XML)
    client = Mock(spec=Elasticsearch)
    client.mget.return_value = {"docs": [
        {"_id": "amendment:109:samdt:990", "found": True},
        {"_id": "amendment:109:hamdt:7", "found": False},
    ]}
    upsert = Mock()
    monkeypatch.setattr("cdm.ingest.stored_amendments.bulk_upsert", upsert)
    report = StoredAmendmentLoader(client, tmp_path).load(109, write=write)
    assert (report.files, report.amendments, report.with_cosponsors) == (1, 2, 1)
    assert report.unknown == ["amendment:109:hamdt:7"]
    assert report.updated == int(write) and upsert.call_count == int(write)
