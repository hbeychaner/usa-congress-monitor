"""In-memory stand-in for the Elasticsearch calls that guarded bill writes use."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from copy import deepcopy
from types import SimpleNamespace

from cdm.utils.json_types import JsonObject


class FakeSearch:
    """Stores documents with versions and rejects writes based on old ones."""

    INDEX = "bills"

    def __init__(self) -> None:
        self.documents: dict[str, JsonObject] = {}
        self.versions: dict[str, int] = {}
        self.writes = 0
        self.after_read: Callable[[], None] | None = None

    def put(self, identity: str, document: JsonObject) -> None:
        self.documents[identity] = deepcopy(document)
        self.versions[identity] = self.versions.get(identity, 0) + 1

    def _hit(self, identity: str, fields: list[str] | None) -> JsonObject:
        source = self.documents[identity]
        return {
            "_id": identity, "_index": self.INDEX, "found": True,
            "_seq_no": self.versions[identity], "_primary_term": 1,
            "_source": deepcopy(
                {k: v for k, v in source.items() if fields is None or k in fields}
            ),
        }

    def mget(
        self, *, index: str, ids: list[str], source_includes: list[str]
    ) -> SimpleNamespace:
        docs = [
            self._hit(identity, source_includes)
            if identity in self.documents
            else {"_id": identity, "_index": index, "found": False}
            for identity in ids
        ]
        if self.after_read is not None:
            hook, self.after_read = self.after_read, None
            hook()
        return SimpleNamespace(body={"docs": docs})

    def scan(self, _client: object, **_: object) -> Iterator[JsonObject]:
        for identity in list(self.documents):
            yield self._hit(identity, None)

    def bulk(
        self, _client: object, actions: list[JsonObject], *, raise_on_error: bool,
        max_chunk_bytes: int,
    ) -> tuple[int, list[JsonObject]]:
        assert raise_on_error is False and max_chunk_bytes > 0
        errors: list[JsonObject] = []
        for action in actions:
            identity = str(action["_id"])
            operation = str(action["_op_type"])
            current = (
                identity not in self.documents
                if operation == "create"
                else self.versions.get(identity) == action["if_seq_no"]
            )
            if not current:
                errors.append({operation: {"_id": identity, "status": 409}})
                continue
            fields = (
                action["_source"]
                if operation == "create"
                else action["script"]["params"]["fields"]
            )
            self.put(identity, {**self.documents.get(identity, {}), **fields})
            self.writes += 1
        return len(actions) - len(errors), errors
