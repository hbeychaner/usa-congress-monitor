"""Print marks no longer split words, and ordinary words stay as they are."""

import time

import pytest

from cdm.utils.lemmatize import lemmatize_text
from cdm.utils.print_marks import PrintMarks


@pytest.mark.parametrize(
    "text,clean",
    [
        (
            "-T-h-e -C-o-n-g-r-e-s-s -a-s -a \n-`-`-A-c-t -o-f \n-1-9-9-3-'-'-.",
            "The Congress as a \n\"Act of \n1993''.",
        ),
        ("-S-E-C-. -2-. -F-I-N-D-I-N-G-S-. -(-1-) text", "SEC. 2. FINDINGS. (1) text"),
        ("-T-I-T-L-E -I----D-u-t-i-e-s-.----T-h-e", "TITLE I--Duties.--The"),
        ("-l-o-w---i-n-c-o-m-e -s-e-l-f-- -m-e-a-n-s---", "low-income self- means--"),
        ("the ``Small Business Act''", "the \"Small Business Act''"),
        ("long-term H-1B A-10 -5 -a-b -- ------- ___", None),
        ("general.--the act X-Y-Z", None),
        ("", None),
    ],
)
def test_marks_are_removed(text: str, clean: str | None) -> None:
    assert PrintMarks.clean(text) == (text if clean is None else clean)


@pytest.mark.parametrize("end", ["", "x", "xy"])
def test_long_lines_of_hyphens_take_no_time(end: str) -> None:
    text = "-T-h-e " + "-" * 20_000 + end
    started = time.perf_counter()

    PrintMarks.clean(text)

    assert time.perf_counter() - started < 1


def test_struck_text_and_quotes_become_searchable_words() -> None:
    text = "cited as the ``-A-n-t-a-r-c-t-i-c`` law. -S-c-i-e-n-t-i-f-i-c -R-e-s-e-a-r-c-h"

    lemmas = lemmatize_text(text).split()

    assert lemmas[-2:] == ["scientific", "research"]
    assert "`" not in lemmas
