"""The bill and cross-type search, wired together around one client."""

from unittest.mock import Mock

from elasticsearch import Elasticsearch

from cdm.backend.services.bill_chart import BillChartService
from cdm.backend.services.bill_counters import (
    BillAggregator,
    FilterCounters,
    TopicCounters,
)
from cdm.backend.services.bill_counts import BillCountService
from cdm.backend.services.bill_scope_resolver import BillScopeResolver
from cdm.backend.services.bill_search import BillFilterCompiler, BillSearch
from cdm.backend.services.bill_service import BillService
from cdm.backend.services.bill_vote_index import BillVoteIndex
from cdm.backend.services.search_service import SearchService
from cdm.backend.services.state_service import STATE_CODES, StateService
from cdm.config.query_reads import QueryReadConfig
from cdm.jobs.freshness import SourceFreshnessService
from cdm.store.bill_scan import BillScan
from cdm.store.bill_search import BillFinder, BillQueryBuilder
from cdm.store.member_search import MemberQueryBuilder


class SearchServices:
    def __init__(
        self, client: Elasticsearch, *, votes: BillVoteIndex | None = None,
        states: StateService | None = None, scopes: BillScopeResolver | None = None,
        topics: TopicCounters | None = None,
    ) -> None:
        reads = QueryReadConfig()
        votes = votes or Mock(spec=BillVoteIndex, **{"counts.return_value": {}})
        finder = BillFinder(client, BillQueryBuilder(str.lower))
        compiler = BillFilterCompiler(votes, scopes or Mock(spec=BillScopeResolver))
        search = BillSearch(finder, compiler, reads)
        self.bills = BillService(
            client, search, votes, reads, BillScan(client, reads.cursor_keep_alive)
        )
        counters = FilterCounters(
            client, topics or Mock(spec=TopicCounters, **{"current.return_value": []})
        )
        aggregator = BillAggregator(client)
        self.counts = BillCountService(aggregator, finder, compiler, counters, reads, 10)
        freshness = Mock(spec=SourceFreshnessService, **{
            "last_success.return_value": "2024-01-02T10:00:00+00:00",
        })
        self.charts = BillChartService(
            aggregator, finder, compiler, counters, freshness, reads
        )
        self.search = SearchService(
            client, states or Mock(spec=StateService), search,
            MemberQueryBuilder(STATE_CODES), reads,
        )
