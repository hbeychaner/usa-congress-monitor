"""Combine repeated list entries in bills that are already stored."""

from __future__ import annotations

import gzip
import os
from collections import Counter
from collections.abc import Iterator
from itertools import batched
from pathlib import Path

from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan
from pydantic import BaseModel, Field

from cdm.config.bill_lists import BillListPolicy
from cdm.store.bill_merge import BillField, BillMerger
from cdm.store.bill_writer import BillWriter, StoredBill
from cdm.utils.json_types import JsonObject


class RepairReport(BaseModel):
    """What a repair found and, when applied, what it changed."""

    applied: bool
    scanned: int = 0
    # Every bill the repair rewrites, including those that only gain common names.
    affected: int = 0
    with_repeats: int = 0
    written: int = 0
    changed_meanwhile: list[str] = Field(default_factory=list)
    repeats_by_field: Counter[str] = Field(default_factory=Counter)
    surplus_entries: Counter[str] = Field(default_factory=Counter)
    affected_by_congress: Counter[str] = Field(default_factory=Counter)


class RestoreReport(BaseModel):
    restored: int = 0
    changed_meanwhile: list[str] = Field(default_factory=list)


class RepairedBill(BaseModel):
    """The replaced and new values of every field one repair changes."""

    id: str
    index: str
    before: JsonObject
    after: JsonObject


class BillListRepair:
    """Previews, applies and restores the combination of repeated entries."""

    BATCH = 200
    BILL_PREFIX = "bill:"

    def __init__(
        self,
        client: Elasticsearch,
        merger: BillMerger,
        writer: BillWriter,
        policy: BillListPolicy,
    ) -> None:
        self._client = client
        self._merger = merger
        self._writer = writer
        self._fields = sorted(
            {*policy.rules, BillField.SPONSOR_IDS, BillField.COSPONSOR_IDS}
        )

    def preview(self, index: str) -> RepairReport:
        """Count what an applied repair would change without writing."""
        report = RepairReport(applied=False)
        for _ in self._affected(index, report):
            pass
        return report

    def apply(self, index: str, backup: Path) -> RepairReport:
        """Save replaced values, then write each bill unless it has changed."""
        report = RepairReport(applied=True)
        with backup.open("xb") as raw, gzip.open(raw, "wt") as archive:
            for batch in batched(self._affected(index, report), self.BATCH):
                for _, repair in batch:
                    archive.write(repair.model_dump_json() + "\n")
                archive.flush()
                os.fsync(raw.fileno())
                conflicts = self._writer.submit(
                    [
                        BillWriter.assign(bill, bill.index, repair.after)
                        for bill, repair in batch
                    ]
                )
                report.written += len(batch) - len(conflicts)
                report.changed_meanwhile.extend(sorted(conflicts))
        return report

    def restore(self, backup: Path) -> RestoreReport:
        """Put back replaced values where the repaired values are still stored."""
        report = RestoreReport()
        with gzip.open(backup, "rt") as archive:
            repairs = map(RepairedBill.model_validate_json, archive)
            for batch in batched(repairs, self.BATCH):
                actions: list[JsonObject] = []
                for repair in batch:
                    stored = self._writer.read(
                        repair.index, [repair.id], set(repair.after)
                    ).get(repair.id)
                    if stored is None or any(
                        stored.source.get(name) != value
                        for name, value in repair.after.items()
                    ):
                        report.changed_meanwhile.append(repair.id)
                        continue
                    actions.append(
                        BillWriter.assign(stored, repair.index, repair.before)
                    )
                conflicts = self._writer.submit(actions)
                report.restored += len(actions) - len(conflicts)
                report.changed_meanwhile.extend(sorted(conflicts))
        return report

    def _affected(
        self, index: str, report: RepairReport
    ) -> Iterator[tuple[StoredBill, RepairedBill]]:
        hits = scan(
            self._client,
            index=index,
            query={"seq_no_primary_term": True, "_source": self._fields},
            size=self.BATCH,
        )
        for hit in hits:
            bill = StoredBill.model_validate(hit)
            if not bill.id.startswith(self.BILL_PREFIX):
                continue
            report.scanned += 1
            compacted = self._merger.compact(bill.source)
            after = {
                name: value
                for name, value in compacted.items()
                if bill.source.get(name) != value
            }
            if not after:
                continue
            before = {name: bill.source.get(name) for name in after}
            self._count(report, bill.id, before, after)
            yield (
                bill,
                RepairedBill(
                    id=bill.id, index=bill.index, before=before, after=after
                ),
            )

    @staticmethod
    def _count(
        report: RepairReport, identity: str, before: JsonObject, after: JsonObject
    ) -> None:
        report.affected += 1
        report.affected_by_congress[identity.split(":")[1]] += 1
        surplus = Counter[str]()
        for name, value in after.items():
            old = before[name]
            if isinstance(old, list) and isinstance(value, list):
                surplus[name] = max(0, len(old) - len(value))
        report.with_repeats += surplus.total() > 0
        report.surplus_entries += surplus
        report.repeats_by_field.update(name for name in surplus if surplus[name])
