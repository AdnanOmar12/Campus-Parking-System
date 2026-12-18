"""Clock abstraction so that time can be controlled in tests and demos (DIP)."""
from __future__ import annotations
import datetime as dt


class Clock:
    """Real system clock."""

    def now(self) -> dt.datetime:
        return dt.datetime.now().replace(microsecond=0)


class FixedClock(Clock):
    """A clock that only moves when told to."""

    def __init__(self, start: dt.datetime):
        self._now = start

    def now(self) -> dt.datetime:
        return self._now

    def set(self, value: dt.datetime) -> None:
        self._now = value

    def advance(self, **kwargs) -> None:
        self._now += dt.timedelta(**kwargs)
