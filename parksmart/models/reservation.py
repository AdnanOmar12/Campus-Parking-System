from __future__ import annotations
import datetime as dt

from .base import Entity
from .enums import ReservationStatus
from ..errors import InvalidTransition


class Reservation(Entity):
    ID_FIELD = "reservation_id"
    FIELDS = {"reservation_id": "str", "driver_id": "str", "plate": "str",
              "lot_id": "str", "space_id": "str", "start_time": "dt",
              "status": ReservationStatus}

    def __init__(self, reservation_id, driver_id, plate, lot_id, space_id, start_time: dt.datetime):
        self._reservation_id = reservation_id
        self._driver_id = driver_id
        self._plate = plate
        self._lot_id = lot_id
        self._space_id = space_id
        self._start_time = start_time
        self._status = ReservationStatus.ACTIVE      # confirm(): created as Active

    reservation_id = property(lambda self: self._reservation_id)
    driver_id = property(lambda self: self._driver_id)
    plate = property(lambda self: self._plate)
    lot_id = property(lambda self: self._lot_id)
    space_id = property(lambda self: self._space_id)
    start_time = property(lambda self: self._start_time)
    status = property(lambda self: self._status)

    def mark_used(self) -> None:
        if self._status != ReservationStatus.ACTIVE:
            raise InvalidTransition("only an Active reservation can be used")
        self._status = ReservationStatus.USED

    def release_if_no_show(self, now: dt.datetime, grace_minutes: int) -> bool:
        """FR4: release the space when the car is more than grace_minutes late."""
        if self._status == ReservationStatus.ACTIVE and \
                now > self._start_time + dt.timedelta(minutes=grace_minutes):
            self._status = ReservationStatus.RELEASED
            return True
        return False
