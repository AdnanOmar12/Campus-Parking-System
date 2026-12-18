"""Shared test setup: an in-memory system with a clock we control."""
import datetime as dt
import unittest

from parksmart.app import build_context
from parksmart.clock import FixedClock
from parksmart.controllers import ParkSmartController
from parksmart.models import Driver, ParkingAdministrator, Role, SecurityGuard
from parksmart.services import InMemoryNotifier, SimulatedGateway

START = dt.datetime(2026, 12, 14, 9, 0)


class SystemTestCase(unittest.TestCase):
    """Builds a fresh system for every test: one admin, one guard, one finance officer,
    two drivers (Sara standard, Omar disability) and Lot A with 50 spaces."""

    def setUp(self):
        self.clock = FixedClock(START)
        self.notifier = InMemoryNotifier()
        self.gateway = SimulatedGateway()
        self.ctx = build_context(clock=self.clock, notifier=self.notifier, gateway=self.gateway,
                                 code_generator=lambda: "123456")
        db = self.ctx.db
        self.admin = ParkingAdministrator("ADM1", "Alex", "admin@uni.edu", "pw", "S1")
        self.finance = ParkingAdministrator("FIN1", "Fatma", "fin@uni.edu", "pw", "S2", role=Role.FINANCE)
        self.guard = SecurityGuard("GRD1", "Gamal", "guard@uni.edu", "pw", "B1")
        self.sara = Driver("DRV1", "Sara", "sara@uni.edu", "pw", "1001")
        self.omar = Driver("DRV2", "Omar", "omar@uni.edu", "pw", "1002", has_disability=True)
        for user in (self.admin, self.finance, self.guard, self.sara, self.omar):
            db.users.add(user)
        self.lot = self.ctx.parking.create_lot("Lot A", standard=45, accessible=5)
        self.gate_in = "G001"
        self.gate_out = "G002"
        self.controller = ParkSmartController(self.ctx)

    # --- small helpers used by many tests ----------------------------------
    def today(self):
        return self.clock.now().date()

    def active_permit(self, driver, plate, category="standard", days=100):
        """Register a car and get an Active permit (as the admin would approve it)."""
        self.ctx.permits.register_vehicle(driver, plate, "Toyota", "white")
        permit = self.ctx.permits.apply_for_permit(
            driver, plate, category, self.today(), self.today() + dt.timedelta(days=days))
        self.ctx.permits.decide_permit(self.admin, permit.permit_id, True, "OK")
        return permit
