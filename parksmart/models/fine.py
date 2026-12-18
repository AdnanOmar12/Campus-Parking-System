"""Violation, Fine (state machine of Figure 13) and Appeal."""
from __future__ import annotations
import datetime as dt

from .base import Entity
from .enums import AppealStatus, FineStatus
from ..errors import InvalidTransition

F = FineStatus
_ALLOWED = {
    F.ISSUED: {F.PAID, F.UNDER_APPEAL, F.OVERDUE},
    F.UNDER_APPEAL: {F.CANCELLED, F.ISSUED},
    F.OVERDUE: {F.PAID},
    F.PAID: set(), F.CANCELLED: set(),
}


class Fine(Entity):
    ID_FIELD = "fine_id"
    FIELDS = {"fine_id": "str", "violation_id": "str", "driver_id": "str",
              "amount": "float", "status": FineStatus, "issued_date": "date",
              "appealed": "bool"}

    def __init__(self, fine_id, violation_id, driver_id, amount, issued_date: dt.date):
        self._fine_id = fine_id
        self._violation_id = violation_id
        self._driver_id = driver_id
        self._amount = float(amount)
        self._status = F.ISSUED
        self._issued_date = issued_date
        self._appealed = False                # one appeal per fine

    fine_id = property(lambda self: self._fine_id)
    violation_id = property(lambda self: self._violation_id)
    driver_id = property(lambda self: self._driver_id)
    amount = property(lambda self: self._amount)
    status = property(lambda self: self._status)
    issued_date = property(lambda self: self._issued_date)
    appealed = property(lambda self: self._appealed)

    def _move_to(self, new: FineStatus) -> None:
        if new not in _ALLOWED[self._status]:
            raise InvalidTransition(f"fine cannot go from {self._status.value} to {new.value}")
        self._status = new

    def age_in_days(self, today: dt.date) -> int:
        return (today - self._issued_date).days

    def can_be_appealed(self, today: dt.date, appeal_days: int = 14) -> bool:
        return (self._status == F.ISSUED and not self._appealed
                and self.age_in_days(today) <= appeal_days)

    def start_appeal(self) -> None:
        self._move_to(F.UNDER_APPEAL)
        self._appealed = True

    def cancel(self) -> None:
        self._move_to(F.CANCELLED)

    def reopen(self) -> None:
        """A rejected appeal returns the fine to Issued (BR6)."""
        self._move_to(F.ISSUED)

    def mark_paid(self) -> None:
        self._move_to(F.PAID)

    def mark_overdue(self) -> None:
        self._move_to(F.OVERDUE)


class Violation(Entity):
    ID_FIELD = "violation_id"
    FIELDS = {"violation_id": "str", "guard_id": "str", "plate": "str", "type": "str",
              "location": "str", "photo": "str", "time": "dt"}

    def __init__(self, violation_id, guard_id, plate, vtype, location, photo, time: dt.datetime):
        self._violation_id = violation_id
        self._guard_id = guard_id
        self._plate = plate
        self._type = vtype
        self._location = location
        self._photo = photo
        self._time = time

    violation_id = property(lambda self: self._violation_id)
    guard_id = property(lambda self: self._guard_id)
    plate = property(lambda self: self._plate)
    type = property(lambda self: self._type)
    location = property(lambda self: self._location)
    photo = property(lambda self: self._photo)
    time = property(lambda self: self._time)

    def create_fine(self, fine_id: str, amount: float, driver_id: str) -> Fine:
        return Fine(fine_id, self._violation_id, driver_id, amount, self._time.date())


class Appeal(Entity):
    ID_FIELD = "appeal_id"
    FIELDS = {"appeal_id": "str", "fine_id": "str", "reason": "str",
              "submitted_at": "dt", "status": AppealStatus}

    def __init__(self, appeal_id, fine_id, reason, submitted_at: dt.datetime):
        self._appeal_id = appeal_id
        self._fine_id = fine_id
        self._reason = reason
        self._submitted_at = submitted_at
        self._status = AppealStatus.PENDING

    appeal_id = property(lambda self: self._appeal_id)
    fine_id = property(lambda self: self._fine_id)
    reason = property(lambda self: self._reason)
    submitted_at = property(lambda self: self._submitted_at)
    status = property(lambda self: self._status)

    def accept(self) -> None:
        self._decide(AppealStatus.ACCEPTED)

    def reject(self) -> None:
        self._decide(AppealStatus.REJECTED)

    def _decide(self, new: AppealStatus) -> None:
        if self._status != AppealStatus.PENDING:
            raise InvalidTransition("this appeal was already decided")
        self._status = new
