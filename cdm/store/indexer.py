"""Transform ingested model dicts into Elasticsearch documents.

The indexer is the boundary between the cdm models and the CDM
storage layer. It may enrich, normalise, or flatten fields before indexing.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from cdm.config.source_policy import SourcePolicy
from cdm.contracts.hydration import BillDetailKind, DetailEvidence, HydrationAssessment
from cdm.data_collection.id_utils import UrlIdParser
from cdm.store.amendment_links import AmendmentLinks
from cdm.store.bill_merge import AppliedSnapshot, BillField, CosponsorLinks
from cdm.store.index_manager import lemma_field_paths
from cdm.store.opensearch import resource_target
from cdm.store.text_versions import PrintedVersion
from cdm.utils.lemmatize import lemmatize_texts

# Hydrated bill items get a ":{introduced_date}" suffix in the ingest runner
# (multi-version disambiguation); the index key is the canonical 4-part id so
# hydrated docs upsert over their skeleton list records.
_BILL_ID_DATE_SUFFIX = re.compile(SourcePolicy().bill_id_pattern)


def _collect_lemma_targets(
    container: object,
    path: tuple[str, ...],
    targets: list[tuple[dict, str, str]],
) -> None:
    if isinstance(container, list):
        for item in container:
            _collect_lemma_targets(item, path, targets)
        return
    if not isinstance(container, dict):
        return
    head, rest = path[0], path[1:]
    if not rest:
        value = container.get(head)
        if isinstance(value, str) and value.strip():
            targets.append((container, head, value))
        return
    _collect_lemma_targets(container.get(head), rest, targets)


def _apply_lemmas(doc: dict, target: str) -> None:
    """Populate ``{field}_lemma`` siblings for the spec-declared lemma fields."""
    targets: list[tuple[dict, str, str]] = []
    for path in lemma_field_paths(target):
        _collect_lemma_targets(doc, path, targets)
    if not targets:
        return
    lemmas = lemmatize_texts([text for _, _, text in targets])
    for (container, field, _), lemma in zip(targets, lemmas):
        if lemma:
            container[f"{field}_lemma"] = lemma


def checked_kinds(details: Mapping[BillDetailKind, DetailEvidence]) -> list[str]:
    """Details that were received in full, even if the source has none."""
    return sorted(kind.value for kind, evidence in details.items() if evidence.complete)


def to_document(
    record: dict,
    resource: str,
    *,
    raw_record: dict | None = None,
    preserve_raw: bool = False,
    ingest_metadata: Mapping[str, object] | None = None,
) -> dict:
    """Return an OS-ready document for *record* from *resource*.

    Adds ``_resource`` metadata and ensures the ``id`` field is present.
    Raw nested payloads may be preserved under ``_raw`` when supplied by a
    caller that retains the original API payload.
    """
    _, metadata = resource_target(resource)
    doc = {**record, **metadata}
    snapshot = doc.pop("source_snapshot", None)
    doc.pop("source_snapshot_unavailable_reason", None)
    doc.pop("source_checked_at", None)
    if ingest_metadata:
        doc.update(dict(ingest_metadata))
    if not doc.get("id"):
        if not doc.get("url"):
            raise ValueError(f"Cannot index {resource} record without id or url")
        doc["id"] = UrlIdParser.parse(str(doc["url"]))

    reference_id = doc.get("reference_id") or doc.get("referenceId")
    doc.pop("referenceId", None)
    if reference_id:
        doc["reference_id"] = str(reference_id)

    if resource == "amendment":
        for kind in (BillDetailKind.ACTIONS, BillDetailKind.COSPONSORS):
            # The API gives a count and a link, which must not replace a stored list.
            if isinstance(doc.get(kind.attribute), dict):
                del doc[kind.attribute]
        doc.update(AmendmentLinks.of(doc).known())

    if resource == "bill":
        assessment = HydrationAssessment.from_record(doc)
        doc["hydration_assessment"] = assessment.model_dump(mode="json")
        doc["hydration_status"] = assessment.status.value
        if checked := checked_kinds(assessment.details):
            doc["checked_details"] = checked
        match = _BILL_ID_DATE_SUFFIX.match(str(doc.get("id") or ""))
        if match:
            doc["id"] = match.group(1)
        doc["sponsor_bioguide_ids"] = CosponsorLinks.active(doc.get("sponsors"))
        doc["cosponsor_bioguide_ids"] = CosponsorLinks.active(doc.get("cosponsors"))
        # Without its version, a text from the API would never be replaced by a later one.
        printed = PrintedVersion.read(str(doc.get("full_text") or ""))
        if printed is not None and not doc.get("full_text_version_code"):
            doc.update(printed.model_dump(mode="json"))
        if snapshot is not None:
            doc[BillField.APPLIED_SNAPSHOT] = AppliedSnapshot.model_validate(
                snapshot
            ).model_dump(mode="json")
        source_metadata = doc.get("source_metadata")
        if isinstance(source_metadata, dict):
            doc["source_metadata"] = [source_metadata]
            for field, metadata_key in (
                ("source_package_ids", "package_id"),
                ("source_urls", "url"),
            ):
                value = source_metadata.get(metadata_key)
                if value:
                    doc[field] = [str(value)]

    if preserve_raw and raw_record is not None:
        doc["_raw"] = dict(raw_record)

    target, _ = resource_target(resource)
    _apply_lemmas(doc, target)

    doc.setdefault("_resource", resource)
    return doc
