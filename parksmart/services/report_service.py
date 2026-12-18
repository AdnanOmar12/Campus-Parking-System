"""FR8: occupancy, revenue and fine reports that can be reconciled with the gateway."""
from __future__ import annotations
import datetime as dt

from ..errors import ValidationError
from ..models import FineStatus, PaymentStatus, Report

REPORT_TYPES = ("occupancy", "revenue", "fines")


class ReportService:
    def __init__(self, db, clock, gateway):
        self._db, self._clock, self._gateway = db, clock, gateway

    def generate(self, report_type: str, lot_id: str, from_date: dt.date, to_date: dt.date) -> Report:
        if report_type not in REPORT_TYPES:
            raise ValidationError(f"report type must be one of {', '.join(REPORT_TYPES)}")
        lot = self._db.lots.get(lot_id)
        build = getattr(self, f"_{report_type}_rows")
        rows = build(lot, from_date, to_date)
        title = f"{report_type.title()} report - {lot.name} - {from_date} to {to_date}"
        return Report(self._db.next_id("RP"), report_type, title, rows)

    def _in_range(self, when, from_date, to_date) -> bool:
        return from_date <= when.date() <= to_date

    def _occupancy_rows(self, lot, from_date, to_date):
        entries = self._db.logs.find(lambda e: e.lot_id == lot.lot_id and e.event_type == "entry"
                                     and e.allowed and self._in_range(e.timestamp, from_date, to_date))
        denied = self._db.logs.find(lambda e: e.lot_id == lot.lot_id and e.event_type == "entry"
                                    and not e.allowed and self._in_range(e.timestamp, from_date, to_date))
        return [("Lot", lot.name), ("Total spaces", lot.total_spaces),
                ("Free spaces now", lot.get_free_spaces()),
                ("Occupancy now (%)", round(lot.get_occupancy() * 100, 1)),
                ("Entries allowed", len(entries)), ("Entries denied", len(denied))]

    def _revenue_rows(self, lot, from_date, to_date):
        paid = self._db.payments.find(lambda p: p.status == PaymentStatus.SUCCESS
                                      and self._in_range(p.timestamp, from_date, to_date))
        database_total = round(sum(p.amount for p in paid), 2)
        gateway_total = round(sum(self._gateway.lookup(p.gateway_ref) or 0.0 for p in paid), 2)
        return [("Payments", len(paid)), ("Revenue (database)", database_total),
                ("Revenue (gateway)", gateway_total),
                ("Totals match", database_total == gateway_total)]

    def _fines_rows(self, lot, from_date, to_date):
        fines = self._db.fines.find(lambda f: from_date <= f.issued_date <= to_date)
        rows = [("Fines issued", len(fines)), ("Total amount", round(sum(f.amount for f in fines), 2))]
        rows += [(f"Status {s.value}", sum(1 for f in fines if f.status == s)) for s in FineStatus]
        return rows
