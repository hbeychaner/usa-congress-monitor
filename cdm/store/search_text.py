"""Separates the quoted phrases of a search from its other words."""

from __future__ import annotations

import re
from typing import ClassVar, Self

from pydantic import BaseModel, ConfigDict


class SearchText(BaseModel):
    """What a visitor typed; a quote that is never closed is ordinary text."""

    model_config = ConfigDict(frozen=True)
    _CURLY: ClassVar[dict[int, int]] = str.maketrans("“”„‟", '""""')
    _QUOTED: ClassVar[re.Pattern[str]] = re.compile(r'"([^"]*)"')

    phrases: tuple[str, ...] = ()
    words: str = ""

    @classmethod
    def parse(cls, text: str) -> Self:
        text = text.translate(cls._CURLY)
        phrases = (" ".join(part.split()) for part in cls._QUOTED.findall(text))
        rest = cls._QUOTED.sub(" ", text).replace('"', " ")
        return cls(
            phrases=tuple(phrase for phrase in phrases if phrase),
            words=" ".join(rest.split()),
        )

    @property
    def only_phrase(self) -> str | None:
        """The phrase, when the whole search is one quoted phrase."""
        return self.phrases[0] if len(self.phrases) == 1 and not self.words else None
