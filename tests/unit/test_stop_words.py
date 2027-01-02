"""Topics and word clouds share one stop word list, which search does not use."""

from __future__ import annotations

import pytest
from sklearn.feature_extraction.text import CountVectorizer

from cdm.config.stop_words import StopWordConfig
from cdm.config.topic_analysis import TopicModelerConfig
from cdm.perspectives.lexicon import BoilerplateLexicon
from cdm.perspectives.terms import Tokenizer
from cdm.utils.lemmatize import try_lemmatize_query
from cdm.utils.stop_words import AnalyticsStopWords

TEXT = "subsection shall strike fire system interest relate paragraph"
SUBJECTS = ["fire", "system", "interest"]


def test_word_clouds_drop_drafting_words_and_keep_subjects() -> None:
    assert Tokenizer(BoilerplateLexicon()).content_words(TEXT) == SUBJECTS


def test_topics_drop_drafting_words_and_keep_subjects() -> None:
    config = TopicModelerConfig()
    vectorizer = CountVectorizer(
        stop_words=sorted(AnalyticsStopWords(config.stop_words).words),
        token_pattern=config.alpha_token_pattern,
    )

    vectorizer.fit([TEXT])

    assert sorted(vectorizer.vocabulary_) == sorted(SUBJECTS)


@pytest.mark.parametrize("word", ["the", "act", "subsection", "etc"])
def test_list_joins_general_legislative_and_drafting_words(word: str) -> None:
    assert word in AnalyticsStopWords(StopWordConfig()).words


@pytest.mark.parametrize(
    ("query", "lemmas"),
    [
        ("constitutional amendment", "constitutional amendment"),
        ("Secretary of State", "secretary state"),
        ("public law", "public law"),
        ("fiscal year", "fiscal year"),
    ],
)
def test_search_keeps_legislative_words(query: str, lemmas: str) -> None:
    assert try_lemmatize_query(query) == lemmas
