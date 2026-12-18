"""FR4: reserve a space up to 7 days ahead; release it after a no-show."""
from __future__ import annotations
import datetime as dt

from ..errors import BusinessRuleError, NoSpaceAvailable, ValidationError
from ..models import PermitCategory, Reservation, ReservationStatus, SpaceType


class ReservationService:
    def __init__(self, db, notifier, clock, rules):
        self._db, self._notifier, self._clock, self._rules = db, notifier, clock, rules

    def reserve_space(self, driver, lot_id: str, start_time: dt.datetime) -> Reservation:
        now = self._clock.now()
        if start_time < now:
            raise ValidationError("the start time is in the past")
        if start_time > now + dt.timedelta(days=self._rules.max_reservation_days):
            raise BusinessRuleError(f"a space can only be reserved {self._rules.max_reservation_days} days ahead")
        permit = self._db.permits.find_one(lambda p: p.owner_id == driver.user_id and p.is_active(now.date()))
        if permit is None:
            raise BusinessRuleError("an Active permit is needed to reserve a space")
        lot = self._db.lots.get(lot_id)
        # Accessible spaces are offered only to the disability category (FR4).
        wanted = ((SpaceType.ACCESSIBLE, SpaceType.STANDARD)
                  if permit.category == PermitCategory.DISABILITY else (SpaceType.STANDARD,))
        space = lot.find_free_space(*wanted)
        if space is None:
            raise NoSpaceAvailable(f"no free space in {lot.name}; try another lot or time")
        space.reserve()
        reservation = Reservation(self._db.next_id("R"), driver.user_id, permit.plate,
                                  lot_id, space.space_id, start_time)
        self._db.reservations.add(reservation)
        self._notifier.send(driver.user_id,
                            f"Reservation {reservation.reservation_id} confirmed in {lot.name}")
        return reservation

    def release_no_shows(self) -> list:
        """Free every space whose car is more than 15 minutes late."""
        now = self._clock.now()
        released = []
        for res in self._db.reservations.find(lambda r: r.status == ReservationStatus.ACTIVE):
            if res.release_if_no_show(now, self._rules.reservation_grace_minutes):
                lot = self._db.lots.get(res.lot_id)
                lot.space_by_id(res.space_id).release()
                self._notifier.send(res.driver_id, f"Reservation {res.reservation_id} was released (no-show)")
                released.append(res)
        return released
