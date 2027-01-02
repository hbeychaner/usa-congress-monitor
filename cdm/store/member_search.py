"""Matches a search text with the names, states and parties of members."""

from __future__ import annotations

from collections.abc import Mapping

from cdm.config.member_search import MemberSearchConfig
from cdm.utils.json_types import JsonObject

_QUOTE = '"'
_MARKS = ".,;:()"


class MemberQueryBuilder:
    """Every word must fit the member; one matching word is not enough."""

    def __init__(
        self, state_codes: Mapping[str, str], config: MemberSearchConfig | None = None
    ) -> None:
        self._state_codes = state_codes
        self._config = config or MemberSearchConfig()

    def build(self, text: str) -> JsonObject:
        quoted = len(text) > 2 and text.startswith(_QUOTE) and text.endswith(_QUOTE)
        text = text.strip(_QUOTE).strip() if quoted else text.strip()
        boost = self._config.exact_boost
        choices: list[JsonObject] = [
            {"term": {"bioguide_id": {"value": text.upper(), "boost": boost}}},
            {"match": {"name": {"query": text, "operator": "and", "boost": boost}}},
            self._states([
                name for name, code in self._state_codes.items()
                if text.casefold() in (name.casefold(), code.casefold())
            ]),
        ]
        words = [] if quoted else self._words(text)
        if words:
            choices.append({
                "bool": {
                    "must": [self._word(word) for word in words],
                    # Initials only order members, because many names lack them.
                    "should": [{"match": {"name": text}}],
                }
            })
        if len(words) == 2:
            choices.append(self._surname(words[1]))
        return {"bool": {"should": choices, "minimum_should_match": 1}}

    def _words(self, text: str) -> list[str]:
        """The words that say who is meant: no titles and no initials."""
        words = [word.strip(_MARKS) for word in text.split()]
        return [
            word for word in words
            if len(word) > 1 and word.casefold() not in self._config.titles
        ]

    def _word(self, word: str) -> JsonObject:
        choices: list[JsonObject] = [
            {"match": {"name": {"query": word, "operator": "and", "fuzziness": "AUTO"}}},
            self._states([
                name for name in self._state_codes
                if word.casefold() in name.casefold().split()
            ]),
        ]
        if len(word) >= self._config.party_prefix:
            party: JsonObject = {"value": word, "case_insensitive": True}
            choices.append({"prefix": {"party_name": party}})
        return {"bool": {"should": choices, "minimum_should_match": 1}}

    def _states(self, names: list[str]) -> JsonObject:
        return {"terms": {"state": names, "boost": self._config.state_boost}}

    @staticmethod
    def _surname(word: str) -> JsonObject:
        """Members known by another first name; names are stored surname first."""
        surname: JsonObject = {"span_term": {"name": word.lower()}}
        return {"span_first": {"match": surname, "end": 1}}
