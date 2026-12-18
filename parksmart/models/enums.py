"""Status and type enumerations used by the domain classes (BR1, BR2)."""
from enum import Enum


class Role(Enum):
    DRIVER = "driver"
    VISITOR = "visitor"
    GUARD = "guard"
    ADMIN = "admin"
    FINANCE = "finance"


class PermitStatus(Enum):
    PENDING = "Pending"
    ACTIVE = "Active"
    REJECTED = "Rejected"
    SUSPENDED = "Suspended"
    EXPIRED = "Expired"
    REVOKED = "Revoked"


class PermitCategory(Enum):
    STANDARD = "standard"
    DISABILITY = "disability"


class FineStatus(Enum):
    ISSUED = "Issued"
    UNDER_APPEAL = "Under Appeal"
    OVERDUE = "Overdue"
    PAID = "Paid"
    CANCELLED = "Cancelled"


class AppealStatus(Enum):
    PENDING = "Pending"
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"


class SpaceType(Enum):
    STANDARD = "standard"
    ACCESSIBLE = "accessible"


class SpaceStatus(Enum):
    FREE = "Free"
    RESERVED = "Reserved"
    OCCUPIED = "Occupied"


class ReservationStatus(Enum):
    ACTIVE = "Active"
    USED = "Used"
    RELEASED = "Released"


class PaymentStatus(Enum):
    SUCCESS = "Success"
    FAILED = "Failed"
