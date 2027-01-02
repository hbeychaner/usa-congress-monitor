"""Divides the bills of a search into the groups and parts of a chart."""

from __future__ import annotations

import datetime as dt
from collections import Counter
from collections.abc import Callable
from typing import ClassVar

from cdm.backend.services.bill_counters import (
    BillAggregator,
    Bucket,
    BucketList,
    FilterAggregation,
    FilterCounters,
    ValueCounter,
)
from cdm.backend.services.bill_search import BillFilterCompiler
from cdm.config.query_reads import QueryReadConfig
from cdm.config.sources import DataSourceName
from cdm.contracts.bill_chart import (
    BillChartQuery,
    BillChartResponse,
    ChartCoverage,
    ChartDimension,
    ChartGroup,
    ChartPart,
    PeriodState,
)
from cdm.jobs.freshness import SourceFreshnessService
from cdm.store.bill_search import BillFinder
from cdm.utils.congress_calendar import CongressCalendar
from cdm.utils.json_types import JsonObject


class ChartPeriods:
    """Says which years and Congresses the stored bills cover completely."""

    def __init__(self, first_congress: int, until: dt.date) -> None:
        self._from = CongressCalendar.starts(first_congress)
        self._until = until

    def state(self, by: ChartDimension, value: str) -> PeriodState | None:
        if not by.is_period:
            return None
        end = self._end(by, value)
        if end <= self._from:
            return PeriodState.BEFORE_RECORDS
        return PeriodState.RUNNING if end > self._until else PeriodState.COMPLETE

    def start_before(self, by: ChartDimension, values: list[str], congress: int) -> bool:
        return by.is_period and any(
            self._end(by, value) <= CongressCalendar.starts(congress) for value in values
        )

    @staticmethod
    def _end(by: ChartDimension, value: str) -> dt.date:
        """The first day after the period."""
        if by is ChartDimension.YEAR:
            return dt.date(int(value) + 1, 1, 1)
        return CongressCalendar.starts(int(value) + 1)


class CountedValues:
    """The values of one dimension that a chart shows, and what it leaves out."""

    def __init__(
        self, counter: ValueCounter, counts: Counter[str], shown: list[str],
        total: int, with_value: int | None,
    ) -> None:
        self.counter = counter
        self.counts = counts
        self.shown = shown
        rest = set(counts) - set(shown)
        counted = counts.total() if with_value is None else with_value
        several = counts.total() > counted
        self.coverage = ChartCoverage(
            without_value=total - counted,
            left_out=len(rest),
            left_out_bills=None if several else sum(counts[value] for value in rest),
            several_values=several,
        )

    @property
    def clauses(self) -> JsonObject:
        return {value: self.counter.clause(value) for value in self.shown}


class BillChartService:
    _TOTAL: ClassVar[str] = "total"
    _ANY: ClassVar[str] = "any"
    _CELLS: ClassVar[str] = "cells"

    def __init__(
        self, aggregator: BillAggregator, finder: BillFinder, compiler: BillFilterCompiler,
        counters: FilterCounters, freshness: SourceFreshnessService, reads: QueryReadConfig,
        now: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.UTC),
    ) -> None:
        self._aggregator = aggregator
        self._finder = finder
        self._compiler = compiler
        self._counters = counters
        self._freshness = freshness
        self._reads = reads
        self._now = now

    def chart(self, query: BillChartQuery) -> BillChartResponse:
        words = (query.query or "").strip()
        if words:
            self._reads.text(words, "query")
        by = self._counters.of(query.by.filter)
        split = self._counters.of(query.split.filter) if query.split else None
        matching = self._compiler.compile(query)
        if words:
            matching.append(self._finder.matching(words))
        found = self._aggregator.run(matching, self._values([by, *([split] if split else [])]))
        groups = self._shown(by, found, self._reads.chart_groups, period=query.by.is_period)
        parts = self._shown(split, found, self._reads.chart_parts) if split else None
        cells = self._cells(matching, groups, parts) if parts else {}
        labels = by.labels(groups.shown)
        part_labels = parts.counter.labels(parts.shown) if parts else {}
        periods = self._periods()
        full_text = self._reads.first_full_text_congress
        textless = bool(words) and periods.start_before(query.by, groups.shown, full_text)
        return BillChartResponse(
            total=found[self._TOTAL].doc_count, by=query.by, split=query.split,
            groups=[
                ChartGroup(
                    value=value, label=labels[value], bills=groups.counts[value],
                    parts=cells.get(value, []), period=periods.state(query.by, value),
                )
                for value in groups.shown
            ],
            parts=[ChartPart(value=value, label=label) for value, label in part_labels.items()],
            groups_coverage=groups.coverage,
            parts_coverage=parts.coverage if parts else None,
            records_from=CongressCalendar.starts(self._reads.first_recorded_congress).year,
            full_text_from=CongressCalendar.starts(full_text).year if textless else None,
        )

    def _values(self, counters: list[ValueCounter]) -> JsonObject:
        aggregations: JsonObject = {self._TOTAL: self._aggregator.limited([], {})}
        for counter in counters:
            aggregations[counter.name] = self._aggregator.limited([], counter.aggregations())
            any_value = counter.any_value()
            if any_value is not None:
                aggregations[f"{self._ANY}_{counter.name}"] = {"filter": any_value}
        return aggregations

    def _shown(
        self, counter: ValueCounter, found: dict[str, FilterAggregation], limit: int,
        *, period: bool = False,
    ) -> CountedValues:
        counts = counter.read(found[counter.name])
        if period:
            # Periods without bills belong in the chart.
            numbers = [int(value) for value in counts]
            shown = [str(n) for n in range(min(numbers), max(numbers) + 1)] if numbers else []
        else:
            shown = counter.order(counts)[:limit]
        with_value = found.get(f"{self._ANY}_{counter.name}")
        return CountedValues(
            counter, counts, shown, found[self._TOTAL].doc_count,
            with_value.doc_count if with_value else None,
        )

    def _cells(
        self, matching: list[JsonObject], groups: CountedValues, parts: CountedValues
    ) -> dict[str, list[int]]:
        if not groups.shown or not parts.shown:
            return {value: [0] * len(parts.shown) for value in groups.shown}
        by_part: JsonObject = {"values": {"filters": {"filters": parts.clauses}}}
        by_group: JsonObject = {
            "values": {"filters": {"filters": groups.clauses}, "aggs": by_part}
        }
        found = self._aggregator.run(
            matching, {self._CELLS: self._aggregator.limited([], by_group)}
        )
        return {
            group: [
                self._named(bucket.values or BucketList())[part].doc_count
                for part in parts.shown
            ]
            for group, bucket in self._named(found[self._CELLS].values).items()
        }

    @staticmethod
    def _named(found: BucketList) -> dict[str, Bucket]:
        if isinstance(found.buckets, list):
            raise TypeError("Named filters give named buckets.")
        return found.buckets

    def _periods(self) -> ChartPeriods:
        now = self._now()
        refreshed = self._freshness.last_success(DataSourceName.BILL_STATUS, now)
        until = dt.datetime.fromisoformat(refreshed) if refreshed else now
        return ChartPeriods(self._reads.first_recorded_congress, until.date())
