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
