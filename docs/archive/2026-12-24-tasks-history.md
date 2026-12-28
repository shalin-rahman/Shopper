# Shopper Platform Tasks: history up to 2026-12-24 (archive)

> Copy of `tasks.md` before it was shortened. History only: boxes still open here are tracked in the [current tasks](../../.specify/specs/shopper-platform/tasks.md) and the master plan.

> **Pick work from the [master plan](../superpowers/plans/2026-11-13-master-plan.md)** (2026-11-13). Every open item below is mapped to a session ID there. This file keeps history and evidence; it is refreshed in session G3, not after each session.

## Priority A: requirement alignment
- [x] Confirm requirement source of truth in [docs/ShopperRequirements.md](../ShopperRequirements.md)
- [x] Record repository evidence and unresolved issues in the spec
- [x] Keep implementation status separate from intended behavior

## Priority B: tenant and security
- [ ] REQ-BR-001 — Tenant model and routing (evidence: unit tests; live wildcard DNS check X4)
- [x] REQ-BR-002 — Tenant isolation and access control (RLS and tenant-key integration tests)
- [ ] REQ-NFR-001 — Security by default (stays open until the live deploy checks, X4)
- [x] REQ-NFR-002 — Auditability (audit triggers; platform status change checked on PostgreSQL)

## Priority C: commerce operations
- [x] REQ-BR-003 — Product catalog management
- [x] REQ-BR-004 — Sales and invoice lifecycle
- [x] REQ-BR-005 — Inventory control and stock movement
- [x] REQ-BR-006 — Offline POS sync and offline punch (device check of the app: X7)
- [ ] REQ-BR-007 — Payments and gateways (X1 provider contracts, X4 live gateway payment)

### Current commerce implementation evidence
- [x] Validate non-negative product prices and stock, and lock products during stock adjustments.
- [x] Keep stock receipts, adjustments, and transfers tenant-scoped and aligned with on-hand quantities.
- [x] Persist invoice discounts and invoice lines with tenant IDs; keep draft invoices inventory-neutral.
- [x] Include allocated POS discounts in VAT register rows, reports, and exports.
- [x] Record sale returns against original invoice lines and reject quantities beyond the unreturned balance.
- [x] Make offline POS sync replay-safe and roll back failures per order.
- [x] Run database-backed integration tests for product, invoice, return, and POS flows. Done in master plan A4 and D1 (2026-11-27).
- [x] Add location-level stock balances so branch transfers preserve destination inventory. Done 2026-10-23 with migration 030 (branches, stock_levels) and services/stock.py.

### Payment and settlement implementation evidence
- [x] Require positive, precision-bounded payment amounts and associate gateway payments with invoices.
- [x] Lock invoices and reserve against pending plus completed payments before starting another installment.
- [x] Derive invoice paid/balance/status values from completed gateway and POS settlement records.
- [x] Record only collected amounts for finalized offline POS sales; omitted `amount_paid` means unpaid, while a missing tender retains the API's cash default.
- [x] Match successful IPNs to amounts, avoid downgrading completed payments, and allow failed callbacks to be followed by a later success.
- [x] Apply migrations 025 and 026 against PostgreSQL. Done 2026-10-24: migrations 01 to 031 applied on local Postgres 18.2 (scratch DB). Payment initiation and callbacks were not run against live gateways.
- [x] Fail closed for bKash/Nagad initiation and callbacks until approved provider-authenticated verification contracts are available.
- [ ] Implement Rocket gateway initiation and verification; it is currently declared in the API enum but returns 501. → master plan X1 (blocked on provider contracts).

## User-prioritized execution queue
- [x] REQ-BR-007 — Implement callback verification boundaries and reconcile completed payments against invoice balances; live PostgreSQL verification remains pending.
- [x] REQ-BR-008/009/010 — Verify reports, storefront, marketplace, and admin business flows.
  - [x] Fix marketplace search failing on undefined database-pool access, observed in smoke tests.
  - [x] Return the expected unavailable-database response when tenant pool state is absent.
  - [x] Verify non-empty global marketplace results through an explicitly public, RLS-safe data path (D2, `test_public_and_lifecycle.py`).
- [x] REQ-BR-002 / REQ-NFR-001/002 — Complete tenant-isolation, security, and audit validation.
  - [x] Bind staff JWT tenant claims to the resolved request tenant and limit the no-token development bypass to testing mode.
  - [x] Explicitly prevent the shopper_app database role from being superuser or bypassing RLS.
  - [x] Add tenant-qualified foreign keys and PostgreSQL assertions for settlement visibility and cross-tenant invoice references.
  - [x] Run RLS integration checks against a configured PostgreSQL app-role connection. Done 2026-11-06 on the scratch DB as a login role that is a member of shopper_app: all 6 tests in test_rls_isolation.py pass (see the handoff notes for the command).

## Review remediation queue (2026-10-20)
- [x] Record approved behavior: omitted POS `amount_paid` means unpaid; specific MFS choices; product-level marketplace opt-in; provider callbacks fail closed without provider contracts.
- [x] REQ-BR-003 — Add product stock to schema/migrations and enforce tenant-qualified category references.
- [x] REQ-BR-004/006/007 — Record offline partial payments accurately; omitted amount means zero; add issued invoice status; zero settlement for credit/unpaid sales; reject overpayment.
- [x] REQ-BR-005/006 — Validate aggregate stock availability under row locks and enforce non-negative DB quantity.
- [x] REQ-BR-006/007 — Align mobile and API tender values for bKash/Nagad/Rocket, card, cash, and credit.
- [x] REQ-BR-007 — Fail closed for unsupported bKash/Nagad verification and compare SSLCommerz provider-verified order, transaction, amount, currency, and status with the local payment. Full bKash/Nagad support is blocked on approved provider API details.
- [x] REQ-BR-008 — Calculate ITR COGS from stock movement/FIFO cost evidence.
- [x] REQ-BR-009 — Add default-private product marketplace opt-in and constrained RLS-safe public search function.
- [x] REQ-BR-001 — Return explicit 403 response from tenant middleware when tenant resolution fails.
- [x] Add focused unit/API coverage for the corrected behavior.
- [x] Run PostgreSQL migration/RLS verification. Done 2026-10-24 on a local scratch DB, as the shopper_app role: all migrations applied, 027/030/031 reran cleanly, and a refund and RLS smoke test passed.
- [x] Fix local product barcode mapping and declare `mocktail` as a direct test dependency; full Flutter tests pass and `flutter analyze` is clean.
- [x] Update release/task evidence after implementation and validation; retain external integration and database deployment gates as pending.

## Review remediation and leftovers (2026-10-23 to 2026-10-24)
Plans, with per-task notes: [review remediation](2026-10-23-review-remediation.md), [per-branch stock](2026-10-23-per-branch-stock.md), [leftovers](2026-10-23-leftovers.md).

- [x] Phase 1 of the review: tenant onboarding, startup refuses weak secrets (JWT_SECRET_KEY is required), storefront respects marketplace opt-in, payment integrity, report fixes, DB hardening (027), mobile sends 2-decimal money.
- [x] Phase 2: per-branch stock (030), web marketplace switch and search on products, /payments review page.
- [x] Leftovers (031): debit note fix, one purchase-return route, legacy transfer table dropped when empty, transfer by product_id, POS sync per branch, staff.branch_id limits cashier and accountant to their branch, fewer audit rows.
- [x] Leftover features: web login (/login, auth guard, Bearer interceptor), invoice issue and cancel on the web, public /checkout/:id pay-link page, payment refunds (payment_refunds table, POST and GET /v1/tenant/payments/{id}/refunds, "Record refund" on /payments).
- [x] Migration 019: the po_lines policy used a tenant_id column that po_lines does not have, so every fresh DB failed at 019. Fixed.
- [x] Printed invoice QR links last PRINTED_CHECKOUT_LINK_DAYS days (default 30, range 1 to 365). Links shown on screen still last 24 hours.
- [x] GET /v1/tenant/payments/{id}/refunds returns 404 for an unknown payment.
- [x] PATCH /v1/tenant/products/{id} with stock_quantity returns 409 when another branch holds stock. Use /v1/tenant/inventory/adjust for per-branch changes.
- [x] GET /v1/tenant/settings fixed (it returned 500). PATCH /v1/tenant/settings added, manager only, body TenantSettingsUpdate. Both checked on the scratch DB.
- [x] Review fixes (2026-11-06):
  - A refund on a completed payment frees that amount, so the invoice can be paid again (reserve_invoice_payment now matches refresh_invoice_balance).
  - The web interceptor sends a 401 to /login only when a token was sent. Checkout customers have no token and stay on the page.
  - docker-compose defaults ALLOW_TENANT_OVERRIDE to false.
  - Purchase returns need a received PO. Each product must be on the PO, and the total returned cannot pass the PO line qty. Cost comes from the PO line, not today's buy_price. The PO total drops by cost without VAT; the debit note keeps the VAT.
  - Checkout error messages are translated (checkout.noPaymentPage, checkout.payFailed).

### Still open
- [x] Printed QR links and gateway return URLs now put the tenant subdomain in front of STOREFRONT_PUBLIC_BASE_URL (core/storefront_url.py), or fill a `{subdomain}` placeholder in it (2026-11-06). Wildcard DNS and TLS must cover the host. Still check on the real deploy.
- [x] Product QR payloads now use the subdomain rule (`https://{sub}.{base}/p/{sku}`) through core/storefront_url.py, like invoice QR links (2026-11-06). No backfill: products created before this keep the old path-prefix payload until they are edited or recreated.
- [ ] Rocket gateway returns 501. bKash and Nagad fail closed until provider contracts arrive. → X1 (blocked).
- [x] Foreign key checks bypassed RLS. Migration 032 makes every tenant foreign key include `tenant_id` (35 links, plus `po_lines.tenant_id`). Applied on the scratch DB, and integration tests show one shop cannot point at another's rows (C1, C2, 2026-11-27).
- [x] Web /settings page for tenant settings (manager only), 2026-11-06: route, nav link, PATCH in the service, page, spec and en/bn strings. Shared form parts (field, notice, segmented, switch) and the --shopper-muted/-tint/-focus-ring/-danger tokens moved to src/styles.scss so the page style fits the budget (2.73 kB; warns over 2 kB, fails over 4 kB). Checked in a browser at 1440, 390 and 360 px (no sideways scroll, save sends only changed fields).
- [x] Web layout and theme fixes, 2026-11-06 (commit a086c86 plus later uncommitted work):
  - Header nav has its own row that scrolls sideways at every width. Phones now get a nav. The current page is marked and kept in view.
  - tailwind.config.js maps the shopper-* colors to the --shopper-* tokens with color-mix. Classes like bg-shopper-primary/10 and hover:bg-shopper-* now emit CSS. Before this they did nothing on every page.
  - Header theme dots use each theme's own primary. Theme names are translated (settings.themeNames).
  - Tokens added for the six themes that had none. Cyberpunk primary darkened to #d000d0 so white text passes 4.5:1.
  - Footer translated (footer.rights), dead "Security / Privacy / Infrastructure" items removed. Logo is a real link. EN/BN buttons have aria-pressed.
  - .animate-in (used on 12 pages) is defined in styles.scss. No Tailwind plugin provides it. Off under reduced motion.
- [x] Web: looked over all pages (B6, 2026-11-22). Fixed sideways scroll at 360 px on home, procurement tabs and suppliers. Bangla letter-spacing and pale grey text fixed in B7.
- [x] Web: nav links hide by role and by module. The Admin link left the staff nav (B1, B2, 2026-11-22; decisions D1, D3).
- [x] Web: /settings asks before you leave with unsaved changes (B3, 2026-11-22).
- [x] Web: no theme switch on screens under 1024 px except the /settings page. Verified 2026-11-13: the header theme dots are `hidden lg:flex`; /settings has its own picker.
- [x] Web: Playwright tests check every page for sideways scroll, /settings at 360 px in Bangla included (B6, 2026-11-22; e2e 37 passed).
- [x] Repo: .gitattributes stores text as LF (2026-11-13, commit 1fff976).
- [x] The QR link expiry stays an app setting (decision D5, 2026-11-13). Reopen only if a tenant asks (X6).
- [x] DB-backed RLS integration tests run against the scratch DB (2026-11-06): 11 passed, 1 skipped. The test cleanup deleted tenants directly, which failed: the cascade hits audited tables, and their audit trigger writes a row for a tenant that is already gone (audit_log_tenant_id_fkey). Cleanup now deletes the audited rows and audit_log rows first. The app itself never deletes tenants.
- [x] test_pos_e2e.py runs against the scratch DB (A4, 2026-11-27). It found that every stock-in failed on a real DB since 013. Migration 033 fixes this, and adds cost layers for stock that had none. Product, invoice, return and refund flows (D1), marketplace search and tenant status (D2) have DB-backed tests too.
- [x] Marketplace search lists trialing and past_due shops as well as active ones. Migration 035 (D3, 2026-11-27).
- [x] Per-branch follow-ups: branch on invoices and POS sales (F2, migration 034), a branches screen on the web (F1), the branch header in mobile (E1, E3). Still deferred: per-branch FIFO costing (X2) and storefront orders taking stock (X5: no storefront ordering exists).

### Found in the 2026-11-13 review (all planned in the master plan)
- [x] Gateway IPN and return URLs are now built from STOREFRONT_PUBLIC_BASE_URL. Returns go to an API route that takes the POST and sends the browser on to /checkout/result (A2, 2026-11-22).
- [x] Any staff role can read GET /v1/tenant/settings. The web loads settings after login through one store (A1, B1, 2026-11-22).
- [x] The settings page shows module switches when module_access is `{}`. A missing key counts as on (B2, 2026-11-22).
- [x] Accounts transfer, expenses and staff create take typed bodies. Transfers and supplier payments need accountant or above (A3, 2026-11-22; decision D2).
- [x] Mobile talks to the API: shop code and API URL, login on `/tenant/auth/login`, products from `/pos/sync`, dead calls removed, and a path test against `docs/openapi.json` (E1 to E4, 2026-12-11).
- [x] All web page strings are in en.json and bn.json, and a unit test checks both files have the same keys (B4, B5, 2026-11-22).
- [x] CI runs on dev, dev2 and dev_gStudio, with web unit tests and a Flutter job (G1, 2026-12-11). Its first GitHub run is master plan H2.
- [x] One-off scripts removed from apps/api and scratch/ (G2, 2026-12-11).

## Catalog, shop profile, tags and product details (2026-12-23, committed as d9a7439)
- [x] REQ-BR-003: shared catalog of 28 categories and 536 products plus 19 expense categories; a shop imports all, by category or item by item (web `/products/catalog`). Imported items have no price until one is set and stay off the till.
- [x] REQ-BR-003 (2026-12-24, committed in 050515f): 303 branded items in 15 of the categories (839 items in all), and a shared list of 153 brands from 50 manufacturers (`services/brand_data.py`); `products.manufacturer` (migration 045); brand suggestions on the product forms and a brand filter on the catalog page. Names and sizes come from shop listings; no prices or factory barcodes. API unit 488 passed, integration 116 passed; web 167 unit, 51 e2e, build ok.
- [x] REQ-BR-003 (2026-12-24, committed in 050515f): the mobile app shows the manufacturer on product tiles and brand and manufacturer on the scan card, and searches both (`/pos/sync` sends them; local database schema 6). Mobile 113 passed, analyze clean; API unit 496 and integration 137 passed. Not tried on a phone (X7).
- [x] REQ-BR-003: brand, size, colour, model, material, supplier, HS code, shelf location, warranty, reorder level, factory barcode, custom fields; full edit form; linked size and colour variants; new categories from the web (migration 039).
- [x] REQ-BR-004/008: shop logo, address, contacts, TIN, trade licence, bank and wallet details; printed on the text slip, A4 receipt and Mushak 6.3 (migration 038; the logo only on A4 PDFs).
- [x] REQ-BR-003: price tags with Code128, roll or A4.
- [x] REQ-BR-005: batch number and expiry date on stock-in, expiring list, first-expiry-first costing (migration 040). Shop-wide, not per branch.
- [x] REQ-BR-006: mobile Scan Product screen (camera, typed or USB code) shows details and adds to the cart. Not tried with a real phone camera.
- [ ] Other records (customers, suppliers, staff, branches, sales, purchases, expenses, till): sessions R1 to R8 in the master plan (written 2026-12-24, to be done before the pilot; R6 is V2).
- [x] S1: sale date, order number clash, Bangladesh dates. Stages S to V (S2 next) are tracked in the master plan.
- Checks: API unit 458 passed, 46 skipped; integration 34 passed (migrations 002 to 040); web 127 unit, 46 e2e, build ok; Flutter 71 passed, analyze clean.

### Open after the plan review (2026-12-23)
Each has its steps in the master plan; the session ID is in brackets.
- [x] S1 and catalog work committed (d9a7439).
- [x] K2 committed (4bb203e).
- [x] Mobile: rejected sales are shown with the reason, and sync starts by itself (S2). Not yet tried on a phone.
- [x] API for invoice payments, dues and refunds (S3, migration 043, 8b3e9e2).
- [x] Web screens for them (S4): take payment, refund, collect on a chosen invoice, apply an old collection. Release the web and the API together.
- [x] Web and mobile show each role only what it may do (S6).
- [x] The API enforces the roles; a test fails when a new write route has no role rule (S7).
- [x] Find any invoice (search, status, dates, pages), true totals on the home page, and the marketplace page shows its products (S8).
- [x] Backup and restore (V5, 2026-12-24, committed in da4d5bb): nightly copies of every database, a restore check, optional encrypted S3 copy. Not tried with a real S3 provider.
- [x] Fixed in S10 (migration 041): full return of a till sale is refused when its VAT was rounded down; 4-decimal web totals cannot be paid off; two tills syncing at once can deadlock; the seller is not stored on a sale.
- [x] Staff checked on every request, password reset, 12-hour sign-in, staff member recorded in the change log (S5, migration 042, 8b3e9e2).
- [ ] The owner has no screen for the change log (U12).
- [x] A second integration run on the same database failed: `test_commerce_flows.py` replayed migration 033 over 040's stock function. It now runs 040 again (S3).
- [x] Goods sent back to a paid supplier are booked as owed by them, and goods received without a purchase order ask how they were paid (T2). The supplier's statement shows it (T5).
- [x] CI runs integration and e2e (V4). Green on GitHub on 8b3e9e2.
- [x] Release builds of the Android app no longer use the debug key; `shopper-mobile/tool/build_release.sh` builds and checks the signed APK (V7, 2026-12-24).
- [ ] The user must make the real signing key and keep two copies (V7).
- [ ] Excel import of products, customers and suppliers (U11).
- [ ] Receipts cut 1.5 to 1 (U1).
- [x] Home showed a made-up sample amount (S8).
- [x] Marketplace page was always empty: it read `items`, the API sends `products` (S8).
- [x] One shop day, end to end through the API, with hand-worked totals (S9). The phone part is open in X7.
- [x] A stock change, or a return without a refund, sent again after a lost answer counted twice (S11).
- [x] Tax numbers for customers and suppliers, the buyer kept on the invoice, and a list of big till sales without a buyer number (V1, migration 047).
- [x] An expense, a supplier return or an account transfer sent again counted twice (S12, migration 048).
- [x] A manager can correct a buyer number stored on an invoice (left over from V1).
- [x] Sales, payments, refunds and returns were missing from the ledger; only collections were posted (T1, migration 049).
- [x] Purchases, supplier payments, stock changes and expenses were missing from the ledger or posted one-sided (T2, migration 050).
- [x] Shops from before the ledger had no opening balances (T3, migration 051). T1 to T3 are released together (`docs/DEPLOY.md`).
- [ ] Expenses page: "Spent this month" adds up every expense ever (S14).
- [ ] The expiry panel and the new invoice number use the UTC date, so they are a day behind before 6 in the morning (S14).
- [ ] The stock type choices ("receive", "damage") on the inventory page are English in Bangla (S14).
- [ ] The collection pickers show only the newest 100 due invoices (S14).
- [ ] The API, web and Render containers run as root; CI does not check the OpenResty configuration (V13).
- [ ] Sales sent to the server are never removed from the phone; a setting per shop, 30 days at first (D26, V14).
- [x] Starting an online payment, and every payment notification, failed on a real database: `module_access` was read as a dict but asyncpg returns text (found and fixed in T1).
- [x] Product page English text ("Manage your catalog...", "Quick Actions", "Active", "Deactivate") translated (04345cb).
- [x] Fixed English on the mobile VAT report, Business Analytics and Inventory Summary screens (8b3e9e2).
- [x] Mobile: common error messages and product names show in Bangla; unused `Order.validate()` removed (8b3e9e2).
- [ ] Scan with a real phone camera, and the other device checks (X7).
- [x] Web reports for VAT and Mushak 6.1 started on the last day of the previous month (Bangladesh time); they now use `shopToday()` in `core/shop-date.ts` (2026-12-24).

### Missing reports and actions (checked 2026-12-24, sessions in the master plan)
- [x] T4: profit and loss, balance sheet, trial balance and cash book, per branch and in Excel (2026-12-24).
- [x] T5: customer and supplier statements with PDF in both languages, credit limit with a shop default, opening dues (2026-12-24, migration 052).
- [x] T6: a read-only script that checks the books of every shop against sales, stock, dues and VAT, and a random run of 200 events (2026-12-24).
- [ ] U6, U8, U9, U12, V2: day-end, low stock, sales reports, change log, purchase VAT (already planned).
- [ ] U13: the shop's admin edits any saved entry, with old and new values in the change log; managers cancel a wrong expense, collection, payment or purchase order; add and rename expense categories; rename product categories; change own password.
- [ ] U14: purchase, expense, stock movement, loss and collection reports; Excel and PDF with the shop's name for every report; one stock value everywhere; aging by the age of the stock.
- [ ] U15: trial end date, subscription payments, a dry run before shops are suspended.
- [ ] U16: platform admin reports: shops, billing, activity, changes.
- [ ] V8: error reports from the API, the web and the phone on the platform admin page, and an outside check with e-mail alerts.
- [ ] V9: HSTS and CSP headers; a sign-in limit per account.
- [ ] V10: the till says when its prices are old.
- [ ] V11: CI fails on known security faults in dependencies and on lint errors.
- [x] Privacy and terms pages in both languages with the owner's details, linked from sign-in, registration and checkout (part of V12, 2026-12-24).
- [ ] V12, the rest: consent at registration; the monthly sales total in the platform report for shops that agreed. The user gave the legal details and rules (2026-12-24, in the draft); the user approved both texts the same day (D28). Left for the user: support hours, and approval of the sentences V12 adds.
- [ ] V17: the platform admin page reminds the owner to delete a closed shop's data after 90 days, as the terms promise.
- [x] The user agreed to D20 (cancel instead of overwrite, fees recorded by hand, platform reports with activity and, changed the same day, the monthly sales total of shops that agreed) and added D21 and D22 (2026-12-24).
- [x] Fixed values that should be settings (D27, 2026-12-24): platform owner's login, shop addresses (`shopper.com`), default VAT on new and imported products, Redis off in Compose.
- [ ] V15: server limits as settings, old owner accounts. V16: operator's details and the buyer-number limit from the server.
- [x] S13: sales by day for any date range, with quick ranges and Excel (2026-12-24).
- [x] S14: expenses by date range with true totals, Bangladesh day for expiry and invoice numbers, stock types in both languages, invoice search when collecting a due (2026-12-24).
- [x] The user decided D23 to D25 on 2026-12-24 (V8 to V12 before the pilot; error reports in our own database, sign-in limit by address; hosting on Render and Neon).
- [x] Product edit, variant and tag controls checked with products in the list at 360 px in Bangla (K2).
- [x] Fixed in K2 (not yet tried on a phone): "Theme" options and "Out of Stock" untranslated; first tab label and "Stock adj..." cut off; sync tooltip says "Syncing..." when idle; `database/seed_from_json.py` inserts a missing `suppliers.name` column.

### Open, waiting on outside input (2026-12-23)
- CI (with the database and browser jobs) and CodeQL are green on da4d5bb (2026-12-24), including the backup test and the image publish. The link check has not run on GitHub.
- X1 gateway contracts. X4 live host checks. X7 emulator or phone checks of the mobile app. X8 is closed: CI published the images on 050515f. Details in the master plan, "Blocked and deferred".
- Deferred by decision: X2 per-branch FIFO costing, X3 API enforcement of module_access, X5 storefront ordering.

### Handoff notes
- 2026-12-24 (T6, no migration; not committed): API unit 614 passed, 12 skipped without `tests/integration`; integration 316 passed, 0 skipped (7 new); web and mobile not rerun (no change there). No fault was found in the API. The next free migration number is 053. Next session: U1.
- 2026-12-24 (T5, migration 052; not committed): API unit 614 passed, 12 skipped without `tests/integration`; integration 309 passed, 0 skipped (migrations 002 to 052); web 264 unit, 66 e2e, build ok; mobile not rerun (no change there). The next free migration number is 053. Next session: T6.
- 2026-12-24 (T4, no migration; not committed): API unit 598 passed, 12 skipped without `tests/integration`; integration 263 passed, 0 skipped; web 244 unit, 61 e2e, build ok; mobile not rerun (no change there). Next session: T5.
- 2026-12-24 (S14, no migration; not committed): API unit 598 passed, 12 skipped without `tests/integration`; integration 249 passed, 0 skipped; web 236 unit, 60 e2e, build ok; mobile not rerun (no change there). Next session: T4.
- 2026-12-24 (S13, no migration; committed in c6a131e): API unit 598 passed, 12 skipped without `tests/integration`; integration 247 passed, 0 skipped; web 226 unit, 59 e2e, build ok; mobile not rerun (no change there).
- 2026-12-24 (T3, migration 051; committed in 209d0a7, not pushed): API unit 598 passed, 12 skipped without `tests/integration`; integration 241 passed, 0 skipped (migrations 002 to 051); web 208 unit, 58 e2e, build ok; mobile not rerun (no change there). The next free migration number is 052. Next session: S13.
- 2026-12-24 (settings instead of fixed values, D27, no session; committed in 8ddbfcd, not pushed): API unit 584 passed, 12 skipped without `tests/integration`; integration 232 passed, 0 skipped; web 204 unit, 57 e2e, build ok; mobile 128, analyze clean; Render image smoke test ok. No built-in platform owner any more: `SUPERUSER_USERNAME` and `SUPERUSER_PASSWORD_HASH` are required, and the published password is refused. Next session: T3.
- 2026-12-24 (planning, no code): every open item now has a session or an entry under "Blocked and deferred". New: S14, V13, V14 and decision D26. No checks rerun. Next session: T3.
- 2026-12-24 (T2, migration 050; committed in 8ddbfcd, not pushed): API unit 581 passed, 238 skipped; integration 232 passed, 0 skipped (migrations 002 to 050); web 198 unit, 54 e2e, build ok; mobile not rerun (no change there). Not to be released before T3. The next free migration number is 051. Next session: T3, then S13.
- 2026-12-24 (report check, no session; not committed): web report dates fixed, sessions U13 to U16 added to the plan. Web 191 unit (with other uncommitted work in the tree), 53 e2e, build ok; API and mobile not rerun. Next session: T2.
- 2026-12-24 (mobile packages, no session): Dependabot pull request #32 failed in `flutter pub get`; four of its ten updates do not fit Flutter 3.41.5 and are now ignored in `.github/dependabot.yml`. With the other six, on the code of f0fd719: 122 tests passed, analyze clean, release APK built with a debug key (SQLite library present for all three processor types). They are not merged and not tried on a phone. A first Render deploy failed with `open Dockerfile: no such file or directory`; the probable cause and fix are in `docs/DEPLOY.md`, "Render and Neon".
- 2026-12-24 (T1, migration 049; committed in b45b739, not pushed): API unit 563 passed, 198 skipped; integration 192 passed, 0 skipped (migrations 002 to 049); web and mobile not rerun (no change there). Not to be released before T2 and T3. The next free migration number is 050. Next session: T2.
- 2026-12-24 (S12, migration 048; committed in 1a8c495): API unit 534 passed, 179 skipped; integration 173 passed, 0 skipped (migrations 002 to 048); web 185 unit, 53 e2e, build ok; mobile not rerun (no change there). The next free migration number is 049. Next session: T1.
- 2026-12-24 (V1, migration 047; committed in f0fd719): API unit 529 passed, 153 skipped; integration 147 passed, 0 skipped (migrations 002 to 047); web 179 unit, 52 e2e, build ok; mobile 122 passed, analyze clean. The next free migration number is 048. Not tried on a phone. Next session: S12.
- 2026-12-24 (V7; committed in da4d5bb): mobile 121 passed, analyze clean; APK built and signed with a throwaway key in a container. Waits for the user's real key. Next session: V1.
- 2026-12-24 (V5; committed in da4d5bb): `infra/backup/test.sh` passed; CI job `backup-restore` runs it (green on GitHub); API unit 507 passed, 144 skipped. Next session: V7.
- 2026-12-24 (S11, migration 046; committed in 050515f): API unit 502 passed, 143 skipped; integration 137 passed, 0 skipped (migrations 002 to 046); web 171 unit, 51 e2e, build ok; mobile 110 passed, analyze clean. The next free migration number is 047. Next session: V5.
- 2026-12-24 (Render, Neon, GitHub Packages, migration 044; committed in 050515f): API unit 490 passed, 122 skipped; the Render image passed `infra/render/smoke.sh` on PostgreSQL 16 and 17. Not yet run on GitHub, Render or Neon. The next free migration number is 045.
- 2026-12-24 (S9, committed in 050515f): API unit 480 passed, 122 skipped; integration 116 passed, 0 skipped (migrations 002 to 043); web and mobile not rerun (no change there). Next session: S11.
- 2026-12-23 (S8, committed in 662cc9e): API unit 480 passed, 121 skipped; integration 115 passed, 0 skipped (migrations 002 to 043); web 165 unit, 51 e2e, build ok; mobile not rerun (no mobile change). The next free migration number is 044. Next session: S9.
- 2026-12-23 (S7, committed in 662cc9e): API unit 480 passed, 118 skipped; integration 112 passed, 0 skipped (migrations 002 to 043); web and mobile not rerun (no change there). The next free migration number is 044. Next session: S8.
- 2026-12-23 (S6, committed in 63e0b8a): web 154 unit, 50 e2e, build ok; mobile 108 passed, analyze clean; API not rerun (no API change). The next free migration number is 044. Next session: S7.
- 2026-12-23 (S4, committed in 0371d18): web 147 unit, 50 e2e, build ok; API unit 479 passed, 68 skipped; integration 61 passed, 0 skipped; mobile not rerun (no mobile change). The next free migration number is 044. Next session: S6.
- 2026-12-23 (S3 and mobile texts, committed in 8b3e9e2): API unit 479 passed, 67 skipped; integration 60 passed, 0 skipped (migrations 002 to 043); mobile 99 passed, analyze clean; web not rerun (no web change). The next free migration number is 044. Next session: S4.
- 2026-12-23 (S5, committed in 8b3e9e2): API unit 473 passed, 56 skipped; integration 49 passed, 0 skipped (migrations 002 to 042); web 131 unit, 48 e2e, build ok; mobile 96 passed, analyze clean. The next free migration number is 043. Next session: S3.
- 2026-12-23 (S2, V4, S10, committed in 04345cb): API unit 468 passed, 48 skipped; integration 41 passed, 0 skipped (migrations 002 to 041); web e2e 47 passed; mobile 90 passed, analyze clean.
- 2026-12-23 (catalog work and S1): counts above.
- 2026-12-23 (M1 to N5): API unit 436 passed, 39 skipped; integration 32 passed, 0 skipped. Web 122 unit tests, 43 e2e. Mobile 66 tests, analyze clean. CI and CodeQL green on 551b331. The next free migration number is 038.
- 2026-12-19 (sessions E1 to G2, F3, H3, I0 to I4): API unit 422 passed, 36 skipped; integration 29 passed on shopper_verify, with migration 034 applied there twice. Web 118 unit tests passed, e2e 40 passed, ng build passes. Mobile: flutter test 57 passed, flutter analyze clean.
- 2026-11-27 (sessions A1 to D3, not yet committed): API unit 369 passed, 35 skipped; integration 28 passed, 0 skipped on shopper_verify; migrations 032, 033 and 035 applied there. Web on 2026-11-22: 97 unit tests passed, e2e 37 passed, ng build passes. Mobile not rerun.
- 2026-11-13: API 318 passed, 19 skipped (rerun); ng build passes. The 2026-11-06 work is committed (1fff976).
- API tests: `python -m pytest -q` in apps/api.
- Integration tests, from apps/api, on a scratch DB only: set `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL` (a superuser or migrate role, used to seed and clean up), `DATABASE_URL` (a login role with shopper_app's rights and no BYPASSRLS) and a `JWT_SECRET_KEY` of 32+ chars, then `python -m pytest tests/integration -q`. Locally the shopper_app password is unknown, so a test role was made: `CREATE ROLE shopper_verify_app LOGIN PASSWORD '...' NOSUPERUSER NOBYPASSRLS IN ROLE shopper_app` (drop it with `DROP ROLE shopper_verify_app`).
- Web tests: `npx ng test --watch=false --browsers=ChromeHeadless` and `npx ng build` in apps/shopper-web.
- Migrations are numbered SQL files in database/migrations, applied in order by database/init/02_apply_migrations.sh or database/run_migrations.py. Each must be safe to rerun. 034 adds the branch to invoices (F2). 036 records deleted shops (I1). The next free number is 037.
- Check migrations on a throwaway scratch database, never on a shared or production one.
- The asyncpg pool has no JSONB codec. JSONB columns come back as text, so parse them, and write them as json.dumps(...) with a ::jsonb cast.
- Lock order for stock: lock product rows (services.stock.lock_products) before lock_levels. A tenant-row lock taken before an audit insert must use FOR NO KEY UPDATE, or it deadlocks with the audit trigger's advisory lock.

## Priority D: reporting and platform
- [x] REQ-BR-008 — Reporting and compliance (`test_reports_and_admin.py`)
- [x] REQ-BR-009 — Public storefront and marketplace (`test_public_and_lifecycle.py`)
- [x] REQ-BR-010 — Admin and platform controls (`test_reports_and_admin.py`)

## Definition of done
- Requirement is traceable to a business requirement ID.
- Acceptance criteria are explicit.
- Verification evidence exists or the gap is documented as a technical debt item.
- Documentation and tests reflect the latest behavior.

## Runs from 2026-12-24 to 2026-12-27 (moved here on 2026-12-29)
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
