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

## Open (in the order of the master plan Tracker)
- [ ] U14: purchase, expense, stock movement, loss and collection reports; Excel and PDF with the shop's name for every report; one stock value everywhere; aging by the age of the stock; shop setting for sales before or after returns; old and new invoice linked.
- [ ] V8: error reports from the API, the web and the phone on the platform admin page, and an outside check with e-mail alerts.
- [ ] U15 (one session with V17): trial end date, subscription payments, a dry run before shops are suspended.
- [ ] V17 (one session with U15): the platform admin page reminds the owner to delete a closed shop's data after 90 days, as the terms promise.
- [ ] U16: platform admin reports: shops, billing, activity, changes.
- [ ] U10: Gate: a grocery and a cloth shop.
- [ ] V2: purchase VAT; "VAT registered" and default profit settings.
- [ ] V9: HSTS and CSP headers; a sign-in limit per account.
- [ ] V10: the till says when its prices are old (times set per shop); staff can change a price at the till.
- [ ] V11: CI fails on known security faults in dependencies and on lint errors.
- [ ] V12: the rest: consent at registration; the monthly sales total in the platform report for shops that agreed. The user gave the legal details and rules (2026-12-24, in the draft); the user approved both texts the same day (D28). Left for the user: support hours, and approval of the sentences V12 adds.
- [ ] V13: The API, web and Render containers run as root; CI does not check the OpenResty configuration.
- [ ] V14: Sales sent to the server are never removed from the phone; a setting per shop, 30 days at first (D26).
- [ ] V15: server limits as settings, old owner accounts.
- [ ] V16: operator's details and the buyer-number limit from the server.
- [ ] V18: checks at the start and at sign-in (TESTING on a server, token expiry, request size, link signing).
  - [ ] `TESTING=true` gives a guest admin access on demo or localhost and skips start checks: refuse it with a real root domain.
  - [ ] Short admin key, open CORS and tenant override are accepted at start: refuse them.
  - [ ] A token without expiry is accepted: require expiry, user and shop.
  - [ ] An unknown user name answers faster, and passwords have no length limit: same check for both, limit 128.
  - [ ] Log lines do not escape the message: write real JSON.
  - [ ] The API has no request size limit: refuse over 2 MB.
  - [ ] Checkout links are signed with the JWT secret itself: use a separate derived key.
- [ ] V19: limits on public sign-up, certificates and storefront; gateway call outside the transaction (D35).
  - [ ] Anyone can create unlimited shops, including `www` or `admin`: limit per address, reserve names.
  - [ ] A new shop signs in at once: optional owner approval.
  - [ ] A certificate is requested for any subdomain, so the Let's Encrypt limit can be used up: only existing shops.
  - [ ] The payment gateway is called inside a transaction, so a slow gateway can stall the API: call it outside.
  - [ ] Storefront and marketplace search have loose limits: escape, cap length, offset and shops searched.
  - [ ] The public checkout returns the whole invoice record: list the fields.
- [ ] V20: HTTPS redirect, gateway settings, Compose ports and passwords.
  - [ ] OpenResty serves sign-in over plain HTTP, shows its version and sets no TLS versions: redirect, hide, TLS 1.2 and 1.3.
  - [ ] Access logs keep checkout link signatures: log the path only.
  - [ ] Render takes the visitor address from a header that may be forged: trust only a safe one.
  - [ ] Compose opens database, Redis (no password) and API ports to all, with default passwords: bind to localhost, require passwords.
- [ ] V21: gateway passwords encrypted, fixed dependencies, clean image (D36).
  - [ ] Gateway passwords and private keys are plain text, also in backups: encrypt them, existing rows too, and never return them.
  - [ ] Dependencies are not locked, test packages are in the image, a local `.env` can be copied into it: lock, split, add `.dockerignore`.
- [ ] V22: phone backup of app data, customers in plain storage, HTTPS only.
  - [ ] Android can back up the app's data off the phone: switch it off.
  - [ ] Nothing forces HTTPS in a release build: refuse `http`.
  - [ ] Till customers (names, phones, dues) are in plain storage: move them to the local database.
  - [ ] Release builds are not obfuscated: obfuscate.
- [ ] V23, V24: lists in pages, a query per order, indexes, delta sync; web paging.
  - [ ] Most lists return every row: page and search them (measure first on large data).
  - [ ] Purchase orders run one query per order: one query.
  - [ ] Name search has no trigram index, and some date indexes seem missing: add what `EXPLAIN` shows.
  - [ ] The till downloads everything at each sync: send only changes.
  - [ ] V24: web pages and pickers load whole lists: page and search on the server.
- [ ] V25: phone with many products (1,000 limit).
  - [ ] One phone method reads at most 1,000 products: remove the limit.
  - [ ] Products are filtered in memory with no local index: query and index.
  - [ ] Sync downloads everything: ask only for changes.
- [ ] V26: load check, workers and connection pools.
  - [ ] One API worker, 10 connections, own-database pools never closed: make them limits and settings.
  - [ ] No load check exists: run one at 1, 10 and 50 users.
- [ ] V27: smaller audit findings.
  - [ ] Staff passwords need only 8 characters; common ones are accepted.
  - [ ] The admin API key has no attempt limit.
  - [ ] The web keeps the admin key and sign-in token in `sessionStorage`, readable by injected script (V9's CSP lowers the risk).
  - [ ] Backups kept on the server's volume are not encrypted (the off-site copy is).
  - [ ] Tokens name no issuer or audience.
- [ ] V6: Gate: pilot shop.

### Waits for something outside
- [ ] V7: The user must make the real signing key and keep two copies.
- [ ] V3: VAT consultant review.
- [ ] X1: Implement Rocket gateway initiation and verification; it is currently declared in the API enum but returns 501. Blocked on provider contracts.
- [ ] X7: device checks: scan with a real phone camera; the till's discount and customer screens (U5), shifts and the day-end report on a printer (U6), the size and colour choice (R8), corrections (U13).

## Waiting on outside input or deferred
- CI (with the database and browser jobs) and CodeQL are green on 390bf25 (2026-12-24), including the backup test and the image publish. The link check has not run on GitHub.
- X1 gateway contracts. X4 live host checks. X7 emulator or phone checks of the mobile app. Details in the master plan, "Blocked and deferred".
- Deferred by decision: X2 per-branch FIFO costing, X3 API enforcement of module_access, X5 storefront ordering.

## Latest run
- 2026-12-27 (U13, migration 066): API unit 796 passed, 12 skipped; integration 442 passed, 0 skipped; web 331 unit, 82 e2e, build ok; mobile not rerun (no change there). The next free migration number is 067. Next session: U14.
- 2026-12-27 (R7, R8, R5, migrations 063 to 065, drift schema 11): API unit 786 passed, 12 skipped; integration 429 passed; web 327 unit, 82 e2e, build ok; mobile 181 passed, analyze clean. 
- 2026-12-27 (U12, R4, R3, migrations 060 to 062): API unit 773 passed, 12 skipped; integration 405 passed, 0 skipped; web 319 unit, 82 e2e, build ok; mobile not rerun (no change there). The next free migration number is 063.
- 2026-12-26 (U6, migration 058): API unit 757 passed, 12 skipped; integration 365 passed, 0 skipped; web 306 unit, 72 e2e, build ok; mobile 180 passed, analyze clean. The next free migration number is 059.
- 2026-12-26 (U7, no migration): API unit 750 passed, 12 skipped; integration 342 passed, 0 skipped; mobile 162 passed (19 new), analyze clean; web not rerun (no change there). Not tried on a real printer (X7). Next session: U4.
- 2026-12-25 (U19, drift schema 8, no migration): mobile 143 passed (6 new), analyze clean; API and web not rerun (no change there). Not tried on a phone (X7). Next session: U7.
- 2026-12-25 (U18 follow-up, migration 055: bill rounding inside sales income): API unit 738 passed, 12 skipped; integration 342 passed, 0 skipped (1 new); web 289 unit, 68 e2e, build ok. The next free migration number is 056.
- 2026-12-25 (U18, migration 054): API unit 735 passed, 12 skipped; integration 341 passed, 0 skipped (12 new; full run repeated after fixing `test_rls_isolation.py`, whose fixture made later files fail in some orders); web 289 unit, 68 e2e, build ok; mobile 137 passed, analyze clean.
- 2026-12-25 (U17, a pure move, no migration): API unit 706 passed, 12 skipped; integration 329 passed, 0 skipped; the same before and after the split. Next session: U18.
- 2026-12-25 (U3, drift schema 7, no migration): mobile 137 passed, analyze clean; API unit 706 passed, 12 skipped; integration 329 passed, 0 skipped; web not rerun (no change there). Not tried on a phone (X7).
- 2026-12-25 (U2, migration 053): API unit 706 passed, 12 skipped without `tests/integration`; integration 328 passed, 0 skipped (9 new); web 268 unit, 68 e2e, build ok. The next free migration number is 054.
- 2026-12-24 (U1, no migration): API unit 691 passed, 12 skipped without `tests/integration`; integration 319 passed, 0 skipped (3 new); web and mobile not rerun (no change there).

## Definition of done
- Requirement is traceable to a business requirement ID.
- Acceptance criteria are explicit.
- Verification evidence exists or the gap is documented as a technical debt item.
- Documentation and tests reflect the latest behavior.
