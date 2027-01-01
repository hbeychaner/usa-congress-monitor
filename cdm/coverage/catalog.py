"""Which fields of each search index the coverage report counts."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from cdm.contracts.hydration import BillDetailKind
from cdm.store.opensearch import index_name


class FieldNeed(StrEnum):
    REQUIRED = "required"
    OPTIONAL = "optional"


class CountMethod(StrEnum):
    # Fast, and reads nothing else; works only for fields that are indexed.
    INDEXED = "indexed"
    # Reads each stored record, so it also counts fields that are only stored.
    STORED = "stored"


class CoverageField(BaseModel):
    """One thing a record can have, in any of several stored fields."""

    model_config = ConfigDict(frozen=True)

    title: str
    paths: tuple[str, ...]
    need: FieldNeed = FieldNeed.OPTIONAL
    nested: bool = False
    # A count with a link is only a reference to the list.
    listed: bool = False
    # If this nested list has entries, an empty field is a gap, not "none".
    expected_with: str | None = None
    # An entry of this nested list counts only if it has one of these attributes.
    identified_by: tuple[str, ...] = ()
    # Bills record separately whether this detail was received.
    detail: BillDetailKind | None = None


class CoverageEntry(BaseModel):
    model_config = ConfigDict(frozen=True)

    title: str
    # Everything stored in this index; the first one names it.
    resources: tuple[str, ...]
    fields: tuple[CoverageField, ...]
    method: CountMethod = CountMethod.STORED
    congress: str | None = "congress"
    updated: str | None = "update_date"
    # A record with any of these was fetched with all its details.
    checked_by: tuple[str, ...] = ()

    @property
    def index(self) -> str:
        return index_name(self.resources[0])


def _required(title: str, *paths: str, nested: bool = False) -> CoverageField:
    return CoverageField(
        title=title, paths=paths, need=FieldNeed.REQUIRED, nested=nested
    )


def _listed(title: str, path: str, need: FieldNeed) -> CoverageField:
    return CoverageField(title=title, paths=(path,), need=need, listed=True)


def _optional(title: str, *paths: str, nested: bool = False) -> CoverageField:
    return CoverageField(title=title, paths=paths, nested=nested)


COVERAGE_ENTRIES: tuple[CoverageEntry, ...] = (
    CoverageEntry(
        title="Bills and laws",
        resources=("bill", "law"),
        method=CountMethod.INDEXED,
        fields=(
            _required("Title", "title"),
            _required("Actions", "actions", nested=True),
            _optional("Sponsor", "sponsor_bioguide_ids", "sponsors.full_name"),
            _optional("Cosponsors", "cosponsors", nested=True),
            CoverageField(
                title="Committees", paths=("committees",), nested=True,
                identified_by=("system_code", "name"), detail=BillDetailKind.COMMITTEES,
            ),
            _optional("Policy area", "policy_area.name"),
            CoverageField(
                title="Subjects", paths=("subjects.legislative_subjects",), nested=True,
                detail=BillDetailKind.SUBJECTS,
            ),
            _optional("Summaries", "summaries", nested=True),
            _optional("Related bills", "related_bills", nested=True),
            CoverageField(
                title="Text", paths=("full_text_lemma",), expected_with="text_versions"
            ),
        ),
    ),
    CoverageEntry(
        title="Amendments", resources=("amendment",), checked_by=("actions",),
        fields=(
            _required("Date", "submitted_date", "proposed_date"),
            _listed("Actions", "actions", FieldNeed.REQUIRED),
            _required("Amended measure", "amended_bill", "amended_treaty", "amended_amendment"),
            _optional("Sponsor", "sponsors"),
            _optional("Searchable sponsor", "sponsor_bioguide_ids"),
            _listed("Cosponsors", "cosponsors", FieldNeed.OPTIONAL),
            _optional("Purpose or description", "purpose", "description"),
            _optional("Text versions", "text_versions"),
        ),
    ),
    CoverageEntry(
        title="Roll-call votes", resources=("rollcall",), checked_by=("question",),
        updated="date",
        fields=(
            _required("Date", "date"),
            _required("Question", "question"),
            _required("Result", "result"),
            _required("Kind of vote", "vote_class"),
            _required("Member votes", "yea_ids", "nay_ids", "present_ids"),
            _optional("Linked bill", "legislation_id"),
        ),
    ),
    CoverageEntry(
        title="House vote list", resources=("house_vote",),
        checked_by=("vote_question",),
        fields=(
            _required("Date", "start_date"),
            _required("Question", "vote_question"),
            _required("Result", "result"),
            _required("Party totals", "vote_party_total"),
            _optional("Linked measure", "legislation_number"),
        ),
    ),
    CoverageEntry(
        title="Members", resources=("member",), congress=None, checked_by=("terms",),
        fields=(
            _required("Name", "name", "full_name"),
            _required("State", "state", "state_code"),
            _required("Party", "party_name", "party"),
            _required("Terms", "terms"),
            _optional("Birth year", "birth_year"),
            _optional("Photo", "depiction"),
        ),
    ),
    CoverageEntry(
        title="Committees", resources=("committee",), congress=None,
        checked_by=("history",),
        fields=(
            _required("Name", "name"),
            _required("Chamber", "chamber"),
            _required("History", "history"),
            _optional("Parent committee", "parent"),
        ),
    ),
    CoverageEntry(
        title="Committee meetings", resources=("committee_meeting",),
        checked_by=("meeting_status",),
        fields=(
            _required("Title", "title"),
            _required("Date", "date"),
            _required("Committees", "committees"),
            _optional("Witnesses", "witnesses"),
            _optional("Documents", "meetingDocuments", "witnessDocuments"),
            _optional("Videos", "videos"),
        ),
    ),
    CoverageEntry(
        title="Committee prints", resources=("committee_print",), checked_by=("text",),
        fields=(
            _required("Title", "title"),
            _required("Text links", "text"),
            _required("Committees", "committees"),
            _optional("Bills", "associated_bills"),
        ),
    ),
    CoverageEntry(
        title="Committee reports", resources=("committee_report",),
        checked_by=("text", "committees"),
        fields=(
            _required("Title", "title"),
            _required("Date", "report_date"),
            _required("Text links", "text"),
            _required("Committees", "committees"),
            _optional("Bills", "associated_bills"),
        ),
    ),
    CoverageEntry(
        title="Hearings", resources=("hearing",), checked_by=("formats", "title"),
        fields=(
            _required("Title", "title"),
            _required("Date", "hearing_date", "dates"),
            _required("Committees", "committees"),
            _required("Text links", "formats"),
            _optional("Meeting", "associated_meeting"),
        ),
    ),
    CoverageEntry(
        title="House and Senate communications",
        resources=("house_communication", "senate_communication"),
        checked_by=("session_number", "congressional_record_date"),
        fields=(
            _required("Type", "communication_type", "type"),
            _required("Abstract", "abstract"),
            _optional("Committees", "committees"),
            _optional("Sender", "sender"),
        ),
    ),
    CoverageEntry(
        title="Nominations", resources=("nomination",), checked_by=("actions",),
        fields=(
            _required("Date received", "received_date"),
            _required("Latest action", "latest_action"),
            _required("Actions", "actions"),
            _optional("Committees", "committees"),
            _optional("Nominees", "nominees"),
            _optional("Description", "description"),
        ),
    ),
    CoverageEntry(
        title="Treaties", resources=("treaty",), congress="congress_received",
        checked_by=("titles",),
        fields=(
            _required("Topic", "topic"),
            _required("Titles", "titles"),
            _required("Date transmitted", "transmitted_date"),
            _optional("Countries", "countries_parties"),
        ),
    ),
    CoverageEntry(
        title="Congressional Record",
        resources=("bound_congressional_record", "daily_congressional_record"),
        checked_by=("sections", "full_issue"),
        fields=(
            _required("Date", "date", "issue_date"),
            _required("Contents", "sections", "full_issue"),
        ),
    ),
    CoverageEntry(
        title="CRS reports", resources=("crsreport",), congress=None,
        checked_by=("authors",),
        fields=(
            _required("Title", "title"),
            _required("Date", "publish_date"),
            _optional("Summary", "summary"),
            _optional("Authors", "authors"),
            _optional("Topics", "topics"),
        ),
    ),
    CoverageEntry(
        title="House requirements", resources=("house_requirement",), congress=None,
        fields=(
            _required("Number", "number"),
            _optional("Nature", "nature", "description"),
            _optional("Agency", "submitting_agency", "submitting_official"),
        ),
    ),
    CoverageEntry(
        title="Congresses and sessions", resources=("congress",), congress=None,
        fields=(
            _required("Name", "name"),
            _required("Years", "start_year"),
            _required("Sessions", "sessions"),
        ),
    ),
    CoverageEntry(
        title="District maps", resources=("district",), congress=None, updated=None,
        fields=(_required("Shape", "geometry"), _required("State", "state_code")),
    ),
)


class CoverageCatalog:
    def __init__(self, entries: tuple[CoverageEntry, ...] = COVERAGE_ENTRIES) -> None:
        self.entries = entries

    def named(self, resource: str) -> CoverageEntry | None:
        return next((e for e in self.entries if resource in e.resources), None)
