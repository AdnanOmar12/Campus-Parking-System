"""Controller: checks who is allowed to do what, then calls the services (MVC)."""
from __future__ import annotations
import datetime as dt

from ..errors import PermissionDenied


class ParkSmartController:
    def __init__(self, ctx):
        self._ctx = ctx
        self._user = None

    # --- session ------------------------------------------------------
    @property
    def current_user(self):
        return self._user

    def login(self, email: str, password: str):
        self._user = self._ctx.auth.authenticate(email, password)
        return self._user

    def request_visitor_code(self, email: str, phone: str = "") -> str:
        return self._ctx.auth.request_one_time_code(email, phone)

    def login_visitor(self, email: str, code: str):
        self._user = self._ctx.auth.register_visitor(email, code)
        return self._user

    def logout(self) -> None:
        self._user = None

    def available_actions(self) -> list:
        return sorted(self._user.allowed_actions()) if self._user else []

    def _require(self, action: str):
        if self._user is None:
            raise PermissionDenied("please log in first")
        if not self._user.can(action):
            raise PermissionDenied(f"your role may not '{action}'")
        return self._user

    def _save(self) -> None:
        self._ctx.db.save()

    # --- driver / visitor actions --------------------------------------
    def view_free_spaces(self) -> list:
        self._require("view_free_spaces")
        return self._ctx.parking.free_spaces_overview()

    def register_vehicle(self, plate: str, make: str, colour: str):
        user = self._require("register_vehicle")
        result = self._ctx.permits.register_vehicle(user, plate, make, colour)
        self._save()
        return result

    def view_my_vehicles(self) -> list:
        return self._ctx.permits.vehicles_of(self._require("view_my_vehicles"))

    def apply_for_permit(self, plate: str, category: str, start_date: dt.date, end_date: dt.date):
        user = self._require("apply_for_permit")
        result = self._ctx.permits.apply_for_permit(user, plate, category, start_date, end_date)
        self._save()
        return result

    def view_my_permits(self) -> list:
        return self._ctx.permits.permits_of(self._require("view_my_permits"))

    def reserve_space(self, lot_id: str, start_time: dt.datetime):
        user = self._require("reserve_space")
        result = self._ctx.reservations.reserve_space(user, lot_id, start_time)
        self._save()
        return result

    def buy_visitor_pass(self, plate: str, hours: int):
        user = self._require("buy_visitor_pass")
        result = self._ctx.passes.buy_pass(user, plate, hours)
        self._save()
        return result

    def view_fines(self) -> list:
        return self._ctx.fines.fines_of(self._require("view_fines"))

    def pay_fine(self, fine_id: str):
        user = self._require("pay_fine")
        result = self._ctx.fines.pay_fine(user, fine_id)
        self._save()
        return result

    def appeal_fine(self, fine_id: str, reason: str):
        user = self._require("appeal_fine")
        result = self._ctx.fines.appeal_fine(user, fine_id, reason)
        self._save()
        return result

    # --- guard actions --------------------------------------------------
    def check_plate(self, plate: str) -> dict:
        self._require("check_plate")
        return self._ctx.gates.check_plate(plate)

    def record_violation(self, plate: str, violation_type: str, location: str, photo: str):
        user = self._require("record_violation")
        result = self._ctx.fines.record_violation(user, plate, violation_type, location, photo)
        self._save()
        return result

    # --- administrator actions -------------------------------------------
    def decide_permit(self, permit_id: str, approve: bool, comment: str = ""):
        user = self._require("decide_permit")
        result = self._ctx.permits.decide_permit(user, permit_id, approve, comment)
        self._save()
        return result

    def revoke_permit(self, permit_id: str, reason: str):
        user = self._require("revoke_permit")
        result = self._ctx.permits.revoke_permit(user, permit_id, reason)
        self._save()
        return result

    def decide_appeal(self, appeal_id: str, accept: bool):
        user = self._require("decide_appeal")
        result = self._ctx.fines.decide_appeal(user, appeal_id, accept)
        self._save()
        return result

    def set_rates(self, hourly: float, daily: float):
        user = self._require("set_rates")
        self._ctx.db.settings["hourly_rate"] = float(hourly)
        self._ctx.db.settings["daily_rate"] = float(daily)
        self._ctx.db.audit(user.user_id, "set_rates", f"{hourly}/{daily}", self._ctx.clock.now())
        self._save()
        return {"hourly_rate": hourly, "daily_rate": daily}

    def run_daily_jobs(self) -> dict:
        """Expire permits, send reminders, mark overdue fines, release no-shows."""
        self._require("run_daily_jobs")
        c = self._ctx
        result = {"expired": len(c.permits.expire_permits()),
                  "reminders": len(c.permits.send_expiry_reminders()),
                  "overdue_fines": len(c.fines.mark_overdue()),
                  "released_reservations": len(c.reservations.release_no_shows())}
        self._save()
        return result

    def view_reports(self, report_type: str, lot_id: str, from_date: dt.date, to_date: dt.date):
        self._require("view_reports")
        return self._ctx.reports.generate(report_type, lot_id, from_date, to_date)

    # --- external system (no login): the gate controller --------------------
    def gate_scan(self, gate_id: str, plate: str):
        result = self._ctx.gates.check_access(gate_id, plate)
        self._save()
        return result
