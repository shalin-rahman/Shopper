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
- [ ] U10: Gate: a grocery and a cloth shop.
- [ ] V10: the till says when its prices are old (times set per shop); staff can change a price at the till.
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
  - [ ] The web keeps the admin key and sign-in token in `sessionStorage`, readable by injected script (the CSP lowers the risk).
  - [ ] Backups kept on the server's volume are not encrypted (the off-site copy is).
  - [ ] Tokens name no issuer or audience.
- [ ] V28: Angular 19 or later: 14 known faults in Angular 17 are accepted in `audit.yml` until 2027-03-28.
- [ ] V6: Gate: pilot shop.

### Waits for something outside
- [ ] V7: The user must make the real signing key and keep two copies.
- [ ] V3: VAT consultant review, before the first VAT-registered shop (not the pilot, D37). The answers of 2026-12-29 and the forms to print are in [V3](../../../docs/superpowers/plans/sessions/V3.md).
- [ ] V29 (before the pilot): the 80 mm receipt and the A4 invoice name "Mushak 6.3" for shops that are not registered for VAT too.
- [ ] V30: VAT after the bill discount (D44); today a discounted bill carries too much VAT.
- [ ] V31: VAT forms (D45), 6.3 on the till receipt (D47) and the address on 6.3 (D46) as shop settings; the 6.2.1 book.
- [ ] V32: VAT when an advance is received (D48); waits for the consultant.
- [ ] X1: Implement Rocket gateway initiation and verification; it is currently declared in the API enum but returns 501. Blocked on provider contracts.
- [ ] X4: live host checks, with one SSLCommerz sandbox payment, before the second shop (D37).
- [ ] X7: device checks: scan with a real phone camera; the till's discount and customer screens (U5), shifts and the day-end report on a printer (U6), the size and colour choice (R8), corrections (U13), error reports (V8), the sign-in limit message (V9).

## Waiting on outside input or deferred
- [ ] After the V11 push: check the first runs of `ci.yml` (now with lint) and `audit.yml` on GitHub; they have run only locally. Then comment `@dependabot recreate` on PR #32.
- CI (with the database and browser jobs) and CodeQL are green on 390bf25 (2026-12-24), including the backup test and the image publish. The link check has not run on GitHub.
- X1 gateway contracts. X4 live host checks. X7 emulator or phone checks of the mobile app. Details in the master plan, "Blocked and deferred".
- Deferred by decision: X2 per-branch FIFO costing, X3 API enforcement of module_access, X5 storefront ordering.

## Latest run
- 2026-12-28 (V11, no migration): API unit 828 passed, 12 skipped; integration 506 passed, 0 skipped; web 375 unit, 115 e2e, build ok; `ruff check`, `npm run lint` and the audit clean; mobile not rerun (no change there). The next free migration number is 073. Next session: V10.

## Definition of done
- Requirement is traceable to a business requirement ID.
- Acceptance criteria are explicit.
- Verification evidence exists or the gap is documented as a technical debt item.
- Documentation and tests reflect the latest behavior.
