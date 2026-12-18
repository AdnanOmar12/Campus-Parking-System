"""Users: an abstract User and its specializations (generalization in Section 11)."""
from __future__ import annotations
import hashlib
from abc import ABC, abstractmethod

from .base import Entity
from .enums import Role


def hash_password(user_id: str, password: str) -> str:
    """Prototype-grade hashing (the real system would use the university SSO)."""
    return hashlib.sha256(f"{user_id}:{password}".encode()).hexdigest()


class User(Entity, ABC):
    """Abstraction: every kind of user can log in and says what it may do."""

    ID_FIELD = "user_id"
    FIELDS = {"user_id": "str", "name": "str", "email": "str",
              "role": Role, "password_hash": "str"}

    def __init__(self, user_id: str, name: str, email: str, role: Role, password: str):
        self._user_id = user_id
        self._name = name
        self._email = email
        self._role = role
        self._password_hash = hash_password(user_id, password)

    user_id = property(lambda self: self._user_id)
    name = property(lambda self: self._name)
    email = property(lambda self: self._email)
    role = property(lambda self: self._role)

    def login(self, password: str) -> bool:
        return self._password_hash == hash_password(self._user_id, password)

    def update_contact(self, email: str) -> None:
        self._email = email

    @abstractmethod
    def allowed_actions(self) -> frozenset:
        """Polymorphism: each subclass returns its own set of actions (FR1)."""

    def can(self, action: str) -> bool:
        return action in self.allowed_actions()


class Driver(User):
    """Student or staff driver."""

    FIELDS = {**User.FIELDS, "university_id": "str", "has_disability": "bool"}

    def __init__(self, user_id, name, email, password, university_id="", has_disability=False):
        super().__init__(user_id, name, email, Role.DRIVER, password)
        self._university_id = university_id
        self._has_disability = has_disability

    university_id = property(lambda self: self._university_id)
    has_disability = property(lambda self: self._has_disability)

    def allowed_actions(self) -> frozenset:
        return frozenset({"view_free_spaces", "register_vehicle", "view_my_vehicles",
                          "apply_for_permit", "view_my_permits", "reserve_space",
                          "view_fines", "pay_fine", "appeal_fine"})


class Visitor(User):
    """A visitor who registers with a one-time code and buys a short pass."""

    FIELDS = {**User.FIELDS, "phone": "str"}

    def __init__(self, user_id, name, email, password, phone=""):
        super().__init__(user_id, name, email, Role.VISITOR, password)
        self._phone = phone

    phone = property(lambda self: self._phone)

    def allowed_actions(self) -> frozenset:
        return frozenset({"view_free_spaces", "buy_visitor_pass"})


class SecurityGuard(User):
    FIELDS = {**User.FIELDS, "badge_no": "str"}

    def __init__(self, user_id, name, email, password, badge_no=""):
        super().__init__(user_id, name, email, Role.GUARD, password)
        self._badge_no = badge_no

    badge_no = property(lambda self: self._badge_no)

    def allowed_actions(self) -> frozenset:
        return frozenset({"check_plate", "record_violation"})


class ParkingAdministrator(User):
    """Administrator. The finance officer is the same class with the FINANCE role."""

    FIELDS = {**User.FIELDS, "staff_id": "str"}

    def __init__(self, user_id, name, email, password, staff_id="", role=Role.ADMIN):
        super().__init__(user_id, name, email, role, password)
        self._staff_id = staff_id

    staff_id = property(lambda self: self._staff_id)

    def allowed_actions(self) -> frozenset:
        if self._role == Role.FINANCE:
            return frozenset({"view_reports"})
        return frozenset({"decide_permit", "revoke_permit", "decide_appeal",
                          "set_rates", "view_reports", "run_daily_jobs"})


_USER_CLASSES = {Role.DRIVER: Driver, Role.VISITOR: Visitor, Role.GUARD: SecurityGuard,
                 Role.ADMIN: ParkingAdministrator, Role.FINANCE: ParkingAdministrator}


def user_from_dict(data: dict) -> User:
    """Factory: pick the right subclass from the stored role."""
    return _USER_CLASSES[Role(data["role"])].from_dict(data)
