"""Business rules in one place (decisions BR1 to BR6 and the numbers of Section 7)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class BusinessRules:
    max_vehicles: int = 3                 # FR2
    max_reservation_days: int = 7         # FR4
    reservation_grace_minutes: int = 15   # FR4
    appeal_days: int = 14                 # FR7
    overdue_days: int = 30                # BR3
    reminder_days: tuple = (14, 1)        # FR2
    min_pass_hours: int = 1               # FR6
    max_pass_hours: int = 168             # FR6 (7 days)
