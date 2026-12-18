"""Scripted demo: walks through the main use cases with a controllable clock.
Run with  python main.py demo   (nothing is typed, nothing is saved)."""
import datetime as dt
import os
import tempfile

from parksmart.app import build_context
from parksmart.clock import FixedClock
from parksmart.controllers import ParkSmartController
from parksmart.errors import ParkSmartError
from parksmart.seed import seed
from parksmart.services import ConsoleNotifier, SimulatedGateway
from parksmart.views import ConsoleView


def step(title):
    print(f"\n--- {title}")


def attempt(view, call, *args, **kwargs):
    """Run an action and show the result or the business-rule error."""
    try:
        view.render(call(*args, **kwargs))
    except ParkSmartError as error:
        print(f"   ! refused: {error}")


def run_demo() -> None:
    clock = FixedClock(dt.datetime(2026, 12, 14, 9, 0))
    ctx = build_context(clock=clock, notifier=ConsoleNotifier(), gateway=SimulatedGateway())
    seed(ctx)
    c = ParkSmartController(ctx)
    view = ConsoleView(c)
    today = clock.now().date()

    step("FR1/FR2: Sara logs in, registers 3 cars, the 4th is refused")
    c.login("sara@uni.edu", "sara123")
    for plate in ("ABC123", "BBB222", "CCC333", "DDD444"):
        attempt(view, c.register_vehicle, plate, "Toyota", "white")

    step("FR2: Sara applies for a permit, the administrator approves it")
    permit = c.apply_for_permit("ABC123", "standard", today, today + dt.timedelta(days=120))
    view.render(permit)
    c.logout(); c.login("admin@uni.edu", "admin123")
    view.render(c.decide_permit(permit.permit_id, True, "OK"))

    step("FR4: reservation 3 days ahead works, 8 days ahead is refused")
    c.logout(); c.login("sara@uni.edu", "sara123")
    attempt(view, c.reserve_space, "L001", clock.now() + dt.timedelta(days=3))
    attempt(view, c.reserve_space, "L001", clock.now() + dt.timedelta(days=8))

    step("FR5/FR3: gate decisions (valid plate, unknown plate)")
    attempt(view, c.gate_scan, "G001", "abc 123")
    attempt(view, c.gate_scan, "G001", "ZZZ999")
    view.render(c.view_free_spaces())

    step("FR6: a visitor buys a 3-hour pass and drives in")
    c.logout()
    code = c.request_visitor_code("vera@mail.com", "0100")
    c.login_visitor("vera@mail.com", code)
    view.render(c.buy_visitor_pass("VIS 001", 3))
    attempt(view, c.gate_scan, "G001", "VIS001")

    step("FR7: guard records a violation, Sara appeals, admin accepts")
    c.logout(); c.login("guard@uni.edu", "guard123")
    fine = c.record_violation("ABC123", "wrong zone", "Lot A, row 3", "photo1.jpg")
    view.render(fine)
    c.logout(); c.login("sara@uni.edu", "sara123")
    appeal = c.appeal_fine(fine.fine_id, "My car was inside the marked zone")
    c.logout(); c.login("admin@uni.edu", "admin123")
    view.render(c.decide_appeal(appeal.appeal_id, True))

    step("BR3/BR4: a second fine becomes overdue (31 days later) and suspends the permit")
    c.logout(); c.login("guard@uni.edu", "guard123")
    fine2 = c.record_violation("ABC123", "no permit", "Lot A", "photo2.jpg")
    clock.advance(days=31)
    c.logout(); c.login("admin@uni.edu", "admin123")
    view.render(c.run_daily_jobs())
    view.render(ctx.db.permits.get(permit.permit_id))
    attempt(view, c.gate_scan, "G001", "ABC123")
    c.logout(); c.login("sara@uni.edu", "sara123")
    attempt(view, c.pay_fine, fine2.fine_id)
    view.render(ctx.db.permits.get(permit.permit_id))

    step("FR8: finance officer creates a revenue report and exports it")
    c.logout(); c.login("finance@uni.edu", "finance123")
    report = c.view_reports("revenue", "L001", today, today + dt.timedelta(days=40))
    view.render(report)
    folder = tempfile.mkdtemp()
    print("   exported:", report.export_csv(os.path.join(folder, "report.csv")),
          report.export_pdf(os.path.join(folder, "report.pdf")))
    print("\nDemo finished.")
