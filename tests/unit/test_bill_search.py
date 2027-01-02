import logging
from unittest.mock import Mock

import pytest
from elasticsearch import ConflictError, Elasticsearch

from cdm.config.bill_search import BillSearchConfig, MatchTier
from cdm.store.bill_search import BillCitation, BillFinder, BillQueryBuilder
from cdm.store.create_only import MeasureType
from cdm.store.lemma_refresh import LemmaUpdater, LongTextLemmaRefresh
from cdm.utils.json_types import JsonObject


@pytest.mark.parametrize(
    "text,kind,number,congress",
    [
        ("H.R. 3590", MeasureType.HR, 3590, None),
        ("hr3590", MeasureType.HR, 3590, None),
        ("S. 12", MeasureType.S, 12, None),
        ("H. Con. Res. 87", MeasureType.HCONRES, 87, None),
        ("h.j.res. 31", MeasureType.HJRES, 31, None),
        ("118 s 3786", MeasureType.S, 3786, 118),
        ("S.Res. 5 (119th Congress)", MeasureType.SRES, 5, 119),
        ("hr 1 103rd", MeasureType.HR, 1, 103),
    ],
)
def test_citations_are_read_as_people_write_them(
    text: str, kind: MeasureType, number: int, congress: int | None
) -> None:
    assert BillCitation.parse(text) == BillCitation(
        type=kind, number=number, congress=congress
    )


@pytest.mark.parametrize(
    "text", ["health 2030", "section 8", "3590", "HR", "student loans", "hr 0", "s corp 12 34"]
)
def test_ordinary_words_are_not_citations(text: str) -> None:
    assert BillCitation.parse(text) is None


def test_a_citation_without_congress_covers_every_congress() -> None:
    builder = BillQueryBuilder(Mock(), BillSearchConfig(first_congress=118, last_congress=119))
    assert builder.identity("H.R. 1") == {
        "terms": {"id": ["bill:118:hr:1", "bill:119:hr:1"]}
    }


def test_scores_cannot_lift_a_match_above_a_better_tier() -> None:
    config = BillSearchConfig()
    assert len({int(tier) for tier in MatchTier}) == len(MatchTier)
    assert config.tier_step > 10 * config.enacted_bonus


def test_words_without_lemmas_search_titles_only() -> None:
    query = str(BillQueryBuilder(lambda _: "").exact("who"))
    assert "titles.title" in query
    assert "lemma" not in query


def hits(total: int) -> Mock:
    body = {
        "timed_out": False, "_shards": {"failed": 0},
        "hits": {"total": {"value": total}, "hits": []},
    }
    return Mock(body=body)


@pytest.mark.parametrize("totals,searches", [([5], 1), ([1, 3], 2), ([0, 0], 2)])
def test_misspellings_are_only_considered_when_hardly_anything_matches(
    totals: list[int], searches: int
) -> None:
    client = Mock(spec=Elasticsearch)
    client.search.side_effect = [hits(total) for total in totals]
    BillFinder(client, BillQueryBuilder(str.lower)).find("Laken Rily", ["id"], 10)
    assert client.search.call_count == searches
    bodies = [str(call.kwargs["body"]) for call in client.search.call_args_list]
    assert "fuzziness" not in bodies[0]
    assert all("fuzziness" in body for body in bodies[1:])


def test_filters_paging_and_order_reach_every_search() -> None:
    client = Mock(spec=Elasticsearch)
    client.search.side_effect = [hits(0), hits(0), hits(0)]
    congress: JsonObject = {"term": {"congress": 119}}
    BillFinder(client, BillQueryBuilder(str.lower)).find("x", ["id"], 10, 20, [congress])
    first, without_filters, closest = client.search.call_args_list
    assert congress not in without_filters.kwargs["body"]["query"]["bool"]["filter"]
    for call in (first, closest):
        body = call.kwargs["body"]
        assert (body["from"], body["size"]) == (20, 10)
        assert congress in body["query"]["bool"]["filter"]
        assert body["sort"][-1] == {"id": "asc"}


@pytest.fixture
def long_bills(monkeypatch: pytest.MonkeyPatch) -> Mock:
    client = Mock(spec=Elasticsearch)
    texts = {"bill:1": "SHORT", "bill:2": "LONG ENOUGH", "bill:3": "ALSO LONG ENOUGH"}
    monkeypatch.setattr(
        "cdm.store.lemma_refresh.scan",
        lambda *_, **__: [{"_id": k, "_source": {"full_text": v}} for k, v in texts.items()],
    )
    client.get.side_effect = lambda *, id, **_: {
        "_source": {"full_text": texts[id], "full_text_lemma": "long enough"},
        "_seq_no": 7, "_primary_term": 1,
    }
    return client


def test_only_long_bills_with_outdated_lemmas_are_updated(long_bills: Mock) -> None:
    refresh = LongTextLemmaRefresh(
        long_bills, LemmaUpdater(long_bills, str.lower), logging.getLogger()
    )
    report = refresh.run(longer_than=5)
    assert (report.selected, report.updated, report.unchanged) == (2, 1, 1)
    update = long_bills.update.call_args.kwargs
    assert update["id"] == "bill:3" and update["if_seq_no"] == 7
    assert update["doc"] == {"full_text_lemma": "also long enough"}


def test_a_bill_changed_meanwhile_is_reported_and_not_overwritten(long_bills: Mock) -> None:
    long_bills.update.side_effect = ConflictError("conflict", Mock(status=409), {})
    report = LongTextLemmaRefresh(
        long_bills, LemmaUpdater(long_bills, str.lower), logging.getLogger()
    ).run(5)
    assert report.changed_meanwhile == ["bill:3"] and report.updated == 0


def test_parts_cover_every_long_bill_once(long_bills: Mock) -> None:
    refresh = LongTextLemmaRefresh(
        long_bills, LemmaUpdater(long_bills, str.lower), logging.getLogger()
    )
    assert [refresh.run(5, part, 2).selected for part in (0, 1)] == [1, 1]


def test_an_interrupted_refresh_continues_after_the_last_bill(long_bills: Mock) -> None:
    refresh = LongTextLemmaRefresh(
        long_bills, LemmaUpdater(long_bills, str.lower), logging.getLogger()
    )
    assert [refresh.run(5, after=last).selected for last in ("", "bill:2", "bill:3")] == [2, 1, 0]
