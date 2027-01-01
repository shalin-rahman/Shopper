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
- [ ] Gateway certificates: the Compose gateway now installs `lua-resty-auto-ssl` and starts, but getting a real certificate on a public domain has not been tried (start with `LETSENCRYPT_STAGING=1`). CI runs only `openresty -t`, which does not catch a start failure in `init_by_lua`.
- [ ] V20 follow-up: check on Render that a visitor cannot set `CF-Connecting-IP` (`docs/DEPLOY.md`, "Render and Neon").
- [ ] Owner, at the next deploy: set `SECRETS_KEY` on Render (`apps/api/scripts/make_keys.py`), then run `apps/api/scripts/encrypt_secrets.py` once to encrypt the secrets already saved.
- [ ] Stock movement dates (reproduced 2027-01-01): `issue_draft`, `replace_invoice` and the till sync (`pos.py`) stamp `stock_transactions.created_at` now, not the sale's date. So a corrected invoice stays at its old quantity in the old period's Mushak 6.2.1 book and stock movement report, with the cancel and the new sale on the day of the correction; a till sale synced late is missing from the day it was made and shows on the sync day; and both make the product look sold today in stock ageing. The VAT register and sales report use the sale's date.
- [ ] Sales report after a cross-period cancel: the old day shows no sale (`sales_count` and `sales_total` 0) but keeps `net_sales` and profit, and the cancel day shows them negative.
- [ ] Changing the quantity of a write-off puts the goods back as a new cost layer without batch or expiry date (found in V49).
- [ ] V6: Gate: pilot shop.

### Waits for something outside
- [ ] V3: VAT consultant review, before the first VAT-registered shop (not the pilot, D37). The answers of 2026-12-29 and the forms to print are in [V3](../../../docs/superpowers/plans/sessions/V3.md).
- [ ] Privacy text: online orders collect the buyer's name, phone and address, which `legal.privacy.*` does not mention. Add it (English and Bangla, new version in `features/legal/legal-info.ts`) before any shop turns ordering on.
- [ ] X1: Implement Rocket gateway initiation and verification; it is currently declared in the API enum but returns 501. Blocked on provider contracts.
- [ ] X4: live host checks, with one SSLCommerz sandbox payment, before the second shop (D37).
- [ ] X7: device checks: scan with a real phone camera; the till's discount and customer screens (U5), shifts and the day-end report on a printer (U6), the size and colour choice (R8), corrections (U13), error reports (V8), the sign-in limit message (V9), the server-unreachable banner and tabs (V35), checkout with the keyboard open and large Bangla text, scan auto-add and login Enter (V37), no scan behind the cart or checkout (V43), logout and shop change, reload on resume (V44).

## Waiting on outside input or deferred
- [ ] After the V11 push: check the first runs of `ci.yml` (now with lint) and `audit.yml` on GitHub; they have run only locally. Then comment `@dependabot recreate` on PR #32.
- CI (with the database and browser jobs) and CodeQL are green on 390bf25 (2026-12-24), including the backup test and the image publish. The link check has not run on GitHub.
- X8: collect a due against the customer's total, oldest invoice first. Only if the owner asks: it changes the approved rule in requirements section 11.
- X1 gateway contracts. X4 live host checks. X7 emulator or phone checks of the mobile app. Details in the master plan, "Blocked and deferred".

## Latest run
- 2027-01-01: API unit 1021 passed; integration 580 passed, 0 skipped; web 472 unit, 126 e2e, build passes; mobile 311 passed, `flutter analyze` clean.

## Definition of done
- Requirement is traceable to a business requirement ID.
- Acceptance criteria are explicit.
- Verification evidence exists or the gap is documented as a technical debt item.
- Documentation and tests reflect the latest behavior.
