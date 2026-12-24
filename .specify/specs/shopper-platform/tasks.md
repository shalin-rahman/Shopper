# Shopper Platform Tasks

> **Pick work from the [master plan](../../../docs/superpowers/plans/2026-11-13-master-plan.md).** This file holds only the status of each requirement and what is open. Finished items, evidence and older handoff notes: [history](../../../docs/archive/2026-12-24-tasks-history.md) (search it, do not read it whole). When a session is done, remove its open item here and replace the latest run below; its evidence goes to the [finished sessions](../../../docs/superpowers/plans/2026-11-13-master-plan-done.md).

## Requirements
- [ ] REQ-BR-001 — Tenant model and routing (evidence: unit tests; live wildcard DNS check X4)
- [x] REQ-BR-002 — Tenant isolation and access control (RLS and tenant-key integration tests)
- [x] REQ-BR-003 — Product catalog management
- [x] REQ-BR-004 — Sales and invoice lifecycle
- [x] REQ-BR-005 — Inventory control and stock movement
- [x] REQ-BR-006 — Offline POS sync and offline punch (device check of the app: X7)
- [ ] REQ-BR-007 — Payments and gateways (X1 provider contracts, X4 live gateway payment)
- [x] REQ-BR-008 — Reporting and compliance (`test_reports_and_admin.py`)
- [x] REQ-BR-009 — Public storefront and marketplace (`test_public_and_lifecycle.py`)
- [x] REQ-BR-010 — Admin and platform controls (`test_reports_and_admin.py`)
- [ ] REQ-NFR-001 — Security by default (stays open until the live deploy checks, X4)
- [x] REQ-NFR-002 — Auditability (audit triggers; platform status change checked on PostgreSQL)

## Open (session IDs of the master plan)
- [ ] Implement Rocket gateway initiation and verification; it is currently declared in the API enum but returns 501. → master plan X1 (blocked on provider contracts).
- [ ] Other records (customers, suppliers, staff, branches, sales, purchases, expenses, till): sessions R1 to R8 in the master plan (written 2026-12-24, to be done before the pilot; R6 is V2).
- [ ] The owner has no screen for the change log (U12).
- [ ] The user must make the real signing key and keep two copies (V7).
- [ ] Excel import of products, customers and suppliers (U11).
- [ ] Receipts cut 1.5 to 1 (U1).
- [ ] The API, web and Render containers run as root; CI does not check the OpenResty configuration (V13).
- [ ] Sales sent to the server are never removed from the phone; a setting per shop, 30 days at first (D26, V14).
- [ ] Scan with a real phone camera, and the other device checks (X7).
- [ ] U6, U8, U9, U12, V2: day-end, low stock, sales reports, change log, purchase VAT (already planned).
- [ ] U13: the shop's admin edits any saved entry, with old and new values in the change log; managers cancel a wrong expense, collection, payment or purchase order; add and rename expense categories; rename product categories; change own password.
- [ ] U14: purchase, expense, stock movement, loss and collection reports; Excel and PDF with the shop's name for every report; one stock value everywhere; aging by the age of the stock.
- [ ] U15: trial end date, subscription payments, a dry run before shops are suspended.
- [ ] U16: platform admin reports: shops, billing, activity, changes.
- [ ] V8: error reports from the API, the web and the phone on the platform admin page, and an outside check with e-mail alerts.
- [ ] V9: HSTS and CSP headers; a sign-in limit per account.
- [ ] V10: the till says when its prices are old.
- [ ] V11: CI fails on known security faults in dependencies and on lint errors.
- [ ] V12, the rest: consent at registration; the monthly sales total in the platform report for shops that agreed. The user gave the legal details and rules (2026-12-24, in the draft); the user approved both texts the same day (D28). Left for the user: support hours, and approval of the sentences V12 adds.
- [ ] V17: the platform admin page reminds the owner to delete a closed shop's data after 90 days, as the terms promise.
- [ ] V15: server limits as settings, old owner accounts. V16: operator's details and the buyer-number limit from the server.

## Waiting on outside input or deferred
- CI (with the database and browser jobs) and CodeQL are green on 390bf25 (2026-12-24), including the backup test and the image publish. The link check has not run on GitHub.
- X1 gateway contracts. X4 live host checks. X7 emulator or phone checks of the mobile app. X8 is closed: CI published the images on 050515f. Details in the master plan, "Blocked and deferred".
- Deferred by decision: X2 per-branch FIFO costing, X3 API enforcement of module_access, X5 storefront ordering.

## Latest run
- 2026-12-24 (T6, no migration): API unit 614 passed, 12 skipped without `tests/integration`; integration 316 passed, 0 skipped (7 new); web and mobile not rerun (no change there). No fault was found in the API. The next free migration number is 053. Next session: U1.
- Last web run (T5): 264 unit, 66 e2e, build ok. Last mobile run (D27): 128 passed, analyze clean.

## Definition of done
- Requirement is traceable to a business requirement ID.
- Acceptance criteria are explicit.
- Verification evidence exists or the gap is documented as a technical debt item.
- Documentation and tests reflect the latest behavior.
