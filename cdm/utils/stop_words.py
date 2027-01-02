"""The one stop word list for topics and word clouds."""

from __future__ import annotations

from spacy.lang.en.stop_words import STOP_WORDS as SPACY_STOP_WORDS

from cdm.config.stop_words import StopWordConfig


class AnalyticsStopWords:
    """Our legislative and drafting words together with spaCy's defaults."""

    def __init__(self, config: StopWordConfig) -> None:
        self.words: frozenset[str] = (
            config.legislative | config.drafting | frozenset(SPACY_STOP_WORDS)
        )
