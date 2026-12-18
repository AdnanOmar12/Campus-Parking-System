"""Lots, spaces and gates; free-space overview (FR3)."""
from __future__ import annotations

from ..models import Gate, ParkingLot, SpaceType


class ParkingService:
    def __init__(self, db):
        self._db = db

    def create_lot(self, name: str, standard: int, accessible: int = 0) -> ParkingLot:
        lot = ParkingLot(self._db.next_id("L"), name, standard, accessible)
        self._db.lots.add(lot)
        self._db.gates.add(Gate(self._db.next_id("G"), lot.lot_id, "in"))
        self._db.gates.add(Gate(self._db.next_id("G"), lot.lot_id, "out"))
        return lot

    def free_spaces_overview(self) -> list:
        """One row per lot: free and total spaces, as shown to drivers and visitors."""
        return [{"lot_id": lot.lot_id, "lot": lot.name, "free": lot.get_free_spaces(),
                 "total": lot.total_spaces,
                 "accessible_free": lot.get_free_spaces(SpaceType.ACCESSIBLE),
                 "occupancy_percent": round(lot.get_occupancy() * 100, 1)}
                for lot in self._db.lots.all()]
