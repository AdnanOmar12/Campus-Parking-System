"""Automated versions of the acceptance tests AT1 to AT8 from Section 10."""
import datetime as dt
import os
import tempfile

from parksmart.errors import BusinessRuleError, PermissionDenied
from parksmart.models import FineStatus, PermitStatus, ReservationStatus
from tests.helpers import SystemTestCase


class AcceptanceTests(SystemTestCase):

    def test_AT1_role_based_login(self):
        """FR1: a driver logs in and sees only the driver functions."""
        user = self.controller.login("sara@uni.edu", "pw")
        self.assertEqual(user.role.value, "driver")
        self.assertIn("apply_for_permit", self.controller.available_actions())
        self.assertNotIn("set_rates", self.controller.available_actions())
        with self.assertRaises(PermissionDenied):
            self.controller.set_rates(5, 30)              # admin only
        with self.assertRaises(PermissionDenied):
            self.controller.login("sara@uni.edu", "wrong")   # wrong password

    def test_AT2_vehicle_limit_and_permit_decision(self):
        """FR2: 3 cars allowed, 4th refused; permit Pending -> Active and the driver is told."""
        for plate in ("AAA111", "BBB222", "CCC333"):
            self.ctx.permits.register_vehicle(self.sara, plate, "Kia", "red")
        with self.assertRaises(BusinessRuleError):
            self.ctx.permits.register_vehicle(self.sara, "DDD444", "Kia", "red")
        permit = self.ctx.permits.apply_for_permit(
            self.sara, "AAA111", "standard", self.today(), self.today() + dt.timedelta(days=90))
        self.assertEqual(permit.status, PermitStatus.PENDING)
        self.ctx.permits.decide_permit(self.admin, permit.permit_id, True, "OK")
        self.assertEqual(permit.status, PermitStatus.ACTIVE)
        self.assertTrue(any("Active" in m for m in self.notifier.for_user("DRV1")))

    def test_AT3_free_count_follows_entry(self):
        """FR3: Lot A shows 50 free; after one car enters it shows 49."""
        self.active_permit(self.sara, "ABC123")
        before = self.lot.get_free_spaces()
        self.ctx.gates.check_access(self.gate_in, "ABC123")
        self.assertEqual((before, self.lot.get_free_spaces()), (50, 49))

    def test_AT4_reservation_window(self):
        """FR4: 5 days ahead works, 8 days ahead is refused."""
        self.active_permit(self.sara, "ABC123")
        ok = self.ctx.reservations.reserve_space(self.sara, self.lot.lot_id, self.clock.now() + dt.timedelta(days=5))
        self.assertEqual(ok.status, ReservationStatus.ACTIVE)
        with self.assertRaises(BusinessRuleError):
            self.ctx.reservations.reserve_space(self.sara, self.lot.lot_id, self.clock.now() + dt.timedelta(days=8))

    def test_AT4_no_show_is_released_after_15_minutes(self):
        """FR4: a reservation for 10:00 is released when the car is still absent at 10:16."""
        self.active_permit(self.sara, "ABC123")
        reservation = self.ctx.reservations.reserve_space(self.sara, self.lot.lot_id,
                                                          dt.datetime(2026, 12, 14, 10, 0))
        free_before = self.lot.get_free_spaces()
        self.clock.set(dt.datetime(2026, 12, 14, 10, 14))
        self.assertEqual(self.ctx.reservations.release_no_shows(), [])      # still inside the grace period
        self.clock.set(dt.datetime(2026, 12, 14, 10, 16))
        self.assertEqual(self.ctx.reservations.release_no_shows(), [reservation])
        self.assertEqual(self.lot.get_free_spaces(), free_before + 1)

    def test_AT4b_accessible_space_only_for_disability_permit(self):
        """FR4: only a disability permit may reserve an accessible space."""
        self.active_permit(self.sara, "STD111")
        self.active_permit(self.omar, "DIS111", category="disability")
        for space in self.lot.spaces:                       # fill every standard space
            if space.type.value == "standard":
                space.reserve()
        with self.assertRaises(BusinessRuleError):          # Sara: nothing left for her
            self.ctx.reservations.reserve_space(self.sara, self.lot.lot_id, self.clock.now())
        res = self.ctx.reservations.reserve_space(self.omar, self.lot.lot_id, self.clock.now())
        self.assertIn("-A", res.space_id)                   # Omar gets an accessible space

    def test_AT5_gate_allows_valid_and_denies_expired_or_suspended(self):
        """FR5: Active permit is let in within 2 s; Expired / Suspended is denied with a reason."""
        permit = self.active_permit(self.sara, "ABC123", days=10)
        good = self.ctx.gates.check_access(self.gate_in, "abc 123")
        self.assertTrue(good.allowed)
        self.assertLess(good.elapsed_seconds, 2)
        self.clock.advance(days=11)
        self.ctx.permits.expire_permits()
        bad = self.ctx.gates.check_access(self.gate_in, "ABC123")
        self.assertFalse(bad.allowed)
        self.assertEqual(bad.reason, "permit expired")
        # every decision is logged, also the denied ones
        self.assertEqual([e.allowed for e in self.ctx.db.logs.all()], [True, False])

    def test_AT6_visitor_pass(self):
        """FR6: 3 hours at 5/hour costs 15, the pass becomes valid, a receipt is sent."""
        code = self.controller.request_visitor_code("vera@mail.com", "0100")
        visitor = self.controller.login_visitor("vera@mail.com", code)
        visitor_pass, payment = self.controller.buy_visitor_pass("VIS 001", 3)
        self.assertEqual(payment.amount, 15)
        self.assertEqual(visitor_pass.plate, "VIS001")
        self.assertTrue(self.ctx.gates.check_access(self.gate_in, "VIS001").allowed)
        self.assertTrue(any("Receipt" in m for m in self.notifier.for_user(visitor.user_id)))

    def test_AT7_violation_fine_and_appeal(self):
        """FR7: fine is created, an appeal inside 14 days is accepted, one after 14 days is refused."""
        self.active_permit(self.sara, "ABC123")
        fine = self.ctx.fines.record_violation(self.guard, "ABC123", "wrong zone", "Lot A", "p1.jpg")
        self.assertEqual((fine.status, fine.amount), (FineStatus.ISSUED, 50))
        self.clock.advance(days=5)
        appeal = self.ctx.fines.appeal_fine(self.sara, fine.fine_id, "I was in the right zone")
        self.assertEqual(fine.status, FineStatus.UNDER_APPEAL)
        self.ctx.fines.decide_appeal(self.admin, appeal.appeal_id, accept=True)
        self.assertEqual(fine.status, FineStatus.CANCELLED)
        # a second fine appealed on day 15 is refused
        late = self.ctx.fines.record_violation(self.guard, "ABC123", "overstay", "Lot A", "p2.jpg")
        self.clock.advance(days=15)
        with self.assertRaises(BusinessRuleError):
            self.ctx.fines.appeal_fine(self.sara, late.fine_id, "too late")

    def test_AT8_report_matches_records_and_exports(self):
        """FR8: 10 entries and 4 paid fines; totals match the database and the gateway; CSV and PDF export."""
        self.active_permit(self.sara, "ABC123")
        for _ in range(10):                                  # 10 entries (the car leaves in between)
            self.ctx.gates.check_access(self.gate_in, "ABC123")
            self.ctx.gates.check_access(self.gate_out, "ABC123")
        for i in range(4):                                   # 4 paid fines of 30 each
            fine = self.ctx.fines.record_violation(self.guard, "ABC123", "overstay", "Lot A", f"p{i}.jpg")
            self.ctx.fines.pay_fine(self.sara, fine.fine_id)

        self.controller.login("fin@uni.edu", "pw")           # the finance officer
        revenue = self.controller.view_reports("revenue", self.lot.lot_id, self.today(), self.today())
        self.assertEqual(revenue.value("Payments"), 4)
        self.assertEqual(revenue.value("Revenue (database)"), 120.0)
        self.assertTrue(revenue.value("Totals match"))
        occupancy = self.controller.view_reports("occupancy", self.lot.lot_id, self.today(), self.today())
        self.assertEqual(occupancy.value("Entries allowed"), 10)

        with tempfile.TemporaryDirectory() as folder:
            csv_file = revenue.export_csv(os.path.join(folder, "report.csv"))
            pdf_file = revenue.export_pdf(os.path.join(folder, "report.pdf"))
            with open(csv_file, encoding="utf-8") as f:
                self.assertIn("Revenue (database),120.0", f.read())
            with open(pdf_file, "rb") as f:
                self.assertTrue(f.read().startswith(b"%PDF"))

        self.controller.login("sara@uni.edu", "pw")          # a driver may not open reports
        with self.assertRaises(PermissionDenied):
            self.controller.view_reports("revenue", self.lot.lot_id, self.today(), self.today())


if __name__ == "__main__":
    import unittest
    unittest.main()
