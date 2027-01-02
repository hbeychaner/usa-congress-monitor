"""Counts how the bills of a search divide by the values of each filter."""

from __future__ import annotations

from typing import ClassVar

from cdm.backend.errors import AnalysisNotBuiltError
from cdm.backend.services.bill_counters import (
    BillAggregator,
    FilterAggregation,
    FilterCounters,
    ValueCounter,
)
from cdm.backend.services.bill_search import BillFilterCompiler
from cdm.config.query_reads import QueryReadConfig
from cdm.contracts.bill_counts import BillCountsResponse, FilterCounts, FilterValue
from cdm.contracts.bill_filters import BillCountsQuery, BillFilterName
from cdm.store.bill_search import BillFinder


class BillCountService:
    _TOTAL: ClassVar[str] = "total"

    def __init__(
        self, aggregator: BillAggregator, finder: BillFinder, compiler: BillFilterCompiler,
        counters: FilterCounters, reads: QueryReadConfig, listed_values: int,
    ) -> None:
        self._aggregator = aggregator
        self._finder = finder
        self._compiler = compiler
        self._counters = counters
        self._reads = reads
        self._listed_values = listed_values

    def count(self, query: BillCountsQuery) -> BillCountsResponse:
        words = (query.query or "").strip()
        if words:
            self._reads.text(words, "query")
        counters, unavailable = list(self._counters.stored), list[BillFilterName]()
        try:
            counters += self._counters.topics()
        except AnalysisNotBuiltError:
            unavailable += self._counters.TOPICS
        filters = self._compiler.by_filter(query)
        any_congress = (
            self._compiler.by_filter(query.model_copy(update={"congress": None}))
            if query.congress is not None else filters
        )
        found = self._aggregator.run(
            [self._finder.matching(words)] if words else [],
            {
                self._TOTAL: self._aggregator.limited(filters.values(), {}),
                **{
                    counter.name.value: self._aggregator.limited(
                        (
                            clause for name, clause in (
                                any_congress if counter.name is BillFilterName.CONGRESS
                                else filters
                            ).items() if name != counter.name
                        ),
                        counter.aggregations(),
                    )
                    for counter in counters
                },
            },
        )
        return BillCountsResponse(
            total=found[self._TOTAL].doc_count,
            filters=[
                self._listed(counter, found[counter.name], query)
                for counter in counters
            ],
            unavailable=unavailable,
        )

    def _listed(
        self, counter: ValueCounter, found: FilterAggregation, query: BillCountsQuery
    ) -> FilterCounts:
        counts = counter.read(found)
        ordered = counter.order(counts)
        shown = ordered[: self._listed_values]
        chosen = query.model_dump(mode="json")[counter.name]
        if chosen is not None and str(chosen) not in shown:
            shown.append(str(chosen))
        labels = counter.labels(shown)
        return FilterCounts(
            filter=counter.name,
            values=[
                FilterValue(value=value, label=labels[value], bills=counts[value])
                for value in shown
            ],
            left_out=len(set(ordered) - set(shown)),
        )
