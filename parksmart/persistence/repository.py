"""Repository abstraction (DIP): services depend on this, not on JSON or SQL."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Callable

from ..errors import NotFoundError


class Repository(ABC):
    @abstractmethod
    def add(self, entity) -> None: ...

    @abstractmethod
    def get(self, entity_id: str): ...

    @abstractmethod
    def all(self) -> list: ...

    @abstractmethod
    def remove(self, entity_id: str) -> None: ...

    def find(self, predicate: Callable) -> list:
        return [e for e in self.all() if predicate(e)]

    def find_one(self, predicate: Callable):
        return next((e for e in self.all() if predicate(e)), None)


class InMemoryRepository(Repository):
    def __init__(self, label: str = "record"):
        self._items: dict = {}
        self._label = label

    def add(self, entity) -> None:
        self._items[entity.entity_id] = entity

    def get(self, entity_id: str):
        try:
            return self._items[entity_id]
        except KeyError:
            raise NotFoundError(f"{self._label} '{entity_id}' not found") from None

    def all(self) -> list:
        return list(self._items.values())

    def remove(self, entity_id: str) -> None:
        self._items.pop(entity_id, None)
