"""Write merged bills only while the stored version is the one that was read."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from http import HTTPStatus
from itertools import batched

from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from cdm.store.bill_merge import BillMerger
from cdm.utils.json_types import JsonObject


class StoredBill(BaseModel):
    """One bill as read, with the version a guarded write must match."""

    model_config = ConfigDict(extra="ignore")

    id: str = Field(alias="_id")
    index: str = Field(alias="_index")
    found: bool = True
    seq_no: int | None = Field(default=None, alias="_seq_no")
    primary_term: int | None = Field(default=None, alias="_primary_term")
    source: JsonObject = Field(default_factory=dict, alias="_source")


class MultiGetResponse(BaseModel):
    docs: list[StoredBill]


class BulkItemError(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str | None = Field(default=None, alias="_id")
    status: int = 0


class BillWriter:
    """Merges bills in Python and retries those another writer changed first."""

    MAX_ATTEMPTS = 8
    READ_BATCH = 200
    # A few hundred long bill texts in one request exceed the worker's time limit.
    MAX_REQUEST_BYTES = 10 * 1024 * 1024
    # Assigns whole fields; a partial-document update would blend nested objects.
    _ASSIGN = (
        "for (entry in params.fields.entrySet()) {"
        " ctx._source[entry.getKey()] = entry.getValue(); }"
    )
    _ERRORS = TypeAdapter(list[dict[str, BulkItemError]])

    def __init__(self, client: Elasticsearch, merger: BillMerger) -> None:
        self._client = client
        self._merger = merger

    def write(self, index: str, documents: Sequence[JsonObject]) -> None:
        """Merge *documents* in order; raise if any cannot be stored."""
        pending: dict[str, list[JsonObject]] = {}
        for document in documents:
            pending.setdefault(str(document["id"]), []).append(document)
        for _ in range(self.MAX_ATTEMPTS):
            conflicts: set[str] = set()
            for identities in batched(pending, self.READ_BATCH):
                stored = self.read(
                    index,
                    identities,
                    {name for key in identities for doc in pending[key] for name in doc},
                )
                actions = [
                    action
                    for identity in identities
                    if (
                        action := self._action(
                            index, identity, stored.get(identity), pending[identity]
                        )
                    )
                ]
                conflicts |= self.submit(actions)
            pending = {key: pending[key] for key in pending if key in conflicts}
            if not pending:
                return
        raise RuntimeError(
            f"Bulk indexing failed: {len(pending)} bills kept changing during the "
            f"merge: {sorted(pending)}"
        )

    def submit(self, actions: list[JsonObject]) -> set[str]:
        """Send guarded actions and return the identities that had changed."""
        if not actions:
            return set()
        _, errors = bulk(
            self._client, actions, raise_on_error=False,
            max_chunk_bytes=self.MAX_REQUEST_BYTES,
        )
        failures = errors if isinstance(errors, list) else []
        conflicts: set[str] = set()
        rejected = []
        for failure, items in zip(failures, self._ERRORS.validate_python(failures)):
            for item in items.values():
                if item.status == HTTPStatus.CONFLICT and item.id is not None:
                    conflicts.add(item.id)
                else:
                    rejected.append(failure)
        if rejected:
            raise RuntimeError(f"Bulk indexing failed: {rejected}")
        return conflicts

    @classmethod
    def assign(cls, bill: StoredBill, index: str, fields: JsonObject) -> JsonObject:
        """Build an update that applies only to the version that was read."""
        return {
            "_op_type": "update",
            "_index": index,
            "_id": bill.id,
            "if_seq_no": bill.seq_no,
            "if_primary_term": bill.primary_term,
            "script": {
                "lang": "painless",
                "source": cls._ASSIGN,
                "params": {"fields": fields},
            },
        }

    def read(
        self, index: str, identities: Iterable[str], fields: set[str]
    ) -> dict[str, StoredBill]:
        """Return the stored bills with every field needed to merge *fields*."""
        response = self._client.mget(
            index=index,
            ids=list(identities),
            source_includes=self._merger.required_fields(fields),
        )
        bills = MultiGetResponse.model_validate(response.body).docs
        return {bill.id: bill for bill in bills if bill.found}

    def _action(
        self,
        index: str,
        identity: str,
        stored: StoredBill | None,
        documents: list[JsonObject],
    ) -> JsonObject | None:
        merged = stored.source if stored is not None else None
        for document in documents:
            merged = self._merger.merge(merged, document)
        assert merged is not None
        if stored is None:
            return {
                "_op_type": "create",
                "_index": index,
                "_id": identity,
                "_source": merged,
            }
        changed: JsonObject = {
            name: value
            for name, value in merged.items()
            if name not in stored.source or stored.source[name] != value
        }
        return self.assign(stored, index, changed) if changed else None
