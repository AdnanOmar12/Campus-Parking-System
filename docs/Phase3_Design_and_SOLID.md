# Phase 3: Refined Design (SOLID, MVC, OO principles)

## 1. What was refined from Phase 2

In the Phase 2 class diagram the actor classes (Driver, SecurityGuard, ParkingAdministrator)
carried the business operations (`applyForPermit`, `recordViolation`, `decidePermit` ...).
That would put login, permits, fines, reservations and reports into a few big classes.
For Phase 3 the behaviour was split by responsibility:

| Phase 2 operation | Phase 3 location | Reason |
|---|---|---|
| `Driver.registerVehicle / applyForPermit` | `PermitService` | permits are one responsibility (SRP) |
| `Driver.reserveSpace`, `Reservation.confirm` | `ReservationService` (a new reservation starts Active) | |
| `Driver.payFine / appealFine`, `ParkingAdministrator.decideAppeal` | `FineService` | |
| `ParkingAdministrator.decidePermit / revokePermit` | `PermitService.decide_permit / revoke_permit` | |
| `ParkingAdministrator.setRate` | `ParkSmartController.set_rates` (settings in `Database`) | |
| `Gate.checkAccess` | `GateService.check_access` (`Gate.open / block` stay in `Gate`) | the decision needs permits, passes, reservations |
| `Visitor.buyVisitorPass`, `VisitorPass.calculateFee` | `VisitorPassService.buy_pass`, `VisitorPass.calculate_fee` | |
| `Report.generate` | `ReportService.generate` (`export_csv / export_pdf` stay in `Report`) | |
| `Payment.sendReceipt` | `Payment.receipt_text` + `Notifier` | notification is a separate concern |
| `Permit.sendExpiryReminder` | `Permit.reminder_due` + `PermitService.send_expiry_reminders` | |
| `User.login / logout` | `User.login`, `ParkSmartController.logout` | |

The actor classes keep what belongs to them: identity, credentials and `allowed_actions()`.
The state rules stay inside the entities: `Permit` and `Fine` only accept the transitions of
the state diagrams (Figures 12 and 13) and raise `InvalidTransition` otherwise.

All 18 classes of the class diagram exist in `parksmart/models/`. Added for the prototype:
`Database`/`Repository` (storage), `Clock`, `Notifier`, `PaymentGateway` (external systems),
and the services.

## 2. MVC

| Part | Classes | Rule |
|---|---|---|
| Model | `models/*`, `services/*`, `persistence/*` | all business rules and data |
| View | `views/console_view.py` | only prints and reads input; contains no rule |
| Controller | `controllers/controller.py` | checks the logged-in user's role (`User.can`), calls services, saves |

Flow of one request: the view reads input, calls a controller method, the controller checks
the permission, a service applies the rules on model objects, and the view prints the result.
A new view (web page, mobile app) could replace `ConsoleView` without touching the rest.

## 3. SOLID

| Principle | How it is applied |
|---|---|
| **S**ingle responsibility | One service per feature (permits, reservations, gate, passes, fines, reports). A view only displays. A controller only authorizes and delegates. Rules such as 3 cars or 14 days live in `config.BusinessRules`. |
| **O**pen / closed | A new role is a new `User` subclass with its own `allowed_actions()`. A new report type is a new `_xxx_rows` method. Rules change in `BusinessRules` without editing services. |
| **L**iskov substitution | Any `User` subclass can be used where `User` is expected (login, `can`, serialization). Any `PaymentGateway`, `Notifier` or `Repository` can replace another without the services noticing (`SimulatedGateway` in tests and demo). |
| **I**nterface segregation | Small interfaces: `Notifier.send`, `PaymentGateway.charge / lookup`, `Repository` (add, get, all, remove). No class is forced to implement methods it does not use. |
| **D**ependency inversion | Services receive their collaborators (database, notifier, gateway, clock, rules) through the constructor. They depend on the abstractions (`PaymentGateway`, `Notifier`, `Clock`), and `app.build_context` is the only place that picks concrete classes. This is why the tests can fix the time and decline payments. |

## 4. OO principles in the code

| Principle | Example |
|---|---|
| **Encapsulation** | Attributes are private (`_status`) and exposed through read-only properties. A permit changes only through `approve()`, `suspend()`, `revoke()` ... , which check the state diagram. Test: `test_state_is_encapsulated`. |
| **Inheritance** | `Driver`, `Visitor`, `SecurityGuard`, `ParkingAdministrator` extend the abstract `User`. All entities extend `Entity`. |
| **Polymorphism** | `allowed_actions()` differs per user class (the finance officer is a `ParkingAdministrator` with a smaller set). `PaymentGateway.charge()`, `Notifier.send()` and `ConsoleView.render()` behave according to the object they receive. |
| **Abstraction** | Abstract classes `User`, `PaymentGateway`, `Notifier`, `Repository` hide how login, payment, messages and storage really work. |

## 5. Data management

`Database` keeps one repository per entity type and saves everything (including settings,
id counters and the audit log) to `data/parksmart.json` after each change made through the
controller. `Entity.to_dict / from_dict` convert objects, enums and dates generically, and
`ParkingLot` stores its spaces inside itself (composition). Test: `PersistenceTests`.

## 6. Known limits of the prototype (to mention in the discussion)

- Console interface only; the real system is a web and mobile app (C1).
- Passwords use a plain SHA-256 hash; the real system uses the university SSO.
- The payment gateway, notifications and gate hardware are simulated.
- A reserved space is blocked from the moment of booking, not only around the start time.
- The daily jobs (expire permits, reminders, overdue fines, no-show release) run when an
  administrator starts them; a real system would schedule them.
- Response times (NFR1) are measured only for the gate decision (`elapsed_seconds`); there is
  no load test.
