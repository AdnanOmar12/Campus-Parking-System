"""View: everything the user sees and types. No business rules live here (MVC)."""
from __future__ import annotations
import dataclasses
import datetime as dt

from ..errors import ParkSmartError
from ..models import Report
from ..models.base import Entity


def _text(s): return s.strip()
def _int(s): return int(s)
def _float(s): return float(s)
def _yes(s): return s.strip().lower() in ("y", "yes", "1", "true")
def _date(s): return dt.date.fromisoformat(s.strip())
def _datetime(s): return dt.datetime.strptime(s.strip(), "%Y-%m-%d %H:%M")


# action -> list of (controller argument, prompt, parser)
ACTION_SPECS = {
    "view_free_spaces": [],
    "view_my_vehicles": [], "view_my_permits": [], "view_fines": [], "run_daily_jobs": [],
    "register_vehicle": [("plate", "Plate", _text), ("make", "Make", _text), ("colour", "Colour", _text)],
    "apply_for_permit": [("plate", "Plate", _text), ("category", "Category (standard/disability)", _text),
                         ("start_date", "Start date (YYYY-MM-DD)", _date), ("end_date", "End date (YYYY-MM-DD)", _date)],
    "reserve_space": [("lot_id", "Lot id (for example L001)", _text),
                      ("start_time", "Start (YYYY-MM-DD HH:MM)", _datetime)],
    "buy_visitor_pass": [("plate", "Plate", _text), ("hours", "Hours (1-168)", _int)],
    "pay_fine": [("fine_id", "Fine id", _text)],
    "appeal_fine": [("fine_id", "Fine id", _text), ("reason", "Reason", _text)],
    "check_plate": [("plate", "Plate", _text)],
    "record_violation": [("plate", "Plate", _text), ("violation_type", "Type (no permit/wrong zone/overstay/blocking)", _text),
                         ("location", "Location", _text), ("photo", "Photo file name", _text)],
    "decide_permit": [("permit_id", "Permit id", _text), ("approve", "Approve? (y/n)", _yes), ("comment", "Comment", _text)],
    "revoke_permit": [("permit_id", "Permit id", _text), ("reason", "Reason", _text)],
    "decide_appeal": [("appeal_id", "Appeal id", _text), ("accept", "Accept? (y/n)", _yes)],
    "set_rates": [("hourly", "Hourly rate", _float), ("daily", "Daily rate", _float)],
    "view_reports": [("report_type", "Type (occupancy/revenue/fines)", _text), ("lot_id", "Lot id", _text),
                     ("from_date", "From (YYYY-MM-DD)", _date), ("to_date", "To (YYYY-MM-DD)", _date)],
}


class ConsoleView:
    def __init__(self, controller):
        self._controller = controller

    # --- rendering ---------------------------------------------------------
    def render(self, result, indent: str = "   ") -> None:
        """Polymorphic printing of whatever the controller returns."""
        if isinstance(result, Report):
            print(f"{indent}{result.title}")
            for key, value in result.rows:
                print(f"{indent}  {key}: {value}")
        elif isinstance(result, Entity):
            data = {k: v for k, v in result.to_dict().items() if k != "password_hash"}
            print(indent + ", ".join(f"{k}={v}" for k, v in data.items() if k != "spaces"))
        elif dataclasses.is_dataclass(result):
            print(indent + ", ".join(f"{k}={v}" for k, v in dataclasses.asdict(result).items()))
        elif isinstance(result, dict):
            print(indent + ", ".join(f"{k}={v}" for k, v in result.items()))
        elif isinstance(result, (list, tuple)):
            if not result:
                print(f"{indent}(nothing to show)")
            for item in result:
                self.render(item, indent)
        else:
            print(f"{indent}{result}")

    # --- interactive session ---------------------------------------------
    def run(self) -> None:
        print("\n=== ParkSmart: Campus Parking Management ===")
        while True:
            if self._controller.current_user is None and not self._login_screen():
                return
            self._menu()

    def _login_screen(self) -> bool:
        print("\n1) Log in   2) Visitor sign-up   3) Gate simulator   0) Quit")
        choice = input("> ").strip()
        try:
            if choice == "1":
                self._controller.login(input("E-mail: ").strip(), input("Password: ").strip())
            elif choice == "2":
                email = input("E-mail: ").strip()
                code = self._controller.request_visitor_code(email, input("Phone: ").strip())
                print(f"   (demo) one-time code sent: {code}")
                self._controller.login_visitor(email, input("Enter code: ").strip())
            elif choice == "3":
                self.render(self._controller.gate_scan(input("Gate id (G001 = Lot A in): ").strip(),
                                                       input("Plate: ").strip()))
            elif choice == "0":
                return False
        except (ParkSmartError, ValueError) as error:
            print(f"   ! {error}")
        return True

    def _menu(self) -> None:
        user = self._controller.current_user
        if user is None:
            return
        actions = self._controller.available_actions()
        print(f"\nLogged in: {user.name} ({user.role.value})")
        for number, action in enumerate(actions, start=1):
            print(f"  {number:2}) {action.replace('_', ' ')}")
        print("   0) Log out")
        choice = input("> ").strip()
        if choice == "0":
            self._controller.logout()
            return
        if not choice.isdigit() or not 1 <= int(choice) <= len(actions):
            print("   ! choose a number from the list")
            return
        self._run_action(actions[int(choice) - 1])

    def _run_action(self, action: str) -> None:
        try:
            kwargs = {name: parse(input(f"   {prompt}: ")) for name, prompt, parse in ACTION_SPECS[action]}
            self.render(getattr(self._controller, action)(**kwargs))
        except (ParkSmartError, ValueError) as error:
            print(f"   ! {error}")
