"""Composition root: the only place where concrete classes are chosen and wired together."""
from __future__ import annotations
from dataclasses import dataclass

from .clock import Clock
from .config import BusinessRules
from .persistence import Database
from .services import (AuthService, FineService, GateService, InMemoryNotifier, ParkingService,
                       PermitService, ReportService, ReservationService, SimulatedGateway,
                       VisitorPassService)


@dataclass
class AppContext:
    db: Database
    clock: Clock
    notifier: object
    gateway: object
    rules: BusinessRules
    auth: AuthService
    permits: PermitService
    parking: ParkingService
    reservations: ReservationService
    gates: GateService
    passes: VisitorPassService
    fines: FineService
    reports: ReportService


def build_context(db=None, clock=None, notifier=None, gateway=None, rules=None,
                  code_generator=None) -> AppContext:
    """Create every service. Tests pass fakes (FixedClock, in-memory db, declining gateway)."""
    db = db or Database()
    clock = clock or Clock()
    notifier = notifier or InMemoryNotifier()
    gateway = gateway or SimulatedGateway()
    rules = rules or BusinessRules()
    permits = PermitService(db, notifier, clock, rules)
    return AppContext(
        db=db, clock=clock, notifier=notifier, gateway=gateway, rules=rules,
        auth=AuthService(db, notifier, code_generator),
        permits=permits,
        parking=ParkingService(db),
        reservations=ReservationService(db, notifier, clock, rules),
        gates=GateService(db, notifier, clock),
        passes=VisitorPassService(db, notifier, clock, rules, gateway),
        fines=FineService(db, notifier, clock, rules, gateway, permits),
        reports=ReportService(db, clock, gateway),
    )
