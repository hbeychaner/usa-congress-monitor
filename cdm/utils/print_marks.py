"""Undoes the print marks in GovInfo's plain text pages that split or hide words."""

from __future__ import annotations

import re

_QUOTES = re.compile(r"`+")
# Struck-out text has a hyphen before every character: "-T-h-e -A-c-t -o-f -1-9-9-3".
_STRUCK_TEXT = re.compile(r"(?<!\S)(?:-[A-Za-z]){3,}(?![A-Za-z])")
_STRUCK_WORD = re.compile(r"(?<!\S)(?:-[^\s-])+(?!\S)")


class PrintMarks:
    """Gives the words as a reader sees them; words without marks stay the same."""

    @classmethod
    def clean(cls, text: str) -> str:
        if _STRUCK_TEXT.search(text):
            text = _STRUCK_WORD.sub(lambda match: match.group()[1::2], text)
        return _QUOTES.sub('"', text)
