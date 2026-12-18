# ParkSmart: Campus Car Parking Management System

Phase 3 code prototype (Team 6). It implements the class diagram (Section 11), the use cases
(Section 9) and the functional requirements FR1 to FR8 of Phases 1 and 2. It is written in
plain Python 3 (standard library only), so nothing needs to be installed.

## How to run

```bash
python main.py            # interactive console (demo accounts are printed at the start)
python main.py demo       # scripted walk-through of every feature (nothing to type)
python main.py --fresh    # start again with new data

python -m unittest discover -s tests -t . -v    # automated tests (44 tests)
# or, if pytest is installed:  pytest
```

Demo accounts: `admin@uni.edu / admin123`, `finance@uni.edu / finance123`,
`guard@uni.edu / guard123`, `sara@uni.edu / sara123`, `omar@uni.edu / omar123`
(Omar has a disability). Visitors sign up with an e-mail and a one-time code. The
**Gate simulator** on the login screen plays the gate controller (`G001` = Lot A entry,
`G002` = Lot A exit, `G003`/`G004` = Lot B).

## Project structure (MVC)

```
parksmart/
  models/         Model: domain classes of the class diagram (User, Permit, Fine, ParkingLot ...)
  services/       Model: business logic of the use cases (one service per feature)
  persistence/    Model: repositories and the JSON file store
  controllers/    Controller: ParkSmartController checks the user's role and calls the services
  views/          View: ConsoleView, the only place that prints or reads input
  app.py          Composition root: creates and connects all objects
  seed.py         Demo accounts and parking lots
main.py, demo.py  Entry points
tests/            Acceptance tests (AT1-AT8), model tests, service tests
docs/             Design notes, SOLID refinement, manual test plan
```

## Where each requirement lives

| Requirement | Code |
|---|---|
| FR1 login, roles, visitor one-time code | `services/auth_service.py`, `models/user.py`, `ParkSmartController._require` |
| FR2 vehicles (max 3), permit request, decision, reminders | `services/permit_service.py`, `models/permit.py` |
| FR3 free-space count | `models/parking.py` (`get_free_spaces`), `services/parking_service.py`, `services/gate_service.py` |
| FR4 reservation (7 days, 15-minute release, accessible spaces) | `services/reservation_service.py`, `models/reservation.py` |
| FR5 gate allow or deny, logging | `services/gate_service.py` |
| FR6 visitor pass, fee, payment, receipt | `services/visitor_pass_service.py`, `models/visitor_pass.py`, `models/payment.py` |
| FR7 violation, fine, pay, appeal | `services/fine_service.py`, `models/fine.py` |
| FR8 reports, CSV and PDF export | `services/report_service.py`, `models/report.py` |
| NFR3 audit log, role-based access | `Database.audit`, `ParkSmartController._require` |
| BR1 to BR6 | `models/permit.py` and `models/fine.py` (state machines), `config.py` |

The design notes, the SOLID refinement and the manual test plan are in `docs/`.

## Git

```bash
git init && git add . && git commit -m "ParkSmart Phase 3 prototype"
git branch -M main
git remote add origin <your GitHub repository URL>
git push -u origin main
```
