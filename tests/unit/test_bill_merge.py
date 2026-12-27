"""Bills keep one entry per fact, whichever source or order supplied it."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from elasticsearch import Elasticsearch

from cdm.config.bill_lists import BillListPolicy
from cdm.ingest.govinfo import GovInfoBillStatusParser, GovInfoPackage
from cdm.store.bill_merge import BillMerger, CosponsorLinks
from cdm.store.bill_repair import BillListRepair
from cdm.store.bill_writer import BillWriter
from cdm.store.indexer import to_document
from cdm.store.opensearch import bulk_upsert
from cdm.utils.json_types import JsonObject
from tests.unit.fake_search import FakeSearch

BILL = "bill:119:hr:1"


def api_bill() -> JsonObject:
    return {
        "id": BILL, "source_type": "bill", "title": "A bill",
        "hydrated_at": "2026-01-02T00:00:00Z", "hydration_status": "complete",
        "full_text": "Section 1.",
        "sponsors": [{"bioguide_id": "S1", "district": 32, "id": "person:S1"}],
        "cosponsors": [
            {"bioguide_id": "C1", "sponsorship_date": "2026-01-01T00:00:00",
             "is_original_cosponsor": True, "district": 8, "url": "https://api/C1"},
        ],
        "cosponsor_bioguide_ids": ["C1"],
        "actions": [
            {"action_date": "2026-01-01T00:00:00", "text": "Introduced",
             "action_code": "1000", "source_system": {"code": 9}},
        ],
        "titles": [
            {"title_type": "Display Title", "title": "A bill",
             "bill_text_version_code": "", "title_type_code": 45},
        ],
        "related_bills": [
            {"id": "bill:119:s:2", "congress": 119, "type": "S",
             "relationship_details": [{"type": "Identical bill"}]},
        ],
        "laws": [{"number": "119-1", "law_type": "Public Law"}],
        "text_versions": [
            {"type": "Introduced in House", "date": "2026-01-01T05:00:00Z",
             "formats": [{"type": "PDF", "url": "https://api/pdf"}]},
        ],
    }


def bulk_xml(
    *,
    day: str = "03",
    cosponsors: str = "",
    actions: str = "<item><actionDate>2026-01-01</actionDate><text>Introduced</text></item>",
    extra: str = "",
) -> str:
    return f"""<billStatus><bill>
        <updateDate>2026-01-{day}T00:00:00Z</updateDate><title>A bill</title>
        <sponsors><item><bioguideId>S1</bioguideId><district>32</district></item></sponsors>
        <cosponsors><item><bioguideId>C1</bioguideId><district>8</district>
            <sponsorshipDate>2026-01-01</sponsorshipDate>
            <isOriginalCosponsor>True</isOriginalCosponsor></item>{cosponsors}</cosponsors>
        <actions>{actions}</actions>
        <titles><item><titleType>Display Title</titleType><title>A bill</title></item></titles>
        <relatedBills><item><title>Twin</title><congress>119</congress><number>2</number>
            <type>S</type><relationshipDetails><item><type>Identical bill</type>
            <identifiedBy>CRS</identifiedBy></item></relationshipDetails></item></relatedBills>
        <textVersions><item><type>Introduced in House</type><date>2026-01-01T05:00:00Z</date>
            <formats><item><url>https://bulk/BILLS-119hr1ih.xml</url></item></formats>
            <url>https://bulk/BILLS-119hr1ih.xml</url></item></textVersions>
        {extra}</bill></billStatus>"""


def bulk_record(xml: str) -> JsonObject:
    package = GovInfoPackage(
        "BILLSTATUS-119hr1", "BILLSTATUS", 119, "hr", "https://bulk/BILLSTATUS-119hr1.xml"
    )
    return GovInfoBillStatusParser().parse(xml, package)


def bulk_bill(xml: str) -> JsonObject:
    return to_document(bulk_record(xml), "bill")


def second_cosponsor(withdrawn: str = "") -> str:
    tag = f"<sponsorshipWithdrawnDate>{withdrawn}</sponsorshipWithdrawnDate>"
    return (
        "<item><bioguideId>C2</bioguideId><sponsorshipDate>2026-01-02</sponsorshipDate>"
        f"{tag if withdrawn else ''}</item>"
    )


@pytest.fixture
def merger() -> BillMerger:
    return BillMerger(BillListPolicy())


@pytest.fixture
def search(monkeypatch: pytest.MonkeyPatch) -> FakeSearch:
    fake = FakeSearch()
    monkeypatch.setattr("cdm.store.bill_writer.bulk", fake.bulk)
    monkeypatch.setattr("cdm.store.bill_repair.scan", fake.scan)
    return fake


def client(search: FakeSearch) -> Elasticsearch:
    return cast(Elasticsearch, search)


class TestMerge:
    LISTS = (
        "sponsors", "cosponsors", "actions", "titles", "related_bills", "text_versions",
    )

    @pytest.mark.parametrize("api_first", [True, False])
    def test_two_sources_leave_one_entry_with_both_details(
        self, merger: BillMerger, api_first: bool
    ) -> None:
        documents = [api_bill(), bulk_bill(bulk_xml())]
        first, second = documents if api_first else reversed(documents)
        merged = merger.merge(merger.merge(None, first), second)

        assert {name: len(merged[name]) for name in self.LISTS} == dict.fromkeys(
            self.LISTS, 1
        )
        assert merged["cosponsors"][0]["district"] == 8
        assert merged["cosponsors"][0]["url"] == "https://api/C1"
        assert merged["actions"][0]["action_code"] == "1000"
        assert merged["titles"][0]["type"] == "Display Title"
        assert {item["url"] for item in merged["text_versions"][0]["formats"]} == {
            "https://api/pdf", "https://bulk/BILLS-119hr1ih.xml",
        }

    def test_same_record_twice_changes_nothing(self, merger: BillMerger) -> None:
        document = bulk_bill(bulk_xml(cosponsors=second_cosponsor()))
        once = merger.merge(api_bill(), document)
        assert merger.merge(once, document) == once

    def test_changed_entry_replaces_its_earlier_version(
        self, merger: BillMerger
    ) -> None:
        committee = {"system_code": "hsju00", "activities": [{"name": "Referred To"}]}
        reported = {"system_code": "hsju00", "activities": [{"name": "Reported By"}]}
        merged = merger.merge(
            {"id": BILL, "committees": [committee]},
            {"id": BILL, "committees": [reported]},
        )
        assert merged["committees"] == [reported]

    def test_complete_snapshot_removes_only_removable_entries(
        self, merger: BillMerger
    ) -> None:
        stored = merger.merge(
            api_bill(), bulk_bill(bulk_xml(cosponsors=second_cosponsor()))
        )
        assert stored["cosponsor_bioguide_ids"] == ["C1", "C2"]

        merged = merger.merge(
            stored, bulk_bill(bulk_xml(day="04", extra="<laws/>"))
        )
        assert merged["cosponsor_bioguide_ids"] == ["C1"]
        assert merged["laws"] == [{"number": "119-1", "law_type": "Public Law"}]
        assert merged["full_text"] == "Section 1."
        assert merged["hydration_status"] == "complete"

    @pytest.mark.parametrize(
        "partial",
        [
            {"cosponsors": []},
            {"cosponsors": None},
            {"cosponsors": {"count": 0, "url": "https://api/cosponsors"}},
            {"cosponsors": [{"bioguide_id": "C9", "sponsorship_date": "2026-01-05"}]},
        ],
    )
    def test_partial_data_removes_nothing(
        self, merger: BillMerger, partial: JsonObject
    ) -> None:
        merged = merger.merge(api_bill(), {"id": BILL, **partial})
        assert merged["cosponsors"][0]["bioguide_id"] == "C1"

    def test_missing_section_is_not_an_empty_list(self, merger: BillMerger) -> None:
        xml = "<billStatus><bill><updateDate>2026-01-09T00:00:00Z</updateDate></bill></billStatus>"
        merged = merger.merge(api_bill(), bulk_bill(xml))
        assert merged["cosponsor_bioguide_ids"] == ["C1"]

    def test_older_file_cannot_undo_a_newer_one(self, merger: BillMerger) -> None:
        older = bulk_bill(bulk_xml(day="03", cosponsors=second_cosponsor()))
        newer = bulk_bill(bulk_xml(day="04"))
        current = merger.merge(None, newer)
        assert merger.merge(current, older) == current

    def test_older_file_keeps_related_bills_from_a_newer_api_copy(
        self, merger: BillMerger
    ) -> None:
        reintroduced: JsonObject = {"id": "bill:120:hr:7", "congress": 120, "type": "HR"}
        stored = api_bill() | {"update_date": "2026-01-05"}
        stored["related_bills"] = [reintroduced]
        merged = merger.merge(stored, bulk_bill(bulk_xml(day="03")))
        assert reintroduced in cast(list[JsonObject], merged["related_bills"])
        assert merged["update_date"] == "2026-01-05"
        # A second reading of the same file must not remove it either.
        again = merger.merge(merged, bulk_bill(bulk_xml(day="03")))
        assert again["related_bills"] == merged["related_bills"]
        newer = merger.merge(merged, bulk_bill(bulk_xml(day="05")))
        assert reintroduced not in cast(list[JsonObject], newer["related_bills"])

    def test_law_identity_survives_a_bill_refresh(self, merger: BillMerger) -> None:
        merged = merger.merge(
            {"id": BILL, "source_type": "law", "_resource": "law"}, api_bill()
        )
        assert merged["source_type"] == merged["_resource"] == "law"

    def test_genuinely_repeated_action_is_kept(self, merger: BillMerger) -> None:
        entry = "<item><actionDate>2026-01-01</actionDate><text>Introduced</text></item>"
        document = bulk_bill(bulk_xml(actions=entry * 2))
        merged = merger.merge(api_bill(), document)
        assert len(merged["actions"]) == 2
        assert merger.merge(merged, document) == merged

    def test_refetched_source_does_not_grow_provenance(
        self, merger: BillMerger
    ) -> None:
        def record(digest: str) -> JsonObject:
            source = {"source": "govinfo:billstatus", "package_id": "P", "url": "u"}
            return {"id": BILL, "source_metadata": [{**source, "sha256": digest}]}

        merged = merger.merge(record("old"), record("new"))
        assert [item["sha256"] for item in merged["source_metadata"]] == ["new"]

    def test_summary_sources_share_one_version(self, merger: BillMerger) -> None:
        def record(version: str) -> JsonObject:
            summary = {"version_code": version, "action_date": "2026-01-01", "text": "T"}
            return {"id": BILL, "summaries": [summary]}

        merged = merger.merge(record("00"), record("id119hr1v00"))
        assert len(merged["summaries"]) == 1


class TestParser:
    def test_laws_relationships_and_withdrawals_are_read(self) -> None:
        extra = "<laws><item><type>Public Law</type><number>119-1</number></item></laws>"
        record = bulk_record(
            bulk_xml(cosponsors=second_cosponsor("2026-02-01"), extra=extra)
        )
        assert record["laws"] == [{"number": "119-1", "law_type": "Public Law"}]
        assert record["related_bills"][0]["relationship"] == "Identical bill"
        assert record["related_bills"][0]["type"] == "S"
        document = to_document(record, "bill")
        assert len(document["cosponsors"]) == 2
        assert document["cosponsor_bioguide_ids"] == ["C1"]

    def test_amendment_actions_are_not_bill_actions(self) -> None:
        nested = """<amendments><amendment><number>5</number><actions><item>
            <actionDate>2026-01-05</actionDate><text>Amendment offered</text>
            </item></actions></amendment></amendments>"""
        record = bulk_record(bulk_xml(extra=nested))
        assert [item["text"] for item in record["actions"]] == ["Introduced"]

    def test_member_who_withdrew_and_rejoined_is_active(self) -> None:
        assert CosponsorLinks.active([
            {"bioguide_id": "C1", "sponsorship_withrawn_date": "2026-01-02"},
            {"bioguide_id": "C1", "sponsorship_date": "2026-01-03"},
            {"bioguide_id": "C2", "sponsorship_withdrawn_date": "2026-01-02"},
        ]) == ["C1"]


class TestWriter:
    def write(self, search: FakeSearch, *documents: JsonObject) -> None:
        bulk_upsert(client(search), "bill", documents)

    def test_repeat_index_performs_no_write(self, search: FakeSearch) -> None:
        self.write(search, api_bill())
        self.write(search, api_bill())
        assert search.writes == 1

    def test_same_bill_twice_in_one_batch_is_merged(self, search: FakeSearch) -> None:
        self.write(search, api_bill(), bulk_bill(bulk_xml(cosponsors=second_cosponsor())))
        assert search.documents[BILL]["cosponsor_bioguide_ids"] == ["C1", "C2"]
        assert search.writes == 1

    @pytest.mark.parametrize("exists", [True, False])
    def test_simultaneous_updates_both_survive(
        self, search: FakeSearch, exists: bool
    ) -> None:
        if exists:
            search.put(BILL, {"id": BILL})
        other = {"id": BILL, "notes": [{"text": "Other writer"}]}
        search.after_read = lambda: search.put(BILL, other)
        self.write(search, api_bill())
        assert search.documents[BILL]["notes"] == [{"text": "Other writer"}]
        assert search.documents[BILL]["cosponsor_bioguide_ids"] == ["C1"]

    def test_endless_conflicts_fail_visibly(
        self, search: FakeSearch, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conflict = {"create": {"_id": BILL, "status": 409}}
        monkeypatch.setattr(
            "cdm.store.bill_writer.bulk", lambda *_, **__: (0, [conflict])
        )
        with pytest.raises(RuntimeError, match="kept changing.*bill:119:hr:1"):
            self.write(search, api_bill())


class TestRepair:
    @pytest.fixture
    def repair(self, search: FakeSearch, merger: BillMerger) -> BillListRepair:
        doubled = api_bill()
        for name in ("sponsors", "cosponsors", "actions"):
            doubled[name] = [*doubled[name], *bulk_bill(bulk_xml())[name]]
        search.put(BILL, doubled)
        search.put("bill:119:hr:2", {"id": "bill:119:hr:2", "title": "No lists"})
        search.put("bill-text:119:hr:1:ih", {"sponsors": doubled["sponsors"]})
        return BillListRepair(
            client(search), merger, BillWriter(client(search), merger), BillListPolicy()
        )

    def test_preview_counts_without_writing(
        self, repair: BillListRepair, search: FakeSearch
    ) -> None:
        report = repair.preview(search.INDEX)
        assert (report.scanned, report.affected, report.written) == (2, 1, 0)
        assert report.with_repeats == 1
        assert report.surplus_entries["cosponsors"] == 1
        assert report.affected_by_congress == {"119": 1}
        assert search.writes == 0

    def test_apply_then_restore_round_trips(
        self, repair: BillListRepair, search: FakeSearch, tmp_path: Path
    ) -> None:
        original = dict(search.documents[BILL])
        backup = tmp_path / "before.jsonl.gz"
        assert repair.apply(search.INDEX, backup).written == 1
        assert len(search.documents[BILL]["cosponsors"]) == 1
        assert repair.preview(search.INDEX).affected == 0

        assert repair.restore(backup).restored == 1
        restored = search.documents[BILL]
        assert {name: restored[name] for name in original} == original

    def test_restore_skips_a_bill_updated_since(
        self, repair: BillListRepair, search: FakeSearch, tmp_path: Path
    ) -> None:
        backup = tmp_path / "before.jsonl.gz"
        repair.apply(search.INDEX, backup)
        search.put(BILL, {**search.documents[BILL], "cosponsors": []})
        report = repair.restore(backup)
        assert (report.restored, report.changed_meanwhile) == (0, [BILL])

    def test_existing_backup_is_never_overwritten(
        self, repair: BillListRepair, search: FakeSearch, tmp_path: Path
    ) -> None:
        backup = tmp_path / "before.jsonl.gz"
        backup.write_bytes(b"earlier backup")
        with pytest.raises(FileExistsError):
            repair.apply(search.INDEX, backup)
        assert search.writes == 0
