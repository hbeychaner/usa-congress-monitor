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
        congress = cls.beginning_by(day.year)
        return congress if day >= cls.starts(congress) else congress - 1

    @classmethod
    def beginning_by(cls, year: int) -> int:
        """The newest Congress that begins in or before a year."""
        return (year - cls._FIRST_YEAR) // 2 + 1

    @classmethod
    def served(cls, start_year: int, end_year: int | None, day: date) -> range:
        """Congresses of a term known by its years only; open terms last until *day*."""
        first = cls.beginning_by(start_year)
        if end_year is None:
            last = cls.current(day)
        else:
            # A term ending in an odd year ended in January, before that Congress began.
            last = cls.beginning_by(end_year - end_year % 2)
        return range(first, max(first, last) + 1)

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
