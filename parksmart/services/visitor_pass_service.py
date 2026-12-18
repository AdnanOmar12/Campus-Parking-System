"""FR6: sell a visitor pass from 1 hour to 7 days."""
from __future__ import annotations
import datetime as dt

from ..errors import PaymentFailed, ValidationError
from ..models import Payment, VisitorPass
from ..utils import normalize_plate


class VisitorPassService:
    def __init__(self, db, notifier, clock, rules, gateway):
        self._db, self._notifier, self._clock = db, notifier, clock
        self._rules, self._gateway = rules, gateway

    def quote(self, hours: int) -> float:
        self._check_hours(hours)
        s = self._db.settings
        return VisitorPass.calculate_fee(hours, s["hourly_rate"], s["daily_rate"])

    def buy_pass(self, visitor, plate: str, hours: int):
        plate = normalize_plate(plate)
        if not plate:
            raise ValidationError("the plate number is required")
        fee = self.quote(hours)
        now = self._clock.now()
        payment = Payment(self._db.next_id("PAY"), visitor.user_id, fee, f"visitor pass for {plate}", now)
        ok = payment.process(self._gateway)
        self._db.payments.add(payment)
        if not ok:
            raise PaymentFailed("payment failed; no pass was issued")
        visitor_pass = VisitorPass(self._db.next_id("VP"), visitor.user_id, plate,
                                   now, now + dt.timedelta(hours=hours), fee)
        self._db.passes.add(visitor_pass)
        self._notifier.send(visitor.user_id, payment.receipt_text())
        return visitor_pass, payment

    def _check_hours(self, hours) -> None:
        if not isinstance(hours, int) or not (self._rules.min_pass_hours <= hours <= self._rules.max_pass_hours):
            raise ValidationError(
                f"a pass lasts {self._rules.min_pass_hours} to {self._rules.max_pass_hours} hours")
