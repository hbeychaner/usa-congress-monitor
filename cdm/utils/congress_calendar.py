"""Which Congress is sitting on a date, and which ones a refresh must cover."""

from __future__ import annotations

from datetime import date, timedelta


class CongressCalendar:
    """Terms of Congress since the 20th Amendment moved their start to January 3."""

    _FIRST_YEAR = 1789
    _START_MONTH = 1
    _START_DAY = 3
    # The outgoing Congress still gains votes, laws and bill updates for weeks,
    # while the files of the incoming one appear gradually.
    TRANSITION = timedelta(days=90)

    @classmethod
    def starts(cls, congress: int, session: int = 1) -> date:
        """First day of a session (1 or 2)."""
        year = cls._FIRST_YEAR + 2 * (congress - 1) + session - 1
        return date(year, cls._START_MONTH, cls._START_DAY)

    @classmethod
    def current(cls, day: date) -> int:
        congress = (day.year - cls._FIRST_YEAR) // 2 + 1
        return congress if day >= cls.starts(congress) else congress - 1

    @classmethod
    def refreshed(cls, day: date) -> list[int]:
        """The current Congress, plus the previous one while its records settle."""
        current = cls.current(day)
        settling = day < cls.starts(current) + cls.TRANSITION
        return [current, current - 1] if settling else [current]

    @classmethod
    def established(cls, day: date) -> int:
        """The newest Congress with enough activity to analyse."""
        return cls.refreshed(day)[-1]

    @classmethod
    def may_be_unpublished(cls, congress: int, session: int, day: date) -> bool:
        """Whether publishers may not have released a session's files yet."""
        return day < cls.starts(congress, session) + cls.TRANSITION
