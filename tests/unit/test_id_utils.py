import json

import pytest

from cdm.data_collection.id_utils import CanonicalIdBuilder, UrlIdParser


def test_parse_url_to_id():
    url = "https://api.congress.gov/v3/bill/110/hconres/10?format=json"
    assert UrlIdParser.parse(url) == "bill:110:hconres:10"


def test_canonical_id_from_bill_item():
    with open("tests/fixtures/bills_ingest2/items.json") as f:
        items = json.load(f)
    assert len(items) > 0
    first = items[0]
    assert CanonicalIdBuilder().build(first) == "bill:110:hconres:10"


def test_canonical_id_person_bioguide():
    rec = {"bioguide_id": "L000551", "full_name": "Rep. Lee"}
    assert CanonicalIdBuilder().build(rec) == "person:L000551"


def test_canonical_id_amendment_like():
    rec = {"congress": 110, "number": "1", "purpose": "test", "type": "HAMDT"}
    assert CanonicalIdBuilder().build(rec) == "amendment:110:hamdt:1"


def test_a_record_without_identity_is_refused():
    with pytest.raises(ValueError, match="no identifying field"):
        CanonicalIdBuilder().build({"foo": "bar"})
