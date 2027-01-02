from datetime import date

import pytest

from cdm.utils.congress_calendar import CongressCalendar


@pytest.mark.parametrize(
    ("day", "current", "refreshed", "established"),
    [
        (date(2026, 12, 27), 119, [119], 119),
        (date(2027, 1, 2), 119, [119], 119),
        (date(2027, 1, 3), 120, [120, 119], 119),
        (date(2027, 4, 2), 120, [120, 119], 119),
        (date(2027, 4, 3), 120, [120], 120),
        (date(2028, 1, 3), 120, [120], 120),
    ],
)
def test_the_previous_congress_is_followed_until_its_records_settle(
    day: date, current: int, refreshed: list[int], established: int
) -> None:
    assert CongressCalendar.current(day) == current
    assert CongressCalendar.refreshed(day) == refreshed
    assert CongressCalendar.established(day) == established


@pytest.mark.parametrize(
    ("congress", "session", "day", "expected"),
    [
        (120, 1, date(2027, 1, 20), True),
        (120, 1, date(2027, 6, 1), False),
        (119, 1, date(2027, 1, 20), False),
        # The second session's files cannot exist during the first one.
        (120, 2, date(2027, 6, 1), True),
        (120, 2, date(2028, 6, 1), False),
    ],
)
def test_files_are_only_excused_around_the_start_of_a_session(
    congress: int, session: int, day: date, expected: bool
) -> None:
    assert CongressCalendar.may_be_unpublished(congress, session, day) is expected


@pytest.mark.parametrize(
    ("start", "end", "day", "expected"),
    [
        (2007, 2025, date(2027, 1, 2), range(110, 119)),
        (2023, 2024, date(2027, 1, 2), range(118, 119)),
        # An appointment that ended in the January it began.
        (2025, 2025, date(2027, 1, 2), range(119, 120)),
        (2025, None, date(2027, 1, 2), range(119, 120)),
        (2025, None, date(2027, 1, 3), range(119, 121)),
        (2025, None, date(2028, 1, 1), range(119, 121)),
    ],
)
def test_a_term_ending_in_january_does_not_reach_the_next_congress(
    start: int, end: int | None, day: date, expected: range
) -> None:
    assert CongressCalendar.served(start, end, day) == expected
