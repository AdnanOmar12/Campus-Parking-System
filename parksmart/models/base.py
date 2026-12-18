"""Base class that gives every persistent entity generic to_dict / from_dict.

Each subclass lists its stored attributes in FIELDS as  name -> codec.
Attributes are kept private (``_name``) so that other code can only change
them through the methods of the class (encapsulation).
"""
from __future__ import annotations
import datetime as dt
from enum import Enum


def _encode(value, codec):
    if value is None:
        return None
    if codec in ("str", "int", "float", "bool"):
        return value
    if codec in ("dt", "date"):
        return value.isoformat()
    if codec == "strlist":
        return list(value)
    if isinstance(codec, tuple):                      # ("list", EntityClass)
        return [item.to_dict() for item in value]
    if isinstance(codec, type) and issubclass(codec, Enum):
        return value.value
    raise TypeError(f"unknown codec {codec!r}")


def _decode(value, codec):
    if value is None:
        return None
    if codec in ("str", "int", "float", "bool"):
        return value
    if codec == "dt":
        return dt.datetime.fromisoformat(value)
    if codec == "date":
        return dt.date.fromisoformat(value)
    if codec == "strlist":
        return list(value)
    if isinstance(codec, tuple):
        return [codec[1].from_dict(item) for item in value]
    if isinstance(codec, type) and issubclass(codec, Enum):
        return codec(value)
    raise TypeError(f"unknown codec {codec!r}")


class Entity:
    """A record that can be stored in a repository and written to JSON."""

    ID_FIELD = ""
    FIELDS: dict = {}

    @property
    def entity_id(self) -> str:
        return getattr(self, "_" + self.ID_FIELD)

    def to_dict(self) -> dict:
        return {n: _encode(getattr(self, "_" + n), c) for n, c in self.FIELDS.items()}

    @classmethod
    def from_dict(cls, data: dict):
        obj = cls.__new__(cls)
        for name, codec in cls.FIELDS.items():
            setattr(obj, "_" + name, _decode(data.get(name), codec))
        return obj

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.entity_id}>"
