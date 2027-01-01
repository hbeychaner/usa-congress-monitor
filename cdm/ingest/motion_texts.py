"""Finds what a Senate motion was about in the actions of its bill."""

from __future__ import annotations

import datetime as dt
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator
from itertools import batched

from elasticsearch import Elasticsearch
from pydantic import BaseModel, Field

from cdm.ingest.vote_classes import MotionKey
from cdm.store.opensearch import read_alias


class _StoredAction(BaseModel):
    action_date: dt.datetime | None = None
    text: str | None = None


class _BillActions(BaseModel):
    id: str
    actions: list[_StoredAction] | None = Field(default=None)


class BillActionMotionTexts:
    """Reads the actions that quote a record vote number."""

    _PAGE = 100
    _VOTE_NUMBER = re.compile(r"Record Vote Number:\s*(\d+)", re.IGNORECASE)

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client

    def read(self, keys: Iterable[MotionKey]) -> dict[MotionKey, str]:
        wanted = set(keys)
        texts: dict[MotionKey, list[str]] = defaultdict(list)
        for bill in self._bills({key.legislation_id for key in wanted}):
            for action in bill.actions or []:
                key = self._key(bill.id, action)
                if key in wanted and action.text:
                    texts[key].append(action.text)
        # Sources repeat an action in other words; the longest one says the most.
        return {key: max(found, key=len) for key, found in texts.items()}

    def _bills(self, bill_ids: set[str]) -> Iterator[_BillActions]:
        for page in batched(sorted(bill_ids), self._PAGE, strict=False):
            response = self._client.search(
                index=read_alias("legislation"), size=len(page),
                query={"terms": {"id": list(page)}},
                source_includes=["id", "actions.action_date", "actions.text"],
            )
            for hit in response["hits"]["hits"]:
                yield _BillActions.model_validate(hit["_source"])

    def _key(self, bill_id: str, action: _StoredAction) -> MotionKey | None:
        match = self._VOTE_NUMBER.search(action.text or "")
        if match is None or action.action_date is None:
            return None
        return MotionKey(
            legislation_id=bill_id, year=action.action_date.year,
            vote_number=int(match.group(1)),
        )
