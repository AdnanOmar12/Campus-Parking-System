"""Vehicles and permits: FR2 (register, apply, approve/reject, reminders) and BR4."""
from __future__ import annotations
import datetime as dt

from ..errors import BusinessRuleError, NotFoundError, ValidationError
from ..models import Permit, PermitCategory, PermitStatus, Role, Vehicle, FineStatus
from ..utils import normalize_plate


class PermitService:
    def __init__(self, db, notifier, clock, rules):
        self._db, self._notifier, self._clock, self._rules = db, notifier, clock, rules

    # --- vehicles ------------------------------------------------------
    def register_vehicle(self, driver, plate: str, make: str, colour: str) -> Vehicle:
        plate = normalize_plate(plate)
        if not plate:
            raise ValidationError("the plate number is required")
        owned = self._db.vehicles.find(lambda v: v.owner_id == driver.user_id)
        if len(owned) >= self._rules.max_vehicles:
            raise BusinessRuleError(f"a driver may register at most {self._rules.max_vehicles} vehicles")
        if self._db.vehicles.find_one(lambda v: v.plate == plate):
            raise ValidationError(f"plate {plate} is already registered")
        vehicle = Vehicle(plate, make, colour, driver.user_id)
        self._db.vehicles.add(vehicle)
        return vehicle

    def vehicles_of(self, driver) -> list:
        return self._db.vehicles.find(lambda v: v.owner_id == driver.user_id)

    # --- permit application and decision -------------------------------
    def apply_for_permit(self, driver, plate: str, category, start_date: dt.date,
                         end_date: dt.date) -> Permit:
        plate = normalize_plate(plate)
        vehicle = self._db.vehicles.find_one(lambda v: v.plate == plate and v.owner_id == driver.user_id)
        if vehicle is None:
            raise ValidationError("register the vehicle first")
        try:
            category = PermitCategory(category)
        except ValueError:
            raise ValidationError("category must be 'standard' or 'disability'") from None
        if category == PermitCategory.DISABILITY and not driver.has_disability:
            raise BusinessRuleError("the disability category is only for drivers with a disability")
        open_states = (PermitStatus.PENDING, PermitStatus.ACTIVE, PermitStatus.SUSPENDED)
        if self._db.permits.find_one(lambda p: p.plate == plate and p.status in open_states):
            raise BusinessRuleError(f"vehicle {plate} already has a permit")
        permit = Permit(self._db.next_id("P"), driver.user_id, plate, category, start_date, end_date)
        self._db.permits.add(permit)
        for admin in self._db.users.find(lambda u: u.role == Role.ADMIN):
            self._notifier.send(admin.user_id, f"New permit request {permit.permit_id} for {plate}")
        return permit

    def decide_permit(self, admin, permit_id: str, approve: bool, comment: str = "") -> Permit:
        permit = self._db.permits.get(permit_id)
        if approve:
            permit.approve(comment)
        else:
            permit.reject(comment)
        self._db.audit(admin.user_id, "approve_permit" if approve else "reject_permit",
                       permit_id, self._clock.now())
        self._notifier.send(permit.owner_id,
                            f"Your permit {permit_id} is now {permit.status.value}. {comment}".strip())
        return permit

    def revoke_permit(self, admin, permit_id: str, reason: str) -> Permit:
        permit = self._db.permits.get(permit_id)
        permit.revoke(reason)
        self._db.audit(admin.user_id, "revoke_permit", permit_id, self._clock.now())
        self._notifier.send(permit.owner_id, f"Your permit {permit_id} was revoked: {reason}")
        return permit

    def permits_of(self, driver) -> list:
        return self._db.permits.find(lambda p: p.owner_id == driver.user_id)

    def find_permit(self, permit_id: str) -> Permit:
        return self._db.permits.get(permit_id)

    # --- scheduled jobs ------------------------------------------------
    def expire_permits(self) -> list:
        today = self._clock.now().date()
        expired = self._db.permits.find(lambda p: p.status == PermitStatus.ACTIVE and p.end_date < today)
        for permit in expired:
            permit.expire()
            self._notifier.send(permit.owner_id, f"Your permit {permit.permit_id} has expired")
        return expired

    def send_expiry_reminders(self) -> list:
        """FR2: one reminder 14 days and one 1 day before the end date."""
        today = self._clock.now().date()
        sent = []
        for permit in self._db.permits.all():
            due = permit.reminder_due(today, self._rules.reminder_days)
            if due is not None:
                self._notifier.send(permit.owner_id,
                                    f"Reminder: permit {permit.permit_id} ends in {due} day(s)")
                permit.mark_reminder_sent(due)
                sent.append((permit, due))
        return sent

    def sync_suspensions(self) -> list:
        """BR4: a permit is Suspended while its owner has an Overdue fine."""
        changed = []
        owners_with_overdue = {f.driver_id for f in
                               self._db.fines.find(lambda f: f.status == FineStatus.OVERDUE)}
        for permit in self._db.permits.all():
            if permit.status == PermitStatus.ACTIVE and permit.owner_id in owners_with_overdue:
                permit.suspend()
                self._notifier.send(permit.owner_id, f"Permit {permit.permit_id} suspended: overdue fine")
                changed.append(permit)
            elif permit.status == PermitStatus.SUSPENDED and permit.owner_id not in owners_with_overdue:
                permit.reactivate()
                self._notifier.send(permit.owner_id, f"Permit {permit.permit_id} is Active again")
                changed.append(permit)
        return changed
