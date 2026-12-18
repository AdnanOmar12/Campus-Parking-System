"""Unit tests of the domain classes: state machines, encapsulation, serialization."""
import datetime as dt
import unittest

from parksmart.errors import InvalidTransition, ValidationError
from parksmart.models import (Appeal, Driver, Fine, FineStatus, ParkingLot, Permit,
                              PermitCategory, PermitStatus, SpaceType, VisitorPass,
                              Violation, user_from_dict)

D = dt.date(2026, 12, 14)


def new_permit():
    return Permit("P1", "DRV1", "ABC123", PermitCategory.STANDARD, D, D + dt.timedelta(days=30))


class PermitStateMachineTests(unittest.TestCase):
    def test_follows_the_state_diagram(self):
        p = new_permit()
        self.assertEqual(p.status, PermitStatus.PENDING)
        p.approve("ok")
        p.suspend()
        p.reactivate()
        p.revoke("misuse")
        self.assertEqual(p.status, PermitStatus.REVOKED)

    def test_final_states_cannot_change(self):
        p = new_permit()
        p.reject("no space")
        with self.assertRaises(InvalidTransition):
            p.approve()

    def test_pending_permit_cannot_be_suspended(self):
        with self.assertRaises(InvalidTransition):
            new_permit().suspend()

    def test_rejection_needs_a_comment(self):
        with self.assertRaises(ValidationError):
            new_permit().reject("  ")

    def test_reminders_are_sent_once_at_14_and_1_days(self):
        p = new_permit()
        p.approve()
        self.assertIsNone(p.reminder_due(D, (14, 1)))                  # 30 days left
        day14 = D + dt.timedelta(days=16)
        self.assertEqual(p.reminder_due(day14, (14, 1)), 14)
        p.mark_reminder_sent(14)
        self.assertIsNone(p.reminder_due(day14, (14, 1)))              # not twice
        self.assertEqual(p.reminder_due(D + dt.timedelta(days=29), (14, 1)), 1)

    def test_state_is_encapsulated(self):
        with self.assertRaises(AttributeError):
            new_permit().status = PermitStatus.ACTIVE                   # read-only property


class FineStateMachineTests(unittest.TestCase):
    def fine(self):
        return Violation("V1", "GRD1", "ABC123", "wrong zone", "Lot A", "p.jpg",
                         dt.datetime(2026, 12, 14, 9, 0)).create_fine("F1", 50, "DRV1")

    def test_appeal_window_is_14_days(self):
        f = self.fine()
        self.assertTrue(f.can_be_appealed(D + dt.timedelta(days=14)))
        self.assertFalse(f.can_be_appealed(D + dt.timedelta(days=15)))

    def test_rejected_appeal_returns_to_issued_and_cannot_repeat(self):
        f = self.fine()
        f.start_appeal()
        f.reopen()
        self.assertEqual(f.status, FineStatus.ISSUED)
        self.assertFalse(f.can_be_appealed(D))                          # one appeal per fine

    def test_paid_fine_is_final(self):
        f = self.fine()
        f.mark_paid()
        with self.assertRaises(InvalidTransition):
            f.mark_overdue()

    def test_overdue_fine_can_still_be_paid(self):
        f = self.fine()
        f.mark_overdue()
        f.mark_paid()
        self.assertEqual(f.status, FineStatus.PAID)

    def test_appeal_can_only_be_decided_once(self):
        a = Appeal("A1", "F1", "reason", dt.datetime(2026, 12, 14))
        a.accept()
        with self.assertRaises(InvalidTransition):
            a.reject()


class OtherModelTests(unittest.TestCase):
    def test_visitor_fee_is_hourly_but_capped_by_the_daily_rate(self):
        self.assertEqual(VisitorPass.calculate_fee(3, 5, 30), 15)
        self.assertEqual(VisitorPass.calculate_fee(10, 5, 30), 30)       # capped at one day
        self.assertEqual(VisitorPass.calculate_fee(30, 5, 30), 60)       # two started days

    def test_parking_lot_counts_and_composition(self):
        lot = ParkingLot("L1", "Lot", standard=3, accessible=1)
        self.assertEqual((lot.total_spaces, lot.get_free_spaces()), (4, 4))
        lot.find_free_space(SpaceType.STANDARD).reserve()
        self.assertEqual(lot.get_free_spaces(), 3)
        self.assertAlmostEqual(lot.get_occupancy(), 0.25)

    def test_polymorphic_permissions(self):
        driver = Driver("D1", "Sara", "s@x", "pw")
        self.assertTrue(driver.can("apply_for_permit"))
        self.assertFalse(driver.can("decide_permit"))

    def test_entities_survive_a_dictionary_round_trip(self):
        driver = Driver("D1", "Sara", "s@x", "pw", "1001", has_disability=True)
        copy = user_from_dict(driver.to_dict())
        self.assertIsInstance(copy, Driver)
        self.assertTrue(copy.has_disability)
        self.assertTrue(copy.login("pw"))
        lot = ParkingLot("L1", "Lot", 2, 1)
        self.assertEqual(ParkingLot.from_dict(lot.to_dict()).total_spaces, 3)


if __name__ == "__main__":
    unittest.main()
