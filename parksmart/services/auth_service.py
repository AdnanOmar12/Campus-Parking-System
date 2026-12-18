"""FR1: login with the university account, and visitor sign-up with a one-time code."""
from __future__ import annotations
import random

from ..errors import PermissionDenied, ValidationError
from ..models import Visitor
from .notifier import Notifier


class AuthService:
    def __init__(self, db, notifier: Notifier, code_generator=None):
        self._db = db
        self._notifier = notifier
        self._new_code = code_generator or (lambda: f"{random.randint(0, 999999):06d}")
        self._pending: dict = {}          # contact -> one-time code

    def authenticate(self, email: str, password: str):
        user = self._db.users.find_one(lambda u: u.email.lower() == email.strip().lower())
        if user is None or not user.login(password):
            raise PermissionDenied("wrong e-mail or password")
        return user

    def request_one_time_code(self, email: str, phone: str = "") -> str:
        if "@" not in email and not phone:
            raise ValidationError("enter an e-mail address or a phone number")
        code = self._new_code()
        self._pending[email or phone] = (code, phone)
        self._notifier.send(email or phone, f"Your ParkSmart one-time code is {code}")
        return code

    def register_visitor(self, email: str, code: str):
        """Create (or find) the visitor account once the right code is entered."""
        stored = self._pending.get(email)
        if stored is None or stored[0] != code:
            raise ValidationError("wrong or expired one-time code")
        del self._pending[email]
        existing = self._db.users.find_one(lambda u: u.email.lower() == email.lower())
        if existing is not None:
            return existing
        visitor = Visitor(self._db.next_id("V"), "Visitor", email, password=code, phone=stored[1])
        self._db.users.add(visitor)
        return visitor
