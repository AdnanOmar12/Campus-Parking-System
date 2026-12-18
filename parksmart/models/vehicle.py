from __future__ import annotations
from .base import Entity
from ..utils import normalize_plate


class Vehicle(Entity):
    ID_FIELD = "plate"
    FIELDS = {"plate": "str", "make": "str", "colour": "str", "owner_id": "str"}

    def __init__(self, plate: str, make: str, colour: str, owner_id: str):
        self._plate = normalize_plate(plate)
        self._make = make
        self._colour = colour
        self._owner_id = owner_id

    plate = property(lambda self: self._plate)
    make = property(lambda self: self._make)
    colour = property(lambda self: self._colour)
    owner_id = property(lambda self: self._owner_id)

    def get_plate(self) -> str:
        return self._plate
