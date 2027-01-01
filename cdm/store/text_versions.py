"""How far along a bill was when a version of its text was printed."""

from __future__ import annotations

import re
from typing import ClassVar, Self

from pydantic import BaseModel, ConfigDict


class TextVersionOrder:
    """Orders GovInfo version codes, so that the latest full text is kept."""

    # Stored with each bill; changing a number would misjudge text already indexed.
    INTRODUCED: ClassVar[int] = 0
    COMMITTEE: ClassVar[int] = 1
    PASSED: ClassVar[int] = 2
    ENROLLED: ClassVar[int] = 3

    # Within a stage, later codes win. Engrossed amendments may be only part of a bill,
    # so the complete engrossed bill comes after them.
    _STAGES: ClassVar[tuple[tuple[int, tuple[str, ...]], ...]] = (
        (INTRODUCED, ("ih", "is")),
        (
            COMMITTEE,
            (
                "rih", "ris", "rch", "rcs", "rth", "rts", "hdh", "hds", "cdh", "cds",
                "pch", "pcs", "rds", "rhuc", "rh", "rs",
            ),
        ),
        (
            PASSED,
            (
                "lth", "lts", "iph", "ips", "fph", "fps", "as", "ash", "eas", "eah",
                "pp", "rdh", "rfh", "rfs", "cph", "cps", "ath", "ats", "eh", "es",
            ),
        ),
        (ENROLLED, ("enr",)),
    )
    _POSITIONS: ClassVar[dict[str, tuple[int, int]]] = {
        code: (stage, position)
        for stage, codes in _STAGES
        for position, code in enumerate(codes)
    }
    _CODE: ClassVar[re.Pattern[str]] = re.compile(r"([a-z]+)(\d*)")

    @classmethod
    def key(cls, code: str) -> tuple[int, int, int]:
        """Stage, place within the stage, and reprint number."""
        match = cls._CODE.fullmatch(code.lower())
        if match is None or match[1] not in cls._POSITIONS:
            return cls.INTRODUCED, -1, 0
        stage, position = cls._POSITIONS[match[1]]
        return stage, position, int(match[2] or 0)

    @classmethod
    def rank(cls, code: str) -> int:
        return cls.key(code)[0]

    @classmethod
    def is_known(cls, code: str) -> bool:
        return cls.key(code)[1] >= 0


class PrintedVersion(BaseModel):
    """The version that a printed bill names in its own heading."""

    model_config = ConfigDict(frozen=True)

    # For example "[H.R. 1 Introduced in House (IH)]".
    _HEADING: ClassVar[re.Pattern[str]] = re.compile(
        r"^\[[HS][^\]\n]*\(([A-Z]+\d*)\)\]", re.MULTILINE
    )
    _HEADING_WITHIN: ClassVar[int] = 2000

    full_text_version_code: str
    full_text_version_rank: int

    @classmethod
    def read(cls, text: str) -> Self | None:
        heading = cls._HEADING.search(text[: cls._HEADING_WITHIN])
        code = heading[1].lower() if heading else ""
        if not TextVersionOrder.is_known(code):
            return None
        return cls(
            full_text_version_code=code,
            full_text_version_rank=TextVersionOrder.rank(code),
        )
