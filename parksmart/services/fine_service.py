"""FR7: violations, fines, payment, appeals and overdue handling."""
from __future__ import annotations

from ..errors import BusinessRuleError, PaymentFailed, PermissionDenied, ValidationError
from ..models import Appeal, FineStatus, Payment, Violation
from ..utils import normalize_plate


class FineService:
    def __init__(self, db, notifier, clock, rules, gateway, permit_service):
        self._db, self._notifier, self._clock = db, notifier, clock
        self._rules, self._gateway, self._permits = rules, gateway, permit_service

    def record_violation(self, guard, plate: str, violation_type: str, location: str, photo: str):
        plate = normalize_plate(plate)
        if not (plate and violation_type and location):
            raise ValidationError("plate, type and location are required")
        if not photo:
            raise ValidationError("a photo is required as evidence")
        amount = self._db.settings["fine_table"].get(violation_type)
        if amount is None:
            raise BusinessRuleError(f"no fine amount is defined for '{violation_type}'")
        now = self._clock.now()
        violation = Violation(self._db.next_id("VI"), guard.user_id, plate, violation_type,
                              location, photo, now)
        vehicle = self._db.vehicles.find_one(lambda v: v.plate == plate)
        owner_id = vehicle.owner_id if vehicle else ""
        fine = violation.create_fine(self._db.next_id("F"), amount, owner_id)
        self._db.violations.add(violation)
        self._db.fines.add(fine)
        self._db.audit(guard.user_id, "create_fine", fine.fine_id, now)
        if owner_id:
            self._notifier.send(owner_id, f"New fine {fine.fine_id}: {amount:.2f} for {violation_type}")
        return fine

    def fines_of(self, driver) -> list:
        return self._db.fines.find(lambda f: f.driver_id == driver.user_id)

    def pay_fine(self, driver, fine_id: str):
        fine = self._own_fine(driver, fine_id)
        if fine.status not in (FineStatus.ISSUED, FineStatus.OVERDUE):
            raise BusinessRuleError(f"a fine that is {fine.status.value} cannot be paid now")
        payment = Payment(self._db.next_id("PAY"), driver.user_id, fine.amount,
                          f"fine {fine_id}", self._clock.now())
        ok = payment.process(self._gateway)
        self._db.payments.add(payment)
        if not ok:
            raise PaymentFailed("payment failed; the fine is unchanged")
        fine.mark_paid()
        self._db.audit(driver.user_id, "pay_fine", fine_id, self._clock.now())
        self._notifier.send(driver.user_id, payment.receipt_text())
        self._permits.sync_suspensions()          # BR4: Suspended -> Active
        return fine, payment

    def appeal_fine(self, driver, fine_id: str, reason: str) -> Appeal:
        fine = self._own_fine(driver, fine_id)
        now = self._clock.now()
        if not reason.strip():
            raise ValidationError("a reason is required")
        if fine.appealed:
            raise BusinessRuleError("this fine was already appealed once")
        if not fine.can_be_appealed(now.date(), self._rules.appeal_days):
            raise BusinessRuleError(f"appeals are only possible within {self._rules.appeal_days} days")
        fine.start_appeal()
        appeal = Appeal(self._db.next_id("AP"), fine_id, reason, now)
        self._db.appeals.add(appeal)
        for admin in self._db.users.find(lambda u: u.can("decide_appeal")):
            self._notifier.send(admin.user_id, f"New appeal {appeal.appeal_id} for fine {fine_id}")
        return appeal

    def decide_appeal(self, admin, appeal_id: str, accept: bool):
        appeal = self._db.appeals.get(appeal_id)
        fine = self._db.fines.get(appeal.fine_id)
        if accept:
            appeal.accept()
            fine.cancel()
        else:
            appeal.reject()
            fine.reopen()
        self._db.audit(admin.user_id, "accept_appeal" if accept else "reject_appeal",
                       appeal_id, self._clock.now())
        self._notifier.send(fine.driver_id, f"Appeal {appeal_id} was {appeal.status.value}; fine is {fine.status.value}")
        return appeal

    def mark_overdue(self) -> list:
        """BR3: an Issued fine becomes Overdue after 30 days; this can suspend the permit."""
        today = self._clock.now().date()
        late = self._db.fines.find(lambda f: f.status == FineStatus.ISSUED
                                   and f.age_in_days(today) > self._rules.overdue_days)
        for fine in late:
            fine.mark_overdue()
            if fine.driver_id:
                self._notifier.send(fine.driver_id, f"Fine {fine.fine_id} is overdue")
        self._permits.sync_suspensions()
        return late

    def _own_fine(self, driver, fine_id: str):
        fine = self._db.fines.get(fine_id)
        if fine.driver_id != driver.user_id:
            raise PermissionDenied("this is not your fine")
        return fine
