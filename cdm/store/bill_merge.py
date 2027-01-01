"""Merge bill records from several sources without repeating list entries."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator
from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict

from cdm.config.bill_lists import BillListPolicy, KeyKind, ListRule
from cdm.config.source_policy import FieldName, SourceName
from cdm.contracts.hydration import CosponsorshipEpisode
from cdm.utils.json_types import JsonObject, JsonValue

type EntryKey = tuple[str, ...]


class BillField(StrEnum):
    """Bill fields whose merge depends on more than their own value."""

    APPLIED_SNAPSHOT = "applied_snapshot"
    SOURCE_TYPE = "source_type"
    RESOURCE = "_resource"
    HYDRATED_AT = "hydrated_at"
    HYDRATION_STATUS = "hydration_status"
    HYDRATION_ASSESSMENT = "hydration_assessment"
    SUBJECTS = "subjects"
    SPONSORS = "sponsors"
    COSPONSORS = "cosponsors"
    SPONSOR_IDS = "sponsor_bioguide_ids"
    COSPONSOR_IDS = "cosponsor_bioguide_ids"
    UPDATE_DATE = "update_date"


_LAW = "law"
_EMPTY: tuple[JsonValue, ...] = (None, "", [], {})


class AppliedSnapshot(BaseModel):
    """The newest official BILLSTATUS version merged into a stored bill."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    source: SourceName
    version: AwareDatetime
    complete_fields: frozenset[FieldName]


class CosponsorLinks:
    """Member identities linked to a bill, leaving out withdrawn sponsorships."""

    @staticmethod
    def active(entries: object) -> list[str]:
        if not isinstance(entries, list):
            return []
        members = (
            str(entry.get("bioguide_id") or entry.get("bioguideId"))
            for entry in entries
            if isinstance(entry, dict)
            and (entry.get("bioguide_id") or entry.get("bioguideId"))
            and CosponsorshipEpisode.is_active(entry)
        )
        return list(dict.fromkeys(members))


class ListMerger:
    """Matches, combines and removes the entries of one list field."""

    _SUMMARY_VERSION = re.compile(r"^id\d+[a-z]+\d+v(?=\d+$)", re.IGNORECASE)
    _MIDNIGHT = re.compile(r"T00:00:00(?:\.0+)?Z?$")
    _ENVELOPE = frozenset({"count", "url"})

    def __init__(self, rule: ListRule | None) -> None:
        self._rule = rule

    @property
    def removable(self) -> bool:
        return self._rule is not None and self._rule.removable

    @property
    def kept_when_newer(self) -> bool:
        return self._rule is not None and self._rule.kept_when_newer

    def compact(self, value: JsonValue) -> list[JsonValue]:
        """Combine entries that describe the same thing in different shapes."""
        return [entry for rows in self._rows(value).values() for entry in rows]

    def merge(
        self, existing: JsonValue, incoming: JsonValue, *, authoritative: bool
    ) -> list[JsonValue]:
        """Add *incoming* entries; an authoritative list also removes the others."""
        stored, arriving = self._rows(existing), self._rows(incoming)
        order = arriving if authoritative else dict.fromkeys([*stored, *arriving])
        merged: list[JsonValue] = []
        for key in order:
            before, after = stored.get(key, []), arriving.get(key, [])
            size = len(after) if authoritative else max(len(before), len(after))
            merged.extend(self._pair(before, after, size))
        return merged

    @classmethod
    def is_envelope(cls, value: JsonValue) -> bool:
        return (
            isinstance(value, dict)
            and "count" in value
            and value.keys() <= cls._ENVELOPE
        )

    def _rows(self, value: JsonValue) -> dict[EntryKey, list[JsonValue]]:
        """Group entries by identity, with one row per genuine occurrence."""
        marked: dict[EntryKey, list[JsonValue]] = {}
        plain: dict[EntryKey, list[JsonValue]] = {}
        order: dict[EntryKey, None] = {}
        marker = self._rule.repeat_marker if self._rule else None
        for entry in self._entries(value):
            key = self._key(entry)
            order[key] = None
            has_marker = (
                marker is not None and isinstance(entry, dict) and marker in entry
            )
            rows = (marked if has_marker else plain).setdefault(key, [])
            if rows and marker is None:
                rows[0] = self._combine(rows[0], entry)
            else:
                rows.append(entry)
        return {
            key: self._fold(plain.get(key, []), marked.get(key, [])) for key in order
        }

    def _fold(
        self, plain: list[JsonValue], marked: list[JsonValue]
    ) -> list[JsonValue]:
        """Join two sources' copies; the marked source decides the repeat count."""
        if not marked:
            return plain
        rows = [*marked]
        for position, entry in enumerate(plain):
            target = min(position, len(rows) - 1)
            rows[target] = self._combine(entry, rows[target])
        return rows

    def _pair(
        self, before: list[JsonValue], after: list[JsonValue], size: int
    ) -> Iterator[JsonValue]:
        for position in range(size):
            if position >= len(after):
                yield before[position]
            elif position >= len(before):
                yield after[position]
            else:
                yield self._combine(before[position], after[position])

    def _entries(self, value: JsonValue) -> Iterator[JsonValue]:
        entries = value if isinstance(value, list) else [value]
        for entry in entries:
            if entry in _EMPTY:
                continue
            if not isinstance(entry, dict):
                yield entry
            elif not self.is_envelope(entry):
                yield self._canonical(entry)

    def _canonical(self, entry: JsonObject) -> JsonObject:
        """Rename source-specific attributes and drop known parser mistakes."""
        if self._rule is None:
            return entry
        result: JsonObject = {}
        for name, value in entry.items():
            target = self._rule.aliases.get(name, name)
            if target not in result or result[target] in _EMPTY:
                result[target] = value
        # Earlier parsers stored the bill type as the relationship.
        if "relationship" in result and result["relationship"] == result.get("type"):
            del result["relationship"]
        return result

    def _key(self, entry: JsonValue) -> EntryKey:
        if self._rule is not None and isinstance(entry, dict):
            parts = tuple(
                self._key_text(entry.get(part.name), part.kind)
                for part in self._rule.key
            )
            if any(parts):
                return parts
        return (json.dumps(entry, sort_keys=True),)

    def _key_text(self, value: JsonValue, kind: KeyKind) -> str:
        text = " ".join(str(value if value is not None else "").split()).lower()
        match kind:
            case KeyKind.DATE:
                return text[:10]
            case KeyKind.SUMMARY_VERSION:
                return self._SUMMARY_VERSION.sub("", text)
            case KeyKind.TEXT:
                return text

    def _combine(self, before: JsonValue, after: JsonValue) -> JsonValue:
        if not isinstance(before, dict) or not isinstance(after, dict):
            return after
        accumulated = self._rule.accumulated if self._rule else {}
        result = dict(before)
        for name, value in after.items():
            current = result.get(name)
            if value in _EMPTY and current not in _EMPTY:
                continue
            if name in accumulated and current not in _EMPTY:
                result[name] = self._accumulate(current, value, accumulated[name])
            else:
                result[name] = self._prefer(current, value)
        return result

    @staticmethod
    def _accumulate(before: JsonValue, after: JsonValue, identity: str) -> JsonValue:
        if not isinstance(before, list) or not isinstance(after, list):
            return after
        entries: dict[str, JsonValue] = {}
        for entry in [*before, *after]:
            key = entry.get(identity) if isinstance(entry, dict) else entry
            entries[json.dumps(key, sort_keys=True)] = entry
        return list(entries.values())

    @classmethod
    def _prefer(cls, before: JsonValue, after: JsonValue) -> JsonValue:
        """Take the new value, or the better-typed one when both say the same."""
        if isinstance(before, (dict, list)) or isinstance(after, (dict, list)):
            return after
        if before in _EMPTY or cls._plain(before) != cls._plain(after):
            return after
        return min(
            (before, after), key=lambda item: (isinstance(item, str), len(str(item)))
        )

    @classmethod
    def _plain(cls, value: JsonValue) -> str:
        text = cls._MIDNIGHT.sub("", str(value).strip())
        return text.lower() if text in {"True", "False"} else text


class BillMerger:
    """Applies one incoming bill record to the stored document."""

    def __init__(self, policy: BillListPolicy) -> None:
        self._lists = {
            name: ListMerger(rule) for name, rule in policy.rules.items()
        }
        self._unruled = ListMerger(None)

    def required_fields(self, incoming: Iterable[str]) -> list[str]:
        """Stored fields that must be read to merge *incoming* fields."""
        return sorted({*incoming, *BillField})

    def merge(self, stored: JsonObject | None, incoming: JsonObject) -> JsonObject:
        """Return the complete value of every field that should be stored."""
        if stored is None:
            return self.compact(incoming)
        snapshot = self._snapshot(incoming)
        applied = self._snapshot(stored)
        outdated = (
            snapshot is not None
            and applied is not None
            and snapshot.version < applied.version
        )
        behind = snapshot is not None and self._is_behind(stored, incoming)
        merged = dict(stored)
        for name, value in incoming.items():
            if behind and name == BillField.UPDATE_DATE:
                continue
            if self._protected(name, stored, incoming):
                continue
            if outdated and stored.get(name) not in _EMPTY:
                continue
            complete = (
                snapshot is not None
                and not outdated
                and name in snapshot.complete_fields
                and not (behind and self._keeps_newer(name))
            )
            result = self._value(name, stored.get(name), value, complete=complete)
            if result is not None:
                merged[name] = result
        return self._link_members(merged)

    def compact(self, document: JsonObject) -> JsonObject:
        """Combine repeated entries already inside one document."""
        result = dict(document)
        for name, merger in self._lists.items():
            value = document.get(name)
            if isinstance(value, list):
                result[name] = merger.compact(value)
        return self._link_members(result)

    def _value(
        self, name: str, stored: JsonValue, value: JsonValue, *, complete: bool
    ) -> JsonValue:
        """Return the merged value, or None to leave the stored value alone."""
        merger = self._lists.get(FieldName(name), self._unruled)
        if isinstance(value, list):
            authoritative = complete and merger.removable
            if not value and not authoritative:
                # An empty list is an answer; a count with a link is not.
                return [] if ListMerger.is_envelope(stored) else None
            return merger.merge(stored, value, authoritative=authoritative)
        if value is None or value == "":
            return None
        if isinstance(stored, list) and stored:
            # A count-only envelope from a failed detail fetch is not a list.
            return None
        if isinstance(value, dict) and isinstance(stored, dict):
            if name == BillField.SUBJECTS and not complete:
                value = {
                    key: item for key, item in value.items() if item not in _EMPTY
                }
            return {**stored, **value}
        return value

    def _keeps_newer(self, name: str) -> bool:
        return self._lists.get(FieldName(name), self._unruled).kept_when_newer

    @staticmethod
    def _is_behind(stored: JsonObject, incoming: JsonObject) -> bool:
        """Compare days, because one source omits the time of day."""
        before = str(stored.get(BillField.UPDATE_DATE) or "")[:10]
        after = str(incoming.get(BillField.UPDATE_DATE) or "")[:10]
        return bool(after) and after < before

    @staticmethod
    def _protected(name: str, stored: JsonObject, incoming: JsonObject) -> bool:
        """Keep law identity and API completeness evidence."""
        if name in (BillField.SOURCE_TYPE, BillField.RESOURCE):
            return stored.get(BillField.SOURCE_TYPE) == _LAW
        if name in (BillField.HYDRATION_STATUS, BillField.HYDRATION_ASSESSMENT):
            return (
                stored.get(BillField.HYDRATED_AT) is not None
                and incoming.get(BillField.HYDRATED_AT) is None
            )
        return name in (BillField.SPONSOR_IDS, BillField.COSPONSOR_IDS)

    @staticmethod
    def _snapshot(document: JsonObject) -> AppliedSnapshot | None:
        value = document.get(BillField.APPLIED_SNAPSHOT)
        return AppliedSnapshot.model_validate(value) if value else None

    @staticmethod
    def _link_members(document: JsonObject) -> JsonObject:
        for people, links in (
            (BillField.SPONSORS, BillField.SPONSOR_IDS),
            (BillField.COSPONSORS, BillField.COSPONSOR_IDS),
        ):
            if isinstance(document.get(people), list):
                document[links] = [*CosponsorLinks.active(document[people])]
        return document
