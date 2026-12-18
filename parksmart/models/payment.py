from __future__ import annotations
import datetime as dt

from .base import Entity
from .enums import PaymentStatus


class Payment(Entity):
    """Stores only amount, status and gateway reference (never card data, C4)."""

    ID_FIELD = "payment_id"
    FIELDS = {"payment_id": "str", "payer_id": "str", "amount": "float",
              "status": PaymentStatus, "gateway_ref": "str",
              "purpose": "str", "timestamp": "dt"}

    def __init__(self, payment_id, payer_id, amount, purpose, timestamp: dt.datetime):
        self._payment_id = payment_id
        self._payer_id = payer_id
        self._amount = float(amount)
        self._status = PaymentStatus.FAILED
        self._gateway_ref = ""
        self._purpose = purpose
        self._timestamp = timestamp

    payment_id = property(lambda self: self._payment_id)
    payer_id = property(lambda self: self._payer_id)
    amount = property(lambda self: self._amount)
    status = property(lambda self: self._status)
    gateway_ref = property(lambda self: self._gateway_ref)
    purpose = property(lambda self: self._purpose)
    timestamp = property(lambda self: self._timestamp)

    def process(self, gateway) -> bool:
        """Ask the payment gateway (any PaymentGateway) to charge the amount."""
        result = gateway.charge(self._amount, self._payment_id)
        self._gateway_ref = result.reference
        self._status = PaymentStatus.SUCCESS if result.success else PaymentStatus.FAILED
        return result.success

    def receipt_text(self) -> str:
        return f"Receipt {self._payment_id}: {self._amount:.2f} paid for {self._purpose} (ref {self._gateway_ref})"
