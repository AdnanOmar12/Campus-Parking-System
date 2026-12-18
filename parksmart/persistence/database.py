"""The data layer: repositories + settings, saved as one local JSON file (Section 3 of Phase 3)."""
from __future__ import annotations
import json
import os

from .repository import InMemoryRepository
from ..models import (Appeal, EntryExitLog, Fine, Gate, ParkingLot, Payment, Permit,
                      Reservation, Vehicle, VisitorPass, Violation, user_from_dict)

_DEFAULT_SETTINGS = {
    "hourly_rate": 5.0,
    "daily_rate": 30.0,
    "fine_table": {"no permit": 100.0, "wrong zone": 50.0, "overstay": 30.0,
                   "blocking": 40.0, "accessible space misuse": 150.0},
}

# collection name -> function that rebuilds one entity from a dict
_FACTORIES = {
    "users": user_from_dict, "vehicles": Vehicle.from_dict, "permits": Permit.from_dict,
    "passes": VisitorPass.from_dict, "payments": Payment.from_dict, "lots": ParkingLot.from_dict,
    "gates": Gate.from_dict, "logs": EntryExitLog.from_dict,
    "reservations": Reservation.from_dict, "violations": Violation.from_dict,
    "fines": Fine.from_dict, "appeals": Appeal.from_dict,
}


class Database:
    """Holds one repository per entity type. Pass a path to persist to JSON."""

    def __init__(self, path: str | None = None):
        self.path = path
        for name in _FACTORIES:
            setattr(self, name, InMemoryRepository(name[:-1]))
        self.settings = json.loads(json.dumps(_DEFAULT_SETTINGS))
        self.counters: dict = {}
        self.audit_log: list = []

    def next_id(self, prefix: str) -> str:
        self.counters[prefix] = self.counters.get(prefix, 0) + 1
        return f"{prefix}{self.counters[prefix]:03d}"

    def audit(self, actor_id: str, action: str, target: str, when) -> None:
        """NFR3: every permit, payment, fine and rate change is logged."""
        self.audit_log.append({"when": when.isoformat(), "actor": actor_id,
                               "action": action, "target": target})

    # --- persistence -----------------------------------------------------
    def save(self) -> None:
        if not self.path:
            return
        data = {name: [e.to_dict() for e in getattr(self, name).all()] for name in _FACTORIES}
        data.update(settings=self.settings, counters=self.counters, audit_log=self.audit_log)
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, path: str) -> "Database":
        db = cls(path)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for name, factory in _FACTORIES.items():
            for item in data.get(name, []):
                getattr(db, name).add(factory(item))
        db.settings = data.get("settings", db.settings)
        db.counters = data.get("counters", {})
        db.audit_log = data.get("audit_log", [])
        return db

    @classmethod
    def open(cls, path: str) -> "Database":
        """Load the file if it exists, otherwise start empty."""
        return cls.load(path) if os.path.exists(path) else cls(path)
