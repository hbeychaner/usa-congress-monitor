"""Recomputes the searchable text of bills whose text is very long."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator

from elasticsearch import ConflictError, Elasticsearch
from elasticsearch.helpers import scan
from pydantic import BaseModel

from cdm.store.opensearch import read_alias, write_alias


class LemmaRefreshReport(BaseModel):
    selected: int = 0
    updated: int = 0
    unchanged: int = 0
    changed_meanwhile: list[str] = []


class LemmaUpdater:
    """Recomputes the lemmas of one bill, unless it changes in the meantime."""

    def __init__(self, client: Elasticsearch, lemmatize: Callable[[str], str]) -> None:
        self._client = client
        self._lemmatize = lemmatize

    def refresh(self, bill_id: str, report: LemmaRefreshReport) -> None:
        stored = self._client.get(
            index=read_alias("bill"),
            id=bill_id,
            source_includes=["full_text", "full_text_lemma"],
        )
        lemma = self._lemmatize(stored["_source"]["full_text"])
        if lemma == stored["_source"].get("full_text_lemma"):
            report.unchanged += 1
            return
        try:
            self._client.update(
                index=write_alias("bill"),
                id=bill_id,
                doc={"full_text_lemma": lemma},
                if_seq_no=stored["_seq_no"],
                if_primary_term=stored["_primary_term"],
            )
        except ConflictError:
            report.changed_meanwhile.append(bill_id)
            return
        report.updated += 1


class LongTextLemmaRefresh:
    """Replaces lemmas that were computed from only the start of a long text."""

    _SCAN_PAGE = 100

    def __init__(
        self, client: Elasticsearch, updater: LemmaUpdater, logger: logging.Logger
    ) -> None:
        self._client = client
        self._updater = updater
        self._logger = logger

    def run(
        self, longer_than: int, part: int = 0, parts: int = 1, after: str = ""
    ) -> LemmaRefreshReport:
        """Refresh every *parts*-th long bill, so that several runs can share the work."""
        # All ids first: lemmatizing takes longer than a scan may stay open.
        selected = sorted(
            bill_id for bill_id in self._long_bills(longer_than) if bill_id > after
        )[part::parts]
        report = LemmaRefreshReport(selected=len(selected))
        for position, bill_id in enumerate(selected, start=1):
            self._updater.refresh(bill_id, report)
            self._logger.info("Checked %s of %s: %s", position, len(selected), bill_id)
        return report

    def _long_bills(self, longer_than: int) -> Iterator[str]:
        for hit in scan(
            self._client,
            index=read_alias("bill"),
            query={
                "query": {"exists": {"field": "full_text_lemma"}},
                "_source": ["full_text"],
            },
            size=self._SCAN_PAGE,
        ):
            if len(hit["_source"].get("full_text") or "") > longer_than:
                yield hit["_id"]
