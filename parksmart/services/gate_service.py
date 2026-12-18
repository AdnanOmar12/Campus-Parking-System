"""FR5 and FR3: decide at the gate, log every event, keep the free count correct."""
from __future__ import annotations
import time
from dataclasses import dataclass

from ..models import EntryExitLog, PermitCategory, PermitStatus, ReservationStatus, SpaceType
from ..utils import normalize_plate


@dataclass
class AccessDecision:
    allowed: bool
    reason: str
    plate: str
    gate_id: str
    space_id: str = ""
    elapsed_seconds: float = 0.0


class GateService:
    def __init__(self, db, notifier, clock):
        self._db, self._notifier, self._clock = db, notifier, clock

    def check_access(self, gate_id: str, plate: str) -> AccessDecision:
        """Entry gates admit or deny a car, exit gates free its space."""
        started = time.perf_counter()
        gate = self._db.gates.get(gate_id)
        plate = normalize_plate(plate)
        if gate.direction == "out":
            decision = self._handle_exit(gate, plate)
        else:
            decision = self._handle_entry(gate, plate)
        decision.elapsed_seconds = time.perf_counter() - started
        return decision

    # --- entry ---------------------------------------------------------
    def _handle_entry(self, gate, plate: str) -> AccessDecision:
        lot = self._db.lots.get(gate.lot_id)
        authorised, reason, category = self._authorise(plate)
        space = None
        if authorised:
            reservation = self._db.reservations.find_one(
                lambda r: r.plate == plate and r.lot_id == lot.lot_id
                and r.status == ReservationStatus.ACTIVE)
            if reservation is not None:
                space = lot.space_by_id(reservation.space_id)
                reservation.mark_used()
            else:
                kinds = ((SpaceType.ACCESSIBLE, SpaceType.STANDARD)
                         if category == PermitCategory.DISABILITY else (SpaceType.STANDARD,))
                space = lot.find_free_space(*kinds)
            if space is None:
                authorised, reason = False, "lot full"
        if authorised:
            space.occupy(plate)
            gate.open()
            reason = "allowed"
        else:
            gate.block(reason)
        self._log(plate, gate, "entry", authorised, reason)
        return AccessDecision(authorised, reason, plate, gate.gate_id, space.space_id if authorised else "")

    def _authorise(self, plate: str):
        """Return (allowed, reason, permit category). Checks permit first, then visitor pass."""
        now = self._clock.now()
        permits = sorted(self._db.permits.find(lambda p: p.plate == plate),
                         key=lambda p: p.end_date, reverse=True)
        for permit in permits:
            if permit.is_active(now.date()):
                return True, "", permit.category
        if permits:
            latest = permits[0]
            if latest.status == PermitStatus.ACTIVE:          # Active but past its end date
                return False, "permit expired", None
            return False, f"permit {latest.status.value.lower()}", None
        if self._db.passes.find_one(lambda p: p.plate == plate and p.is_valid(now)):
            return True, "", None
        return False, "not registered", None

    # --- exit ----------------------------------------------------------
    def _handle_exit(self, gate, plate: str) -> AccessDecision:
        lot = self._db.lots.get(gate.lot_id)
        space = lot.space_of_plate(plate)
        if space is not None:
            space.release()
        gate.open()
        self._log(plate, gate, "exit", True, "allowed")
        return AccessDecision(True, "allowed", plate, gate.gate_id, space.space_id if space else "")

    def _log(self, plate, gate, event_type, allowed, reason) -> None:
        self._db.logs.add(EntryExitLog(self._db.next_id("E"), self._clock.now(), plate,
                                       gate.gate_id, gate.lot_id, event_type, allowed, reason))

    def check_plate(self, plate: str) -> dict:
        """Guard tool (UC5 step 1): permit status of a plate."""
        plate = normalize_plate(plate)
        allowed, reason, _ = self._authorise(plate)
        vehicle = self._db.vehicles.find_one(lambda v: v.plate == plate)
        return {"plate": plate, "registered": vehicle is not None,
                "valid_permit_or_pass": allowed, "note": reason or "valid"}
