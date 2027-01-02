"""One definition of which bills match a search, and in which order."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from typing import Any, ClassVar, Self

from elasticsearch import Elasticsearch
from pydantic import BaseModel, ConfigDict, Field

from cdm.config.bill_search import BillSearchConfig, MatchTier
from cdm.contracts.bill_filters import BillSort
from cdm.store.bill_scope import BillReadScope
from cdm.store.client import SearchCompletion
from cdm.store.create_only import MeasureType
from cdm.store.opensearch import read_alias
from cdm.store.search_text import SearchText
from cdm.utils.json_types import JsonObject


class BillCitation(BaseModel):
    """A bill named the way people write it, such as "H.R. 3590" or "118 S. 12"."""

    model_config = ConfigDict(frozen=True)
    _PATTERN: ClassVar[re.Pattern[str]] = re.compile(
        r"(?:(?P<before>\d{1,3})(?:st|nd|rd|th)?[\s:-]+)?"
        r"(?P<type>[hs][a-z.\s]*?)[\s:]*"
        r"(?P<number>[1-9]\d{0,5})"
        r"(?:[\s,(]+(?P<after>\d{1,3})(?:st|nd|rd|th)(?:\s+congress)?\)?)?"
    )

    type: MeasureType
    number: int = Field(gt=0)
    congress: int | None = Field(default=None, gt=0)

    @classmethod
    def parse(cls, text: str) -> Self | None:
        match = cls._PATTERN.fullmatch(text.strip().lower())
        if match is None:
            return None
        kind = re.sub(r"[.\s]", "", match["type"])
        if kind not in MeasureType:
            return None
        congress = match["before"] or match["after"]
        return cls(
            type=MeasureType(kind),
            number=int(match["number"]),
            congress=int(congress) if congress and int(congress) else None,
        )

    def bill_ids(self, congresses: Sequence[int]) -> list[str]:
        selected = congresses if self.congress is None else [self.congress]
        return [f"bill:{item}:{self.type.value}:{self.number}" for item in selected]


class BillHit(BaseModel):
    id: str = Field(validation_alias="_id")
    source: dict[str, Any] = Field(default_factory=dict, validation_alias="_source")


class HitTotal(BaseModel):
    value: int = Field(ge=0)


class BillHits(BaseModel):
    """One page of matching bills, and how many there are in all."""

    total: HitTotal
    hits: list[BillHit]


class BillQueryBuilder:
    """Turns search text into queries; knows nothing about filters or paging."""

    def __init__(
        self, lemmatize: Callable[[str], str], config: BillSearchConfig | None = None
    ) -> None:
        self._lemmatize = lemmatize
        self._config = config or BillSearchConfig()

    def identity(self, text: str) -> JsonObject | None:
        exact = BillReadScope.identity_query(text)
        if exact is not None:
            return exact
        citation = BillCitation.parse(text)
        if citation is None:
            return None
        congresses = range(
            self._config.first_congress, self._config.last_congress + 1
        )
        return {"terms": {"id": citation.bill_ids(congresses)}}

    def exact(self, text: str) -> JsonObject:
        """Bills that contain every word of *text* in one place."""
        lemmas = self._lemmatize(text)
        tiers = [
            self._tier(MatchTier.TITLE_PHRASE, [
                {"match_phrase_prefix": {"title": {"query": text}}},
                self._nested("titles", {"match_phrase": {"titles.title": text}}),
            ]),
            self._tier(MatchTier.TITLE_WORDS, [
                self._words("title", text),
                self._nested("titles", self._words("titles.title", text)),
                *([self._words("title_lemma", lemmas)] if lemmas else []),
            ]),
            self._tier(MatchTier.LABEL, [
                self._words("sponsors.full_name", text),
                self._keyword("policy_area.name", text),
                self._nested(
                    "subjects.legislative_subjects",
                    self._keyword("subjects.legislative_subjects.name", text),
                ),
            ]),
        ]
        if text.isascii() and text.isdigit():
            tiers.append(self._tier(MatchTier.NUMBER, [{"term": {"number": text}}]))
        if lemmas:
            tiers += [
                self._body_phrase(lemmas),
                self._tier(MatchTier.BODY_WORDS, [
                    self._words("full_text_lemma", lemmas),
                    self._nested(
                        "summaries", self._words("summaries.text_lemma", lemmas)
                    ),
                ]),
            ]
        return {"dis_max": {"queries": tiers}}

    def phrase(self, text: str) -> JsonObject:
        """Bills that contain exactly the words of *text*, together and in this order."""
        return {
            "dis_max": {
                "queries": [
                    self._tier(MatchTier.TITLE_PHRASE, [
                        {"match_phrase": {"title": text}},
                        self._nested("titles", {"match_phrase": {"titles.title": text}}),
                    ]),
                    self._tier(MatchTier.BODY_PHRASE, [
                        {"match_phrase": {"full_text.exact": text}},
                        self._nested("summaries", {"match_phrase": {"summaries.text": text}}),
                    ]),
                ]
            }
        }

    def quoted(self, text: SearchText) -> JsonObject:
        """Bills with every quoted phrase and every other word of a search."""
        required = [self.phrase(phrase) for phrase in text.phrases]
        if text.words:
            required.append(self.exact(text.words))
        return {"bool": {"must": required}}

    def similar(self, text: str) -> JsonObject:
        """Bills with misspelled words in the title, or with most of the words."""
        fuzzy: JsonObject = {
            "query": text,
            "operator": "and",
            "fuzziness": "AUTO",
            "prefix_length": self._config.fuzzy_prefix,
        }
        queries = [
            self._tier(MatchTier.MISSPELLED, [
                {"match": {"title": fuzzy}},
                self._nested("titles", {"match": {"titles.title": fuzzy}}),
                {"match": {"sponsors.full_name": fuzzy}},
            ])
        ]
        lemmas = self._lemmatize(text)
        if lemmas:
            most: JsonObject = {"query": lemmas, "minimum_should_match": self._config.similar_words}
            queries.append(
                self._tier(MatchTier.SIMILAR, [
                    {"match": {"title_lemma": most}},
                    {"match": {"full_text_lemma": most}},
                    self._nested("summaries", {"match": {"summaries.text_lemma": most}}),
                ])
            )
        return {"dis_max": {"queries": queries}}

    def _body_phrase(self, lemmas: str) -> JsonObject:
        return self._tier(MatchTier.BODY_PHRASE, [
            {"match_phrase": {"full_text_lemma": lemmas}},
            self._nested("summaries", {"match_phrase": {"summaries.text_lemma": lemmas}}),
        ])

    def _tier(self, tier: MatchTier, queries: list[JsonObject]) -> JsonObject:
        bonuses: list[JsonObject] = [
            {"match_all": {"boost": float(tier * self._config.tier_step + 1)}}
        ]
        if tier in self._config.enacted_first:
            enacted = self._nested("laws", {"exists": {"field": "laws.number"}})
            bonuses.append(
                {"constant_score": {"filter": enacted, "boost": self._config.enacted_bonus}}
            )
        return {
            "bool": {"must": [{"dis_max": {"queries": queries}}], "should": bonuses}
        }

    @staticmethod
    def _words(field: str, text: str) -> JsonObject:
        return {"match": {field: {"query": text, "operator": "and"}}}

    @staticmethod
    def _keyword(field: str, text: str) -> JsonObject:
        return {"term": {field: {"value": text, "case_insensitive": True}}}

    @staticmethod
    def _nested(path: str, query: JsonObject) -> JsonObject:
        return {
            "nested": {
                "path": path, "score_mode": "max", "ignore_unmapped": True, "query": query,
            }
        }


class BillFinder:
    """Finds bills by text; adds near matches when hardly anything matches."""

    _FIRST: ClassVar[dict[BillSort, tuple[str | JsonObject, ...]]] = {
        BillSort.RELEVANCE: (
            "_score", {"congress": {"order": "desc", "missing": "_last"}},
        ),
        BillSort.INTRODUCED: (
            {"introduced_date": {"order": "desc", "missing": "_last"}},
        ),
        BillSort.LATEST_ACTION: (
            {"latest_action.action_date": {"order": "desc", "missing": "_last"}},
        ),
        BillSort.UPDATED: ({"update_date": {"order": "desc", "missing": "_last"}},),
    }

    def __init__(
        self,
        client: Elasticsearch,
        builder: BillQueryBuilder,
        config: BillSearchConfig | None = None,
    ) -> None:
        self._client = client
        self._builder = builder
        self._config = config or BillSearchConfig()

    def find(
        self,
        text: str,
        fields: Sequence[str],
        limit: int,
        offset: int = 0,
        filters: Sequence[JsonObject] = (),
        sort: BillSort = BillSort.RELEVANCE,
    ) -> BillHits:
        complete = self._complete(text)
        if complete is not None:
            return self._run(complete, fields, limit, offset, filters, sort)
        exact = self._builder.exact(text)
        hits = self._run(exact, fields, limit, offset, filters, sort)
        enough = hits.total.value >= self._config.few_matches
        if enough or (filters and not self._rare(exact)):
            return hits
        return self._run(self._closest(text, exact), fields, limit, offset, filters, sort)

    def near_matches(self, text: str) -> bool:
        """Whether `find` adds near matches for *text*."""
        return self._complete(text) is None and self._rare(self._builder.exact(text))

    def matching(self, text: str, near_matches: bool | None = None) -> JsonObject:
        """The query whose bills `find` returns for *text*, whatever the filters."""
        complete = self._complete(text)
        if complete is not None:
            return complete
        exact = self._builder.exact(text)
        near = self._rare(exact) if near_matches is None else near_matches
        return self._closest(text, exact) if near else exact

    def _complete(self, text: str) -> JsonObject | None:
        """The query for text that never gets near matches: phrases and bill numbers."""
        parsed = SearchText.parse(text)
        return self._builder.quoted(parsed) if parsed.phrases else self._builder.identity(text)

    def _rare(self, exact: JsonObject) -> bool:
        """Whether near matches are needed; filters have no say, so counts stay true."""
        response = self._client.search(
            index=read_alias("bill"), allow_partial_search_results=False,
            body={
                "size": 0,
                "track_total_hits": self._config.few_matches,
                "query": {"bool": {"filter": [BillReadScope.query(), exact]}},
            },
        )
        SearchCompletion.model_validate(response.body).require_complete()
        found = BillHits.model_validate(response.body["hits"]).total.value
        return found < self._config.few_matches

    def _closest(self, text: str, exact: JsonObject) -> JsonObject:
        # A bill may share a typing error, and a very long one contains almost any words.
        return {"dis_max": {"queries": [exact, self._builder.similar(text)]}}

    def browse(
        self,
        fields: Sequence[str],
        limit: int,
        offset: int = 0,
        filters: Sequence[JsonObject] = (),
        sort: BillSort = BillSort.UPDATED,
    ) -> BillHits:
        """Return all bills that pass the filters."""
        return self._run({"match_all": {}}, fields, limit, offset, filters, sort)

    def request(
        self, text: str | None, filters: Sequence[JsonObject], sort: BillSort,
        near_matches: bool,
    ) -> JsonObject:
        """The query and order behind `find` and `browse`, for reading all bills."""
        query = self.matching(text, near_matches) if text else {"match_all": {}}
        return self._ordered(query, filters, sort)

    def _ordered(
        self, query: JsonObject, filters: Sequence[JsonObject], sort: BillSort
    ) -> JsonObject:
        return {
            "query": {
                "bool": {"filter": [BillReadScope.query(), *filters], "must": [query]}
            },
            "sort": [*self._FIRST[sort], {"id": "asc"}],
        }

    def _run(
        self,
        query: JsonObject,
        fields: Sequence[str],
        limit: int,
        offset: int,
        filters: Sequence[JsonObject],
        sort: BillSort,
    ) -> BillHits:
        response = self._client.search(
            index=read_alias("bill"),
            allow_partial_search_results=False,
            body={
                "from": offset,
                "size": limit,
                "_source": list(fields),
                "track_total_hits": True,
                **self._ordered(query, filters, sort),
            },
        )
        SearchCompletion.model_validate(response.body).require_complete()
        return BillHits.model_validate(response.body["hits"])
