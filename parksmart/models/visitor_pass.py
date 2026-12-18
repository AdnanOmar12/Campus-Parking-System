from __future__ import annotations
import datetime as dt
import math

from .base import Entity


class VisitorPass(Entity):
    ID_FIELD = "pass_id"
    FIELDS = {"pass_id": "str", "visitor_id": "str", "plate": "str",
              "valid_from": "dt", "valid_to": "dt", "fee": "float"}

    def __init__(self, pass_id, visitor_id, plate, valid_from: dt.datetime,
                 valid_to: dt.datetime, fee: float):
        self._pass_id = pass_id
        self._visitor_id = visitor_id
        self._plate = plate
        self._valid_from = valid_from
        self._valid_to = valid_to
        self._fee = fee

    pass_id = property(lambda self: self._pass_id)
    visitor_id = property(lambda self: self._visitor_id)
    plate = property(lambda self: self._plate)
    valid_from = property(lambda self: self._valid_from)
    valid_to = property(lambda self: self._valid_to)
    fee = property(lambda self: self._fee)

    @staticmethod
    def calculate_fee(hours: int, hourly_rate: float, daily_rate: float) -> float:
        """Hourly price, but never more than the daily rate per started day (FR6)."""
        return float(min(hours * hourly_rate, math.ceil(hours / 24) * daily_rate))

    def is_valid(self, at: dt.datetime) -> bool:
        return self._valid_from <= at <= self._valid_to
