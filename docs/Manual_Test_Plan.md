# Manual Test Plan

Run `python main.py --fresh` (or `python main.py demo` for the automatic version of most steps).
Fill the **Result** column while testing (Pass / Fail and the date). Demo accounts are listed in
the README. `G001` is the entry gate and `G002` the exit gate of Lot A (`L001`).

| ID | Req. | Steps | Expected result | Result |
|---|---|---|---|---|
| MT1 | FR1 | Log in as sara@uni.edu with the right password; then with a wrong one | First login shows the driver menu only; the second shows an error | |
| MT2 | FR1 | Log in as sara and look for "set rates" | The option is not in her menu | |
| MT3 | FR1 | Choose "Visitor sign-up", enter an e-mail, then a wrong code, then the right code | Wrong code refused; right code logs in a visitor | |
| MT4 | FR2 | As sara, register 3 cars (ABC123, BBB222, CCC333), then a 4th | 4th car is refused with the limit message | |
| MT5 | FR2 | Register ABC123 again as omar | Refused: plate already registered | |
| MT6 | FR2 | As sara, apply for a standard permit for ABC123 (today to +90 days); log in as admin and approve it | Status is Pending, then Active; sara has a notification | |
| MT7 | FR2 | As sara, apply for the "disability" category | Refused (sara has no disability) | |
| MT8 | FR2 | As admin, reject a Pending permit with an empty comment | Refused: a comment is needed | |
| MT9 | FR3 | As sara, view free spaces; scan ABC123 at G001; view free spaces again | Lot A free count goes down by 1 | |
| MT10 | FR4 | As sara (Active permit), reserve Lot A for tomorrow 10:00; then for 8 days ahead | First is confirmed; second is refused | |
| MT11 | FR4 | As omar (disability permit), reserve a space | An accessible space (id with "-A") is given | |
| MT12 | FR5 | Scan ABC123 at G001 (valid), then ZZZ999 | Allowed and logged; denied with "not registered" | |
| MT13 | FR5 | Scan ABC123 at G002 (exit) | Space is freed; free count goes up by 1 | |
| MT14 | FR6 | As a visitor, buy a pass for VIS001 for 3 hours | Fee 15.00, receipt shown, VIS001 is allowed at G001 | |
| MT15 | FR6 | As a visitor, buy a pass for 0 hours and 169 hours | Both refused | |
| MT16 | FR7 | As guard, record "wrong zone" for ABC123 with a photo name | Fine of 50 appears for sara | |
| MT17 | FR7 | As guard, record a violation with an empty photo | Refused: photo needed | |
| MT18 | FR7 | As sara, appeal the fine; as admin, accept the appeal | Fine becomes Under Appeal, then Cancelled | |
| MT19 | FR7 | As sara, pay a new fine | Fine becomes Paid; receipt shown | |
| MT20 | BR3/BR4 | As admin, set the date 31 days later (demo mode) and run daily jobs | Fine Overdue and permit Suspended; gate denies the car; paying the fine makes the permit Active again | |
| MT21 | FR8 | As finance officer, create a revenue report and look at "Totals match" | True; as sara, the same action is refused | |
| MT22 | FR8 | Export the report to CSV and PDF (demo mode) | Both files open and show the same numbers | |
| MT23 | Data | Register a car, quit, start again without `--fresh` | The car is still there | |

Automated tests that cover the same behaviour: `tests/test_acceptance.py` (AT1 to AT8),
`tests/test_models.py`, `tests/test_services.py`.
