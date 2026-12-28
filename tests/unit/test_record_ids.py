"""Every resource has one id per record, in lists, details and every process."""

import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError

from cdm.data_collection.client import CDGClient, get_client
from cdm.ingest.runner import IngestRunner, Resource
from cdm.models.bills import (
    Amendment,
    Committee,
    CommitteeMeeting,
    CommitteePrint,
    CommitteeReport,
    Hearing,
    Treaty,
)
from cdm.models.committees import (
    CommitteeListItem,
    CommitteeMeetingListItem,
    CommitteePrintListItem,
    CommitteeReportListItem,
    HearingListItem,
)
from cdm.models.legislation import AmendmentListItem, TreatyListItem
from cdm.models.nominations import Nomination, NominationListItem
from cdm.models.people import Member
from cdm.models.people_lists import MemberListItem
from cdm.models.records import BoundCongressionalRecordListItem
from cdm.models.shared import EntityBase

type Payload = dict[str, object]

API = "https://api.congress.gov/v3"
REPOSITORY = Path(__file__).resolve().parents[2]

AMENDMENT: Payload = {"congress": 118, "type": "SAMDT", "updateDate": "2024-01-02T00:00:00Z"}
REPORT: Payload = {
    "congress": 118,
    "chamber": "House",
    "type": "HRPT",
    "number": 9,
    "citation": "H. Rept. 118-9",
}
JACKET: Payload = {"congress": 118, "jacketNumber": 64184}
MEETING: Payload = {"congress": 118, "chamber": "House", "eventId": "116832"}
TREATY: Payload = {"congressReceived": 114, "number": 13}
NOMINATION: Payload = {"congress": 118, "number": 230, "partNumber": "02"}
MEMBER: Payload = {"bioguideId": "S000364", "state": "Illinois", "name": "Shimkus, John"}

CASES: list[tuple[type[EntityBase], type[EntityBase], Payload, Payload, str]] = [
    (AmendmentListItem, Amendment, AMENDMENT | {"number": "5"}, AMENDMENT | {"number": 5}, "amendment:118:samdt:5"),
    (CommitteeReportListItem, CommitteeReport, REPORT | {"part": 2}, REPORT | {"part": 2}, "committee-report:118:hrpt:9:2"),
    (HearingListItem, Hearing, JACKET | {"chamber": "House"}, JACKET | {"chamber": "House of Representatives"}, "hearing:118:house:64184"),
    (HearingListItem, Hearing, JACKET | {"chamber": "NoChamber"}, JACKET | {"chamber": "NoChamber"}, "hearing:118:nochamber:64184"),
    (CommitteePrintListItem, CommitteePrint, JACKET | {"chamber": "Senate"}, JACKET | {"chamber": "Senate", "number": "C"}, "committee-print:118:senate:64184"),
    (CommitteeMeetingListItem, CommitteeMeeting, MEETING, MEETING | {"title": "Markup"}, "committee-meeting:118:house:116832"),
    (TreatyListItem, Treaty, TREATY | {"suffix": "A"}, TREATY | {"suffix": "A"}, "treaty:114:13:a"),
    (TreatyListItem, Treaty, TREATY | {"suffix": ""}, TREATY, "treaty:114:13"),
    (NominationListItem, Nomination, NOMINATION, NOMINATION | {"citation": "PN230-2"}, "nomination:118:230:part02"),
    (CommitteeListItem, Committee, {"systemCode": "sssb02", "chamber": "Senate"}, {"systemCode": "sssb02", "type": "Standing", "name": "Contracting"}, "committee:sssb02"),
    (MemberListItem, Member, MEMBER, MEMBER | {"firstName": "John", "lastName": "Shimkus"}, "person:S000364"),
]


@pytest.mark.parametrize(("listed", "detailed", "entry", "detail", "expected"), CASES)
def test_list_and_detail_share_one_id(
    listed: type[EntityBase],
    detailed: type[EntityBase],
    entry: Payload,
    detail: Payload,
    expected: str,
) -> None:
    ids = {
        listed.model_validate(entry).build_id(),
        detailed.model_validate(detail).build_id(),
    }
    assert ids == {expected}


@pytest.mark.parametrize(
    ("model", "payload"),
    [
        (AmendmentListItem, {"congress": 118, "type": "SAMDT"}),
        (CommitteeReportListItem, {"type": "SRPT", "citation": ""}),
        (HearingListItem, {"congress": 118, "jacketNumber": 1}),
        (CommitteePrintListItem, {"congress": 118, "chamber": "House"}),
        (CommitteeMeetingListItem, {"congress": 118, "chamber": "House"}),
        (TreatyListItem, {"number": 1}),
        (BoundCongressionalRecordListItem, {"congress": 80}),
    ],
)
def test_a_record_without_its_key_is_refused(
    model: type[BaseModel], payload: Payload
) -> None:
    with pytest.raises(ValidationError, match="lacks an identifying field"):
        model.model_validate(payload)


def test_ids_do_not_depend_on_the_process_or_on_other_fields() -> None:
    script = (
        "from cdm.models.bills import CommitteeMeeting as M; import sys, json;"
        "print(M.model_validate(json.loads(sys.argv[1])).id)"
    )

    def identify(seed: str, title: str) -> str:
        return subprocess.run(
            [sys.executable, "-c", script, json.dumps(MEETING | {"title": title})],
            check=True,
            capture_output=True,
            text=True,
            cwd=REPOSITORY,
            env=os.environ | {"PYTHONHASHSEED": seed, "PYTHONPATH": str(REPOSITORY)},
        ).stdout.splitlines()[-1]

    assert identify("1", "Hearing") == identify("2", "Hearing, postponed")


class Replay:
    """Serves one list page and one item response per path."""

    def __init__(self, listing: Payload, items: dict[str, Payload]) -> None:
        self._listing, self._items = listing, items

    def __call__(self, url: str, *_: object, **__: object) -> "Replay.Response":
        path = url.removeprefix(API).split("?")[0].lower()
        return self.Response(self._items.get(path, self._listing))

    class Response:
        status_code = 200

        def __init__(self, body: Payload) -> None:
            self.headers = {"content-type": "application/json"}
            self._body = body

        def json(self) -> Payload:
            return json.loads(json.dumps(self._body))

        def raise_for_status(self) -> None:
            return None


def _ingest(
    monkeypatch: pytest.MonkeyPatch,
    folder: Path,
    resource: Resource,
    data_key: str,
    entries: Sequence[Payload],
    items: dict[str, Payload],
) -> list[Payload]:
    client: CDGClient = get_client(api_key="test")
    listing: Payload = {data_key: list(entries), "pagination": {"count": len(entries)}}
    monkeypatch.setattr(client, "_request_with_backoff", Replay(listing, items))
    monkeypatch.setattr("cdm.ingest.runner.get_client", lambda *_, **__: client)
    result = IngestRunner(outdir=folder, resource=resource, fetch_items=True).run()
    return sorted(result["records"], key=lambda record: str(record["id"]))


def test_every_part_of_a_report_is_stored(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    url = f"{API}/committee-report/118/HRPT/9?format=json"
    parts = [REPORT | {"part": part, "title": f"Part {part}"} for part in (1, 2)]
    records = _ingest(
        monkeypatch,
        tmp_path,
        Resource.COMMITTEE_REPORT,
        "reports",
        [part | {"url": url} for part in parts],
        {"/committee-report/118/hrpt/9": {"committeeReports": parts}},
    )
    assert [(record["id"], record["title"]) for record in records] == [
        ("committee-report:118:hrpt:9:1", "Part 1"),
        ("committee-report:118:hrpt:9:2", "Part 2"),
    ]


def test_the_filled_copy_of_a_report_is_kept() -> None:
    empty = REPORT | {"part": 1, "citation": "H. Rept. 118-9"}
    filled = empty | {"title": "Water Resources Development Act"}
    listed = CommitteeReportListItem.model_validate(empty)
    for copies in ([empty, filled], [filled, empty]):
        details = [CommitteeReport.model_validate(copy) for copy in copies]
        assert CommitteeReport.from_details(details, listed).title == filled["title"]


def test_an_errata_edition_does_not_replace_its_report() -> None:
    report = REPORT | {"part": 1}
    ids = [
        model.model_validate(report | {"citation": citation}).build_id()
        for model in (CommitteeReportListItem, CommitteeReport)
        for citation in ("H. Rept. 118-9", "H. Rept. 118-9,Errata")
    ]
    plain, errata = "committee-report:118:hrpt:9:1", "committee-report:118:hrpt:9:1:errata"
    assert ids == [plain, errata, plain, errata]


def test_a_day_of_the_bound_record_keeps_all_its_sections(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    day: Payload = {"congress": 49, "date": "1887-01-28", "volumeNumber": 18}
    entry = day | {"url": f"{API}/bound-congressional-record/1887/1/28?format=json"}
    details = [
        day | {"sections": [{"name": name, "startPage": 1119, "endPage": 1141}]}
        for name in ("Entire Issue", "Senate")
    ]
    records = _ingest(
        monkeypatch,
        tmp_path,
        Resource.BOUND_CONGRESSIONAL_RECORD,
        "boundCongressionalRecord",
        [entry, entry],
        {"/bound-congressional-record/1887/1/28": {"boundCongressionalRecord": details}},
    )
    assert [record["id"] for record in records] == ["bound-congressional-record:1887:1:28"]
    sections = records[0]["sections"]
    assert isinstance(sections, list)
    assert [section["title"] for section in sections] == ["Entire Issue", "Senate"]


def test_a_list_entry_does_not_replace_details() -> None:
    member = MemberListItem.model_validate(
        MEMBER | {"terms": {"item": [{"chamber": "Senate", "startYear": 1997}]}}
    )
    committee = CommitteeListItem.model_validate(
        {"systemCode": "sssb00", "subcommittees": [{"systemCode": "sssb02"}]}
    )
    assert "terms" not in member.model_dump()
    assert "subcommittees" not in committee.model_dump()
