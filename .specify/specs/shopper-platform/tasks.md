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
- [ ] V15: server limits as settings, old owner accounts.
- [ ] Gateway certificates: the Compose gateway now installs `lua-resty-auto-ssl` and starts, but getting a real certificate on a public domain has not been tried (start with `LETSENCRYPT_STAGING=1`). CI runs only `openresty -t`, which does not catch a start failure in `init_by_lua`.
- [ ] V20: HTTPS redirect, gateway settings, Compose ports and passwords.
  - [ ] OpenResty serves sign-in over plain HTTP, shows its version and sets no TLS versions: redirect, hide, TLS 1.2 and 1.3.
  - [ ] Access logs keep checkout link signatures: log the path only.
  - [ ] Render takes the visitor address from a header that may be forged: trust only a safe one.
  - [ ] Compose opens database, Redis (no password) and API ports to all, with default passwords: bind to localhost, require passwords.
  - [ ] Owner, at the next deploy: set `SECRETS_KEY` on Render (`apps/api/scripts/make_keys.py`), then run `apps/api/scripts/encrypt_secrets.py` once to encrypt the secrets already saved.
- [ ] V22: data on the phone. Code and tests are done (no Android backup, `https` only in release, till customers in the local database, obfuscated builds); left: one release APK build with a throwaway key.
- [ ] V26: load check, workers and connection pools.
  - [ ] One API worker, 10 connections, own-database pools never closed: make them limits and settings.
  - [ ] No load check exists: run one at 1, 10 and 50 users.
- [ ] V27: smaller audit findings.
  - [ ] Staff passwords need only 8 characters; common ones are accepted.
  - [ ] The admin API key has no attempt limit.
  - [ ] The web keeps the admin key and sign-in token in `sessionStorage`, readable by injected script (the CSP lowers the risk).
  - [ ] Backups kept on the server's volume are not encrypted (the off-site copy is).
  - [ ] Tokens name no issuer or audience.
- [ ] V6: Gate: pilot shop.

### Waits for something outside
- [ ] V7: The user must make the real signing key and keep two copies.
- [ ] V3: VAT consultant review, before the first VAT-registered shop (not the pilot, D37). The answers of 2026-12-29 and the forms to print are in [V3](../../../docs/superpowers/plans/sessions/V3.md).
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
- 2026-12-30 (V25, no server migration; till schema 14): mobile 248 passed, `flutter analyze` clean. Other suites as recorded in `AGENTS.md`: API unit 975 passed, 12 skipped; integration 529 passed; web 401 unit, 116 e2e. The next free migration number is 079.

## Definition of done
- Requirement is traceable to a business requirement ID.
- Acceptance criteria are explicit.
- Verification evidence exists or the gap is documented as a technical debt item.
- Documentation and tests reflect the latest behavior.
