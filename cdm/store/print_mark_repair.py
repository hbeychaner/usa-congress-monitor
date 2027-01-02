"""Removes print marks from the searchable text of bills stored earlier."""

from __future__ import annotations

import logging
import string

from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan
from pydantic import BaseModel

from cdm.store.lemma_refresh import LemmaRefreshReport, LemmaUpdater
from cdm.store.opensearch import read_alias, write_alias
from cdm.utils.json_types import JsonObject

_FIELD = "full_text_lemma"
_MARK = "`"
# The first letters of struck-out words, as they were stored; hardly any other bill has them.
_SPELLED_OUT = [f"-{letter}" for letter in string.ascii_lowercase]
_DROP_MARKS = f"""
String text = ' ' + ctx._source.{_FIELD} + ' ';
while (text.contains(params.mark)) {{ text = text.replace(params.mark, ' '); }}
ctx._source.{_FIELD} = text.trim();
"""


class QuoteRepairReport(BaseModel):
    found: int
    updated: int
    changed_meanwhile: int


class PrintMarkRepair:
    """Safe to repeat: only bills that still contain marks are selected."""

    def __init__(
        self, client: Elasticsearch, updater: LemmaUpdater, logger: logging.Logger
    ) -> None:
        self._client = client
        self._updater = updater
        self._logger = logger

    def recompute_struck_text(self) -> LemmaRefreshReport:
        spelled_out: JsonObject = {"terms": {_FIELD: _SPELLED_OUT}}
        selected = [
            hit["_id"]
            for hit in scan(
                self._client, index=read_alias("bill"),
                query={"query": spelled_out, "_source": False},
            )
        ]
        report = LemmaRefreshReport(selected=len(selected))
        for bill_id in selected:
            self._updater.refresh(bill_id, report)
        return report

    def drop_quote_marks(
        self, limit: int, per_second: float, page_size: int = 100
    ) -> QuoteRepairReport:
        """Clean up to *limit* bills without lemmatizing them again."""
        query: JsonObject = {"term": {_FIELD: _MARK}}
        found = self._client.count(index=read_alias("bill"), query=query)["count"]
        result = self._client.options(request_timeout=3600).update_by_query(
            index=write_alias("bill"),
            query=query,
            script={"source": _DROP_MARKS, "params": {"mark": f" {_MARK} "}},
            max_docs=limit,
            scroll_size=min(page_size, limit),
            requests_per_second=per_second,
            conflicts="proceed",
            refresh=True,
        )
        report = QuoteRepairReport(
            found=found, updated=result["updated"],
            changed_meanwhile=result["version_conflicts"],
        )
        self._logger.info("Updated %s of %s bills", report.updated, found)
        return report
