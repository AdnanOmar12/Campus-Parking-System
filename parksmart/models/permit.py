"""Permit with the state machine of Figure 12 (Permit lifecycle)."""
from __future__ import annotations
import datetime as dt

from .base import Entity
from .enums import PermitCategory, PermitStatus
from ..errors import InvalidTransition, ValidationError

S = PermitStatus
_ALLOWED = {
    S.PENDING: {S.ACTIVE, S.REJECTED},
    S.ACTIVE: {S.SUSPENDED, S.EXPIRED, S.REVOKED},
    S.SUSPENDED: {S.ACTIVE},
    S.REJECTED: set(), S.EXPIRED: set(), S.REVOKED: set(),
}


class Permit(Entity):
    ID_FIELD = "permit_id"
    FIELDS = {"permit_id": "str", "owner_id": "str", "plate": "str",
              "category": PermitCategory, "status": PermitStatus,
              "start_date": "date", "end_date": "date", "comment": "str",
              "last_reminder": "int"}

    def __init__(self, permit_id: str, owner_id: str, plate: str,
                 category: PermitCategory, start_date: dt.date, end_date: dt.date):
        if end_date < start_date:
            raise ValidationError("end date must not be before the start date")
        self._permit_id = permit_id
        self._owner_id = owner_id
        self._plate = plate
        self._category = category
        self._status = S.PENDING
        self._start_date = start_date
        self._end_date = end_date
        self._comment = ""
        self._last_reminder = 0

    permit_id = property(lambda self: self._permit_id)
    owner_id = property(lambda self: self._owner_id)
    plate = property(lambda self: self._plate)
    category = property(lambda self: self._category)
    status = property(lambda self: self._status)
    start_date = property(lambda self: self._start_date)
    end_date = property(lambda self: self._end_date)
    comment = property(lambda self: self._comment)

    def _move_to(self, new: PermitStatus) -> None:
        if new not in _ALLOWED[self._status]:
            raise InvalidTransition(f"permit cannot go from {self._status.value} to {new.value}")
        self._status = new

    # --- transitions of the state diagram -------------------------------
    def approve(self, comment: str = "") -> None:
        self._move_to(S.ACTIVE)
        self._comment = comment

    def reject(self, comment: str) -> None:
        if not comment.strip():
            raise ValidationError("a rejection needs a comment")
        self._move_to(S.REJECTED)
        self._comment = comment

    def suspend(self) -> None:
        self._move_to(S.SUSPENDED)

    def reactivate(self) -> None:
        self._move_to(S.ACTIVE)

    def expire(self) -> None:
        self._move_to(S.EXPIRED)

    def revoke(self, reason: str) -> None:
        self._move_to(S.REVOKED)
        self._comment = reason

    # --- queries ----------------------------------------------------------
    def is_active(self, on: dt.date) -> bool:
        return self._status == S.ACTIVE and self._start_date <= on <= self._end_date

    def days_left(self, today: dt.date) -> int:
        return (self._end_date - today).days

    def reminder_due(self, today: dt.date, offsets: tuple) -> int | None:
        """Return 14 or 1 when a reminder must go out today and was not sent yet."""
        left = self.days_left(today)
        if self._status == S.ACTIVE and left in offsets and self._last_reminder != left:
            return left
        return None

    def mark_reminder_sent(self, days_left: int) -> None:
        self._last_reminder = days_left
