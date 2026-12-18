"""Business-rule tests of the services (BR1 to BR6, FR2, FR6, FR7)."""
import datetime as dt
import os
import tempfile

from parksmart.app import build_context
from parksmart.errors import BusinessRuleError, PaymentFailed, PermissionDenied, ValidationError
from parksmart.models import FineStatus, PermitStatus
from parksmart.persistence import Database
from parksmart.services import SimulatedGateway
from tests.helpers import SystemTestCase


class PermitRuleTests(SystemTestCase):
    def test_duplicate_plate_is_refused(self):
        self.ctx.permits.register_vehicle(self.sara, "ABC 123", "Kia", "red")
        with self.assertRaises(ValidationError):
            self.ctx.permits.register_vehicle(self.omar, "abc123", "Kia", "red")

    def test_disability_category_needs_a_disability(self):
        self.ctx.permits.register_vehicle(self.sara, "ABC123", "Kia", "red")
        with self.assertRaises(BusinessRuleError):
            self.ctx.permits.apply_for_permit(self.sara, "ABC123", "disability", self.today(),
                                              self.today() + dt.timedelta(days=30))

    def test_second_permit_for_the_same_car_is_refused(self):
        self.active_permit(self.sara, "ABC123")
        with self.assertRaises(BusinessRuleError):
            self.ctx.permits.apply_for_permit(self.sara, "ABC123", "standard", self.today(),
                                              self.today() + dt.timedelta(days=30))

    def test_expiry_reminders_at_14_and_1_days(self):
        self.active_permit(self.sara, "ABC123", days=20)
        self.clock.advance(days=6)                                        # 14 days left
        self.assertEqual(len(self.ctx.permits.send_expiry_reminders()), 1)
        self.assertEqual(len(self.ctx.permits.send_expiry_reminders()), 0)   # not twice
        self.clock.advance(days=13)                                       # 1 day left
        self.assertEqual(len(self.ctx.permits.send_expiry_reminders()), 1)

    def test_expired_permits_are_closed(self):
        permit = self.active_permit(self.sara, "ABC123", days=5)
        self.clock.advance(days=6)
        self.ctx.permits.expire_permits()
        self.assertEqual(permit.status, PermitStatus.EXPIRED)


class FineRuleTests(SystemTestCase):
    def setUp(self):
        super().setUp()
        self.permit = self.active_permit(self.sara, "ABC123")
        self.fine = self.ctx.fines.record_violation(self.guard, "ABC123", "no permit", "Lot A", "p.jpg")

    def test_violation_needs_a_photo_and_a_known_type(self):
        with self.assertRaises(ValidationError):
            self.ctx.fines.record_violation(self.guard, "ABC123", "no permit", "Lot A", "")
        with self.assertRaises(BusinessRuleError):
            self.ctx.fines.record_violation(self.guard, "ABC123", "littering", "Lot A", "p.jpg")

    def test_overdue_fine_suspends_the_permit_and_payment_restores_it(self):
        """BR3 and BR4 together."""
        self.clock.advance(days=31)
        self.ctx.fines.mark_overdue()
        self.assertEqual(self.fine.status, FineStatus.OVERDUE)
        self.assertEqual(self.permit.status, PermitStatus.SUSPENDED)
        self.assertFalse(self.ctx.gates.check_access(self.gate_in, "ABC123").allowed)
        self.ctx.fines.pay_fine(self.sara, self.fine.fine_id)
        self.assertEqual(self.permit.status, PermitStatus.ACTIVE)
        self.assertTrue(self.ctx.gates.check_access(self.gate_in, "ABC123").allowed)

    def test_rejected_appeal_returns_the_fine_to_issued(self):
        """BR6: the driver still owes the fine and can pay it."""
        appeal = self.ctx.fines.appeal_fine(self.sara, self.fine.fine_id, "unfair")
        self.ctx.fines.decide_appeal(self.admin, appeal.appeal_id, accept=False)
        self.assertEqual(self.fine.status, FineStatus.ISSUED)
        with self.assertRaises(BusinessRuleError):                         # only one appeal per fine
            self.ctx.fines.appeal_fine(self.sara, self.fine.fine_id, "again")
        self.ctx.fines.pay_fine(self.sara, self.fine.fine_id)
        self.assertEqual(self.fine.status, FineStatus.PAID)

    def test_a_fine_under_appeal_cannot_be_paid(self):
        self.ctx.fines.appeal_fine(self.sara, self.fine.fine_id, "unfair")
        with self.assertRaises(BusinessRuleError):
            self.ctx.fines.pay_fine(self.sara, self.fine.fine_id)

    def test_nobody_else_can_pay_my_fine(self):
        with self.assertRaises(PermissionDenied):
            self.ctx.fines.pay_fine(self.omar, self.fine.fine_id)

    def test_declined_payment_leaves_the_fine_unchanged(self):
        self.gateway.approve = False
        with self.assertRaises(PaymentFailed):
            self.ctx.fines.pay_fine(self.sara, self.fine.fine_id)
        self.assertEqual(self.fine.status, FineStatus.ISSUED)


class GateAndPassTests(SystemTestCase):
    def test_full_lot_denies_entry_BR5(self):
        self.active_permit(self.sara, "ABC123")
        for space in self.lot.spaces:
            space.reserve()
        decision = self.ctx.gates.check_access(self.gate_in, "ABC123")
        self.assertEqual((decision.allowed, decision.reason), (False, "lot full"))

    def test_exit_frees_the_space(self):
        self.active_permit(self.sara, "ABC123")
        self.ctx.gates.check_access(self.gate_in, "ABC123")
        self.ctx.gates.check_access(self.gate_out, "ABC123")
        self.assertEqual(self.lot.get_free_spaces(), 50)

    def test_declined_visitor_payment_issues_no_pass(self):
        code = self.controller.request_visitor_code("v@mail.com")
        self.controller.login_visitor("v@mail.com", code)
        self.gateway.approve = False
        with self.assertRaises(PaymentFailed):
            self.controller.buy_visitor_pass("VIS001", 3)
        self.assertEqual(self.ctx.db.passes.all(), [])

    def test_pass_length_must_be_1_to_168_hours(self):
        for hours in (0, 169):
            with self.assertRaises(ValidationError):
                self.ctx.passes.quote(hours)

    def test_wrong_one_time_code_is_rejected(self):
        self.controller.request_visitor_code("v@mail.com")
        with self.assertRaises(ValidationError):
            self.controller.login_visitor("v@mail.com", "000000")

    def test_guard_check_plate(self):
        self.active_permit(self.sara, "ABC123")
        self.assertTrue(self.ctx.gates.check_plate("abc 123")["valid_permit_or_pass"])
        self.assertFalse(self.ctx.gates.check_plate("ZZZ999")["registered"])


class PersistenceTests(SystemTestCase):
    def test_data_survives_save_and_load(self):
        """Data management: everything is written to a local JSON file and read back."""
        self.active_permit(self.sara, "ABC123")
        self.ctx.gates.check_access(self.gate_in, "ABC123")
        self.ctx.fines.record_violation(self.guard, "ABC123", "overstay", "Lot A", "p.jpg")
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.json")
            self.ctx.db.path = path
            self.ctx.db.save()
            loaded = Database.load(path)
        self.assertEqual(len(loaded.users.all()), 5)
        self.assertEqual(loaded.permits.get("P001").status, PermitStatus.ACTIVE)
        self.assertEqual(loaded.lots.get("L001").get_free_spaces(), 49)
        self.assertEqual(loaded.fines.get("F001").amount, 30)
        self.assertEqual(loaded.next_id("P"), "P002")                      # counters are kept
        self.assertTrue(loaded.users.get("DRV1").login("pw"))
        # the loaded data can run the system again
        ctx2 = build_context(db=loaded, clock=self.clock, gateway=SimulatedGateway())
        self.assertFalse(ctx2.gates.check_access("G001", "NEW111").allowed)

    def test_audit_log_records_admin_decisions(self):
        self.active_permit(self.sara, "ABC123")
        self.assertEqual(self.ctx.db.audit_log[-1]["action"], "approve_permit")
