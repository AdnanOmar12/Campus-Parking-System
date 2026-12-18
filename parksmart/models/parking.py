"""ParkingLot (composition of ParkingSpace), Gate and EntryExitLog."""
from __future__ import annotations
import datetime as dt

from .base import Entity
from .enums import SpaceStatus, SpaceType
from ..errors import BusinessRuleError


class ParkingSpace(Entity):
    ID_FIELD = "space_id"
    FIELDS = {"space_id": "str", "type": SpaceType, "status": SpaceStatus,
              "occupant_plate": "str"}

    def __init__(self, space_id: str, space_type: SpaceType):
        self._space_id = space_id
        self._type = space_type
        self._status = SpaceStatus.FREE
        self._occupant_plate = ""

    space_id = property(lambda self: self._space_id)
    type = property(lambda self: self._type)
    status = property(lambda self: self._status)
    occupant_plate = property(lambda self: self._occupant_plate)

    def reserve(self) -> None:
        if self._status != SpaceStatus.FREE:
            raise BusinessRuleError(f"space {self._space_id} is not free")
        self._status = SpaceStatus.RESERVED

    def occupy(self, plate: str) -> None:
        if self._status == SpaceStatus.OCCUPIED:
            raise BusinessRuleError(f"space {self._space_id} is already occupied")
        self._status = SpaceStatus.OCCUPIED
        self._occupant_plate = plate

    def release(self) -> None:
        self._status = SpaceStatus.FREE
        self._occupant_plate = ""


class ParkingLot(Entity):
    """A lot owns its spaces; they do not exist without it (composition)."""

    ID_FIELD = "lot_id"
    FIELDS = {"lot_id": "str", "name": "str", "spaces": ("list", ParkingSpace)}

    def __init__(self, lot_id: str, name: str, standard: int, accessible: int = 0):
        self._lot_id = lot_id
        self._name = name
        self._spaces = (
            [ParkingSpace(f"{lot_id}-S{i + 1:03d}", SpaceType.STANDARD) for i in range(standard)]
            + [ParkingSpace(f"{lot_id}-A{i + 1:03d}", SpaceType.ACCESSIBLE) for i in range(accessible)]
        )

    lot_id = property(lambda self: self._lot_id)
    name = property(lambda self: self._name)
    spaces = property(lambda self: tuple(self._spaces))
    total_spaces = property(lambda self: len(self._spaces))

    def get_free_spaces(self, space_type: SpaceType | None = None) -> int:
        return sum(1 for s in self._spaces
                   if s.status == SpaceStatus.FREE and (space_type is None or s.type == space_type))

    def get_occupancy(self) -> float:
        """Share of spaces that are taken (reserved or occupied), 0.0 to 1.0."""
        return 0.0 if not self._spaces else 1 - self.get_free_spaces() / len(self._spaces)

    def find_free_space(self, *space_types: SpaceType) -> ParkingSpace | None:
        for s in self._spaces:
            if s.status == SpaceStatus.FREE and s.type in space_types:
                return s
        return None

    def space_by_id(self, space_id: str) -> ParkingSpace | None:
        return next((s for s in self._spaces if s.space_id == space_id), None)

    def space_of_plate(self, plate: str) -> ParkingSpace | None:
        return next((s for s in self._spaces
                     if s.status == SpaceStatus.OCCUPIED and s.occupant_plate == plate), None)


class Gate(Entity):
    """A barrier. 'in' gates admit cars, 'out' gates let them leave."""

    ID_FIELD = "gate_id"
    FIELDS = {"gate_id": "str", "lot_id": "str", "direction": "str",
              "online": "bool", "last_action": "str"}

    def __init__(self, gate_id: str, lot_id: str, direction: str = "in"):
        self._gate_id = gate_id
        self._lot_id = lot_id
        self._direction = direction
        self._online = True
        self._last_action = "closed"

    gate_id = property(lambda self: self._gate_id)
    lot_id = property(lambda self: self._lot_id)
    direction = property(lambda self: self._direction)
    online = property(lambda self: self._online)
    last_action = property(lambda self: self._last_action)

    def open(self) -> None:
        self._last_action = "open"

    def block(self, reason: str) -> None:
        self._last_action = f"blocked: {reason}"


class EntryExitLog(Entity):
    ID_FIELD = "log_id"
    FIELDS = {"log_id": "str", "timestamp": "dt", "plate": "str", "gate_id": "str",
              "lot_id": "str", "event_type": "str", "allowed": "bool", "reason": "str"}

    def __init__(self, log_id, timestamp: dt.datetime, plate, gate_id, lot_id,
                 event_type, allowed: bool, reason: str):
        self._log_id = log_id
        self._timestamp = timestamp
        self._plate = plate
        self._gate_id = gate_id
        self._lot_id = lot_id
        self._event_type = event_type
        self._allowed = allowed
        self._reason = reason

    timestamp = property(lambda self: self._timestamp)
    plate = property(lambda self: self._plate)
    gate_id = property(lambda self: self._gate_id)
    lot_id = property(lambda self: self._lot_id)
    event_type = property(lambda self: self._event_type)
    allowed = property(lambda self: self._allowed)
    reason = property(lambda self: self._reason)
