"""Notification abstraction: e-mail, SMS or in-app all look the same to the services."""
from __future__ import annotations
from abc import ABC, abstractmethod


class Notifier(ABC):
    @abstractmethod
    def send(self, user_id: str, message: str) -> None: ...


class InMemoryNotifier(Notifier):
    """Keeps every message so that tests and the demo can read them."""

    def __init__(self):
        self.messages: list = []

    def send(self, user_id: str, message: str) -> None:
        self.messages.append((user_id, message))

    def for_user(self, user_id: str) -> list:
        return [m for u, m in self.messages if u == user_id]


class ConsoleNotifier(InMemoryNotifier):
    def send(self, user_id: str, message: str) -> None:
        super().send(user_id, message)
        print(f"   [notification to {user_id}] {message}")
