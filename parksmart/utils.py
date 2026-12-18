"""Small helpers shared by several layers."""
from __future__ import annotations


def normalize_plate(plate: str) -> str:
    """'abc 123' -> 'ABC123' so every layer compares plates the same way."""
    return "".join(str(plate).split()).upper()
