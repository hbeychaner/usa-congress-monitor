"""Every stored field that a read asks for is one that indexing really fills."""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from functools import cache
from pathlib import Path

import pytest
from pydantic import BaseModel

from cdm.backend.services.relationship_service import AMENDERS, SPONSORS
from cdm.config.query_reads import QueryReadConfig
from cdm.data_collection.specs.amendment_specs import (
    AMENDMENT_ITEM_SPEC,
    AMENDMENT_LIST_SPEC,
)
from cdm.data_collection.specs.bill_specs import BILL_ITEM_SPEC, BILL_LIST_SPEC
from cdm.data_collection.specs.member_specs import MEMBER_ITEM_SPEC, MEMBER_LIST_SPEC
from cdm.ingest.runner import Resource
from cdm.models.endpoint_spec import EndpointSpec
from cdm.store.indexer import to_document
from cdm.utils.json_types import JsonObject

FIXTURES = Path(__file__).parents[1] / "fixtures"
# Stored records combine an entry of the source's list with its details.
SPECS: dict[Resource, tuple[EndpointSpec, EndpointSpec]] = {
    Resource.BILL: (BILL_LIST_SPEC, BILL_ITEM_SPEC),
    Resource.AMENDMENT: (AMENDMENT_LIST_SPEC, AMENDMENT_ITEM_SPEC),
    Resource.MEMBER: (MEMBER_LIST_SPEC, MEMBER_ITEM_SPEC),
}
READS = QueryReadConfig()


def paths(value: object, prefix: str = "") -> Iterator[str]:
    if isinstance(value, Mapping):
        for name, item in value.items():
            yield from paths(item, f"{prefix}.{name}" if prefix else str(name))
    elif value not in (None, "", []):
        yield prefix


@cache
def filled(resource: Resource) -> frozenset[str]:
    """Fields, and the objects around them, in documents made from recorded replies."""
    found: set[str] = set()
    for spec, name in zip(SPECS[resource], ("raw_list.json", "raw_items.json"), strict=True):
        model = spec.response_model
        assert isinstance(model, type) and issubclass(model, BaseModel)
        replies: list[JsonObject] = json.loads(
            (FIXTURES / resource.value / name).read_text()
        )
        for reply in replies:
            record = model.model_validate(reply.get(resource.value, reply)).model_dump(
                mode="json", exclude_none=True
            )
            # The importer derives the identity from the request.
            record.setdefault("id", f"{resource.value}:1")
            for path in paths(to_document(record, resource.value)):
                parts = path.split(".")
                found |= {".".join(parts[:end]) for end in range(1, len(parts) + 1)}
    return frozenset(found)


@pytest.mark.parametrize(
    ("resources", "fields"),
    [
        ((Resource.BILL,), READS.bill_fields),
        ((Resource.BILL,), READS.bill_search_fields),
        ((Resource.BILL,), SPONSORS.fields),
        ((Resource.AMENDMENT,), AMENDERS.fields),
        ((Resource.BILL, Resource.AMENDMENT), READS.activity_fields),
        ((Resource.MEMBER,), READS.member_fields),
        ((Resource.MEMBER,), READS.member_search_fields),
    ],
)
def test_reads_ask_only_for_fields_that_are_filled(
    resources: tuple[Resource, ...], fields: tuple[str, ...]
) -> None:
    available = frozenset().union(*(filled(resource) for resource in resources))
    assert set(fields) - available == set()


@pytest.mark.parametrize("field", READS.activity_date_fields.values())
def test_activity_is_ordered_by_filled_fields(field: str) -> None:
    assert field in filled(Resource.BILL) | filled(Resource.AMENDMENT)
