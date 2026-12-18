"""Payment gateway abstraction (external system). Card data never reaches ParkSmart (C4)."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class GatewayResult:
    success: bool
    reference: str


class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, amount: float, reference: str) -> GatewayResult: ...

    @abstractmethod
    def lookup(self, gateway_ref: str) -> float | None:
        """Amount the gateway recorded for a reference (used to reconcile reports)."""


class SimulatedGateway(PaymentGateway):
    """Stand-in for the real gateway. Set approve=False to simulate a declined card."""

    def __init__(self, approve: bool = True):
        self.approve = approve
        self._charges: dict = {}

    def charge(self, amount: float, reference: str) -> GatewayResult:
        if not self.approve:
            return GatewayResult(False, "")
        ref = f"GW-{len(self._charges) + 1:04d}"
        self._charges[ref] = amount
        return GatewayResult(True, ref)

    def lookup(self, gateway_ref: str) -> float | None:
        return self._charges.get(gateway_ref)
