"""Identity and removal rules for the list fields of a bill document."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from cdm.config.source_policy import FieldName


class KeyKind(StrEnum):
    TEXT = "text"
    DATE = "date"
    SUMMARY_VERSION = "summary_version"


class KeyPart(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    kind: KeyKind = KeyKind.TEXT


class ListRule(BaseModel):
    """How entries of one list are matched, combined and removed."""

    model_config = ConfigDict(frozen=True)

    key: tuple[KeyPart, ...]
    aliases: dict[str, str] = Field(default_factory=dict)
    # Absence from a complete BILLSTATUS snapshot deletes the entry.
    removable: bool = False
    # A snapshot older than the stored bill cannot delete entries it lacks.
    kept_when_newer: bool = False
    # Present on one source's entries only; lets a source repeat an entry.
    repeat_marker: str | None = None
    # Nested lists whose entries accumulate, with the attribute that identifies them.
    accumulated: dict[str, str] = Field(default_factory=dict)


class BillListPolicy(BaseModel):
    """Rules for every bill list that more than one source can supply."""

    model_config = ConfigDict(frozen=True)

    rules: dict[FieldName, ListRule] = {
        FieldName("sponsors"): ListRule(
            key=(KeyPart(name="bioguide_id"),), removable=True
        ),
        # A member can withdraw and rejoin, so the date is part of the identity.
        FieldName("cosponsors"): ListRule(
            key=(
                KeyPart(name="bioguide_id"),
                KeyPart(name="sponsorship_date", kind=KeyKind.DATE),
            ),
            aliases={"sponsorship_withrawn_date": "sponsorship_withdrawn_date"},
            removable=True,
        ),
        FieldName("titles"): ListRule(
            key=(
                KeyPart(name="type"),
                KeyPart(name="title"),
                KeyPart(name="version_code"),
            ),
            aliases={"title_type": "type", "bill_text_version_code": "version_code"},
            removable=True,
        ),
        FieldName("actions"): ListRule(
            key=(KeyPart(name="action_date", kind=KeyKind.DATE), KeyPart(name="text")),
            removable=True,
            repeat_marker="source_system",
        ),
        FieldName("committees"): ListRule(
            key=(KeyPart(name="system_code"),), removable=True
        ),
        FieldName("related_bills"): ListRule(
            key=(KeyPart(name="id"),), removable=True, kept_when_newer=True
        ),
        FieldName("summaries"): ListRule(
            key=(
                KeyPart(name="version_code", kind=KeyKind.SUMMARY_VERSION),
                KeyPart(name="action_date", kind=KeyKind.DATE),
            ),
            aliases={"versionCode": "version_code", "updateDate": "update_date"},
        ),
        FieldName("text_versions"): ListRule(
            key=(KeyPart(name="type"), KeyPart(name="date", kind=KeyKind.DATE)),
            repeat_marker="package_id",
            accumulated={"formats": "url"},
        ),
        FieldName("amendments"): ListRule(
            key=(KeyPart(name="type"), KeyPart(name="number"))
        ),
        FieldName("laws"): ListRule(
            key=(KeyPart(name="number"),), aliases={"type": "law_type"}
        ),
        FieldName("cbo_cost_estimates"): ListRule(key=(KeyPart(name="url"),)),
        FieldName("committee_reports"): ListRule(key=(KeyPart(name="citation"),)),
        FieldName("notes"): ListRule(key=(KeyPart(name="text"),)),
        FieldName("source_metadata"): ListRule(
            key=(
                KeyPart(name="source"),
                KeyPart(name="package_id"),
                KeyPart(name="url"),
            )
        ),
    }
