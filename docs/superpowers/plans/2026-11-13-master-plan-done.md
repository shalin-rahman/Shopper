# Master plan: finished sessions (archive)

Moved from the [master plan](2026-11-13-master-plan.md). History only: nothing here is to be done.

## Tracker rows as they were

| ID | Session | Needs | Status | Notes |
|---|---|---|---|---|
| D3 | DB: marketplace search lists trialing and past_due shops (migration 035) | D2 | done | 2026-11-27: 035 applied twice on shopper_verify; integration 28 passed, 0 skipped (the trialing/past_due test now also checks marketplace search; the blocked-status test now also covers `deleted`); unit 369 passed / 35 skipped (+4 in test_migration_035.py) |
| D2 | Tests: marketplace search and suspended tenant on a real DB | A4 | done | 2026-11-27: integration 28 passed, 0 skipped; unit 365/35 (the 4 new tests skip without the integration env). Suspended, canceled and pending shops also drop out of marketplace search. Found: `search_public_marketplace_products` (026) lists only `active` shops, so trialing and past_due shops can sell but are not in the marketplace. User chose to list them: session D3 |
| D1 | Tests: DB-backed product, invoice, return and refund flows | A4, C2 | done | 2026-11-27: integration 24 passed, 0 skipped; unit 365/31 (the new tests skip without the integration env). Review of 033 found that stock with no cost layers sold at cost 0; user chose to fix it in 033: `cost_layers.transaction_id` is now nullable and each product with stock and no layers gets one layer at its WAC or buy price (sixth test covers it). Not fixed: damage, expired, gift_out, return_out and transfer movements never touch cost layers (same as 013). Also `core/db.py` now sets the pools to None on shutdown, so a later test in the same run does not pick up a closed pool. |
| P0 | Commit pending work, LF line endings, sync docs and agent memory | none | done | 2026-11-13: API 318/19, ng build ok |
| A1 | API: tenant settings readable by all staff | none | done | 2026-11-22: API 320/19 |
| A2 | API+web: gateway return and IPN URLs | none | done | 2026-11-22: API 330/19, web 64 passed, ng build ok |
| A3 | API: typed bodies and roles for money and staff endpoints | none | done | 2026-11-22: API 354/19; no web form posts these routes, so no web change |
| A4 | API: make test_pos_e2e run against the scratch DB | none | done | 2026-11-27: integration 18 passed, 0 skipped; unit 364/25. The test found that every stock-in movement failed on a real DB since 013: the BEFORE INSERT trigger added a cost_layers row before its stock_transactions row existed (FK violation, old one-column FK too). Fixed by new migration 033_cost_layer_after_insert.sql (cost layer and WAC now AFTER INSERT; 'out' stays BEFORE) with test_migration_033.py; applied twice on shopper_verify. F2 moves to migration 034 |
| B1 | Web: tenant settings store, theme and language after login | A1 | done | 2026-11-22: web 78 passed, ng build ok |
| B2 | Web: nav by role and module, module guard, module switches | B1 | done | 2026-11-22: web 89 passed, ng build ok |
| B3 | Web: warn before leaving /settings with unsaved changes | none | done | 2026-11-22: web 93 passed, ng build ok |
| B4 | Web: translate home, accounting, customers, expenses | none | done | 2026-11-22: web 96 passed, ng build ok. Shared data grid now pipes `label` through transloco; page headers wrap at 360 px |
| B5 | Web: translate inventory, invoices, procurement, staff, suppliers | B4 | done | 2026-11-22: web 97 passed, ng build ok. Also checkout gateway labels; added missing `suppliers.addTitle`; invoice cancel prompt and error fallback go through TranslocoService |
| B6 | Web: Playwright checks (settings 360 px Bangla) and page look-over | B2, B3, B5 | done | 2026-11-22: e2e 37 passed, twice in a row (`npm run e2e`, all API calls stubbed, so no DB). Stable enough for G1 to add to CI. Web 97 passed, ng build ok. Fixed 360 px overflow on home, procurement tabs, suppliers with wrap/padding classes. Note: settings-page.component.scss is 2.9 kB, over the 2 kB soft limit (4 kB fails the build). Left as is by choice. If it grows, move the receipt preview into its own component and .savebar into styles.scss. |
| B7 | Web: Bangla letter-spacing and pale tints | B6 | done | 2026-11-22: web 97 passed, build clean, e2e 37 passed (each Bangla page now also fails on letter-spacing). Letter-spacing is off under `[lang\|=bn]`, not `:lang(bn)`: the build's CSS optimizer drops `:lang`. All `text-slate-300/400/500` now `text-shopper-muted` (new Tailwind color from `--shopper-muted`). Found in B6 look-over. `tracking-widest` and `tracking-[0.2em]` split Bangla letters (data grid headers, stat labels on 9 pages); turn letter-spacing off under `:lang(bn)` in styles.scss. Grid empty text `text-slate-300` is too pale; move hard-coded `slate-*` text to a `--shopper-*` muted token. Check with `E2E_SHOTS=1 npm run e2e`. |
| C1 | DB: migration 032, tenant-qualified foreign keys | none | done | 2026-11-27: API 360/19. The 35 links match every one-column FK in shopper_verify. Precheck takes po_lines' tenant from its purchase order, since po_lines has no tenant_id before 032 |
| C2 | DB: apply 032 on scratch, cross-tenant FK integration tests | C1 | done | 2026-11-27: precheck all 0; 032 applied and rerun on shopper_verify (35 `_tfk` FKs). Integration 17 passed, 1 skipped (test_pos_e2e, A4); unit 360/25 (new file skips without DB). Applied with asyncpg as postgres: psql is not on PATH, and shopper_verify has no platform.schema_migrations table |
| E1 | Mobile: API URL, shop code and request headers | none | done | Code implemented (`ApiConfig.baseFor`, `AppPreferences` `tenant_code`/`branch_id`, `X-Shopper-Tenant`/`X-Shopper-Branch`, `api_config_test.dart`, `shopper-mobile/README.md`). **Verified 2026-12-11:** `flutter test` 35 passed, `flutter analyze` no issues (after review fixes: logout and shop switch refused while sales or stock are unsynced). Closed in G3 (2026-12-19). |
| E2 | Mobile: login matches the API | E1 | done | Code implemented (`/tenant/auth/login` + JWT `exp`/`uid`/`role`, `AuthBloc` startup check & session-expiry listener, `LoginScreen` gated from `main.dart` with EN/BN l10n, shop code saved only after login success, logout clearing token/`tenant_code`/`branch_id`, `utf8.decode(response.bodyBytes)`). **Verified 2026-12-11:** `flutter test` 35 passed, `flutter analyze` no issues (after review fixes: logout and shop switch refused while sales or stock are unsynced). Closed in G3 (2026-12-19). |
| E3 | Mobile: products from /pos/sync, remove dead calls | E1 | done | Code implemented (`fetchPosCatalog()`, `branch_id` saved, numeric/Decimal-string mapping, `utf8.decode(response.bodyBytes)` for Bangla, `SyncOrdersUseCase` DI registration, `syncAdjustments` `'qty'` payload). **Verified 2026-12-11:** `flutter test` 35 passed, `flutter analyze` no issues (after review fixes: logout and shop switch refused while sales or stock are unsynced). Closed in G3 (2026-12-19). |
| E4 | Contract check: openapi.json and a mobile path test | E2, E3 | done | Added `apps/api/scripts/export_openapi.py`, `test_openapi_current.py`, `shopper-mobile/test/api_paths_test.dart`, and minimal route stub `docs/openapi.json`. **Verified 2026-12-11:** `export_openapi.py` regenerated `docs/openapi.json` (63 paths); `pytest -q` 384 passed, 36 skipped; `flutter test` 35 passed. Closed in G3 (2026-12-19). |
| F1 | Web: branches screen | B2 | done | Added `BranchService`, `BranchesPageComponent` (+ `.spec.ts`, checkbox revert on failed toggle, `--shopper-danger` token), `/branches` admin route & `NAV_ITEMS` entry, `en.json`/`bn.json` (288 keys), `e2e/fixtures.ts` (`manager` default, `admin` only for `/branches`). `ng build` & `ngc --noEmit` pass. **Verified 2026-12-11:** `ng test` 101/101, `npm run e2e` 40 passed, `ng build` OK. Closed in G3 (2026-12-19). |
| F2 | DB+API: branch on invoices and POS sales (migration 034) | C2, D1 | done | Added `034_invoice_branch.sql` (backfills from `'sale'` `stock_transactions` first, then main branch), `test_migration_034.py`, `InvoiceOut.branch_id`, `branch_id` persistence & branch-scoped `issue`/`cancel`/`return`, `test_commerce_flows.py` branch test. **Verified 2026-12-11:** 034 applied twice on `shopper_verify` (no issued invoice left without a branch; drafts stay NULL); `pytest -q` 384 passed, 36 skipped; integration 29 passed. Review added branch checks on issue, cancel and return. Closed in G3 (2026-12-19). |
| G1 | CI: run on dev, dev2, dev_gStudio, add web unit tests and Flutter | none | done | Updated `.github/workflows/ci.yml` with `dev`/`dev2`/`dev_gStudio` triggers, `npx ng test --watch=false --browsers=ChromeHeadless`, and `mobile` Flutter job. **Verified 2026-12-11:** YAML parses (jobs api-tests, web-build, mobile, compose-config, docker-build-push); `docker compose config --quiet` exit 0. First CI run still pending. 2026-12-23: first green run on 551b331. |
| G2 | Repo: remove one-off scripts, mark old docs historical | none | done | Removed `fix_kwargs.py`, `fix_routers.py`, `fix_sql.py`, `refactor.py`, `scratch/clean_emojis.py` and duplicate root `TODO.md` / `ShopperRequirments.*` / `.github/.github/workflows/ci.yml`; kept historical banners on legacy docs. **Verified 2026-12-11:** the scripts were still in the tree on review; now removed with the AI Studio files (`package.json`, `bun.lock`, `server.mjs`, `.aistudio/`, `public/`). Root `ShopperRequirments.txt` kept: it has 74 lines the `docs/` copy lacks. `pytest -q` 384 passed. Closed in G3 (2026-12-19). |
| F3 | DB: reapply the changed 034 on shopper_verify, rerun integration | F2 | done | 2026-12-18: 034 applied twice on shopper_verify (fk 1, indexes 2, issued_without_branch 0); integration 29 passed, 0 skipped; unit 414/36. |
| H3 | Web: settings page styles under 2 kB | none | done | 2026-12-19: receipt preview moved to its own component, save bar to `styles.scss`; ng test 115, build without warnings. |
| I0 | Owner login (web+mobile), shop delete, `run_local.bat` | none | done | 2026-12-18: API 414/36, web 110, mobile 52, flutter analyze clean. Files and Redis keys of a deleted shop: nothing to clean (see I0). |
| I1 | DB+API+web: shop deletion record, owner-only delete (migration 036) | none | done | 2026-12-19: migration 036 applied twice on `shopper_verify`; API 419 passed, web 118 passed. |
| I2 | OpenResty login rate limit, bcrypt off the event loop | I1 | done | 2026-12-19: `shopper_login` zone, bcrypt in a thread pool; API 422 passed. Emulator and nginx runtime check not run. |
| I3 | Mobile: owner login and offline messages, picker Close | none | done | 2026-12-19: owner login message and offline message in EN/BN, picker Close; flutter test 55, analyze clean. Emulator check not run. |
| I4 | Mobile: home shows today's local numbers, fix action overflow | I3 | done | 2026-12-19: home reads today's sales, unsynced and low stock from the phone DB; badge and sample card gone; flutter test 57, analyze clean. Emulator check not run. |
| G3 | Docs close-out (README, DEPLOY, ARCHITECTURE_MAP, spec, tasks, AGENTS) | F3, H3, I1, I2, I3, I4 | done | 2026-12-19: docs closed; API 422/36, web 118, e2e 40, flutter 57 |
| H1 | Requirements: fold the root `ShopperRequirments.txt` into `docs/ShopperRequirements.txt` | user decision | done | 2026-12-11: root copy deleted (user chose option 1). On 2026-12-23 the `.txt` and `.docx` were merged into `docs/ShopperRequirements.md`. |
| H4 | Repo: remove stray untracked copies | user decision | done | 2026-12-11: removed root `ARCHITECTURE_MAP.md` (`cmp` equal to the docs copy) and `shopper-mobile/COMPONENTS_README.md`, `THEME_SYSTEM.md`, `VALIDATION_README.md`. |
| M1 | Repo: merge dev_gStudio (incl. dev2) into dev, keep dev's own features | none | done | 2026-12-22: base is dev_gStudio; dev's commit cdb5d13 was an older, unverified copy of E1–G2 plus new work. Kept from dev: ledger fixes (migration renumbered 036 → `037_ledger_and_account_fixes.sql`), customer/supplier/staff PATCH, collection and expense double entry, Bangla PDF receipt, dunning audit rows, /health service breakdown, web reports/register/marketplace pages and health badge, mobile VAT in cart, printer settings, analytics/VAT/inventory-summary screens. Re-removed the AI Studio files and duplicate docs (G2, H4); restored docker-compose env vars that dev's old copy dropped. Review fixes: `/pos/sync` sends `default_vat_rate_pct` (mobile no longer calls /settings on every sync), invoices list no longer waits for customers, feature routes lazy-loaded (initial bundle 415 kB, was 579 kB), specs fixed for invoices/login. API 436/39, web 122, e2e 43, ng build no warnings. |
| M2 | DB: apply 037 on shopper_verify, run integration incl. `test_reports_and_admin.py` | M1 | done | 2026-12-23: fresh `shopper_verify` in a temporary PostgreSQL 16 container (local Postgres is no longer installed), 002–037 applied by `database/init`, 037 rerun twice more; integration 32 passed, 0 skipped; unit 436/39. |
| H2 | CI: commit the work and watch the first CI run | G3, H1, H4, M2, user commit | done | 2026-12-23: the workflow has run on GitHub and always failed in `mobile` (unpinned Flutter; behind it a const compile error and two missing asset folders). Fixed in the tree and checked on Flutter 3.41.5 (analyze clean, 66 tests); needs commit and push. Added 2026-12-20, also unrun: `.github/workflows/codeql.yml`, `.github/workflows/link-check.yml`, `.github/dependabot.yml`. Check them in the first run too. The link check may list dead links in older docs. Pushed as 551b331: CI and CodeQL green; docker-build-push skipped (runs only on main/master, which do not exist). Link check not yet run (weekly, pull request or manual). |
| N1 | CI: publish images from `dev`, after the tests pass | H2 | done | 2026-12-23: `docker-build-push` runs on push to dev/main/master, needs the four test jobs, and only warns while `DOCKER_REGISTRY` is unset (X8). The three images build locally. Not yet run on GitHub. |
| N2 | Repo: group Dependabot minor and patch updates | H2 | done | 2026-12-23: pip, pub and github-actions grouped like npm; YAML parses. Major updates still arrive one by one. 2026-12-24: the `shopper-mobile` pull request (#32) failed in `flutter pub get`; versions that Flutter 3.41.5 cannot take are now ignored (`shopper-mobile/README.md`, "Package updates"). |
| N3 | CI: first run of the link check | H2 | done | 2026-12-23: run locally with lychee: 16 dead `file:///` links, all in `docs/AI_*`; those files are now excluded; 0 errors. Not yet run on GitHub. |
| N4 | Runtime check of the I2 login rate limit | I2 | done | 2026-12-23: on the built OpenResty image, HTTP and HTTPS: 6 sign-in requests pass, then 429; other API routes not limited. Stand-in upstreams, so passed requests gave 502. |
| N5 | Docs: bring `spec.md` and `tasks.md` up to date | N1, N2, N3, N4 | done | 2026-12-23: the admin and role DB tests that `spec.md` called missing are in `test_reports_and_admin.py`; requirement checkboxes ticked where evidence exists. |
| N6 | CI: commit and push N1 to N5, watch the run | N5, user commit | done | 2026-12-23: CI and CodeQL green on e0c5f71. |
| K1 | Product catalog import, shop profile and logo on papers, price tags, mobile scanning, linked variants, more product fields, batch and expiry (migrations 038 to 040) | none | done | 2026-12-23, committed in d9a7439: API 457 unit and 33 integration passed; web 127 unit, 46 e2e, build ok; Flutter 71, analyze clean (S1's later API run: 458 and 34). Not tried: scanning with a real phone camera; edit and variant forms not looked at with products in the list. |
| S1 | API: sale date, order number clash, Bangladesh dates | none | done | 2026-12-23: API unit 458 passed; integration 34 passed, 0 skipped (fresh `shopper_verify`, 002 to 040). Beyond the first list of files: each shop transaction sets the `Asia/Dhaka` time zone, so SQL dates and printed times are right too. |
| V4 | CI runs everything | none | done | 2026-12-23: new job `api-integration` (all migrations, 024 and later twice, fails on any skip), `npm run e2e` in the web job, publishing needs both. Checked here with the same commands: 41 passed, 0 skipped; YAML parses. Committed in 04345cb; green on GitHub on 8b3e9e2. |
| S10 | API: full returns, money to 2 decimals, sync deadlock, who sold | S1 | done | 2026-12-23: migration 041 applied twice on `shopper_verify`; API unit 468 passed; integration 41 passed, 0 skipped. Six of the seven new integration tests fail on the old routers. Committed in 04345cb. |
| S2 | Mobile: honest sync, automatic sync, change due | S1 | done | 2026-12-23, committed in 04345cb: mobile 90 passed, analyze clean. A sale made while a sync runs is sent right after it. Order numbers are redrawn when a suffix repeats within one second (4 characters alone repeat in about 1 of 4 runs of 1000). The VAT report now always loads its list; it was blank after a sale. Not tried on a phone. The fixed English on the VAT report, Business Analytics and Inventory Summary screens was translated later the same day. The unused `Order.validate()` was removed later, with raw English error messages and English product names in Bangla (`lib/core/localized_text.dart`). |
| S5 | API: check staff on every request, reset passwords | none | done | 2026-12-23: migration 042 applied twice on `shopper_verify`; API unit 473 passed; integration 49 passed, 0 skipped; web 131 unit, 48 e2e, build ok; committed in 8b3e9e2. Sign-in locks the staff row, so a session opened during a reset is ended too. Also fixed: adding staff without a full name gave a server error (it now takes the username). Beyond the first list of files: `test_rls_isolation.py` (its tokens named staff that did not exist), a staff page spec and an e2e case. Roles on the staff page are translated. Found, not fixed: `test_commerce_flows.py` replays 033 and leaves its stock function in place of 040's, so a second integration run on the same database fails in `test_catalog_import`; use a fresh one. |
| S3 | DB+API: pay, collect and refund on an invoice | S10 | done | 2026-12-23: migration 043 applied twice on `shopper_verify`; API unit 479 passed; integration 60 passed, 0 skipped. **Do not release before S4**: the present web collection form gets 422. `apply` also takes a `request_id` (Shared rules). A return with `refund` on an invoice where nothing is due back makes no refund row and is not an error. |
| S4 | Web: take payment, collect a due, refund | S3 | done | 2026-12-23: web 147 unit, 50 e2e, build ok; API unit 479 passed; integration 61 passed, 0 skipped; committed in 0371d18. The user added API files to the session: `InvoiceOut` lacked the buyer's name and phone; the public checkout route shares that schema and leaves both out. "Take payment" is hidden when nothing is due (an unpaid invoice returned in full stays `issued`). The return form also offers "refund later". S3 and S4 can now be released together. Found, not fixed: a return without a refund has no `request_id`, so a retry after a lost answer can record it twice; the pickers list the newest 100 invoices of each kind. |
| S6 | Web and mobile: show each role only what it may do | S5 | done | 2026-12-23: web 154 unit, 50 e2e, build ok; mobile 108 passed, analyze clean; committed in 63e0b8a. A test checks that each page opens for exactly the roles that see it in the menu. Mobile: a refused (403) stock change shows a notice on home, products and stock; loading the products now sends waiting stock changes, one run at a time, so a manager's sign-in is enough; logout keeps the shop code while a change waits, or a switch of shop would wipe it. Which changes were refused is remembered until the next sign-in or restart, then each is tried once more. Not tried on a phone. Found, not fixed: `/inventory/adjust` takes no `request_id`, so a stock change resent after a lost answer is counted twice. |
| S7 | API: enforce the roles | S6 | done | 2026-12-23: API unit 480 passed; integration 112 passed, 0 skipped (51 new); committed in 662cc9e. Not in the table, so decided here: editing a supplier and the lists of supplier payments and purchase returns need an accountant; the Mushak 6.5 paper follows stock history. A cashier who cancels an issued or paid invoice gets 403. Outside the Files list: `MANAGER_ROLES` in `core/dependencies.py`, and `test_invoice_issue.py` now cancels as a manager. |
| S8 | API+web: find any invoice, true home totals, marketplace | S4 | done | 2026-12-23: API unit 480 passed; integration 115 passed, 0 skipped; web 165 unit, 51 e2e, build ok; committed in 662cc9e. Decided here: `due_created` is what is owed now on the sales of the range; a till payment counts on the sale's day and an old collection on its own day; `collected` gives received and refunded per method. The home page keeps its VAT card (from the VAT register) and shows a dash, not 0, when a total does not load; its month now starts on the Bangladesh date. Outside the Files list: the e2e fixtures and one e2e test. Not done: the collection pickers on the customers page still list the newest 100 invoices. |
| S9 | Gate: one shop day, end to end | S2, S3, S4, S5, S6, S7, S8, S10 | done | 2026-12-24: API unit 480 passed; integration 116 passed, 0 skipped (migrations 002 to 043); committed in 050515f. No fault found in the API. The new test fails, as it should, on each of five faults put into a copy of the API. **Not done: the phone check** (sell offline, reconnect, see the sale on the web), because there is no phone or emulator here; it stays open in X7. Outside the Files list, with the user's agreement: `test_reports_and_admin.py` asked for the UTC date, so it failed from 00:00 to 06:00 Dhaka time |
| S11 | API+web+mobile: a repeated stock change or return counts once | S9 | done | 2026-12-24: migration 046 applied twice on `shopper_verify`; API unit 502 passed; integration 137 passed, 0 skipped (21 new); web 171 unit, 51 e2e, build ok; mobile 110 passed, analyze clean; committed in 050515f. Decided here: a repeat is still answered after the product was switched off; a repeated return that adds a refund the first one did not make is 409, unless nothing is due back. Limit: a stock change stores its reason, not the `type` beside it, so the same id with the same `reason_code` and another `type` of the same direction is taken as a repeat (no client of ours does this). Outside the Files list: `test_credit_note_vat.py` expects the new column in the insert. Not tried on a phone. |
| V5 | Backup and restore | none | done | 2026-12-24: `infra/backup/test.sh` passes (scratch databases backed up, dropped and restored; rows per table, policies and grants equal) and notices each of seven faults put into a copy of the script; the steps in DEPLOY.md were tried through Compose with `shopper_verify`; API unit 507 passed, 144 skipped; integration not rerun (no API or migration change); committed in da4d5bb. Decided here: a backup runs at the first start and then after 02:00 Dhaka time, retried each hour; the weekly copy is the first of the week; row counts are taken in the same snapshot as the dump. Outside the Files list: the test `infra/backup/test.sh`. Added later the same day at the user's request: CI job `backup-restore`, which publishing needs; not yet run on GitHub. Not tried with a real S3 provider. |
| V1 | Tax numbers for customers and suppliers | S9 | done | 2026-12-24: migration 047 applied twice on `shopper_verify`, also over old rows; API unit 529 passed, 153 skipped; integration 147 passed, 0 skipped (9 new); web 179 unit, 52 e2e, build ok; mobile 122 passed, analyze clean; committed in f0fd719. Decided here: a TIN still satisfies the 200,000 rule, as before; the buyer number is filled in on the invoices page by an accountant, manager or admin (`POST /invoices/{id}/buyer`) and a stored number cannot be changed there (since S12 a manager may correct it); a till sale tied to a customer with a number takes the customer's name and number together; old invoices with a customer took the customer's present details; the till only warns, it does not take the number. Also: Mushak 6.3 now prints the buyer (it had none), and 6.10 shows address and number. Left for V2: supplier numbers in 6.1. Not tried on a phone. |
| S12 | API+web: a repeated expense, supplier payment, supplier return or transfer counts once | S9 | done | 2026-12-24: migration 048 applied twice on `shopper_verify`; API unit 534 passed, 179 skipped; integration 173 passed, 0 skipped (26 new); web 185 unit, 53 e2e, build ok; mobile not rerun (no change there); committed in 1a8c495. Decided by the user: the same id with another `payment_no` or `ref_no`, or a return from another branch, is 409; descriptions and reasons are not compared. Also decided by the user, left over from V1: a manager or admin may correct a buyer number stored on an invoice (`POST /invoices/{id}/buyer`, button on the invoices page); the 6.3 lines and the 6.7 lines of its credit notes follow; the old number is not recorded until U12. Outside the Files list: `once_per_request` in `services/payment_settlement.py`, one line of `test_procurement_stock.py`, and the files of the buyer correction (`invoices.py`, `services/buyer.py`, `schemas/invoice.py`, `test_party_tax.py`, web invoices files, `en.json`, `bn.json`, `layout.spec.ts`). |
| T1 | DB+API: ledger posting service, sales side | S12 | done | 2026-12-24: migration 049 applied twice on `shopper_verify`, also over a shop with old ledger rows (dates by Dhaka midnight, balances and audit log unchanged); API unit 563 passed, 198 skipped; integration 192 passed, 0 skipped (19 new); web and mobile not rerun (no change there); no route or schema change, `docs/openapi.json` is current; committed in b45b739 (not pushed on 2026-12-24). **Not to be released before T2 and T3.** Decided by the user: a gateway payment without an invoice is an advance (`2300`); `POST /payments` refuses any currency but BDT, and an older foreign payment that still completes is logged, not posted; each line carries its own branch (money where it was taken, `1100` at the invoice's branch) and `1900` Between branches makes every branch balance. Decided here: a sale and its cost are one journal; `2200` takes the VAT of the lines, as the VAT register does; a cancel reverses at the cost the goods came back at; a web invoice is dated the day it is issued, like its 6.3; a gateway refund stays at the invoice's branch. `storefront.py` needed no change: it only starts payments. Outside the Files list: `services/payment_gateway.py` (reading `module_access` crashed every online payment and IPN on a real database), `seed.py`, a comment in `test_own_database.py`, and unit fakes. For T3: `2300` has no opening amount, so an advance taken before 049 and refunded after leaves a debit there. |
| T2 | API: ledger posting, purchase, stock and expense side | T1 | done | 2026-12-24: migration 050 applied twice on `shopper_verify`; API unit 581 passed, 238 skipped; integration 232 passed, 0 skipped (40 new, run in parts); web 198 unit, 54 e2e, build ok, the three changed forms looked at in 360 px Bangla; mobile not rerun (no change there); committed in 8ddbfcd (not pushed). **Not to be released before T3.** Decided here: opening stock and a raised product total post to `3000`, a lowered total to `5002`; stock on supplier credit makes a received purchase order `DR-<date>-<id>`, so it shows in what the shop owes; a payment above what is owed is 409 unless marked as an advance; transfers only between `1000` to `1003` and `3000`. Four T1 tests now expect the opening stock journal. Outside the Files list: `services/ledger.py`, `services/stock.py`, web procurement and accounting pages (the advance and the limited accounts need them), `layout.spec.ts`. |
| T3 | DB+API+web: opening balances | T2 | done | 2026-12-24: migration 051 applied twice on `shopper_verify`; API unit 598 passed, 12 skipped without `tests/integration`; integration 241 passed, 0 skipped (9 new, run in four parts); web 208 unit, 58 e2e, build ok, the form looked at in 360 px Bangla; mobile not rerun (no change there); committed in 209d0a7 (not pushed). Decided here: `as_of` means the end of that day, and a day before the last one entered is 409; an amount left out stays as it is; the money is for the whole shop and is posted at the main branch; `accounts.opening_as_of` keeps the day, so an owner who enters 0 is not asked again. Added beyond the text: `2300` is opened too (asked for in the T1 row); each old day with one-sided collections gets its other side on `3000` (reference type `legacy`, no journal id), or the trial balance of T4 could not be zero. Outside the Files list: `services/ledger.py` (`signed_line` made public), `test_typed_bodies.py`, `test_role_matrix.py`, web e2e. Fixed on the page: total liabilities were shown below zero. Known limit: old dues are opened at the main branch, so a later payment at another branch's invoice leaves `1100` per branch off; the shop's total is right. |
| S13 | API+web: sales by day, for any date range | S8, T3 | done | 2026-12-24: API unit 598 passed, 12 skipped without `tests/integration`; integration 247 passed, 0 skipped (6 new, run in five parts); web 226 unit, 59 e2e, build ok, looked at in 360 px Bangla; mobile not rerun (no change there); no migration; not committed. Decided here: VAT is the VAT sold less the VAT returned that day; the totals are the first row on the page and the last in the file; the headings of the file are English, like the 6.3 export; ranges still running end today. Outside the Files list: `invoices-page.component.ts` and its spec (the list had to read the day from the address), `features/reports/save-blob.ts`, `reports-page.component.spec.ts`, `layout.spec.ts`. Fixed on the page: the VAT, 6.1 and 6.10 tables used a date format that cannot read the API's DD-MM-YYYY dates; a slow answer for another tab could replace the present one. |
| S14 | API+web: small faults of the back office (month total, dates, stock types, invoice search) | S13 | done | 2026-12-24: API unit 598 passed, 12 skipped without `tests/integration`; integration 249 passed, 0 skipped (2 new, run in four parts); web 236 unit, 60 e2e, build ok, looked at in 360 px Bangla; mobile not rerun (no change there); no migration; not committed. Decided here: one search field in the collection form narrows both lists (the customer's invoices and the till sales); a chosen invoice that the search takes off the list is no longer chosen; the expense list has 50 rows a page and `limit` is at most 500; categories without spending in the dates are not listed. One fact was wrong: `CURRENT_DATE` in `GET /inventory/expiring` was already the Bangladesh day inside a shop transaction (S1); it now uses `shop_today()` as rule 2 says, so a test can set the time. Seen, not changed, now in U13 rule 8 and U14 rule 5: categories and payment methods in the expense and collection lists are in English; the four totals on the stock page count only the newest 100 movements. |
| T4 | API+web: trial balance, profit and loss, balance sheet, cash book | T3 | done | 2026-12-24: API unit 598 passed, 12 skipped without `tests/integration`; integration 263 passed, 0 skipped (14 new, run in four parts); web 244 unit, 61 e2e, build ok, looked at in 360 px Bangla; mobile not rerun (no change there); no migration; not committed. Decided here: every report takes `date_from`, `date_to` and an optional `branch_id`; an accountant may read any branch, as in the older reports; lines from before 049 have no branch and count at the main one, where 051 opened the books; a closed branch keeps its reports; the balance sheet shows profit before the dates and in the dates as two lines under equity; an expense line without a record shows as "Other expenses"; `ledger` takes `account` (default `1000`), 100 lines a page, at most 366 days, and its file has every line; the web offers `1000` to `1003`; file headings are English, like the 6.3 export. Outside the Files list: `reports-page.component.spec.ts`, web e2e, `test_role_matrix.py`. Seen, not changed, now in U14 rules 6 and 7. |
| T5 | API+web: customer and supplier statements, credit limit | T4 | done | 2026-12-24: migration 052 applied twice on `shopper_verify`, also over a shop with data; API unit 614 passed, 12 skipped without `tests/integration`; integration 309 passed, 0 skipped (34 new and 12 role checks, run in five parts); web 264 unit, 66 e2e, build ok, looked at in 360 px Bangla; the PDF looked at in both languages; mobile not rerun (no change there); not committed. The user decided D29 to D31. Decided here: `credit_unlimited` on the customer tells "no limit" from "use the shop's default"; `credit_allowed = false` means nothing may be left unpaid; the opening due is saved on the same row again when corrected, never below what is already paid on it; one opening due per customer or supplier; statements are at most 366 days, a customer's for all staff and a supplier's for accountants and above; a cashier may not go above the limit even with the override; an invoice allowed above the limit is flagged like a till sale (`over_credit_limit`), and the home page counts them with a link to the list. New package: `uharfbuzz`, without which reportlab does not join Bangla letters. Outside the Files list: settings schema, router and page; `services/party.py`, `statement_pdf.py`, `buyer.py`; `reports.py`, `procurement.py`, `receipts.py`, `storefront.py`; web invoices, procurement and home pages and `invoice.service.ts`; `test_role_matrix.py`, `test_api_fixes.py`; web e2e. Seen, not changed, now in U4, U5, U6, U7, U13 and V12. |
| T6 | Gate: the books always balance | T5 | done | 2026-12-24: API unit 614 passed, 12 skipped without `tests/integration`; integration 316 passed, 0 skipped (7 new, run in six parts); web and mobile not rerun (no change there); no migration or route; not committed. No fault was found in the API: the random run also passed with 20 other seeds, and it failed as it should with each of three faults put into a copy of the API (VAT of returns, price of supplier returns, `1900`). The script was also run as `shopper_migrate` and with the Render command, on a scratch database, not on Render. Decided here: a line for an account the shop does not have is a difference; in the random run, a kind of event that has not happened yet is chosen more often, so every kind happened with each seed tried. Found for U1: quantities with 3 decimals make the check on `1200` report differences that are none (see U1). |
| U1 | DB+API: decimal quantities by unit | S9 | done | 2026-12-24, committed in e996685: API unit 672 passed, 12 skipped without `tests/integration`; integration 319 passed, 0 skipped (3 new, run in six parts); web and mobile not rerun (no change there); no migration or route. The `1200` check was settled by the user: 0.00005 for each line on `1200`, and configurable, built as the option `--line-rounding` of `check_books.py` (0 is strict; another value than the usual one is printed). The random run now weighs two of its three goods in 3 decimals; it also passed with 16 other seeds. Outside the Files list: `routers/suppliers.py` (its return takes a quantity), `scripts/check_books.py`, `test_check_books.py`, `tests/unit/line_money.json` (the value table), fakes of seven unit tests, `docs/openapi.json` (one description). Decided here: a return may always bring back all that is left, even 1.5 pieces sold before the rule; issuing a draft and receiving an order do not check again; an invoice line without a product may have 3 decimals; a product's unit cannot change to pieces while its stock is not whole; other edits of such a product still work; the reorder level is not checked; `/pos/sync` also sends `unit`. Added the same day at the user's request, after e996685: the Bangla names কেজি, কে.জি., কিলো, কিলোগ্রাম, গ্রাম, লিটার, মিলি, মিলিলিটার, মিটার, ফুট, ফিট and গজ count as weighed; API unit then 691 passed; committed in b152e0f. Integration was rerun with them in U2 (2026-12-25): 328 passed, 0 skipped. Found for U2: purchase lines are not in whole paisa (see U2); for U7: the text receipt prints no paisa. |
| U2 | DB+API+web: buy by box, sell by piece | U1 | done | 2026-12-25, migration 053: API unit 706 passed, 12 skipped without `tests/integration`; integration 328 passed, 0 skipped; web 268 unit, 68 e2e, build ok. Decided here: a line is given in units or in packs, never both, and packs are whole numbers; the price of a line comes from the pack price and the piece price is kept at 4 decimals; name and factor of a used pack are fixed (409); a pack is switched off, not deleted, and that frees its name and barcode; a pack without a price costs factor x product price; a return names the invoice line, and without it loose pieces go back before pieces of a box; goods sent back to a supplier are credited in whole paisa, and an order sent back in full ends at 0; goods paid by the owner are posted at their stock value; variants do not copy packs. |
| U3 | Mobile: decimals and packs | U1, U2, S2 | done | 2026-12-25, drift schema 7, no migration: `flutter test` 137 passed, analyze clean; API unit 706 passed, 12 skipped without `tests/integration`; integration 329 passed, 0 skipped; web not rerun (no change there). Not tried on a phone (X7). Decided here: "money to spend" includes VAT; a box and loose pieces of one product are two cart lines; changing the pack keeps the number (3 pieces become 3 boxes) and a part such as 1.5 kg becomes 1; a tap on the products screen adds one piece, and the pack is chosen in the cart or on the scan card; a pack line keeps the pack and its price as JSON on the phone; the seller is also the `created_by` of the sale's ledger entries, and an unknown or malformed `soldBy` falls back to whoever syncs; prices are sent with up to 4 decimals. Limits: 9999 pieces or packs a line, 999999 for weighed goods, which count as one item. Corrected after the first full run: the tax label in the cart footer was too wide for its row; three test files (a tap behind the footer, a version 6 test database without `stock_adjustments`, a matcher inside a record). |
| U17 | API: split `routers/invoices.py` | U2 | done | 2026-12-25, a pure move, no migration: API unit 706 passed, 12 skipped without `tests/integration`; integration 329 passed, 0 skipped; the same counts before and after the split; web and mobile not rerun for it (no change there). `docs/openapi.json` unchanged. Also corrected: a test fake in `test_pos_offline_validation.py` that did not know the `soldBy` query. |
| U18 | DB+API+web: rounding as a shop setting | U2, U17 | done | 2026-12-25, migration 054: API unit 735 passed, 12 skipped without `tests/integration`; integration 341 passed, 0 skipped (12 new, `test_rounding.py`); web 289 unit, 68 e2e, build ok; mobile 137 passed, analyze clean. Answered by the user the same day: the rounding is inside sales income, so migration 055 removes account `5003` (steps 8 and the tests below describe it as first built); VAT always keeps 2 decimals; a partial return worth more than the rounded amount still open takes the rounding back at once, so an invoice never goes below 0. Touched outside **Files**: `schemas/report.py`, `scripts/check_books.py`, the web books page, `e2e/fixtures.ts`, `money_test.dart` (skips the `decimals` rows until U19), and tests that knew the old signatures. New in the web: `shared/line-money.ts` and `form-totals.component.ts`. Seen, not changed: the text receipt and its PDF do not print the discount (U7 adds it). |
| U19 | Mobile: the shop's rounding at the till | U3, U18 | done | 2026-12-25, drift schema 8, no migration: `flutter test` 143 passed (6 new), `flutter analyze` clean; the API and web were not changed, so their suites were not rerun. The two settings are read from `/pos/sync` and from the shop settings. Touched outside **Files**: `core/money.dart` (`roundBill`; `lineMoney` takes the decimals), the cart screen, the quantity pad, the receipt text of the sales register and the VAT report ("Rounding" when it is not 0). Not tried on a phone (X7). |
| U7 | Receipts with the shop's name | U3, U19 | done | 2026-12-26, no migration, drift schema unchanged: API unit 750 passed, 12 skipped (12 new); integration 342 passed; `flutter test` 162 passed (19 new), `flutter analyze` clean; web not rerun (no change there). One builder (`lib/core/receipt.dart`) for checkout and register. `/pos/sync` sends `shop` in English and Bangla; the receipt follows the app's language, and a text with Bangla letters prints as an image. Decided here: the paper width (58 or 80 mm, 58 at first) is a setting of the phone, not of the shop, because each till has its own printer. "Received" on the API's receipts is the amount paid, at most the bill, because the API does not store the cash handed over; the till shows cash received and change at the sale only, and a copy shows paid and due. Limits: a copy shows paid and due as they were at the sale, so a later payment on the web is not in it; a copy of another cashier's sale has no cashier name; a sale from before drift schema 5 shows nothing paid. Touched outside **Files**: `services/shop_print.py` (`till_papers`), the order entity and repository, the settings screen, and two rows that did not fit 360 px (register total, settings info). Not tried on a real printer or phone (X7). |
| K2 | Cleanup: untranslated and cut-off app text, sync tooltip, seed script, product forms at 360 px | none | done | 2026-12-23, done before S2 at the user's choice; committed in 4bb203e. Mobile 73 passed, analyze clean; web 127 unit, 47 e2e, build ok; API unit 464 passed, 41 skipped. Seed script ran twice with both data files; customers, expenses and staff name were broken too. Also changed `app_router.dart` (first tab is now "Home"). The product forms fit at 360 px, no web change needed. Not tried on a phone. |
| V7 | Android app signed with the user's own key | none | done | 2026-12-30: the owner's key made and backed up; signed APK 1.0.0+1 built. Not run on a phone. |
| U8 | Low stock, stock count, cost rules | T6, U2 | done | Decided here (2026-12-26): low is a tracked product with a reorder level above 0 and at most that much at the branch; suggested quantity is twice the level less what is there; a count is one open per branch, over the goods the branch has a stock row for; movements after a line is entered are allowed for by comparing with the stock at entry; approving needs a manager; one journal per count, so check_books.py is unchanged |
| U9 | Sales reports | T6, U5 | done | 2026-12-26: sales by product, category, brand, cashier, branch and payment method, cost and profit by day, dues by age, branch and Excel; API unit 760, integration 388, web 314 unit and 79 e2e |
| R7 | Expenses: payee, reference, receipt photo, repeating | U6 | done | 2026-12-27: migration 063, receipt and monthly-expense routes |
| R8 | Size and colour on the scan card, more than one bank account | U4, U6 | done | 2026-12-27: migration 064, till variant choice |
| R5 | Sales: delivery challan, salesperson, terms | U4, U7, U17, R1, R4 | done | 2026-12-27: migration 065, challan PDF, sales by salesperson |
| U13 | DB+API+web: cancel or edit any saved entry, cancel a purchase order, manage categories, change own password | T6, U6, U12, R3, R7 | done | 2026-12-27, migration 066; phone check not run |
| U14 | API+web: purchase, expense and stock reports; Excel and PDF for every report | U9, U13, R4 | done | 2026-12-28, migration 067; phone check not run |
| V8 | API+web+mobile: error reports and an outside check | S9 | done | 2026-12-28, migration 068; phone check not run |
| U15 | DB+API+web: platform billing: trial end and subscription payments | S9, V8 | done | 2026-12-28, with V17 (D34); migration 069 |
| V17 | DB+API+web: reminder to delete a closed shop's data | V8, with U15 | done | 2026-12-28, with U15 (D34) |
| U16 | API+web: platform admin reports | U14, U15 | done | 2026-12-28: `/admin/reports` |
| U10 | Gate: a grocery and a cloth shop | U4, U6, U7, U8, U9, U11, U12, U13, U14, U17, U18, U19, R1, R2, R3, R4, R5, R7, R8 | done | 2026-12-30: a grocery and a cloth shop day, through the API with a check of the books and through the web on a stubbed API; no product fault found. Phone check not run. |
| V2 | Purchases with supplier invoice and input VAT | V1, T6, U13, U14 | done | 2026-12-28, migration 070 |
| V9 | API+infra: security headers and a limit per account | U13 | done | 2026-12-28, migration 071; phone check not run |
| V10 | DB+API+web+mobile: say when prices are old; change a price at the till | U5, U6 | done | 2026-12-29, migration 073; phone check not run |
| V11 | CI: known security faults and code checks | none | done | 2026-12-28; ruff rule B904 is off (50 hits); the two workflows have not run on GitHub yet |
| V12 | API+web: privacy and terms pages, consent, sales total for the platform | V8, U16 | done | 2026-12-28, migration 072; legal text approved 2026-12-28 |
| V13 | Infra: containers do not run as root | V9, V11 | done | 2026-12-29: API and Render images uid 10001, web image uid 101 on 8080; the Compose stack started, signed in and sold once, smoke.sh passed, openresty -t passed. openresty Dockerfile unchanged. CI jobs not run on GitHub |
| V14 | DB+API+web+mobile: how long sent sales stay on the phone, set per shop | U3, U5, U6, V10 | done | 2026-12-29, migration 074; phone check not run |
| V15 | API+infra: server limits as settings, old owner accounts | V9, V13 | done | 2026-12-30, migration 079 |
| V16 | API+web+mobile: operator's details and the buyer-number limit from the server | V12, U5 | done | 2026-12-29; set `OPERATOR_*` on Render before the deploy; phone check not run |
| V18 | API: checks at the start and at sign-in | U13 | done | 2026-12-29, no migration. Before the deploy: remove `CORS_ALLOW_ORIGINS=*` from the `.env` of a server with a real domain, or the API does not start. After it everyone signs in again once. |
| V19 | DB+API+web: limits on the public pages | V9 | done | 2026-12-29, migration 075. Also edited outside Files (user agreed): tenant_context.py and the sign-in page; also conftest.py, admin-platform.service.ts and two tests. API unit 908, integration 514, web 382 unit and 115 e2e. The Compose gateway did not install lua-resty-auto-ssl; fixed the same day, real certificate issuance not tried (tasks.md) |
| V20 | Infra: transport, gateway and Compose hardening | V13 | done | 2026-12-30. What Render sends: not checked live |
| V21 | API: encrypted gateway secrets and a fixed image | V11, V13 | done | 2026-12-29: gateway secrets encrypted, saved through the settings API (no web form); hashed lock file, no test packages in the images. Also added `scripts/make_keys.py`. Waits for the owner: `SECRETS_KEY` on Render, then `encrypt_secrets.py` |
| V22 | Mobile: data on the phone | V10 | done | 2026-12-30: release APK built with a throwaway key (60.1 MB, obfuscated, symbol files made). Not run on a phone. |
| V23 | DB+API: long lists in pages, no query per row, indexes | U13, U14 | done | 2026-12-29, migration 076; release with V24 and V25. |
| V24 | Web: paged lists and search on the server | V23 | done | 2026-12-29; release with V23 and V25. |
| V25 | Mobile: a shop with many products | V23, V14, V22 | done | 2026-12-30; release with V23 and V24. A sale the server refuses leaves local stock reduced until "refresh all". |
| V26 | API+infra: load check and server size | V23, V15 | done | 2026-12-30. 10 users: all under 1 s |
| V27 | API+web+infra: smaller audit findings | V9, V18 | done | 2026-12-30: common passwords refused, admin key limited and kept in memory, token issuer and audience, encrypted local dumps. |
| V28 | Web: Angular 19 or later (before 2027-03-28) | V11 | done | 2026-12-29, Angular 21. |
| V29 | API: "Mushak 6.3" only on a VAT-registered shop's papers (before the pilot) | V2 | done | 2026-12-30, only a registered shop's A4 invoice is Mushak 6.3. |
| V30 | DB+API+web+mobile: VAT after the bill discount (before a VAT-registered shop) | V10 | done | 2026-12-30, the discount is shared over the lines before VAT; migration 077. |
| V31 | DB+API+web+mobile: VAT forms, 6.3 on the receipt and its address, set per shop (before a VAT-registered shop) | V29, V30 | done | 2026-12-30, three shop settings and the 6.2.1 book; migration 078. |
| V32 | DB+API+web: VAT when an advance is received (before a VAT-registered shop) | V30, V31 | done | 2026-12-31, migration 082, not released (D53). Money with no sale named gets no VAT; V3 confirms. |
| V33 | API: refuse schema mode, one lock per shop for web orders | none | done | 2026-12-31: API unit 1015, integration 555 passed, 0 skipped; ruff clean. The race test slows `_order_lines`, else it passes on the old code too. |

## P0. Commit pending work, sync docs and agent memory (done 2026-11-13)

Done in the session that wrote this plan:
- Committed the 2026-11-06 work (storefront URLs, web settings follow-ups, RLS test cleanup) after rerunning the API suite (318 passed, 19 skipped) and `ng build`.
- `.gitattributes`: `* text=auto eol=lf`, CRLF for `.bat/.cmd/.ps1`, binaries marked. Closes the "add .gitattributes" item.
- `.gitignore`: Playwright screenshots and logs, `.angular/`.
- Verified done, no work: "no theme switch under 1024 px except /settings". The header theme dots are `hidden lg:flex` (app.component.html), and /settings has its own theme picker.
- AGENTS.md and CLAUDE.md added for all agents; tasks.md, plan.md, spec.md, README and the plans README point here; tasks.md maps every open item to a session.
- Historical banner added to `docs/Shopper-Refactor-Plan.md` and `docs/COMPREHENSIVE_ARCHITECTURE_SECURITY_REVIEW.md`.

---

## A1. API: tenant settings readable by all staff

**Why:** `GET /v1/tenant/settings` needs a manager, so a cashier's web app never gets the shop's theme, language or modules (B1, B2 need it). The response has no secrets: gateway credentials are only in `TenantSettingsInternalOut`.

**Files:** `apps/api/routers/settings.py`, `apps/api/tests/api/test_api_smoke.py` (or a new `tests/unit/test_settings_roles.py`).

**Steps**
1. In `routers/settings.py`, import `StaffDep` and change `get_tenant_settings(..., _auth: ManagerDep, ...)` to `_auth: StaffDep`. Leave `update_tenant_settings` on `ManagerDep`. In `update_tenant_settings`, the no-change path calls `get_tenant_settings(ctx, _auth, settings)`; keep it.
2. New file `tests/unit/test_settings_roles.py`:
   ```python
   def test_cashier_can_read_settings(client, staff_token_headers):
       assert client.get("/v1/tenant/settings", headers=staff_token_headers).status_code == 200

   def test_cashier_cannot_change_settings(client, staff_token_headers):
       r = client.patch("/v1/tenant/settings", json={"theme_id": "ruby"}, headers=staff_token_headers)
       assert r.status_code == 403
   ```

**Acceptance:** cashier GET 200, cashier PATCH 403, manager PATCH unchanged (existing tests pass).
**Verify:** API unit suite: 320 passed, 19 skipped.

---

## A2. API+web: gateway return and IPN URLs

**Bugs fixed:**
- `ipn_url` is built from `PLATFORM_ROOT_DOMAIN`, which is a bare domain used for Host matching (`shopper.com`). The result has no scheme, no tenant and no `/api` prefix, so SSLCommerz cannot reach it.
- `success_url`, `fail_url`, `cancel_url` point at `/checkout/success|fail|cancel` on the web app. SSLCommerz sends a **POST** there, which the static web server refuses, and the web route `/checkout/:id` would read `success` as an invoice id.

**Files:** `apps/api/services/payment_gateway.py`, `apps/api/routers/storefront.py`, new `apps/api/tests/unit/test_checkout_return.py`, `apps/shopper-web/src/app/app.routes.ts`, new `apps/shopper-web/src/app/features/checkout/checkout-result.component.ts` (+ `.spec.ts`), `en.json`, `bn.json`.

**Steps**
1. `routers/storefront.py` (prefix `/v1/storefront`), add:
   ```python
   from typing import Literal
   from fastapi.responses import RedirectResponse

   @router.api_route("/checkout/return/{result}", methods=["GET", "POST"], include_in_schema=False)
   async def checkout_return(result: Literal["success", "fail", "cancel"]):
       # Gateways POST here; the browser then loads the web page on the same host.
       return RedirectResponse(url=f"/checkout/result?status={result}", status_code=303)
   ```
2. `services/payment_gateway.py`, in `SSLCommerzGateway.initiate_payment`: delete the `api_base = ...` line and build:
   ```python
   api_url_base = f"{storefront_url}/api"  # openresty strips /api and forwards to the API
   ipn_url = f"{api_url_base}/v1/tenant/payments/ipn/sslcommerz?tenant={tenant_subdomain}"
   return_base = f"{api_url_base}/v1/storefront/checkout/return"
   ```
   and set `success_url`, `fail_url`, `cancel_url` to `f"{return_base}/success"`, `/fail`, `/cancel`.
3. `git grep -n "checkout/success\|api.shopper.com\|ipn_url" apps/api` and update any test assertion to the new URLs.
4. Test file `test_checkout_return.py`:
   - POST and GET `/v1/storefront/checkout/return/success` with `X-Shopper-Tenant: demo`, `follow_redirects=False` → 303, `location == "/checkout/result?status=success"`.
   - `/checkout/return/other` → 422.
   - Call `SSLCommerzGateway().initiate_payment` with `httpx.AsyncClient.post` monkeypatched to capture `data`, settings `storefront_public_base_url="https://shop.example"`, subdomain `acme`: assert `ipn_url == "https://acme.shop.example/api/v1/tenant/payments/ipn/sslcommerz?tenant=acme"` and `success_url == "https://acme.shop.example/api/v1/storefront/checkout/return/success"`. Build `TenantSettingsInternalOut` the same way existing payment tests do (`git grep -n "TenantSettingsInternalOut(" apps/api/tests`).
5. Web: in `app.routes.ts` add `{ path: 'checkout/result', component: CheckoutResultComponent }` **above** `checkout/:id`. The component reads `status` from the query string and shows `checkout.result.success|fail|cancel`, or `checkout.result.unknown` for anything else, plus a short line that the shop will see the payment once the gateway confirms it. No guard, no API call.
6. Strings (en / bn): `checkout.result.success` "Payment received. You can close this page." / "পেমেন্ট পাওয়া গেছে। এই পাতা বন্ধ করতে পারেন।", `fail` "The payment did not go through. Nothing was charged." / "পেমেন্ট হয়নি। কোনো টাকা কাটা হয়নি।", `cancel` "You cancelled the payment." / "আপনি পেমেন্ট বাতিল করেছেন।", `unknown` "We could not read the payment result." / "পেমেন্টের ফল পড়া যায়নি।", `pending` "The shop will see the payment once the gateway confirms it." / "গেটওয়ে নিশ্চিত করলে দোকান পেমেন্টটি দেখতে পাবে।".
7. Spec: the component shows the success text for `?status=success` and the unknown text for `?status=x`.

**Acceptance:** gateway URLs reach the API through the tenant host; a POST from the gateway lands the customer on `/checkout/result`; bKash and Nagad still fail closed (no change there).
**Verify:** API suite (+4 or more tests), web tests and build. Note for G3: DEPLOY must say that `STOREFRONT_PUBLIC_BASE_URL` must be host style (no path), because openresty serves `/api/` only at the root of the host.

---

## A3. API: typed bodies and roles for money and staff endpoints

**Bugs fixed:** `POST /accounts/transfer`, `POST /expenses` and `POST /staff` take `body: dict`. Bad input gives 500 (`Decimal("abc")`, `pwd_context.hash(None)`, a bad role hits the enum, a duplicate username hits the unique key). Any cashier can move money between accounts and record supplier payments.

**Files:** `apps/api/schemas/common.py` (or a new `schemas/admin_ops.py`, exported from `schemas/__init__.py`), `routers/accounts.py`, `routers/expenses.py`, `routers/staff.py`, `routers/procurement.py`, new `tests/unit/test_typed_bodies.py`.

**Steps**
1. Schemas:
   ```python
   class AccountTransferCreate(BaseModel):
       from_account_code: str = Field(min_length=1, max_length=50)
       to_account_code: str = Field(min_length=1, max_length=50)
       amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
       description: str | None = Field(default=None, max_length=500)

       @model_validator(mode="after")
       def _different(self):
           if self.from_account_code == self.to_account_code:
               raise ValueError("from and to accounts must differ")
           return self

   class ExpenseCreate(BaseModel):
       category_id: UUID
       amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
       description: str | None = Field(default=None, max_length=500)

   class StaffCreate(BaseModel):
       username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9._-]+$")
       password: str = Field(min_length=8, max_length=128)
       full_name: str | None = Field(default=None, max_length=120)
       role: Literal["cashier", "accountant", "manager", "admin"] = "cashier"
       branch_id: UUID | None = None
   ```
2. Routers: replace `body: dict` with the schema and `body.get("x")` with `body.x`. Keep the response shapes.
   - accounts `transfer_funds`: `auth: AccountantDep` (D2).
   - procurement `record_supplier_payment`: `_auth: AccountantDep` (D2).
   - staff `create_staff`: keep the admin check. Wrap the insert in `try/except asyncpg.UniqueViolationError` → `HTTPException(409, "Username already exists")`. Remove the manual `UUID(str(...))` parse (the schema does it).
3. Web: the accounting page has a transfer form? `git grep -n "transfer" apps/shopper-web/src/app/features/accounting`. If it posts a transfer, hide the form unless `auth.role()` is `accountant`, `manager` or `admin`. Same for the supplier payment form in procurement.
4. Tests (`test_typed_bodies.py`, call the route functions with fake ctx/conn like `test_staff_branch.py` does, or use `client` with tokens):
   - transfer amount `"abc"` → 422, same accounts → 422, cashier → 403, accountant passes validation.
   - expense with non-UUID category → 422.
   - staff create without password → 422, role `owner` → 422, duplicate username → 409.
   - supplier payment as cashier → 403.

**Acceptance:** no 500 for bad bodies on these routes; D2 roles enforced; existing tests pass after updating any that posted dicts.
**Verify:** API suite and web tests/build.

---

## A4. API: make test_pos_e2e run against the scratch DB

**Bug:** `tests/conftest.py` sets `TESTING=1` at import, and `test_pos_e2e.py` skips when `TESTING == "1"`. So it can never run. It also expects a seeded `demo` tenant with `admin/password`.

**Files:** `apps/api/tests/integration/test_pos_e2e.py`, new `apps/api/tests/integration/seed.py`.

**Steps**
1. `seed.py`: `async def seed_demo(migrate_dsn) -> dict` that, as the migrate role, creates tenant `e2e<6 hex>` (status `active`), its `platform.tenant_settings` row, a main branch (`is_main = true`), and a staff `admin` with role `admin` and password `password-e2e` hashed with `passlib` bcrypt (same `pwd_context` as `routers/auth.py`). Return ids and the subdomain. Add `async def drop_tenant(migrate_dsn, tenant_id)` using the same cleanup order as `_cleanup_tenant_data` in `test_rls_isolation.py`, extended with every `tenant_data` table the flow writes (find them with `SELECT table_name FROM information_schema.columns WHERE table_schema='tenant_data' AND column_name='tenant_id'`, delete children before parents, `audit_log` last).
2. `test_pos_e2e.py`:
   - Skip unless `INTEGRATION_TEST=1` and both DSNs are set (same rule as `test_rls_isolation.py`).
   - In the test: `monkeypatch.setenv("TESTING", "0")`, `monkeypatch.setenv("ALLOW_TENANT_OVERRIDE", "true")`, call `clear_settings_cache()`, then `async with app.router.lifespan_context(app):` and `AsyncClient(transport=ASGITransport(app=app), base_url=f"http://{sub}.localhost")`.
   - Keep the flow: login, create product with stock, POS offline-punch one sale, check stock and invoice balance. Fix field names to the current schemas if they fail.
   - `finally:` drop the tenant.

**Acceptance:** with integration env set, `tests/integration` runs 12 passed, 0 skipped; without it, the unit suite is unchanged (318 passed, 19 skipped, or the new count after earlier sessions).
**Verify:** both API commands.

---

## B1. Web: tenant settings store, theme and language after login

**Bugs fixed:** `tenant-bootstrap.ts` runs at app start, before login, and only managers could read settings. So the tenant theme and language are almost never applied. When it does run it sets `data-theme` directly, bypassing `ThemeService`, so the header shows the wrong current theme. `ThemeService` reads `localStorage` without a guard and trusts any saved string.

**Files:** new `src/app/core/tenant/tenant-settings.store.ts` (+ spec), `core/tenant/tenant-bootstrap.ts`, `core/theme/theme.service.ts` (+ spec), `features/login/login-page.component.ts`, `app.component.ts`, `app.config.ts`.

**Steps**
1. `ThemeService`:
   - Export `SHOPPER_THEMES` (the 12 ids) and `isShopperTheme(x): x is ShopperTheme`.
   - `hasSavedTheme(): boolean` (true when storage holds a valid id).
   - Constructor: read storage in try/catch, apply only a valid id.
   - `setTheme(t, opts = { persist: true })`: when `persist` is false, apply and set the signal but do not write storage.
2. `TenantSettingsStore` (`providedIn: 'root'`): signal `settings = signal<TenantSettingsDto | null>(null)`; `load(): Promise<void>` calls `TenantSettingsService.load()`, on success sets the signal and applies:
   - theme: if `!theme.hasSavedTheme() && isShopperTheme(s.theme_id)` → `theme.setTheme(s.theme_id, { persist: false })` (D4).
   - language: if no `shopper.lang` in storage → `locale.setLanguage(lang, { persist: false })` (same as today).
   - on error: leave the signal null, apply nothing.
   `clear()` sets null. `moduleOn(key)` returns `settings()?.module_access?.[key] !== false` (D3).
3. `tenant-bootstrap.ts`: only call `store.load()` when `auth.isLoggedIn()`. Delete the direct `setAttribute`.
4. Login page: after a successful login call `store.load()` before navigating. `AppComponent.logout()`: call `store.clear()`.
5. Settings page save: after `this.theme.setTheme(...)` also `store.settings.set(s)`.
6. Specs: store applies the tenant theme when nothing is saved; keeps the saved theme otherwise; does nothing on error; bootstrap does not call the API when logged out.

**Acceptance:** a cashier who logs in gets the shop's theme and language unless they picked their own; header dots show the active theme; logged-out start makes no settings call.
**Verify:** web tests and build.

---

## B2. Web: nav by role and module, module guard, module switches

**Bugs fixed:** every nav link shows to everyone; Admin (platform) shows to shop staff; with `module_access = {}` (what seeds and registration create) the settings page shows no module switches at all.

**Files:** new `src/app/core/nav/nav-items.ts` (+ spec), new `core/nav/module.guard.ts`, `app.component.ts`, `app.component.html`, `app.routes.ts`, `features/settings/settings-page.component.ts` and `.html`, `en.json`, `bn.json`.

**Steps**
1. `nav-items.ts`:
   ```ts
   export type StaffRole = 'cashier' | 'accountant' | 'manager' | 'admin';
   export const MODULE_KEYS = ['inventory', 'procurement', 'expenses', 'accounting', 'customers', 'pos'] as const;
   export interface NavItem { path: string; label: string; roles?: StaffRole[]; module?: typeof MODULE_KEYS[number]; exact?: boolean }
   export const NAV_ITEMS: NavItem[] = [
     { path: '/', label: 'nav.home', exact: true },
     { path: '/products', label: 'nav.products' },
     { path: '/invoices', label: 'nav.invoices' },
     { path: '/inventory', label: 'nav.inventory', module: 'inventory' },
     { path: '/procurement', label: 'nav.procurement', module: 'procurement' },
     { path: '/suppliers', label: 'nav.suppliers', module: 'procurement' },
     { path: '/expenses', label: 'nav.expenses', module: 'expenses' },
     { path: '/payments', label: 'nav.payments', roles: ['manager', 'admin'] },
     { path: '/accounting', label: 'nav.accounting', module: 'accounting' },
     { path: '/customers', label: 'nav.customers', module: 'customers' },
     { path: '/staff', label: 'nav.staff' },
     { path: '/branches', label: 'nav.branches', roles: ['admin'] },   // added by F1; leave out until F1
     { path: '/settings', label: 'nav.settings', roles: ['manager', 'admin'] },
   ];
   export function visibleNav(role: string | null, moduleOn: (k: string) => boolean): NavItem[]
   ```
   Roles follow the API: payments review and settings edit need a manager. `pos` has no web page (mobile only).
2. `app.component.html`: render the nav with `@for (item of nav(); track item.path)` where `nav = computed(() => visibleNav(auth.role(), k => store.moduleOn(k)))`. Remove the Admin link (D1). Make `auth` public or expose `role`.
3. `module.guard.ts`: `moduleGuard(key)` returns true when `store.moduleOn(key)`, else `createUrlTree(['/'])`. Add `canActivate: [moduleGuard('inventory')]` etc. to the routes that have a module. Add `roleGuard(['manager','admin'])` on `payments` and `settings`. Guards allow the route when settings are not loaded yet (store null) so a slow API never locks pages; the API still checks roles.
4. Settings page: build the switch list from `MODULE_KEYS` merged with any extra keys in `module_access`. A missing key shows as on. Save sends the full map only when something changed (keep "send only changed fields"). Translate every key: `settings.moduleNames.inventory|procurement|expenses|accounting|customers|pos` (en: Inventory, Purchasing and suppliers, Expenses, Accounting, Customers, Mobile POS; bn: ইনভেন্টরি, ক্রয় ও সরবরাহকারী, খরচ, হিসাব, গ্রাহক, মোবাইল পিওএস). Remove `NAMED_MODULES`.
5. Specs: `visibleNav` for cashier hides payments and settings; module `inventory: false` hides Inventory; admin sees settings; guard redirects when the module is off; settings page shows six switches for `module_access = {}`.

**Acceptance:** as listed; no route is removed; `/admin/tenants` still opens by URL.
**Verify:** web tests and build.

---

## B3. Web: warn before leaving /settings with unsaved changes

**Files:** new `src/app/core/nav/unsaved-changes.guard.ts` (+ spec), `app.routes.ts`, `features/settings/settings-page.component.ts`, `en.json`, `bn.json`.

**Steps**
1. `export interface HasUnsavedChanges { hasUnsavedChanges(): boolean }` and `unsavedChangesGuard: CanDeactivateFn<HasUnsavedChanges> = (c) => !c.hasUnsavedChanges() || window.confirm(translate('settings.leaveUnsaved'))` (use `TranslocoService.translate`).
2. Settings page implements it with the same diff it uses to build the PATCH body (empty diff = no changes). Also add `@HostListener('window:beforeunload', ['$event'])` that calls `event.preventDefault()` when there are changes.
3. Route: `{ path: 'settings', ..., canDeactivate: [unsavedChangesGuard] }`.
4. Strings: `settings.leaveUnsaved` en "You have unsaved changes. Leave this page?" bn "সেভ না করা পরিবর্তন আছে। পাতা ছেড়ে যাবেন?"
5. Spec: guard returns true with no changes, asks `confirm` with changes (spy returns false → false).

**Verify:** web tests and build.

---

## B4. Web: translate home, accounting, customers, expenses

Hard-coded English found on 2026-11-13 (rough count of visible strings): home 6, accounting 8, customers 6, expenses 7.

**Files:** the four feature files plus `en.json`, `bn.json`.

**Steps**
1. For each file, replace every visible English string (headings, labels, buttons, table headers, empty states, placeholders, error text) with a Transloco key under the page's namespace: `home.*`, `accounting.*`, `customers.*`, `expenses.*`. Table column definitions with `label: 'X'` become `label: 'customers.cols.x'` and the template pipes them through `transloco`.
2. Add every key to both JSON files. Bangla must be real Bangla, not English.
3. Check with: `git grep -nE ">[A-Z][a-z]+[ a-zA-Z,.]*<|label: '[A-Z]|placeholder=\"[A-Z]" -- <the four files>` → no hits.
4. Add a key-parity test `src/app/core/i18n/i18n-keys.spec.ts` that flattens both JSON files and expects the same key set.

**Verify:** web tests (+1 spec) and build.

---

## B5. Web: translate inventory, invoices, procurement, staff, suppliers

Same method as B4 for: inventory 9, invoices 7, procurement 17, staff 6, suppliers 6 strings, plus the 2 left in checkout. Namespaces `inventory.*`, `invoices.*`, `procurement.*`, `staff.*`, `suppliers.*`, `checkout.*`. The grep check and the key-parity test from B4 must pass.

**Verify:** web tests and build.

---

## B6. Web: Playwright checks and page look-over

**Files:** `apps/shopper-web/package.json` (devDependency `@playwright/test`, script `"e2e": "playwright test"`), new `apps/shopper-web/playwright.config.ts`, new `apps/shopper-web/e2e/fixtures.ts`, new `apps/shopper-web/e2e/layout.spec.ts`, `.gitignore` (`apps/shopper-web/test-results/`, `apps/shopper-web/playwright-report/`).

**Steps**
1. Config: `webServer: { command: 'npx ng serve --port 4300', url: 'http://localhost:4300', reuseExistingServer: true }`, `use.baseURL`, one Chromium project.
2. `fixtures.ts`: a test fixture that puts a fake JWT in `sessionStorage['shopper.token']` (payload `{role:'manager', exp: now+3600}`), sets `localStorage['shopper.lang']='bn'`, and stubs `**/api/v1/tenant/**` with `page.route`: settings returns the DTO from `settings-page.component.spec.ts`; every list endpoint returns `[]`.
3. `layout.spec.ts`: for each width 360, 390, 1440 and each route in `NAV_ITEMS` plus `/settings`: open it, wait for `main`, assert `document.documentElement.scrollWidth <= window.innerWidth`. For `/settings` at 360 px also change one field and assert the PATCH body has only that field.
4. Look-over: run it once with `--headed` or screenshots, look at each page for unreadable tints or hover colours turned on by the Tailwind colour fix (2026-11-06). Fix only colour classes and spacing in the page files. List anything bigger as a new row in the Tracker.
5. G1 adds this to CI only if it is stable in two runs in a row; otherwise it stays a local check (write that in the row).

**Acceptance:** no sideways scroll on any page at 360 px in Bangla.
**Verify:** `npx playwright install chromium && npm run e2e`, web tests and build.

---

## C1. DB: migration 032, tenant-qualified foreign keys

**Bug:** foreign key checks ignore RLS. A tenant who knows another tenant's row id can point at it (for example an expense in another tenant's category). Only 4 links were tenant-qualified (invoice lines, payments, settlements, product category). `po_lines` has no `tenant_id` at all.

**Files:** new `database/migrations/032_tenant_fks.sql`, new `apps/api/tests/unit/test_migration_032.py`, new `database/checks/032_precheck.sql`.

**Precheck (`database/checks/032_precheck.sql`)**: one `SELECT` per link in the table below that counts child rows whose parent has a different `tenant_id`, for example
`SELECT 'expenses.category_id', count(*) FROM tenant_data.expenses c JOIN tenant_data.expense_categories p ON p.id = c.category_id WHERE p.tenant_id <> c.tenant_id`, joined with `UNION ALL`. Every count must be 0 before 032 runs on a real DB. Run as the migrate role.

**Migration**
```sql
-- database/migrations/032_tenant_fks.sql
-- Foreign keys check tenant_id too, so a row can only point at a row of its own tenant
-- (FK checks bypass RLS). po_lines gets tenant_id. One FK per link; delete rules unchanged.
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.po_lines ADD COLUMN IF NOT EXISTS tenant_id UUID;
UPDATE tenant_data.po_lines l SET tenant_id = po.tenant_id
  FROM tenant_data.purchase_orders po
 WHERE po.id = l.po_id AND l.tenant_id IS NULL;
ALTER TABLE tenant_data.po_lines ALTER COLUMN tenant_id SET DEFAULT tenant_data.app_tenant_id();
ALTER TABLE tenant_data.po_lines ALTER COLUMN tenant_id SET NOT NULL;
DROP POLICY IF EXISTS tenant_isolation_po_lines ON tenant_data.po_lines;
CREATE POLICY tenant_isolation_po_lines ON tenant_data.po_lines FOR ALL TO shopper_app
  USING (tenant_id = tenant_data.app_tenant_id())
  WITH CHECK (tenant_id = tenant_data.app_tenant_id());

DO $$
DECLARE
  r record;
  c record;
  fk text;
BEGIN
  FOR r IN SELECT * FROM (VALUES
    ('product_categories',  'parent_id',       'product_categories', 'SET NULL'),
    ('products',            'category_id',     'product_categories', 'SET NULL'),
    ('stock_transactions',  'product_id',      'products',           'CASCADE'),
    ('stock_transactions',  'branch_id',       'branches',           'NO ACTION'),
    ('invoices',            'customer_id',     'customers',          'SET NULL'),
    ('invoice_lines',       'invoice_id',      'invoices',           'CASCADE'),
    ('invoice_lines',       'product_id',      'products',           'SET NULL'),
    ('payments',            'invoice_id',      'invoices',           'SET NULL'),
    ('cost_layers',         'product_id',      'products',           'CASCADE'),
    ('cost_layers',         'transaction_id',  'stock_transactions', 'CASCADE'),
    ('purchase_orders',     'supplier_id',     'suppliers',          'NO ACTION'),
    ('po_lines',            'po_id',           'purchase_orders',    'CASCADE'),
    ('po_lines',            'product_id',      'products',           'NO ACTION'),
    ('expenses',            'category_id',     'expense_categories', 'NO ACTION'),
    ('expenses',            'staff_id',        'staff',              'NO ACTION'),
    ('customer_collections','customer_id',     'customers',          'NO ACTION'),
    ('customer_collections','collected_by',    'staff',              'NO ACTION'),
    ('account_transfers',   'from_account_id', 'accounts',           'NO ACTION'),
    ('account_transfers',   'to_account_id',   'accounts',           'NO ACTION'),
    ('account_transfers',   'staff_id',        'staff',              'NO ACTION'),
    ('credit_notes',        'invoice_id',      'invoices',           'CASCADE'),
    ('debit_notes',         'supplier_id',     'suppliers',          'NO ACTION'),
    ('debit_notes',         'po_id',           'purchase_orders',    'NO ACTION'),
    ('supplier_payments',   'supplier_id',     'suppliers',          'NO ACTION'),
    ('supplier_payments',   'po_id',           'purchase_orders',    'NO ACTION'),
    ('credit_note_lines',   'credit_note_id',  'credit_notes',       'CASCADE'),
    ('credit_note_lines',   'invoice_id',      'invoices',           'CASCADE'),
    ('credit_note_lines',   'invoice_line_id', 'invoice_lines',      'CASCADE'),
    ('credit_note_lines',   'product_id',      'products',           'RESTRICT'),
    ('stock_levels',        'branch_id',       'branches',           'NO ACTION'),
    ('stock_levels',        'product_id',      'products',           'CASCADE'),
    ('staff',               'branch_id',       'branches',           'NO ACTION'),
    ('payment_refunds',     'payment_id',      'payments',           'NO ACTION'),
    ('payment_refunds',     'invoice_id',      'invoices',           'NO ACTION'),
    ('payment_refunds',     'credit_note_id',  'credit_notes',       'NO ACTION')
  ) AS t(child, col, parent, on_delete)
  LOOP
    -- The parent needs a unique key on (tenant_id, id).
    IF NOT EXISTS (
      SELECT 1 FROM pg_index i
       WHERE i.indrelid = format('tenant_data.%I', r.parent)::regclass
         AND i.indisunique
         AND pg_get_indexdef(i.indexrelid) LIKE '%(tenant_id, id)'
    ) THEN
      EXECUTE format('CREATE UNIQUE INDEX %I ON tenant_data.%I (tenant_id, id)',
                     'uq_' || r.parent || '_tenant_id_id', r.parent);
    END IF;

    -- Drop every FK on this column (the old one-column FK, or an earlier tenant FK).
    FOR c IN
      SELECT con.conname
        FROM pg_constraint con
        JOIN pg_attribute a ON a.attrelid = con.conrelid AND a.attnum = ANY (con.conkey)
       WHERE con.conrelid = format('tenant_data.%I', r.child)::regclass
         AND con.contype = 'f'
         AND a.attname = r.col
    LOOP
      EXECUTE format('ALTER TABLE tenant_data.%I DROP CONSTRAINT %I', r.child, c.conname);
    END LOOP;

    fk := r.child || '_' || r.col || '_tfk';
    EXECUTE format(
      'ALTER TABLE tenant_data.%I ADD CONSTRAINT %I FOREIGN KEY (tenant_id, %I) '
      'REFERENCES tenant_data.%I (tenant_id, id) ON DELETE %s NOT VALID',
      r.child, fk, r.col, r.parent,
      CASE WHEN r.on_delete = 'SET NULL' THEN format('SET NULL (%I)', r.col) ELSE r.on_delete END);
    EXECUTE format('ALTER TABLE tenant_data.%I VALIDATE CONSTRAINT %I', r.child, fk);
  END LOOP;
END $$;

COMMIT;
```
Notes for the executor:
- `ON DELETE SET NULL (col)` needs PostgreSQL 15 or later. docker-compose uses 16, local is 18.2. Without the column list, a parent delete would also null `tenant_id` and fail.
- The old composite FKs from 025/026 (`invoice_lines_invoice_tenant_fk`, `payments_invoice_tenant_fk`, `products_category_tenant_fk`) used NO ACTION while the one-column FK used CASCADE or SET NULL. The loop replaces both with one FK that keeps the one-column rule. `invoice_settlements` already has a correct composite FK and is not in the list.
- `init/01_schema_rls.sql` is not changed; 032 runs after it on a fresh DB.
- `procurement.py` inserts `po_lines` without `tenant_id`; the column default fills it from the request's tenant. No code change.

**Static test (`test_migration_032.py`)**: one transaction; every pair in the VALUES list appears; `SET NULL (%I)` is used for SET NULL; `po_lines` gets `tenant_id`, default, NOT NULL and the new policy with `WITH CHECK`; the precheck file has one SELECT per link (count of `UNION ALL` = links − 1).

**Verify:** API unit suite (+5 or so tests).

---

## C2. DB: apply 032 on scratch, cross-tenant FK integration tests

**Files:** new `apps/api/tests/integration/test_tenant_fks.py`.

**Steps**
1. Run `database/checks/032_precheck.sql` on `shopper_verify` → all zeros.
2. Apply migrations on `shopper_verify`, then run 032 a second time → no error.
3. Test file (same env and fixtures style as `test_rls_isolation.py`; seed two tenants A and B with the migrate DSN):
   - As shopper_app with tenant A set, insert an expense pointing at tenant B's expense category → `asyncpg.ForeignKeyViolationError`.
   - Same for `invoice_lines.product_id` → B's product, and `stock_levels.branch_id` → B's branch.
   - Delete a product category in A that a product uses → succeeds and the product's `category_id` is NULL, `tenant_id` unchanged.
   - Delete an invoice in A (migrate role) → its `invoice_lines` are gone, its `payments.invoice_id` is NULL.
   - Clean up both tenants.
4. Run the whole integration folder.

**Acceptance:** cross-tenant references fail; delete rules behave as before; all earlier integration tests pass.
**Verify:** API unit and integration suites.

---

## E1. Mobile: API URL, shop code and request headers

**Bugs fixed:** `ApiClient.baseUrl` is the constant `https://api.shopper.com/v1`. The API finds the tenant from the host (`<tenant>.<root>/api/...`) or, in dev, `X-Shopper-Tenant`. The app sends neither, so every call is refused with 403.

**Files:** `shopper-mobile/lib/data/sources/remote/api_client.dart`, `lib/data/sources/local/preferences/app_preferences.dart`, new `lib/core/config/api_config.dart`, `test/` new `api_config_test.dart`, `shopper-mobile/README.md` (run command).

**Steps**
1. `api_config.dart`:
   ```dart
   class ApiConfig {
     static const urlTemplate = String.fromEnvironment('SHOPPER_API_URL', defaultValue: 'https://{tenant}.shopper.com/api');
     static String baseFor(String tenant) => urlTemplate.replaceAll('{tenant}', tenant).replaceAll(RegExp(r'/+$'), '');
   }
   ```
   Dev: `flutter run --dart-define=SHOPPER_API_URL=http://10.0.2.2:8000` (no `{tenant}`; the header carries it, needs `ALLOW_TENANT_OVERRIDE=true` on the API).
2. `AppPreferences`: `getTenantCode()/setTenantCode(String)` and `getBranchId()/setBranchId(String?)` (SharedPreferences keys `tenant_code`, `branch_id`).
3. `ApiClient`: replace the constant with `Future<String> _base()` = `ApiConfig.baseFor(tenant)` + `/v1`. Every `Uri.parse('$baseUrl/...')` becomes `Uri.parse('${await _base()}/...')`. Paths keep their `/tenant/...` part. `_getHeaders()` adds `X-Shopper-Tenant: <tenant>` and, when set, `X-Shopper-Branch: <branchId>`.
4. Test: `baseFor('acme')` with the default template gives `https://acme.shopper.com/api`; headers include the tenant.

**Verify:** `flutter test`, `flutter analyze`.

---

## E2. Mobile: login matches the API

**Bugs fixed:** the app posts `{email, password}` to `/v1/auth/login`; the API takes `{username, password}` at `/v1/tenant/auth/login` and returns only `access_token` and `token_type`. `/auth/refresh` and `/auth/me` do not exist.

**Files:** `api_client.dart`, `lib/data/repositories/auth_repository.dart`, `lib/domain/repositories/auth_repository.dart`, the login use case, bloc and screen (find with `grep -rn "login(" lib test`), `lib/domain/entities/auth_token.dart`, tests under `test/` that mock login, `en`/`bn` strings if the app has them.

**Steps**
1. `ApiClient.login({required String tenant, required String username, required String password})`: save the tenant with `setTenantCode` first, POST `/tenant/auth/login` with `{'username': username, 'password': password}`. Build `AuthToken(accessToken: data['access_token'], refreshToken: null, expiresAt: <JWT exp>)`; decode the JWT payload (base64url middle part) for `exp`, `uid`, `role`.
2. Make `AuthToken.refreshToken` nullable if it is not.
3. Delete `ApiClient.refreshToken` and `getCurrentUser`. `AuthRepository.getCurrentUser()` builds `User` from the stored token's claims (`id = uid`, `role`, `name = username` saved at login, `email = ''`). `refreshToken()` returns `Left(AuthFailure('Session expired'))` and the bloc logs out.
4. `_handleResponse`: on 401 when a token was sent → clear the token (preferences) and return an `AuthFailure`, so the bloc shows the login screen.
5. Login screen: fields Shop code, Username, Password (rename the email field, keep validation non-empty). Rename the chain `email` → `username` and add `tenant`.
6. Update tests that mocked `login(email: ...)`. Add a test that the request body is `{"username","password"}` and the path ends with `/v1/tenant/auth/login`, using a `MockClient` from `package:http/testing.dart`.

**Verify:** `flutter test`, `flutter analyze`. Manual check when the API runs locally: log in as the seeded staff.

---

## E3. Mobile: products from /pos/sync, remove dead calls

**Bugs fixed:** `getProducts` calls `/v1/products` (does not exist) and expects `{"products": [...]}` with fields `price`, `brand`, `variants`; the API's product list is a bare list with `sell_price`. `ApiClient.createOrder` posts to `/v1/orders` (does not exist) and is unused: orders are saved locally and sent with `offline-punch`.

**Files:** `api_client.dart`, `lib/data/repositories/product_repository_impl.dart`, tests for product sync.

**Steps**
1. Replace `getProducts` with `fetchPosCatalog()` → `GET /tenant/pos/sync`, returning `{branch_id, categories, products}`. Map each product: `id`, `sku`, `nameEn = name_en`, `nameBn = name_bn`, `barcode`, `price = sellPrice = toDouble(sell_price)`, `taxRate = toDouble(vat_rate_pct)`, `isTaxable = taxRate > 0`, `stockQuantity = toDouble(stock_quantity).round()` (or keep double if the entity allows), `category = category name from categories by category_id`, `isActive = true`, `createdAt = updatedAt = DateTime.now()`. Add `double toDouble(dynamic v) => v is num ? v.toDouble() : double.tryParse('$v') ?? 0` (the API may send numbers or strings).
2. Save `branch_id` from the response with `setBranchId` so later calls send the same branch.
3. `ProductRepositoryImpl`: use `fetchPosCatalog()`; search and category filters run on the local cache (the API has no server search for POS).
4. Delete `ApiClient.createOrder` and `syncPosData` (now `fetchPosCatalog`). `git grep` both names in `lib` and `test` to fix callers.
5. Tests: mapping from a sample `/pos/sync` body with Decimal-as-string and number values.

**Acceptance:** stock shown is the till branch's stock (closes "per-branch stock in mobile").
**Verify:** `flutter test`, `flutter analyze`.

---

## E4. Contract check: openapi.json and a mobile path test

**Files:** new `apps/api/scripts/export_openapi.py`, new `docs/openapi.json`, new `apps/api/tests/unit/test_openapi_current.py`, new `shopper-mobile/test/api_paths_test.dart`.

**Steps**
1. `export_openapi.py`: set `TESTING=1`, import `main.app`, write `json.dumps(app.openapi(), indent=2, sort_keys=True)` to `docs/openapi.json`.
2. `test_openapi_current.py`: regenerate in memory and compare with the file; on mismatch fail with "run python scripts/export_openapi.py".
3. `api_paths_test.dart`: read `../docs/openapi.json`, collect `paths`; read `lib/data/sources/remote/api_client.dart` as text, extract every `'/tenant/...` path literal after `_base()` (regex `\$\{await _base\(\)\}(/[a-z0-9/_{}$-]+)`), replace `$var` parts with `{x}`, and assert each `/v1` + path exists in the spec (compare with `{...}` segments normalised).
4. Every later API change that touches routes must rerun the export (add this line to AGENTS.md "After a change").

**Verify:** API suite, `flutter test`.

---

## F1. Web: branches screen

API exists: `GET /v1/tenant/branches` (staff), `POST` and `PATCH /{id}` (admin).

**Files:** new `src/app/features/branches/branch.service.ts`, `branches-page.component.ts` (+ specs), `app.routes.ts`, `core/nav/nav-items.ts` (add the `/branches` item from B2), `en.json`, `bn.json`.

**Steps:** list (name, code, main, active), create form (name, code), edit name and active flag. Disable the active switch on the main branch. The API also refuses (409, show its `detail` in the row): deactivating the main branch, deactivating a branch that still holds stock, and a duplicate code on create. Route guarded by `roleGuard(['admin'])`. Strings under `branches.*`.

**Verify:** web tests (+2 specs) and build.

---

## F2. DB+API: branch on invoices and POS sales (migration 034)

**Files:** new `database/migrations/034_invoice_branch.sql`, `test_migration_034.py`, `routers/invoices.py`, `routers/pos.py`, `schemas/invoice.py` (`InvoiceOut.branch_id`), integration test additions in `test_commerce_flows.py`.

**Steps**
1. 034: `ALTER TABLE tenant_data.invoices ADD COLUMN IF NOT EXISTS branch_id UUID;` backfill each invoice from its earliest `'sale'` row in `tenant_data.stock_transactions` first, then fall back to the tenant's main branch; composite FK `(tenant_id, branch_id) → branches (tenant_id, id)` NOT VALID + VALIDATE (same pattern as 032); index `(tenant_id, branch_id, created_at)`. Leave it nullable for rows of tenants with no branch.
2. `POST /invoices` takes `BranchDep`, resolves it and stores `branch_id`. `issue` and `cancel` take stock from and return it to `invoice.branch_id` (fallback main branch when NULL), not the request's branch. Today `cancel_invoice` has no `BranchDep`; find which branch `_restock_at_sale_cost` and the issue path use (`git grep -n "_restock_at_sale_cost\|def issue_invoice" apps/api/routers/invoices.py`) and pass `invoice.branch_id` to both. Offline-punch already resolves a branch; store it on the invoice it creates.
3. Tests: static 034 test; integration: an invoice created with header branch B issues stock from B even when issued with header A.

**Verify:** API unit and integration suites.

---

## F3. DB: reapply the changed 034 on shopper_verify, rerun integration

**Needs:** F2. **Files:** none in the repo. The session only runs commands against the scratch DB `shopper_verify`. Never point any URL below at `shopper`, `ShoppersDB` or Neon.

**Facts the steps rely on:** psql is not on PATH. shopper_verify has no `platform.schema_migrations` table, so `database/run_migrations.py` is not used there. The postgres superuser is `postgres:postgres@localhost`. The login role for the app is `shopper_verify_app` (member of shopper_app, NOBYPASSRLS); its password is not known, so step 1 sets it.

**Steps** (Git Bash, from the repo root)

1. Set the test role's password:
   ```bash
   cd apps/api && python - <<'EOF'
   import asyncio, asyncpg
   async def main():
       conn = await asyncpg.connect("postgresql://postgres:postgres@localhost/shopper_verify")
       try:
           await conn.execute("ALTER ROLE shopper_verify_app PASSWORD 'verify_app_local'")
       finally:
           await conn.close()
   asyncio.run(main())
   print("password set")
   EOF
   ```
   Expected output: `password set`.
2. Apply 034 twice. Run this exact command two times:
   ```bash
   cd apps/api && python - <<'EOF'
   import asyncio, asyncpg, pathlib
   SQL = pathlib.Path("../../database/migrations/034_invoice_branch.sql").read_text(encoding="utf-8")
   async def main():
       conn = await asyncpg.connect("postgresql://postgres:postgres@localhost/shopper_verify")
       try:
           await conn.execute(SQL)
       finally:
           await conn.close()
   asyncio.run(main())
   print("034 applied")
   EOF
   ```
   Expected output both times: `034 applied`.
3. Check the result:
   ```bash
   cd apps/api && python - <<'EOF'
   import asyncio, asyncpg
   CHECKS = {
       "fk": "SELECT count(*) FROM pg_constraint WHERE conname = 'invoices_branch_id_tfk'",
       "indexes": "SELECT count(*) FROM pg_indexes WHERE indexname IN ('uq_branches_tenant_id_id', 'idx_invoices_tenant_branch_created')",
       "issued_without_branch": "SELECT count(*) FROM tenant_data.invoices i WHERE i.status <> 'draft' AND i.branch_id IS NULL AND EXISTS (SELECT 1 FROM tenant_data.branches b WHERE b.tenant_id = i.tenant_id)",
   }
   async def main():
       conn = await asyncpg.connect("postgresql://postgres:postgres@localhost/shopper_verify")
       try:
           for name, sql in CHECKS.items():
               print(name, await conn.fetchval(sql))
       finally:
           await conn.close()
   asyncio.run(main())
   EOF
   ```
   Expected output: `fk 1`, `indexes 2`, `issued_without_branch 0`.

**Verify** (Git Bash, from `apps/api`)

1. `python -m pytest -q` → `414 passed, 36 skipped`.
2. Integration:
   ```bash
   INTEGRATION_TEST=1 \
   MIGRATE_DATABASE_URL=postgresql://postgres:postgres@localhost/shopper_verify \
   DATABASE_URL=postgresql://shopper_verify_app:verify_app_local@localhost/shopper_verify \
   JWT_SECRET_KEY=integration-only-secret-0123456789abcdef \
   python -m pytest tests/integration -q
   ```
   → `29 passed` and no skips. The F2 test `test_invoice_uses_its_creation_branch_even_when_issued_from_another` must be among the passes (`-q` lists failures only, so a pass count of 29 is enough).

**Done when:** the F3 row reads `done` and `<DATE>: 034 applied twice on shopper_verify (fk 1, indexes 2, issued_without_branch 0); integration <I_PASS> passed, 0 skipped; unit <U_PASS>/<U_SKIP>`, with the counts from Verify 1 and 2.

**Out of scope:** any code or migration change. If a check or test fails, set the row to `blocked` with the failing output; F2 is then reopened.

---

## G1. CI: run on dev2, add web unit tests and Flutter

**File:** `.github/workflows/ci.yml`.

**Steps:** add `dev2` to `push` and `pull_request` branches. In `web-build` add `- run: npx ng test --watch=false --browsers=ChromeHeadless` before the build (ubuntu-latest has Chrome). New job `mobile` with `subosito/flutter-action@v2` (channel stable), `working-directory: shopper-mobile`, `flutter pub get`, `flutter analyze`, `flutter test`. Keep `docker-build-push` on main/master only.

**Verify:** `docker compose -f docker-compose.yml config --quiet` still passes; the workflow file parses (`python -c "import yaml,sys;yaml.safe_load(open('.github/workflows/ci.yml'))"`). The real check is the first CI run on dev2.

---

## G2. Repo: remove one-off scripts, mark old docs historical

**Steps**
1. `git rm apps/api/fix_kwargs.py apps/api/fix_routers.py apps/api/fix_sql.py apps/api/refactor.py scratch/clean_emojis.py` (nothing imports or runs them: checked with `git grep` on 2026-11-13). Keep `seed_db.py` and `run_and_start.bat` (local dev entry points).
2. Done in P0: `docs/Shopper-Refactor-Plan.md` and `docs/COMPREHENSIVE_ARCHITECTURE_SECURITY_REVIEW.md` carry the "Historical (superseded)" line. Check it is still there.

**Verify:** API suite unchanged.

---

## H3. Web: settings page styles under 2 kB

**Needs:** none. **Files:**
- new `apps/shopper-web/src/app/features/settings/receipt-preview.component.ts`
- new `apps/shopper-web/src/app/features/settings/receipt-preview.component.scss`
- new `apps/shopper-web/src/app/features/settings/receipt-preview.component.spec.ts`
- `apps/shopper-web/src/app/features/settings/settings-page.component.ts`
- `apps/shopper-web/src/app/features/settings/settings-page.component.html`
- `apps/shopper-web/src/app/features/settings/settings-page.component.scss`
- `apps/shopper-web/src/styles.scss`

**Design (decided):** the receipt preview becomes its own standalone component with its own styles. The `.savebar` block moves unchanged into `src/styles.scss`. `receiptTitle()` stays in the settings page, and its spec stays as it is. No visual change.

**Steps**

1. Create `receipt-preview.component.ts` with exactly this content:
   ```ts
   import { Component, Input } from '@angular/core';

   /** Fixed receipt wording, copied from apps/api/routers/receipts.py so the preview matches the print. */
   export const RECEIPT_TEXT = {
     en: { bin: 'BIN:', mushak: 'Mushak 6.3 - Tax Invoice' },
     bn: { bin: 'বিআইএন:', mushak: 'মূসক ৬.৩ - কর চালান' },
   } as const;

   @Component({
     selector: 'app-receipt-preview',
     standalone: true,
     template: `
       <div class="receipt" [attr.lang]="lang">
         <p class="receipt__title">{{ title || '········' }}</p>
         @if (bin.trim()) {
           <p>{{ text[lang].bin }} {{ bin.trim() }}</p>
         }
         <p>{{ text[lang].mushak }}</p>
         <p class="receipt__rule" aria-hidden="true"></p>
         <span class="receipt__ghost" aria-hidden="true"></span>
         <span class="receipt__ghost receipt__ghost--short" aria-hidden="true"></span>
       </div>
     `,
     styleUrl: './receipt-preview.component.scss',
   })
   export class ReceiptPreviewComponent {
     @Input() title = '';
     @Input() bin = '';
     @Input() lang: 'en' | 'bn' = 'en';
     readonly text = RECEIPT_TEXT;
   }
   ```
2. Create `receipt-preview.component.scss`. Its content is these 6 lines, then one blank line, then the whole `.receipt` block cut from `settings-page.component.scss` (from the line `// Receipt preview: the top of a 42-column, 80 mm thermal slip.` down to and including the `}` that closes `.receipt`), unchanged:
   ```scss
   :host {
     display: block;
     // Printed paper is white with black ink whatever the screen theme is.
     --receipt-paper: #ffffff;
     --receipt-ink: #1c1917;
   }
   ```
3. Create `receipt-preview.component.spec.ts` with exactly this content:
   ```ts
   import { TestBed } from '@angular/core/testing';
   import { ReceiptPreviewComponent } from './receipt-preview.component';

   function render(title: string, bin: string, lang: 'en' | 'bn'): HTMLElement {
     const fixture = TestBed.configureTestingModule({ imports: [ReceiptPreviewComponent] }).createComponent(
       ReceiptPreviewComponent,
     );
     fixture.componentRef.setInput('title', title);
     fixture.componentRef.setInput('bin', bin);
     fixture.componentRef.setInput('lang', lang);
     fixture.detectChanges();
     return fixture.nativeElement as HTMLElement;
   }

   describe('ReceiptPreviewComponent', () => {
     it('shows the shop name as the title', () => {
       const el = render('Acme Ltd', '', 'en');
       expect(el.querySelector('.receipt__title')?.textContent?.trim()).toBe('Acme Ltd');
     });

     it('shows dots when there is no name', () => {
       const el = render('', '', 'en');
       expect(el.querySelector('.receipt__title')?.textContent?.trim()).toBe('········');
     });

     it('shows the BIN line when a BIN is set', () => {
       const el = render('Acme Ltd', ' 123 ', 'en');
       expect(el.textContent).toContain('BIN: 123');
     });

     it('leaves out the BIN line when the BIN is blank', () => {
       const el = render('Acme Ltd', '   ', 'en');
       expect(el.textContent).not.toContain('BIN:');
     });

     it('uses Bangla wording and lang for bn', () => {
       const el = render('একমি লিমিটেড', '123', 'bn');
       expect(el.querySelector('.receipt')?.getAttribute('lang')).toBe('bn');
       expect(el.textContent).toContain('বিআইএন: 123');
       expect(el.textContent).toContain('মূসক ৬.৩ - কর চালান');
     });
   });
   ```
4. `settings-page.component.ts`, three edits:
   - Delete these lines and the blank line after them (one blank line stays between the imports and `interface SettingsForm`):
     ```ts
     /** Fixed receipt wording, copied from apps/api/routers/receipts.py so the preview matches the print. */
     export const RECEIPT_TEXT = {
       en: { bin: 'BIN:', mushak: 'Mushak 6.3 - Tax Invoice' },
       bn: { bin: 'বিআইএন:', mushak: 'মূসক ৬.৩ - কর চালান' },
     } as const;
     ```
   - Delete the line `  readonly receiptText = RECEIPT_TEXT;`.
   - Old → new:
     ```text
     import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
     →
     import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
     import { ReceiptPreviewComponent } from './receipt-preview.component';
     ```
     ```text
       imports: [CommonModule, FormsModule, TranslocoPipe, ShopperButtonComponent],
     →
       imports: [CommonModule, FormsModule, TranslocoPipe, ShopperButtonComponent, ReceiptPreviewComponent],
     ```
5. `settings-page.component.html`, old → new:
   ```text
           <div class="receipt mt-4" [attr.lang]="f.default_language">
             <p class="receipt__title">{{ receiptTitle() || '········' }}</p>
             @if (f.bin.trim()) {
               <p>{{ receiptText[f.default_language].bin }} {{ f.bin.trim() }}</p>
             }
             <p>{{ receiptText[f.default_language].mushak }}</p>
             <p class="receipt__rule" aria-hidden="true"></p>
             <span class="receipt__ghost" aria-hidden="true"></span>
             <span class="receipt__ghost receipt__ghost--short" aria-hidden="true"></span>
           </div>
   →
           <app-receipt-preview
             class="mt-4"
             [title]="receiptTitle()"
             [bin]="f.bin"
             [lang]="f.default_language"
           />
   ```
6. `settings-page.component.scss`:
   - Old → new:
     ```text
     // Shared parts (field, notice, segmented, switch, muted) and the --shopper-* tokens
     →
     // Shared parts (field, notice, segmented, switch, muted, savebar) and the --shopper-* tokens
     ```
     ```text
       display: block;
       // Printed paper is white with black ink whatever the screen theme is.
       --receipt-paper: #ffffff;
       --receipt-ink: #1c1917;
       color: var(--shopper-text);
     →
       display: block;
       color: var(--shopper-text);
     ```
   - Cut everything after the `}` that closes `.logo-well` (the `.receipt` block went to step 2; the `.savebar` block, from `// The save bar stays at the bottom of the screen while the form is longer than it.` to the end, goes to step 7). The file then ends with that `}` and one newline.
7. `src/styles.scss`: paste the `.savebar` block from step 6, unchanged (its comment line first), followed by one blank line, directly above the line `.animate-in {`.

**Verify** (from `apps/shopper-web`)

1. `npx ng test --watch=false --browsers=ChromeHeadlessCI` → `Executed 106 of 106 SUCCESS` (101 before, plus the 5 new tests).
2. `npx ng build` → exit 0, and no output line names `settings-page.component.scss` or `receipt-preview.component.scss` (no budget warning for either).
3. `npm run e2e` → `40 passed`. `e2e/layout.spec.ts` already opens `/settings` at 360 px in Bangla and fails on sideways scroll and on letter-spacing in Bangla.

**Done when:** the H3 row reads `done` and `<DATE>: receipt preview is its own component, .savebar in styles.scss; ng test <W>, build has no settings budget warning, e2e <E> passed`.

**Out of scope:** the theme picker (`.swatch`) and `.logo-well` styles stay in the settings page. No new translation keys.

---

## I0. Owner login, shop delete, local run script (done 2026-12-18)

Done outside the plan, in the session of 2026-12-18. Recorded here so G3 documents it.

- Built-in super user `shalin` (bcrypt hash in `core/config.py`, never the plain password). Signing in to any shop recreates its staff row as admin. `POST /v1/admin/login` gives a platform token (role `superuser`, scope `platform`) that opens `/v1/admin/*` and no shop route.
- Owner login with no shop: web login has an owner checkbox; mobile treats an empty shop code as owner login and then lists the shops to pick from.
- `DELETE /v1/admin/tenants/{id}` deletes a pending, suspended, deleted or canceled shop and all its rows in one transaction (`services/tenant_delete.py`, children first). The body must carry the shop code as `confirm`.
- `run_local.bat` (CRLF) stops earlier API, web and emulator app runs, then starts the API on `shopper_verify`, `ng serve`, and the Flutter app on the emulator through `adb reverse`.
- Checks on 2026-12-18: API unit 414 passed, 36 skipped; web `ng test` 110 passed, `ng build` ok (settings scss warning, H3); mobile `flutter test` 52 passed, `flutter analyze` no issues.
- Closed with no session: a deleted shop leaves no files (the API stores none; `logo_url` is only a URL), and its Redis keys (`shopper:ipn:v1:...`) expire by TTL.

---

## I1. Shop deletion record and owner-only delete (migration 036)

**Needs:** none. **Files:**
- new `database/migrations/036_tenant_deletions.sql`
- new `apps/api/tests/unit/test_migration_036.py`
- `apps/api/routers/admin.py`
- `apps/api/tests/unit/test_admin_delete_tenant.py`
- `apps/api/tests/unit/test_superuser.py`
- `docs/openapi.json` (regenerated, not edited by hand)
- `apps/shopper-web/src/app/features/admin/admin-tenants.component.ts`
- `apps/shopper-web/src/app/features/admin/admin-tenants.component.html`
- new `apps/shopper-web/src/app/features/admin/admin-tenants.component.spec.ts`
- `apps/shopper-web/src/assets/i18n/en.json`, `apps/shopper-web/src/assets/i18n/bn.json`

**Design (decided by the user, 2026-12-18):** a new table `platform.tenant_deletions` keeps one row per deleted shop. It has no foreign key, because the shop row it names is deleted in the same transaction. The row is written in that transaction, before `delete_tenant_rows`, so a failed delete leaves no record and a done delete always has one. Only the super user's platform token may delete; the admin API key alone gets 403. Listing and status changes still accept either.

**Values used below:** `<DATE>`: the day the session runs. `<U0>`, `<S0>`: API unit pass and skip counts from the baseline run in step 0. `<W0>`: web `ng test` count from step 0.

**Steps**

0. Baseline. From `apps/api`: `python -m pytest -q`, note `<U0>` and `<S0>`. From `apps/shopper-web`: `npx ng test --watch=false --browsers=ChromeHeadlessCI`, note `<W0>`.
1. New file `database/migrations/036_tenant_deletions.sql`:
   ```sql
   -- 036: one row per deleted shop; it outlives the shop's own rows.
   BEGIN;

   CREATE TABLE IF NOT EXISTS platform.tenant_deletions (
       id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
       tenant_id UUID NOT NULL,
       subdomain TEXT NOT NULL,
       status TEXT NOT NULL,
       deleted_by TEXT NOT NULL,
       deleted_at TIMESTAMPTZ NOT NULL DEFAULT now()
   );

   CREATE INDEX IF NOT EXISTS idx_tenant_deletions_deleted_at
       ON platform.tenant_deletions (deleted_at);

   GRANT SELECT, INSERT ON platform.tenant_deletions TO shopper_migrate;

   COMMIT;
   ```
2. New file `apps/api/tests/unit/test_migration_036.py`:
   ```python
   """Static checks on migration 036 (record of deleted shops)."""

   from pathlib import Path

   MIGRATIONS = Path(__file__).resolve().parents[4] / "database" / "migrations"
   SQL = (MIGRATIONS / "036_tenant_deletions.sql").read_text(encoding="utf-8")
   FLAT = " ".join(SQL.split())


   def test_036_is_one_transaction():
       assert SQL.startswith("--")
       assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")
       assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


   def test_036_is_safe_to_rerun():
       assert "CREATE TABLE IF NOT EXISTS platform.tenant_deletions (" in FLAT
       assert "CREATE INDEX IF NOT EXISTS idx_tenant_deletions_deleted_at" in FLAT


   def test_036_has_no_foreign_key_and_grants_migrate():
       assert "REFERENCES" not in FLAT
       assert "GRANT SELECT, INSERT ON platform.tenant_deletions TO shopper_migrate;" in FLAT
   ```
3. `apps/api/routers/admin.py`, old → new (the guard):
   ```text
   PlatformAdminDep = Annotated[None, Depends(require_platform_admin)]
   →
   PlatformAdminDep = Annotated[None, Depends(require_platform_admin)]


   def require_platform_owner(
       settings: SettingsDep,
       credentials: HTTPAuthorizationCredentials | None = Depends(auth_scheme),
   ) -> str:
       """Only the super user's platform token; the admin key alone may not delete shops."""
       if credentials and _is_superuser_token(credentials.credentials, settings):
           return settings.superuser_username
       raise HTTPException(status_code=403, detail="Only the platform owner can delete shops")


   PlatformOwnerDep = Annotated[str, Depends(require_platform_owner)]
   ```
4. `apps/api/routers/admin.py`, old → new (the route argument):
   ```text
       body: DeleteTenantBody,
       _admin: PlatformAdminDep,
   ):
   →
       body: DeleteTenantBody,
       owner: PlatformOwnerDep,
   ):
   ```
5. `apps/api/routers/admin.py`, old → new (the record):
   ```text
           await conn.execute("SET LOCAL lock_timeout = '10s'")
           await delete_tenant_rows(conn, tenant_id)
       # The shop's audit rows go with it, so the app log is the only record of the delete.
       logger.warning("platform admin deleted shop %s (%s)", tenant["subdomain"], tenant_id)
   →
           await conn.execute("SET LOCAL lock_timeout = '10s'")
           await conn.execute(
               "INSERT INTO platform.tenant_deletions (tenant_id, subdomain, status, deleted_by) "
               "VALUES ($1, $2, $3, $4)",
               tenant_id,
               tenant["subdomain"],
               tenant["status"],
               owner,
           )
           await delete_tenant_rows(conn, tenant_id)
       logger.warning("%s deleted shop %s (%s)", owner, tenant["subdomain"], tenant_id)
   ```
6. `apps/api/tests/unit/test_admin_delete_tenant.py`, old → new:
   ```text
       return delete_tenant(request, TENANT_ID, DeleteTenantBody(confirm=confirm), None)
   →
       return delete_tenant(request, TENANT_ID, DeleteTenantBody(confirm=confirm), "shalin")
   ```
   and old → new:
   ```text
       assert "FOR NO KEY UPDATE" in conn.fetchrow_sql[0]
   →
       assert "FOR NO KEY UPDATE" in conn.fetchrow_sql[0]
       all_sql = [sql for sql, _ in conn.executed]
       record = next(i for i, s in enumerate(all_sql) if s.startswith("INSERT INTO platform.tenant_deletions"))
       first_delete = next(i for i, s in enumerate(all_sql) if s.startswith("DELETE"))
       assert record < first_delete
       assert conn.executed[record][1] == (TENANT_ID, "demo", "suspended", "shalin")
   ```
7. `apps/api/tests/unit/test_superuser.py`, old → new:
   ```text
       r = client.get("/v1/admin/tenants", headers={"X-Shopper-Admin-Key": "real-key"})
       assert r.status_code == 503
   →
       r = client.get("/v1/admin/tenants", headers={"X-Shopper-Admin-Key": "real-key"})
       assert r.status_code == 503


   def test_admin_key_cannot_delete_a_shop(client, monkeypatch):
       _admin_env(monkeypatch)
       r = client.request(
           "DELETE",
           f"/v1/admin/tenants/{TENANT_ID}",
           headers={"X-Shopper-Admin-Key": "real-key"},
           json={"confirm": "demo"},
       )
       assert r.status_code == 403
       assert r.json()["detail"] == "Only the platform owner can delete shops"


   def test_platform_token_passes_the_delete_owner_check(client, monkeypatch):
       _admin_env(monkeypatch)
       token = client.post("/v1/admin/login", json={"username": "shalin", "password": PASSWORD}).json()[
           "access_token"
       ]
       r = client.request(
           "DELETE",
           f"/v1/admin/tenants/{TENANT_ID}",
           headers={"Authorization": f"Bearer {token}"},
           json={"confirm": "demo"},
       )
       # Past the owner check: tests have no migrate pool.
       assert r.status_code == 503
   ```
8. Apply 036 twice on shopper_verify (Git Bash, repo root). Run this exact command two times:
   ```bash
   cd apps/api && python - <<'EOF'
   import asyncio, asyncpg, pathlib
   SQL = pathlib.Path("../../database/migrations/036_tenant_deletions.sql").read_text(encoding="utf-8")
   async def main():
       conn = await asyncpg.connect("postgresql://postgres:postgres@localhost/shopper_verify")
       try:
           await conn.execute(SQL)
           print("table", await conn.fetchval("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'platform' AND table_name = 'tenant_deletions'"))
           print("fks", await conn.fetchval("SELECT count(*) FROM pg_constraint WHERE conrelid = 'platform.tenant_deletions'::regclass AND contype = 'f'"))
       finally:
           await conn.close()
   asyncio.run(main())
   EOF
   ```
   Expected output both times: `table 1` then `fks 0`.
9. From the repo root: `python apps/api/scripts/export_openapi.py`. Then `git diff --stat docs/openapi.json` must show a change, and `git diff docs/openapi.json` must touch only the `delete` operation of `/v1/admin/tenants/{tenant_id}` (its `X-Shopper-Admin-Key` header parameter goes away).
10. `apps/shopper-web/src/app/features/admin/admin-tenants.component.ts`, old → new:
    ```text
    const DELETABLE: readonly string[] = ['pending', 'suspended', 'deleted', 'canceled'];
    →
    const DELETABLE: readonly string[] = ['pending', 'suspended', 'deleted', 'canceled'];

    /** Same rule as the API: only the platform owner, and only a stopped shop. */
    export function canDeleteShop(status: string, owner: boolean): boolean {
      return owner && DELETABLE.includes(status);
    }
    ```
    and old → new:
    ```text
      /** Same list as the API; the user types the shop code to confirm. */
      canDelete(row: PlatformTenantRow): boolean {
        return DELETABLE.includes(row.status);
      }
    →
      /** The user types the shop code to confirm. */
      canDelete(row: PlatformTenantRow): boolean {
        return canDeleteShop(row.status, this.owner());
      }
    ```
11. `apps/shopper-web/src/app/features/admin/admin-tenants.component.html`, old → new:
    ```text
                  [attr.title]="canDelete(row) ? null : ('admin.deleteHint' | transloco)"
    →
                  [attr.title]="canDelete(row) ? null : ((owner() ? 'admin.deleteHint' : 'admin.deleteOwnerOnly') | transloco)"
    ```
12. `en.json`, old → new:
    ```text
        "deleteHint": "Suspend the shop before deleting it.",
    →
        "deleteHint": "Suspend the shop before deleting it.",
        "deleteOwnerOnly": "Only the platform owner can delete shops.",
    ```
    `bn.json`, old → new:
    ```text
        "deleteHint": "মোছার আগে দোকানটি স্থগিত করুন।",
    →
        "deleteHint": "মোছার আগে দোকানটি স্থগিত করুন।",
        "deleteOwnerOnly": "শুধু প্ল্যাটফর্ম মালিক দোকান মুছতে পারেন।",
    ```
13. New file `apps/shopper-web/src/app/features/admin/admin-tenants.component.spec.ts`:
    ```ts
    import { canDeleteShop } from './admin-tenants.component';

    describe('canDeleteShop', () => {
      it('lets the owner delete a suspended shop', () => {
        expect(canDeleteShop('suspended', true)).toBeTrue();
      });

      it('keeps an active shop even for the owner', () => {
        expect(canDeleteShop('active', true)).toBeFalse();
      });

      it('refuses anyone who signed in with the admin key only', () => {
        expect(canDeleteShop('suspended', false)).toBeFalse();
      });
    });
    ```

**Verify**

1. From `apps/api`: `python -m pytest -q` → `<U0 + 5> passed, <S0> skipped` (3 in `test_migration_036.py`, 2 in `test_superuser.py`). `test_openapi_current.py` passes, so the export in step 9 matches the routes.
2. From `apps/shopper-web`: `npx ng test --watch=false --browsers=ChromeHeadlessCI` → `<W0 + 3>` SUCCESS. `npx ng build` → exit 0.
3. Step 8 printed `table 1` and `fks 0` on both runs.

**Done when:** the I1 row reads `done` and `<DATE>: 036 applied twice on shopper_verify (table 1, fks 0); API <U>/<S>, web <W>, ng build ok`.

**Out of scope:** a page that lists `tenant_deletions`; restoring a deleted shop; dropping a shop's own database.

---

## I2. Login rate limit and bcrypt off the event loop

**Needs:** I1 (both edit `test_superuser.py`). **Files:**
- `infra/openresty/nginx.conf`
- `apps/api/routers/auth.py`
- `apps/api/routers/admin.py`
- `apps/api/tests/unit/test_superuser.py`

**Design (decided by the user, 2026-12-18):** OpenResty gets a login zone of 10 requests a minute per client IP with a burst of 5, on `/api/v1/admin/login` and `/api/v1/tenant/auth/login`, in both server blocks. Requests over the limit get 429. A regex `location ~` wins over the prefix `location /api/`, so the login block keeps the general `shopper_api` limit too. The API runs each bcrypt check in a worker thread, so a burst of logins does not stall other requests.

**Values used below:** `<DATE>`, and `<U0>`, `<S0>` from step 0.

**Steps**

0. Baseline. From `apps/api`: `python -m pytest -q`, note `<U0>` and `<S0>`.
1. `infra/openresty/nginx.conf`, old → new:
   ```text
       limit_req_zone $binary_remote_addr zone=shopper_api:10m rate=30r/s;
   →
       limit_req_zone $binary_remote_addr zone=shopper_api:10m rate=30r/s;
       limit_req_zone $binary_remote_addr zone=shopper_login:10m rate=10r/m;
       limit_req_status 429;
   ```
2. `infra/openresty/nginx.conf`, port 80 server, old → new:
   ```text
           # API proxy
           location /api/ {
   →
           # Sign-in has its own tighter limit against password guessing.
           location ~ ^/api/v1/(admin/login|tenant/auth/login)$ {
               limit_req zone=shopper_login burst=5 nodelay;
               limit_req zone=shopper_api burst=60 nodelay;
               rewrite ^/api/(.*)$ /$1 break;
               proxy_pass http://shopper_api;
               proxy_http_version 1.1;
               proxy_set_header Host $host;
               proxy_set_header X-Forwarded-Host $host;
               proxy_set_header X-Forwarded-Proto $scheme;
               proxy_set_header Connection "";
           }

           # API proxy
           location /api/ {
   ```
3. `infra/openresty/nginx.conf`, port 443 server, old → new:
   ```text
   always;

           location /api/ {
   →
   always;

           # Sign-in has its own tighter limit against password guessing.
           location ~ ^/api/v1/(admin/login|tenant/auth/login)$ {
               limit_req zone=shopper_login burst=5 nodelay;
               limit_req zone=shopper_api burst=60 nodelay;
               rewrite ^/api/(.*)$ /$1 break;
               proxy_pass http://shopper_api;
               proxy_http_version 1.1;
               proxy_set_header Host $host;
               proxy_set_header X-Forwarded-Host $host;
               proxy_set_header X-Forwarded-Proto https;
               proxy_set_header Connection "";
           }

           location /api/ {
   ```
4. `apps/api/routers/auth.py`, old → new:
   ```text
   from pydantic import BaseModel
   →
   from pydantic import BaseModel
   from starlette.concurrency import run_in_threadpool
   ```
   old → new:
   ```text
       if is_superuser_login(body.username, body.password, settings):
   →
       if await run_in_threadpool(is_superuser_login, body.username, body.password, settings):
   ```
   old → new:
   ```text
           if not row or not pwd_context.verify(body.password, row["password_hash"]):
   →
           if not row or not await run_in_threadpool(pwd_context.verify, body.password, row["password_hash"]):
   ```
5. `apps/api/routers/admin.py`, old → new:
   ```text
   from pydantic import BaseModel
   →
   from pydantic import BaseModel
   from starlette.concurrency import run_in_threadpool
   ```
   old → new:
   ```text
       if not is_superuser_login(body.username, body.password, settings):
   →
       if not await run_in_threadpool(is_superuser_login, body.username, body.password, settings):
   ```
6. `apps/api/tests/unit/test_superuser.py`, old → new:
   ```text
   from contextlib import asynccontextmanager
   from uuid import UUID
   →
   from contextlib import asynccontextmanager
   from pathlib import Path
   from uuid import UUID
   ```
   Then append at the end of the file:
   ```python


   def _spy(seen):
       async def run(fn, *args, **kwargs):
           seen.append(fn.__name__)
           return fn(*args, **kwargs)

       return run


   async def test_shop_login_checks_passwords_off_the_event_loop(monkeypatch):
       import routers.auth as auth_module

       seen = []
       monkeypatch.setattr(auth_module, "run_in_threadpool", _spy(seen))
       conn = FakeConn(staff_row={"password_hash": DEFAULT_SUPERUSER_PASSWORD_HASH})
       with pytest.raises(HTTPException) as exc:
           await login(FakeCtx(conn), LoginBody(username="someone", password="wrong"))
       assert exc.value.status_code == 401
       assert seen == ["is_superuser_login", "verify"]


   def test_platform_login_checks_the_password_off_the_event_loop(client, monkeypatch):
       import routers.admin as admin_module

       seen = []
       monkeypatch.setattr(admin_module, "run_in_threadpool", _spy(seen))
       _admin_env(monkeypatch)
       r = client.post("/v1/admin/login", json={"username": "shalin", "password": PASSWORD})
       assert r.status_code == 200
       assert seen == ["is_superuser_login"]


   def test_nginx_limits_sign_in_in_both_servers():
       conf = (Path(__file__).resolve().parents[4] / "infra" / "openresty" / "nginx.conf").read_text(
           encoding="utf-8"
       )
       assert "limit_req_zone $binary_remote_addr zone=shopper_login:10m rate=10r/m;" in conf
       assert "limit_req_status 429;" in conf
       assert conf.count("location ~ ^/api/v1/(admin/login|tenant/auth/login)$ {") == 2
       assert conf.count("limit_req zone=shopper_login burst=5 nodelay;") == 2
   ```

**Verify**

1. From `apps/api`: `python -m pytest -q` → `<U0 + 3> passed, <S0> skipped`.
2. `git diff --stat infra/openresty/nginx.conf` → `1 file changed, 30 insertions(+)` and no deletions.

**Done when:** the I2 row reads `done` and `<DATE>: login zone 10r/m burst 5 in both servers, 429 status; bcrypt in a worker thread; API <U>/<S>`.

**Out of scope:** a live `nginx -t` and a real 429 check (they need the deploy stack, X4); account lockout; limits on any other route.

---

## I3. Mobile: owner login messages

**Needs:** none. **Files:**
- `shopper-mobile/lib/core/error/failures.dart`
- `shopper-mobile/lib/data/sources/remote/api_client.dart`
- `shopper-mobile/lib/core/config/api_config.dart`
- `shopper-mobile/lib/core/bloc/auth/auth_bloc.dart`
- `shopper-mobile/lib/screens/login_screen.dart`
- `shopper-mobile/lib/l10n/app_en.arb`, `shopper-mobile/lib/l10n/app_bn.arb`
- `shopper-mobile/lib/l10n/app_localizations.dart`, `app_localizations_en.dart`, `app_localizations_bn.dart` (regenerated by `flutter gen-l10n`, not edited by hand)
- `shopper-mobile/test/core/bloc/auth_bloc_test.dart`
- `shopper-mobile/test/core/config/api_config_test.dart`

**Design (decided by the user, 2026-12-18):** an empty shop code still means owner login. When that login fails with a wrong name or password, the screen shows "Enter your shop code. Only the platform owner can leave it empty." in the app's language, not the raw "Authentication failed". With no network, both logins show "No internet connection" in the app's language. The shop picker gets a Close button, so an owner with no shops can leave it. `platformBase()` refuses a URL template where `{tenant}` is not the first part of the host, since cutting it out elsewhere gives a wrong URL.

**Values used below:** `<DATE>`, and `<F0>`: the `flutter test` pass count from step 0.

**Steps** (from `shopper-mobile`)

0. Baseline: `flutter test`, note `<F0>`.
1. `lib/core/error/failures.dart`, old → new:
   ```text
   import 'package:equatable/equatable.dart';
   →
   import 'package:equatable/equatable.dart';

   const kNoConnectionMessage = 'No internet connection';
   ```
2. `lib/data/sources/remote/api_client.dart`: replace all 5 occurrences of `NetworkFailure('No internet connection')` with `NetworkFailure(kNoConnectionMessage)`:
   ```bash
   sed -i "s/NetworkFailure('No internet connection')/NetworkFailure(kNoConnectionMessage)/" lib/data/sources/remote/api_client.dart
   grep -c "NetworkFailure(kNoConnectionMessage)" lib/data/sources/remote/api_client.dart
   ```
   Expected output: `5`.
3. `lib/core/config/api_config.dart`, old → new:
   ```text
     // Platform owner calls use the root domain, with no shop subdomain.
     static String platformBase() => urlTemplate
         .replaceAll('{tenant}.', '')
         .replaceAll('{tenant}', '')
         .replaceAll(RegExp(r'/+$'), '');
   →
     // Platform owner calls use the root domain, with no shop subdomain.
     static String platformBase() => platformBaseFor(urlTemplate);

     static String platformBaseFor(String template) {
       if (template.contains('{tenant}') && !template.contains('://{tenant}.')) {
         throw StateError('API_URL_TEMPLATE must start the host with {tenant}., as https://{tenant}.example.com/api');
       }
       return template.replaceAll('{tenant}.', '').replaceAll(RegExp(r'/+$'), '');
     }
   ```
4. `lib/core/bloc/auth/auth_bloc.dart`, old → new:
   ```text
   class AuthError extends AuthState {
     final String message;

     const AuthError(this.message);

     @override
     List<Object?> get props => [message];
   }
   →
   enum AuthErrorReason { ownerLoginFailed, noInternet }

   class AuthError extends AuthState {
     final String message;
     final AuthErrorReason? reason;

     const AuthError(this.message, {this.reason});

     @override
     List<Object?> get props => [message, reason];
   }
   ```
   old → new:
   ```text
           (failure) => emit(AuthError(failure.message)),
           (list) => emit(AuthShopChoice(
   →
           (failure) => emit(AuthError(failure.message,
               reason: _offline(failure) ??
                   (failure is AuthFailure ? AuthErrorReason.ownerLoginFailed : null))),
           (list) => emit(AuthShopChoice(
   ```
   old → new:
   ```text
           } else {
             emit(AuthError(failure.message));
           }
   →
           } else {
             emit(AuthError(failure.message, reason: _offline(failure)));
           }
   ```
   old → new:
   ```text
     Future<void> _onLogoutRequested(
   →
     static AuthErrorReason? _offline(Failure failure) =>
         failure is NetworkFailure && failure.message == kNoConnectionMessage
             ? AuthErrorReason.noInternet
             : null;

     Future<void> _onLogoutRequested(
   ```
5. `lib/screens/login_screen.dart`, old → new:
   ```text
     Future<void> _pickShop(List<OwnerShop> shops) async {
   →
     String _errorText(AppLocalizations l10n, AuthError error) => switch (error.reason) {
           AuthErrorReason.ownerLoginFailed => l10n.ownerLoginFailed,
           AuthErrorReason.noInternet => l10n.noInternet,
           null => error.message,
         };

     Future<void> _pickShop(List<OwnerShop> shops) async {
   ```
   old → new:
   ```text
                   subtitle: Text('${shop.code} · ${shop.status}'),
                 ),
               ),
           ],
   →
                   subtitle: Text('${shop.code} · ${shop.status}'),
                 ),
               ),
             SimpleDialogOption(
               onPressed: () => Navigator.of(dialogContext).pop(),
               child: Text(l10n.close),
             ),
           ],
   ```
   old → new:
   ```text
                       if (state is AuthError) ShopperErrorText(error: state.message),
   →
                       if (state is AuthError) ShopperErrorText(error: _errorText(l10n, state)),
   ```
6. `lib/l10n/app_en.arb`, old → new:
   ```text
     "logoutDiscardConfirm": "Delete and log out"
   }
   →
     "logoutDiscardConfirm": "Delete and log out",
     "ownerLoginFailed": "Enter your shop code. Only the platform owner can leave it empty.",
     "noInternet": "No internet connection",
     "close": "Close"
   }
   ```
   `lib/l10n/app_bn.arb`, old → new:
   ```text
     "logoutDiscardConfirm": "মুছে লগ আউট করুন"
   }
   →
     "logoutDiscardConfirm": "মুছে লগ আউট করুন",
     "ownerLoginFailed": "আপনার দোকানের কোড লিখুন। শুধু প্ল্যাটফর্ম মালিক এটি খালি রাখতে পারেন।",
     "noInternet": "ইন্টারনেট সংযোগ নেই",
     "close": "বন্ধ করুন"
   }
   ```
   Then run `flutter gen-l10n`. Expected: exit 0, and `grep -c "ownerLoginFailed" lib/l10n/app_localizations_bn.dart` prints `1`.
7. `test/core/bloc/auth_bloc_test.dart`, old → new:
   ```text
         expect: () => [AuthLoading(), const AuthError('Authentication failed')],
       );
     });
   }
   →
         expect: () => [
           AuthLoading(),
           const AuthError('Authentication failed', reason: AuthErrorReason.ownerLoginFailed),
         ],
       );

       blocTest<AuthBloc, AuthState>(
         'owner sign-in with no network says so',
         build: () {
           when(() => authRepository.ownerShops(
                 username: any(named: 'username'),
                 password: any(named: 'password'),
               )).thenAnswer((_) async => const Left(NetworkFailure(kNoConnectionMessage)));
           return buildBloc();
         },
         act: (bloc) => bloc.add(const LoginRequested(tenant: '', username: 'x', password: 'p')),
         expect: () => [
           AuthLoading(),
           const AuthError(kNoConnectionMessage, reason: AuthErrorReason.noInternet),
         ],
       );

       blocTest<AuthBloc, AuthState>(
         'shop sign-in with no network says so',
         build: () {
           when(() => loginUseCase(any()))
               .thenAnswer((_) async => const Left(NetworkFailure(kNoConnectionMessage)));
           return buildBloc();
         },
         act: (bloc) => bloc.add(const LoginRequested(tenant: 'demo', username: 'x', password: 'p')),
         expect: () => [
           AuthLoading(),
           const AuthError(kNoConnectionMessage, reason: AuthErrorReason.noInternet),
         ],
       );
     });
   }
   ```
8. `test/core/config/api_config_test.dart`, old → new:
   ```text
           expect(() => ApiConfig.baseFor(code), throwsArgumentError, reason: code);
         }
       });
     });
   →
           expect(() => ApiConfig.baseFor(code), throwsArgumentError, reason: code);
         }
       });

       test('platformBaseFor drops the shop subdomain and refuses other {tenant} places', () {
         expect(ApiConfig.platformBaseFor('https://{tenant}.shopper.com/api/'), 'https://shopper.com/api');
         expect(ApiConfig.platformBaseFor('http://127.0.0.1:8000'), 'http://127.0.0.1:8000');
         expect(() => ApiConfig.platformBaseFor('http://host/{tenant}/api'), throwsStateError);
       });
     });
   ```

**Verify** (from `shopper-mobile`)

1. `flutter test` → `<F0 + 3>` passed, none failed.
2. `flutter analyze` → `No issues found!`
3. On the emulator (`run_local.bat`), leave the shop code empty, sign in as `staff1` with any password: the red text under the form reads the new owner message (English), and in Bangla after switching language in Settings.

**Done when:** the I3 row reads `done` and `<DATE>: owner login message and offline message in EN/BN, picker Close; flutter test <F>, analyze clean`.

**Out of scope:** owner login on the web; changing what an empty shop code means.

---

## I4. Mobile: home shows today's numbers from the phone, fix the action overflow

**Needs:** I3 (both append to the arb files). **Files:**
- `shopper-mobile/lib/data/sources/local/database/app_database.dart`
- `shopper-mobile/lib/screens/home_screen.dart` (full new content)
- `shopper-mobile/lib/l10n/app_en.arb`, `shopper-mobile/lib/l10n/app_bn.arb`, and the three regenerated `app_localizations*.dart`
- new `shopper-mobile/test/data/sources/local/home_stats_test.dart`
- new `shopper-mobile/test/screens/home_screen_test.dart`

**Design (decided by the user, 2026-12-18):** the home screen reads the phone's own database, so it works offline: today's completed sales (total and count), sales not yet synced, and active products at or under their minimum stock. The made-up numbers, the "PRO PLAN • ACTIVE" badge and the Bengali sample card go. The hero greets with the shop code, since the app stores only the code, not the shop name. Each quick action label gets one line with an ellipsis, which fixes the "Stock Adjustment" overflow at 360 px. The screen reloads its numbers each time its tab opens, because `MainNavigation` rebuilds the tab body on each switch. New Sale and Reports stay without a tap action.

**Values used below:** `<DATE>`, and `<F0>`: the `flutter test` pass count from step 0.

**Steps** (from `shopper-mobile`)

0. Baseline: `flutter test`, note `<F0>`.
1. `lib/data/sources/local/database/app_database.dart`, old → new (the end of the class, then a new class after it):
   ```text
         await clearAllAdjustments();
       });
     }
   }
   →
         await clearAllAdjustments();
       });
     }

     Future<HomeStats> homeStats(DateTime now) async {
       final dayStart = DateTime(now.year, now.month, now.day);
       final today = await (select(orders)..where((t) => t.createdAt.isBiggerOrEqualValue(dayStart))).get();
       final sales = today.where((o) => o.status == 'completed').toList();
       final unsynced = await (select(orders)..where((t) => t.isSynced.equals(false))).get();
       final active = await (select(products)..where((t) => t.isActive.equals(true))).get();
       return HomeStats(
         salesTotal: sales.fold(0.0, (sum, o) => sum + o.total),
         salesCount: sales.length,
         unsyncedSales: unsynced.length,
         lowStock: active
             .where((p) => p.minStockLevel != null && p.stockQuantity <= p.minStockLevel!)
             .length,
       );
     }
   }

   class HomeStats {
     const HomeStats({
       required this.salesTotal,
       required this.salesCount,
       required this.unsyncedSales,
       required this.lowStock,
     });

     final double salesTotal;
     final int salesCount;
     final int unsyncedSales;
     final int lowStock;
   }
   ```
2. `lib/l10n/app_en.arb`, old → new:
   ```text
     "close": "Close"
   }
   →
     "close": "Close",
     "homeYourShop": "Your shop",
     "homeTodaySales": "Today's sales",
     "homeTodayCount": "Sales today",
     "homeUnsynced": "Not synced",
     "homeLowStock": "Low stock",
     "homeQuickActions": "Quick actions",
     "homeNewSale": "New sale",
     "homeStockAdjustment": "Stock adjustment"
   }
   ```
   `lib/l10n/app_bn.arb`, old → new:
   ```text
     "close": "বন্ধ করুন"
   }
   →
     "close": "বন্ধ করুন",
     "homeYourShop": "আপনার দোকান",
     "homeTodaySales": "আজকের বিক্রি",
     "homeTodayCount": "আজ বিক্রির সংখ্যা",
     "homeUnsynced": "সিঙ্ক বাকি",
     "homeLowStock": "কম মজুদ",
     "homeQuickActions": "দ্রুত কাজ",
     "homeNewSale": "নতুন বিক্রি",
     "homeStockAdjustment": "মজুদ সমন্বয়"
   }
   ```
   Then run `flutter gen-l10n` → exit 0.
3. Replace all of `lib/screens/home_screen.dart` with:
   ```dart
   import 'package:flutter/material.dart';
   import 'package:shopper_mobile/l10n/app_localizations.dart';
   import '../core/design_system.dart';
   import '../core/di/injection.dart';
   import '../data/sources/local/database/app_database.dart';
   import '../data/sources/local/preferences/app_preferences.dart';
   import '../widgets/index.dart';

   class HomeScreen extends StatefulWidget {
     const HomeScreen({super.key, this.loadStats, this.loadShopCode});

     // Tests pass these; the app reads the local database and preferences.
     final Future<HomeStats> Function()? loadStats;
     final Future<String?> Function()? loadShopCode;

     @override
     State<HomeScreen> createState() => _HomeScreenState();
   }

   class _HomeScreenState extends State<HomeScreen> {
     HomeStats? _stats;
     String? _shopCode;

     @override
     void initState() {
       super.initState();
       _load();
     }

     Future<void> _load() async {
       final stats = await (widget.loadStats ?? () => getIt<AppDatabase>().homeStats(DateTime.now()))();
       final code = await (widget.loadShopCode ?? () => getIt<AppPreferences>().getTenantCode())();
       if (!mounted) return;
       setState(() {
         _stats = stats;
         _shopCode = code;
       });
     }

     @override
     Widget build(BuildContext context) {
       final l10n = AppLocalizations.of(context)!;
       return ShopperScreen(
         title: l10n.appTitle,
         body: SingleChildScrollView(
           padding: const EdgeInsets.all(kSpacing16),
           child: ShopperColumn(
             spacing: kSpacing24,
             children: [
               _buildHero(l10n),
               _buildMetricsGrid(l10n),
               _buildShortcuts(context, l10n),
             ],
           ),
         ),
       );
     }

     Widget _buildHero(AppLocalizations l10n) {
       final code = _shopCode?.trim() ?? '';
       return Container(
         width: double.infinity,
         padding: const EdgeInsets.all(kSpacing24),
         decoration: BoxDecoration(
           gradient: LinearGradient(
             colors: [kPrimaryColor, kPrimaryColor.withValues(alpha: 0.8)],
             begin: Alignment.topLeft,
             end: Alignment.bottomRight,
           ),
           borderRadius: BorderRadius.circular(kBorderRadiusLarge * 2),
           boxShadow: [
             BoxShadow(
               color: kPrimaryColor.withValues(alpha: 0.3),
               blurRadius: 20,
               offset: const Offset(0, 10),
             ),
           ],
         ),
         child: Column(
           crossAxisAlignment: CrossAxisAlignment.start,
           children: [
             Text(
               l10n.homeYourShop,
               style: const TextStyle(color: Colors.white70, fontSize: 16, fontWeight: FontWeight.bold),
             ),
             const SizedBox(height: 8),
             Text(
               code.isEmpty ? l10n.appTitle : code,
               maxLines: 1,
               overflow: TextOverflow.ellipsis,
               style: kHeadline3.copyWith(color: Colors.white, fontWeight: FontWeight.w900),
             ),
           ],
         ),
       );
     }

     Widget _buildMetricsGrid(AppLocalizations l10n) {
       final stats = _stats;
       String show(Object? value) => value == null ? '—' : '$value';
       return GridView.count(
         crossAxisCount: 2,
         shrinkWrap: true,
         physics: const NeverScrollableScrollPhysics(),
         crossAxisSpacing: kSpacing16,
         mainAxisSpacing: kSpacing16,
         childAspectRatio: 1.4,
         children: [
           _buildMetricCard(
             l10n.homeTodaySales,
             stats == null ? '—' : '৳${stats.salesTotal.toStringAsFixed(2)}',
             Icons.trending_up,
             Colors.green,
           ),
           _buildMetricCard(l10n.homeTodayCount, show(stats?.salesCount), Icons.receipt_long_outlined, kPrimaryColor),
           _buildMetricCard(l10n.homeUnsynced, show(stats?.unsyncedSales), Icons.cloud_off_outlined, Colors.blue),
           _buildMetricCard(l10n.homeLowStock, show(stats?.lowStock), Icons.inventory_2_outlined, Colors.orange),
         ],
       );
     }

     Widget _buildMetricCard(String label, String value, IconData icon, Color color) {
       return ShopperCard(
         padding: const EdgeInsets.all(kSpacing16),
         child: Column(
           crossAxisAlignment: CrossAxisAlignment.start,
           mainAxisAlignment: MainAxisAlignment.spaceBetween,
           children: [
             Icon(icon, color: color, size: 24),
             Column(
               crossAxisAlignment: CrossAxisAlignment.start,
               children: [
                 Text(
                   label,
                   maxLines: 1,
                   overflow: TextOverflow.ellipsis,
                   style: kBodySmall.copyWith(color: Colors.grey, fontWeight: FontWeight.bold),
                 ),
                 Text(
                   value,
                   maxLines: 1,
                   overflow: TextOverflow.ellipsis,
                   style: kHeadline6.copyWith(fontWeight: FontWeight.w900),
                 ),
               ],
             ),
           ],
         ),
       );
     }

     Widget _buildShortcuts(BuildContext context, AppLocalizations l10n) {
       return ShopperColumn(
         spacing: kSpacing12,
         crossAxisAlignment: CrossAxisAlignment.start,
         children: [
           Text(
             l10n.homeQuickActions,
             style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Colors.grey),
           ),
           Row(
             children: [
               Expanded(child: _buildActionChip(l10n.homeNewSale, Icons.add_shopping_cart, kPrimaryColor)),
               const SizedBox(width: kSpacing12),
               Expanded(child: _buildActionChip(l10n.reports, Icons.bar_chart, Colors.indigo)),
             ],
           ),
           Row(
             children: [
               Expanded(
                 child: _buildActionChip(
                   l10n.homeStockAdjustment,
                   Icons.inventory_2_outlined,
                   Colors.orange,
                   onTap: () => Navigator.pushNamed(context, '/inventory'),
                 ),
               ),
               const SizedBox(width: kSpacing12),
               const Expanded(child: SizedBox.shrink()),
             ],
           ),
         ],
       );
     }

     Widget _buildActionChip(String label, IconData icon, Color color, {VoidCallback? onTap}) {
       return GestureDetector(
         onTap: onTap,
         child: Container(
           decoration: BoxDecoration(
             color: color.withValues(alpha: 0.05),
             borderRadius: BorderRadius.circular(kBorderRadiusLarge),
             border: Border.all(color: color.withValues(alpha: 0.15)),
           ),
           padding: const EdgeInsets.all(kSpacing16),
           child: Row(
             children: [
               Icon(icon, color: color, size: 20),
               const SizedBox(width: 12),
               Flexible(
                 child: Text(
                   label,
                   maxLines: 1,
                   overflow: TextOverflow.ellipsis,
                   style: kBodyMedium.copyWith(fontWeight: FontWeight.bold, color: color),
                 ),
               ),
             ],
           ),
         ),
       );
     }
   }
   ```
4. New file `test/data/sources/local/home_stats_test.dart`:
   ```dart
   import 'package:drift/drift.dart' hide isNull;
   import 'package:flutter_test/flutter_test.dart';
   import 'package:shopper_mobile/data/sources/local/database/app_database.dart';

   import '../../../helpers/test_database.dart';

   void main() {
     test('homeStats counts today, unsynced sales and low stock', () async {
       final db = createTestDatabase();
       addTearDown(db.close);
       final now = DateTime(2026, 12, 18, 15);
       final today = DateTime(2026, 12, 18, 9);
       final yesterday = DateTime(2026, 12, 17, 20);

       Future<void> order(String id, double total, String status, DateTime at, bool synced) =>
           db.into(db.orders).insert(OrdersCompanion.insert(
                 id: id,
                 orderNumber: id,
                 subtotal: total,
                 total: total,
                 status: status,
                 paymentStatus: 'paid',
                 createdAt: at,
                 updatedAt: at,
                 isSynced: Value(synced),
               ));
       await order('o1', 100, 'completed', today, true);
       await order('o2', 50.5, 'completed', today, false);
       await order('o3', 999, 'cancelled', today, false);
       await order('o4', 70, 'completed', yesterday, true);

       Future<void> product(String id, int stock, int? min, bool active) =>
           db.into(db.products).insert(ProductsCompanion.insert(
                 id: id,
                 nameEn: id,
                 price: 10,
                 stockQuantity: stock,
                 createdAt: now,
                 updatedAt: now,
                 minStockLevel: Value(min),
                 isActive: Value(active),
               ));
       await product('p1', 2, 5, true);
       await product('p2', 10, 5, true);
       await product('p3', 0, null, true);
       await product('p4', 1, 5, false);

       final stats = await db.homeStats(now);
       expect(stats.salesTotal, 150.5);
       expect(stats.salesCount, 2);
       expect(stats.unsyncedSales, 2);
       expect(stats.lowStock, 1);
     });
   }
   ```
5. New file `test/screens/home_screen_test.dart`:
   ```dart
   import 'package:flutter/material.dart';
   import 'package:flutter_test/flutter_test.dart';
   import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
   import 'package:shopper_mobile/l10n/app_localizations.dart';
   import 'package:shopper_mobile/screens/home_screen.dart';

   void main() {
     testWidgets('home shows local numbers and the shop code at 360 px in Bangla', (tester) async {
       tester.view.physicalSize = const Size(360, 800);
       tester.view.devicePixelRatio = 1;
       addTearDown(tester.view.reset);

       await tester.pumpWidget(MaterialApp(
         localizationsDelegates: AppLocalizations.localizationsDelegates,
         supportedLocales: AppLocalizations.supportedLocales,
         locale: const Locale('bn'),
         home: HomeScreen(
           loadStats: () async =>
               const HomeStats(salesTotal: 1250.5, salesCount: 3, unsyncedSales: 2, lowStock: 4),
           loadShopCode: () async => 'demo',
         ),
       ));
       await tester.pumpAndSettle();

       expect(find.text('demo'), findsOneWidget);
       expect(find.text('৳1250.50'), findsOneWidget);
       expect(find.text('3'), findsOneWidget);
       expect(find.text('2'), findsOneWidget);
       expect(find.text('4'), findsOneWidget);
       expect(find.text('মজুদ সমন্বয়'), findsOneWidget);
       expect(find.text('PRO PLAN • ACTIVE'), findsNothing);
       expect(tester.takeException(), isNull);
     });
   }
   ```

**Verify** (from `shopper-mobile`)

1. `flutter test` → `<F0 + 2>` passed, none failed. A layout overflow fails the widget test, so a pass also covers the 360 px fix.
2. `flutter analyze` → `No issues found!`
3. On the emulator (`run_local.bat`): sign in to `demo`, make one cash sale, open Home. Today's sales shows the sale total, the count is 1, Not synced is 1 while offline and 0 after a sync. Switch to Bangla: the Stock adjustment chip shows no yellow-black overflow stripe.

**Done when:** the I4 row reads `done` and `<DATE>: home reads today's sales, unsynced and low stock from the phone DB; badge and sample card gone; flutter test <F>, analyze clean`.

**Out of scope:** tap actions for New sale and Reports; the shop name on the phone (the API login reply does not send it); server-side numbers.

---

## G3. Docs close-out

**Needs:** F3, H3, I1, I2, I3, I4. **Files:** `README.md`, `docs/DEPLOY.md`, `.specify/specs/shopper-platform/spec.md`, `.specify/specs/shopper-platform/tasks.md`, `docs/ARCHITECTURE_MAP.md`, `AGENTS.md`, this plan's Tracker.

**Values used below**
- `<DATE>`: the day this session runs, `YYYY-MM-DD`.
- `<U_PASS>`, `<U_SKIP>`: from Step 1a. `<W>`: from 1b. `<E>`: from 1c. `<F>`: from 1d.
- `<I_PASS>` and `<I_DATE>`: the integration count and date in the F3 row (G3 does not rerun integration).

**Steps**

1. Run the suites and note the counts. Each must pass; if one fails, stop (`blocked`).
   - a. `cd apps/api && python -m pytest -q`
   - b. `cd apps/shopper-web && npx ng test --watch=false --browsers=ChromeHeadlessCI && npx ng build`
   - c. `cd apps/shopper-web && npm run e2e`
   - d. `cd shopper-mobile && flutter test && flutter analyze` (analyze must print `No issues found!`)
2. `README.md`, old → new:
   ```text
   - The current task list tracks unresolved items such as auth guards, OpenAPI alignment, and mobile DI gaps in [.specify/specs/shopper-platform/tasks.md](.specify/specs/shopper-platform/tasks.md).
   →
   - Open work and its order are in the [master plan](docs/superpowers/plans/2026-11-13-master-plan.md). [tasks.md](.specify/specs/shopper-platform/tasks.md) keeps the history and the evidence.
   ```
   ```text
   Latest recorded checks (2026-11-27): API unit tests had 369 passes and 35 skips; API integration tests had 28 passes on a scratch database. The web checks last ran on 2026-11-22: 97 unit tests passed, the build passed, and 37 Playwright checks passed. The mobile app has not been rechecked against the API.
   →
   Latest recorded checks (<DATE>): API unit tests had <U_PASS> passes and <U_SKIP> skips; API integration tests had <I_PASS> passes on a scratch database (<I_DATE>). Web: <W> unit tests passed, the build passed, and <E> Playwright checks passed. Mobile: <F> Flutter tests passed and `flutter analyze` found no issues. The CI workflow has not run on GitHub yet (master plan H2).
   ```
3. `docs/DEPLOY.md`, old → new:
   ```text
   2. **Apply Migrations** (01 to 033 and 035 today; 034 is kept for master plan session F2 and will be added later):
   →
   2. **Apply Migrations** (01 to 035):
   ```
4. `.specify/specs/shopper-platform/spec.md`, old → new (the REQ-BR-004 "Tested" line):
   ```text
   Tested on PostgreSQL (2026-11-27): `test_commerce_flows.py` (issue and cancel with VAT, partial return with credit note, refund that raises the balance and is capped at the amount paid) and `test_pos_e2e.py`.
   →
   Tested on PostgreSQL (<I_DATE>): `test_commerce_flows.py` (issue and cancel with VAT, partial return with credit note, refund that raises the balance and is capped at the amount paid, an invoice keeps the branch it was created in when issued from another) and `test_pos_e2e.py`.
   ```
5. `.specify/specs/shopper-platform/tasks.md`, old → new, each line whole:
   ```text
   - [ ] Run database-backed integration tests for product, invoice, return, and POS flows. → master plan A4, D1.
   →
   - [x] Run database-backed integration tests for product, invoice, return, and POS flows. Done in master plan A4 and D1 (2026-11-27).
   ```
   ```text
   - [ ] Out of scope from the per-branch stock plan: per-branch FIFO costing (X2, deferred), branch on invoices and POS sales (F2), a branches screen on the web (F1), per-branch stock in mobile (E1, E3), storefront orders taking stock (X5: no storefront ordering exists).
   →
   - [x] Per-branch follow-ups: branch on invoices and POS sales (F2, migration 034), a branches screen on the web (F1), the branch header in mobile (E1, E3). Still deferred: per-branch FIFO costing (X2) and storefront orders taking stock (X5: no storefront ordering exists).
   ```
   ```text
   - [ ] Mobile cannot talk to the API: fixed base URL with no tenant, login posts `{email}` to `/v1/auth/login`, calls `/auth/refresh`, `/auth/me`, `/v1/products`, `/v1/orders` that do not exist. → E1 to E4.
   →
   - [x] Mobile talks to the API: shop code and API URL, login on `/tenant/auth/login`, products from `/pos/sync`, dead calls removed, and a path test against `docs/openapi.json` (E1 to E4, 2026-12-11).
   ```
   ```text
   - [ ] CI runs only on main/master (work happens on dev2), and has no web unit tests or Flutter job. → G1.
   →
   - [x] CI runs on dev, dev2 and dev_gStudio, with web unit tests and a Flutter job (G1, 2026-12-11). Its first GitHub run is master plan H2.
   ```
   ```text
   - [ ] One-off scripts tracked in apps/api (fix_*.py, refactor.py) and scratch/. → G2.
   →
   - [x] One-off scripts removed from apps/api and scratch/ (G2, 2026-12-11).
   ```
   ```text
   034 is kept for master plan F2. After that, the next free number is 036.
   →
   034 adds the branch to invoices (F2). 036 records deleted shops (I1). The next free number is 037.
   ```
   Then add this line directly under `### Handoff notes`:
   ```text
   - <DATE> (sessions E1 to G2, F3, H3, I0 to I4): API unit <U_PASS> passed, <U_SKIP> skipped; integration <I_PASS> passed on shopper_verify, with migration 034 applied there twice. Web <W> unit tests passed, e2e <E> passed, ng build passes. Mobile: flutter test <F> passed, flutter analyze clean.
   ```
6. `docs/ARCHITECTURE_MAP.md`:
   - `> **Last Updated:** 2026-12-09` → `> **Last Updated:** <DATE>`.
   - Rename these headings, old → new, each line whole:

     | Old | New |
     |---|---|
     | `### 3.3 HTTP Interceptors` | `### 3.5 HTTP Interceptors` |
     | `### 3.4 Feature Components` | `### 3.6 Feature Components` |
     | `### 4.4 BLoC Layer (State Management)` | `### 4.5 BLoC Layer (State Management)` |
     | `### 4.5 Data Layer (Sources & Repositories)` | `### 4.6 Data Layer (Sources & Repositories)` |
     | `### 4.6 Presentation Layer (Screens & Demo)` | `### 4.7 Presentation Layer (Screens & Demo)` |
     | `### 4.5 Global UI Widgets (Theming & Base)` | `### 4.8 Global UI Widgets (Theming & Base)` |
     | `### 4.6 Data Display & List Widgets` | `### 4.9 Data Display & List Widgets` |
     | `### 4.7 Layout & Spacer Widgets` | `### 4.10 Layout & Spacer Widgets` |

     (`### 3.3 Feature Components (UI Layer)`, `### 3.4 Mobile POS UI (Flutter)` and `### 4.4 Core Layer` keep their numbers.)
   - Replace the Table of Contents entries for sections 3 and 4 (from `3. [Web Frontend (Angular 17+)](#3-web-frontend)` down to the `4.9` line) with:
     ```text
     3. [Web Frontend (Angular 17+)](#3-web-frontend)
         - [3.1 App Layout & Routing](#31-app-layout--routing)
         - [3.2 Core Services & Interceptors](#32-core-services--interceptors)
         - [3.3 Feature Components (UI Layer)](#33-feature-components-ui-layer)
         - [3.4 Mobile POS UI (Flutter)](#34-mobile-pos-ui-flutter)
         - [3.5 HTTP Interceptors](#35-http-interceptors)
         - [3.6 Feature Components](#36-feature-components)
     4. [Mobile App (Flutter / Dart)](#4-mobile-app)
         - [4.1 Domain Entities](#41-domain-entities)
         - [4.2 Domain Repositories](#42-domain-repositories-contracts)
         - [4.3 Domain Use Cases](#43-domain-use-cases)
         - [4.4 Core Layer](#44-core-layer)
         - [4.5 BLoC Layer (State Management)](#45-bloc-layer-state-management)
         - [4.6 Data Layer (Sources & Repositories)](#46-data-layer-sources--repositories)
         - [4.7 Presentation Layer (Screens & Demo)](#47-presentation-layer-screens--demo)
         - [4.8 Global UI Widgets](#48-global-ui-widgets-theming--base)
         - [4.9 Data Display & List Widgets](#49-data-display--list-widgets)
         - [4.10 Layout & Spacer Widgets](#410-layout--spacer-widgets)
     ```
   - In section 2.4 Core Modules, add this block, followed by one blank line, directly above the line ``#### `main.py` ``:
     ```text
     #### `core/superuser.py`
     | Function | Signature | Description |
     |----------|-----------|-------------|
     | `is_superuser_login` | `(username, password, settings) -> bool` | Checks the built-in super user's name and password hash; the hash check always runs |
     | `reject_reserved_username` | `(username, settings) -> None` | 400 when a normal user would take the super user's name |
     | `ensure_superuser_staff` | `async (conn, tenant_id, settings) -> UUID` | Creates or repairs the super user's admin staff row in a shop |
     ```
   - In the 6.3 Web Tests table, add this row directly under the `app.component.spec.ts` row:
     ```text
     | `karma.conf.js` | Karma config; `ChromeHeadlessCI` launcher (`--no-sandbox`) for CI and local headless runs |
     ```
7. `AGENTS.md`, old → new, each line whole:
   ```text
   - **Plan for all remaining work:** `docs/superpowers/plans/2026-11-13-master-plan.md`. Sessions `A1`–`D3` are `done`; `E1`–`G2` code changes are in the tree (`doing`, awaiting external CI/DB/Flutter/Chrome runs). Only session `G3` finalizes `README.md`, `docs/DEPLOY.md`, `spec.md`, and `tasks.md` after all non-blocked sessions pass verification.
   →
   - **Plan for all remaining work:** `docs/superpowers/plans/2026-11-13-master-plan.md`. Take the first `todo` row in its Tracker whose Needs are done. Sessions are written step by step: follow them exactly, and set the row to `blocked` if the tree does not match a step. `G1` stays `doing` until its first GitHub run (`H2`).
   ```
   ```text
   - API: `cd apps/api && python -m pytest -q` (recorded baseline 2026-11-27: 369 passed, 35 skipped; re-run needed after `export_openapi.py` and `034` changes).
   →
   - API: `cd apps/api && python -m pytest -q` (recorded <DATE>: <U_PASS> passed, <U_SKIP> skipped).
   ```
   ```text
   - API integration (scratch DB `shopper_verify` only): `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL`, `DATABASE_URL` (member of shopper_app, NOBYPASSRLS), `JWT_SECRET_KEY` (32+ chars), then `python -m pytest tests/integration -q` (recorded 2026-11-27: 28 passed, 0 skipped; `F2` branch-invoice test not yet run).
   →
   - API integration (scratch DB `shopper_verify` only): `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL`, `DATABASE_URL` (member of shopper_app, NOBYPASSRLS), `JWT_SECRET_KEY` (32+ chars), then `python -m pytest tests/integration -q` (recorded <I_DATE>: <I_PASS> passed, 0 skipped).
   ```
   ```text
   - Web: `cd apps/shopper-web && npx ng test --watch=false --browsers=ChromeHeadless && npx ng build` (`ng build` & `ngc --noEmit` verified; Karma/Playwright pending ChromeHeadless).
   →
   - Web: `cd apps/shopper-web && npx ng test --watch=false --browsers=ChromeHeadlessCI && npx ng build`, then `npm run e2e` (recorded <DATE>: <W> unit tests, <E> e2e passed).
   ```
   ```text
   - Mobile: `cd shopper-mobile && flutter test && flutter analyze` (updated E1–E4 + auth/UTF-8 fixes; pending Flutter CLI verification).
   →
   - Mobile: `cd shopper-mobile && flutter test && flutter analyze` (recorded <DATE>: <F> passed, analyze clean).
   ```
8. This plan's Tracker: in rows E1, E2, E3, E4, F1, F2 and G2 change the status `doing` → `done` and add ` Closed in G3 (<DATE>).` at the end of the Result. G1 stays `doing`.

**Verify**
1. `git grep -n "034 is kept" -- README.md docs/DEPLOY.md .specify AGENTS.md` → no output.
2. `grep -nE "^### [34]\.[0-9]+ " docs/ARCHITECTURE_MAP.md` → 3.1 to 3.6, then 4.1 to 4.10, in order, each number once.
3. Run `git diff --stat` before step 2 and again after step 8. The only files whose line counts changed between the two are the seven in **Files**.

**Done when:** the G3 row reads `done` and `<DATE>: docs closed; API <U_PASS>/<U_SKIP>, web <W>, e2e <E>, flutter <F>`.

**Out of scope:** ticking more spec acceptance criteria or tasks.md priority boxes (REQ-BR-008/009/010 stay open), the "Recommended interpretation" part of README, and any code.

---

## H1. Requirements: the root `ShopperRequirments.txt`

**Needs:** a user decision, asked in the question dialog. The root file (510 lines, old spelling, opens with a "Mission and scope" summary) is a different document from the authoritative `docs/ShopperRequirements.txt` (793 lines). The options to offer, recommended first:
1. Delete the root copy (the docs copy is authoritative).
2. Move the root file to `docs/history/ShopperRequirments-original.txt` with a first line `Historical (superseded by docs/ShopperRequirements.txt).`
3. Merge its "Mission and scope" summary into `docs/ShopperRequirements.txt` as a new opening section, then delete the root copy.

**Decision (2026-12-11):** option 1, delete the root copy.

**Files:** `ShopperRequirments.txt` at the repo root (untracked; last tracked before commit a05f125, so `git show a05f125^:ShopperRequirments.txt` restores it).

**Steps** (Git Bash, from the repo root)
1. `rm ShopperRequirments.txt`

**Verify:** `git grep -n "ShopperRequirments" -- ':!docs/AI_IMPLEMENTATION_PLAN.md' ':!docs/superpowers/plans/2026-11-13-master-plan.md'` → no output. (`docs/AI_*` is historical and keeps its old mentions.) `ls ShopperRequirments.txt` → `No such file or directory`.

**Done when:** the H1 row reads `done` and `<DATE>: root copy deleted (user chose option 1)`.

---

## H4. Repo: remove stray untracked copies

**Needs:** a user decision, asked in the question dialog: delete these four untracked files, or keep them.
- `ARCHITECTURE_MAP.md` at the repo root (byte copy of `docs/ARCHITECTURE_MAP.md`).
- `shopper-mobile/COMPONENTS_README.md`, `shopper-mobile/THEME_SYSTEM.md`, `shopper-mobile/VALIDATION_README.md` (tracked until commit a05f125, then removed from git; the copies came back on 2026-12-11).

**Decision (2026-12-11):** delete. All four were last tracked before commit a05f125 (`git show a05f125^:<path>` restores one).

**Steps**
1. `cmp ARCHITECTURE_MAP.md docs/ARCHITECTURE_MAP.md` → no output. If it prints a difference, stop (`blocked`).
2. `rm ARCHITECTURE_MAP.md shopper-mobile/COMPONENTS_README.md shopper-mobile/THEME_SYSTEM.md shopper-mobile/VALIDATION_README.md`

**Verify:** `git status --short -- ARCHITECTURE_MAP.md shopper-mobile/*.md` → no line starting with `??` for these four.

**Done when:** the H4 row reads `done` and `<DATE>: removed` (or `<DATE>: kept by the user`).

---

## H2. CI: commit and watch the first run

**Needs:** G3, H1, H4 (so no stray file is left to stage), and the user asking for the commit. Commit only when the user asks.

**Steps**
1. When the user asks: on `dev_gStudio`, run `git add -A`, then `git status --short`. If any staged path is a `.env` file or holds a secret, stop (`blocked`). Commit with the subject `chore: master plan E1 to H4`, unless the user gives a message.
2. The user pushes (or asks the agent to push).
3. `gh run list --branch dev_gStudio --limit 1` → note the run id. `gh run watch <id>`.
4. Expected jobs: `api-tests`, `web-build` (with Karma), `mobile` (Flutter), `compose-config`. `docker-build-push` does not run on this branch.

**Verify:** `gh run view <id>` shows every job above as success.

**Done when:** the H2 row reads `done` and `<DATE>: first CI run <id> green`; the G1 row goes `doing` → `done` with ` First GitHub run <id> green (<DATE>).` added. If a job fails in CI, set H2 to `blocked` with the failing job and its first error line; the fix becomes a new session written in the form above.

---

## N6. CI: commit and push N1 to N5, watch the run

**Needs:** N5 done, and the user asking for the commit and push.

**Files:** none beyond those N1 to N5 changed, plus this plan.

**Steps**
1. Run `git status --short`. It must list only `.github/dependabot.yml`, `.github/workflows/ci.yml`, `.github/workflows/link-check.yml`, `.specify/specs/shopper-platform/spec.md`, `.specify/specs/shopper-platform/tasks.md` and this plan.
2. `git add -u`, then commit with the subject `ci: N1 to N5 publish from dev, group updates, link check`.
3. `git push origin dev`.
4. Read the runs at `https://api.github.com/repos/<OWNER>/<REPO>/actions/runs?branch=dev&per_page=4` (`<OWNER>/<REPO>`: from `git remote get-url origin`) until CI and CodeQL are `completed`.

**Verify:** both runs for the new commit have conclusion `success`. While X8 is open, `docker-build-push` succeeds with the warning `DOCKER_REGISTRY is not set`.

**Done when:** the N6 row reads `done` and `<DATE>: CI and CodeQL green on <SHA>.` (`<SHA>`: the pushed commit).

**Out of scope:** deleting the `dev2` and `dev_gStudio` branches; adding registry secrets (X8). The link check runs on Mondays, on pull requests or by hand.

---

## S1. API: sale date, order number clash, Bangladesh dates

**Needs:** none. **Files:** new `apps/api/core/clock.py`; `apps/api/routers/pos.py`; `apps/api/routers/invoices.py`; `apps/api/routers/suppliers.py`; `apps/api/routers/reports.py`, `receipts.py`, `inventory.py`; `apps/api/core/tenant_context.py`; new `apps/api/tests/unit/test_sale_date.py`; `apps/api/tests/integration/test_pos_e2e.py`.

**Facts:** the till sends `createdAt` as local time without an offset; `OfflinePunchOrder.created_at` has no `createdAt` alias, so it is ignored. The till's `orderNumber` is `ORD-` plus 6 digits.

**Rules**
1. `core/clock.py`: `SHOP_TZ` is a fixed UTC+6 `timezone` (Bangladesh has no daylight saving; no tzdata needed). `shop_now()`, `shop_today()`, and `sale_time(value: datetime | None) -> datetime`: `None` gives now; a value without an offset is read as `SHOP_TZ`; a time in the future gives now.
2. `created_at` accepts `createdAt` and `created_at`. The invoice's `created_at` and the 6.3 `invoice_date` both come from `sale_time(order.created_at)`; the date is the `SHOP_TZ` date.
3. Number clash: if another order already has `order_number`, save this one as `<order_number>-<first 6 hex of sha256(order id)>`. A replay of the same order id is `synced` when the stored number is the order number or that suffixed form; any other stored number is still an error. The 6.3 line and stock note use the saved number.
4. Replace `datetime.now()` and `date.today()` used as business dates in the listed routers with `clock`. Leave the testing-mode sample data alone.
5. `tenant_transaction` sets the time zone to `Asia/Dhaka`, so `::date` and `CURRENT_DATE` in SQL are shop dates. asyncpg still returns UTC: use `.astimezone(SHOP_TZ)` before printing a time.

**Tests:** unit: the three `sale_time` cases, and 23:30 and 00:30 Dhaka give the right date. Integration: a sale with `createdAt` seven weeks back has that date on the invoice and in the VAT register; two orders with one number both sync with different invoice numbers; replaying both adds nothing.

---

## S10. API: full returns, money to 2 decimals, sync deadlock, who sold

**Needs:** S1. **Files:** new `database/migrations/<MIG>_invoice_rounding.sql` (expected 041); `apps/api/routers/invoices.py`, `pos.py`, `procurement.py`; `apps/api/services/payment_settlement.py`; new `test_migration_<MIG>.py`; new `apps/api/tests/integration/test_sale_integrity.py`; `apps/api/tests/unit/` tests that assert unrounded totals.

**Facts (all reproduced or read on 2026-12-23):** a till sale of 89.90 at 7.5% stores VAT 6.74, but `_allocate_return_item` works out 6.7425, so returning all of it gives 400 "Return exceeds the remaining invoice total". `_calculate_invoice_totals` does not round. `pos_offline_punch` locks products order by order inside one transaction, and `receive_po` line by line, while the audit trigger (027) holds a shop-wide lock. `invoices` has no column for the seller.

**Rules**
1. New web invoices: line subtotal and line VAT are each rounded half up to 2 decimals; totals are sums of rounded lines. Old invoices are not rewritten.
2. Returns: the return that empties a line gives back what is left of that line's stored subtotal and VAT; a part return is pro rata, rounded to 2 decimals and never more than what is left. Discount keeps its present rule.
3. `refresh_invoice_balance`: compare and store `ROUND(total_amount - paid, 2)`, so an old 96.6425 invoice is `paid` after 96.64. `reserve_invoice_payment` rounds the available amount the same way. The return route keeps its own update, with the same rounding: an unpaid invoice stays `issued` even after a full return (an existing test fixes this). A full return may differ from the stored total by up to 0.03, which the till's checks allow; the difference goes on the last returned line so the invoice ends at 0.
4. `pos_offline_punch` locks the products of all orders in the batch once, before the first order. `receive_po` calls `lock_products` before its loop.
5. `invoices.created_by UUID NULL` (tenant-qualified link to staff), set from the token by both sale paths. Old rows stay empty.

**Tests:** full and split returns of the 89.90 sale; a payment of 96.64 clears a stored 96.6425; two batches of 20 orders over the same two products in opposite order, sent at once, 10 rounds, no rejection; `created_by` on a web and a till sale.

---

## S2. Mobile: honest sync, automatic sync, change due

**Needs:** S1. **Files:** `shopper-mobile/lib/data/repositories/order_repository_impl.dart`; `lib/data/sources/remote/api_client.dart`; `lib/domain/repositories/order_repository.dart`; `lib/domain/usecases/orders/sync_orders_usecase.dart`; `lib/core/bloc/orders/orders_bloc.dart`; `lib/screens/checkout_screen.dart`; `lib/screens/daily_sales_register_screen.dart`; `lib/screens/vat_report_screen.dart`; `lib/main.dart`; `lib/l10n/app_en.arb`, `app_bn.arb` and generated files; `test/data/repositories/order_repository_test.dart`; new `test/data/order_sync_test.dart`; new `test/screens/checkout_change_test.dart`.

**Facts:** unsynced orders are sent again on every sync, so stuck sales heal once the payload is right. No local database change is needed. `syncOrders` returns `void` and drops `rejected`.

**Rules**
1. The sync payload sends `amount_paid = min(amountPaid, total)`, which also heals sales already stuck. Credit sends 0.
2. Checkout: the field is money received. Show "Change" as received minus total when positive. Save `amountPaid` as `min(received, total)`; print received and change on the receipt. Less than the total for any method but credit asks for confirmation that the rest is due.
3. `syncOrders` returns `SyncResult(synced, rejected)`, where a rejected item has local id, order number and message (`error[0].msg`, or the text). New state `OrdersSyncPartial(result)`; `OrdersSyncSuccess` only when `rejected` is empty. "Sync complete" is never shown with a rejection.
4. The sales register lists rejected sales with number, total and reason, and a retry button. For "Insufficient stock" the text says to receive the stock on the server, then retry. A sale is never deleted from here.
5. Sync starts by itself after a completed sale, on app start when signed in, and when the connection returns. One sync at a time (a flag in the bloc). An automatic failure from having no connection stays silent.
   - Automatic sync emits no `OrdersLoading` and no `OrdersError`: checkout listens to the same bloc and would show a false error or a busy button.
   - Automatic sync with an expired token does nothing except show "Sign in to sync". Today `offlinePunchOrders` clears the token, which would close a sale in progress.
   - The bloc keeps the last rejected list, because `OrdersRefreshed` replaces `OrdersSyncPartial` right after it.
6. Order number: `ORD-<yyMMdd>-<HHmmss>-<4 random base36>`, from `Random.secure()`. `_generateId` keeps its form but uses 8 random base36 characters: with 999 values, two lines saved in one millisecond can clash and the sale fails.
7. An amount that is not a number stops the sale with a message; today it is saved as 0 paid. Bangla digits are accepted. Changing from credit to another method fills in the total again.

**Tests:** received 1000 on 800 sends 800 and shows change 200; one rejected of two gives `OrdersSyncPartial` and leaves that order unsynced; two sync requests at once send one call; 1000 order numbers and 1000 ids made in one second are unique; an automatic sync with an expired token leaves the user signed in; "abc" as amount saves nothing; "১০০০" is 1000. Check the register at 360 px in Bangla.

---

## S3. DB+API: pay, collect and refund on an invoice

Release with S4: the present web collection form sends no invoice and gets 422 from rule 2.

**Needs:** S10. **Files:** new `database/migrations/<MIG>_invoice_money.sql` (expected 043); `apps/api/routers/invoices.py`; `apps/api/routers/customers.py`; `apps/api/services/payment_settlement.py`; `apps/api/services/migration_service.py`; `apps/api/schemas/invoice.py`, `customer.py`, `__init__.py`; new `test_migration_<MIG>.py`; new `apps/api/tests/integration/test_invoice_money.py`; `apps/api/tests/integration/test_commerce_flows.py`; `docs/openapi.json`.

**Facts:** `refresh_invoice_balance` (031) sums `payments` + `invoice_settlements` - `payment_refunds`; `reserve_invoice_payment` repeats that sum and must change with it. Triggers on `invoice_settlements` refresh the balance. `trg_customer_collection_ledger` (037) posts the credit to 1100; leave it until T1.

**Migration**
- `invoice_settlements`: `source` check gains `'counter'` and `'collection'`; add `collection_id UUID` (tenant-qualified FK to `customer_collections`, needs a unique index on `(tenant_id, id)` there), `received_by UUID`, `reference_no TEXT`.
- `customer_collections`: `payment_method` check gains `'rocket'` and `'card'`; add `request_id UUID`, unique per tenant where not null.
- New `invoice_refunds`: `id, tenant_id, invoice_id, credit_note_id NULL, amount NUMERIC(18,4) CHECK (> 0), payment_method, reference_no, note, request_id UUID NOT NULL, created_by, created_at`; unique `(tenant_id, request_id)`; audit trigger; balance trigger like `payment_refunds`.
- `refresh_invoice_balance`: as left by S10, also minus `invoice_refunds`.

**Routes**
1. `POST /v1/tenant/invoices/{id}/payments` (StaffDep) `{amount, payment_method: cash|bkash|nagad|rocket|bank|card, reference_no?, request_id}`: lock the invoice, `branch.check_access`, `reserve_invoice_payment`, then a `counter` settlement with `source_reference = request_id`. Returns the invoice.
2. `POST /v1/tenant/customers/collections`: `invoice_id` is now required (D8: staff always picks the invoice). It must be this customer's, or an invoice with no customer (every till sale until U5), which is then linked to this customer. Writes the collection and a `collection` settlement of the same amount in one transaction. More than the balance: 400.
3. `POST /v1/tenant/customers/collections/{id}/apply` `{invoice_id, amount, request_id}` (AccountantDep): ties an old, unlinked collection to an invoice. The sum of settlements of a collection never exceeds its amount.
4. `GET /v1/tenant/customers/collections` adds `unapplied_amount`.
5. `POST /v1/tenant/invoices/{id}/refunds` (StaffDep, D7 lets cashiers take returns) `{amount, payment_method, reference_no?, note?, request_id}`: at most `refund_due`.
6. `InvoiceOut.refund_due = max(0, amount_paid - total_amount)`. `POST /returns` takes an optional `refund {payment_method, reference_no?, request_id}` that refunds the whole `refund_due` in the same transaction.
7. `list_invoices` gains `customer_id`, `no_customer=true` and `unpaid=true` filters for the pickers. `unpaid` leaves out draft and cancelled invoices.
8. `test_commerce_flows.py` replays migration 033, which leaves 033's stock function in place of 040's. After the replay it runs 040 again, so the integration suite passes twice on one database.

**Tests:** pay in two parts to `paid`; same `request_id` twice makes one row; overpay 400; draft and cancelled 400; two payments at once on one balance: one wins; collection clears the due; collecting on a till sale without a customer links it, and on another customer's invoice is 400; applying an old collection above its rest 400; return of a paid sale shows `refund_due`, refund brings it to 0, a second refund 400; another shop's ids 404; gateway payment tests unchanged; cashier of branch A on branch B's invoice 403.

---

## S4. Web: take payment, collect a due, refund

**Needs:** S3. **Files:** `apps/shopper-web/src/app/features/invoices/invoice.service.ts`, `invoices-page.component.ts`; new `features/invoices/invoice-money.component.ts` and `.spec.ts`; `features/customers/customers-page.component.ts`; new `features/customers/customers-page.component.spec.ts`; `en.json`, `bn.json`; `e2e/fixtures.ts`, `e2e/layout.spec.ts`. Added 2026-12-23 (user): `apps/api/schemas/invoice.py`, a test and `docs/openapi.json`, for the buyer's name and phone; and, found while doing it, `apps/api/routers/storefront.py`, so the public link does not show them.

**Rules:** "Take payment" on issued and partly paid invoices, amount prefilled with the balance. "Refund" when `refund_due > 0`. The return form asks for the refund method when the invoice is paid. The collection form: choose customer, then one of their unpaid invoices (number, date, balance) or, in a second group, an unpaid till sale without a customer (also buyer name and phone); amount prefilled; no invoice, no submit. Old unlinked collections show "Not applied" with an "Apply to invoice" action for accountant and up. A new `request_id` is made when a form opens and kept on retry; the button is off while saving. Amounts are sent as strings with 2 decimals.

**Tests:** request bodies, one `request_id` across a failed and retried submit, no submit without an invoice. e2e at 360 px in Bangla for both forms.

---

## S5. API: check staff on every request, reset passwords

**Needs:** none. **Files:** `apps/api/core/dependencies.py`, `tenant_context.py`; `apps/api/routers/staff.py`, `auth.py`; new `database/migrations/<MIG>_staff_sessions.sql` (expected 042) and its static test; `apps/api/schemas/admin_ops.py`; `apps/shopper-web/src/app/features/staff/staff-page.component.ts`; `en.json`, `bn.json`; new `apps/api/tests/integration/test_staff_access.py`; `apps/api/tests/unit/test_typed_bodies.py`; `docs/openapi.json`.

**Rules**
1. `has_role`: after the tenant check, read `role, is_active` of the token's `uid` in `ctx.transaction()`. Missing or inactive: 401. Use the database role, not the token's, for the check and in the returned payload. Skip only when `settings.testing` and there is no pool. The owner token (`su`) has a staff row, so it follows the same path.
2. `StaffUpdate.password` (8 to 128, optional), admin only, hashed in a thread pool as in I2. Never returned or logged.
3. An admin cannot disable, demote or lock out the last active admin: 409. The platform owner's staff row does not count as one.
4. Staff tokens last 12 hours (one shop day) instead of 60 minutes, set in `auth.py`. This is safe only with rule 1, so both ship together. Owner tokens on `/v1/admin` keep their present lifetime.
5. A password reset or a disable ends older sessions: add `staff.sessions_valid_from TIMESTAMPTZ` (the migration), put `iat` in the token, and refuse a token issued before it.
6. Change log names (D13): the audit trigger (008) reads `app.changed_by`, but nothing sets it, so every shop change is logged as `system`. `has_role` puts the staff id in `request.state`, and `tenant_transaction` sets `app.changed_by` from it with `set_config(..., true)`. Requests without a staff member (gateway callbacks, storefront) stay `system`. Old rows cannot be repaired.

**Tests:** disabled staff get 401 with a valid token; a demoted manager loses manager routes at once; reset works with the new password and not the old, and a token from before the reset gets 401; last admin 409; a token of shop A on shop B still 403; a price change is logged with the staff id, a gateway callback as `system`, and the next request on the same pooled connection does not inherit the name.

---

## S6. Web and mobile: show each role only what it may do

**Needs:** S5. Ships before S7, so no one sees buttons that fail. **Files:** web `core/nav/nav-items.ts`, `app.routes.ts`, `features/products/*`, `features/inventory/inventory-page.component.ts`, `features/inventory/expiry-panel.component.*`, `features/invoices/invoice.service.ts`, `features/invoices/invoices-page.component.ts` and their specs; mobile `lib/screens/home_screen.dart`, `lib/screens/inventory_screen.dart`, `lib/screens/products_screen.dart`, `lib/data/repositories/product_repository_impl.dart`, `lib/data/repositories/auth_repository.dart`, `lib/data/sources/local/database/app_database.dart` (`hasUnsyncedTenantData`, `clearTenantData`), `.arb` files and tests.

**Rules:** apply the S7 table to buttons, routes and menu. A cashier has no Inventory, Procurement, Suppliers, Accounting or Staff in the web menu, no product edit, variants, new category or catalog import (`/products/catalog`, already manager only), and no cancel on an issued invoice. Tag printing stays. The accountant sees batches and expiring stock but cannot edit a batch. Mobile reads `role` from the token and hides stock adjustment for a cashier. If the server answers 403 to a queued adjustment, keep it, stop retrying in this session, and tell the user that a manager must sign in. A 403 adjustment alone must not block logout, or the manager could never sign in: logout keeps it on the phone for the next user of the same shop. Unsynced sales still block logout.

**Tests:** menu per role; cashier with a 403 adjustment can log out and the row is still there after a manager signs in to the same shop; switching shop with it is still refused.

---

## S7. API: enforce the roles

**Needs:** S6. **Files:** `apps/api/routers/products.py`, `inventory.py`, `invoices.py`, `procurement.py`, `suppliers.py`, `accounts.py`, `staff.py`; `apps/api/schemas/product.py`; `docs/openapi.json`; new `apps/api/tests/integration/test_role_matrix.py`.

| Action | cashier | accountant | manager, admin |
|---|---|---|---|
| Sell, issue, take payment, collect, return, refund, cancel a draft | yes | yes | yes |
| Customers: list, add, edit. Expenses: list, add (D2) | yes | yes | yes |
| Products: list and labels | yes, `buy_price` is null | yes | yes |
| Products: add, edit, delete, variants, categories | no | no | yes |
| Shared catalog: list, import | no | no | yes |
| Stock: receive, adjust, transfer, batch edit | no | no | yes |
| Stock history, batches, expiring | no | yes | yes |
| Suppliers and purchase orders: list, add, return to supplier | no | yes | yes |
| Receive a purchase order | no | yes | yes |
| Cancel an issued invoice | no | no | yes |
| Accounts list | no | yes | yes |
| Staff list | no | no | yes |

**Rules:** use the existing `StaffDep`, `AccountantDep`, `ManagerDep`; no new role system. Read `buy_price` as null for a cashier in every product response, including after S5's role read. If one route serves both a yes and a no (cancel draft or issued), check inside the route after the lock.

**Tests:** one parametrised test over every row and every role, on real routes. A second test lists `app.routes` and fails when a `/v1/tenant` write route is in neither the matrix nor a named exception list, so a later route cannot be forgotten.

---

## S8. API+web: find any invoice, true home totals, marketplace

**Needs:** S4. **Files:** `apps/api/routers/invoices.py`, `reports.py`; `apps/api/schemas/report.py`, `__init__.py`; web `features/invoices/*`, `features/home/home.component.ts` and `.html`, `features/marketplace/marketplace-page.component.ts` with specs; `en.json`, `bn.json`; `docs/openapi.json`; `apps/api/tests/integration/test_reports_and_admin.py`.

**Rules:** the summary leaves out draft and cancelled invoices. `list_invoices` gains `q` (number, buyer name, phone, customer name), `status`, `date_from`, `date_to`; order `created_at DESC, id DESC`; the response stays a list. The page asks for 26, shows 25 and turns "Next" on when there are 26. New `GET /v1/tenant/reports/summary?date_from&date_to` (AccountantDep): sales count and total, returns, collected by method, due created, stock value from `cost_layers`; all summed in SQL. Home uses it and hides the cards for a cashier. Remove the "sample amount" block from home. Marketplace reads `res.products`.

**Tests:** 30 invoices page through with no repeat or gap; search by phone; summary equals a hand-worked example with a discount, a return and a cancelled invoice; marketplace spec uses the API's real shape.

---

## S9. Gate: one shop day, end to end

**Needs:** S2, S3, S4, S5, S6, S7, S8, S10. **Files:** new `apps/api/tests/integration/test_shop_day.py`; docs that describe changed behaviour: `docs/ShopperRequirements.md` section 11, `spec.md`, `docs/DEPLOY.md`.

**Test, in one run through the API:** manager adds stock; cashier sells for cash, on credit, with a late sync and a clashing number; collects the due; takes a return with refund; manager cancels an issued invoice; a disabled cashier is refused. Then: every invoice has `balance_due = max(0, total - paid)`, stock equals opening plus in minus out per branch, VAT register sums equal invoices minus credit notes. **Also:** on a phone, sell offline, reconnect, and see the sale on the web (needs X7; if no device, say so in the row and leave X7 open).

---

## S11. API+web+mobile: a repeated stock change or return counts once

Added 2026-12-24 (user). Found while S6 and S3 were built; not covered by any other session.

**Needs:** S9. **Files:** new `database/migrations/<MIG>_stock_request_id.sql`; new `apps/api/tests/unit/test_migration_<MIG>.py`; `apps/api/routers/inventory.py`, `invoices.py`; `apps/api/services/stock.py`; `apps/api/schemas/invoice.py`; `docs/openapi.json`; new `apps/api/tests/integration/test_repeated_requests.py`; web `features/inventory/inventory-page.component.ts`, `features/invoices/invoices-page.component.ts`, `invoice.service.ts` and their specs; mobile `lib/data/repositories/product_repository_impl.dart` and its test.

**Facts (read on 2026-12-24):** `/inventory/adjust`, `/receive` and `/transfer` take no request id. The phone queues an adjustment and sends it again when the answer was lost, so it counts twice. `POST /invoices/returns` is protected only when it carries `refund`, whose `request_id` is stored on the refund. The phone's adjustment id is the clock in milliseconds, saved as text; the mobile app has no `uuid` package.

**Migration:** `stock_transactions` and `credit_notes` each gain `request_id UUID NULL`, unique per `(tenant_id, request_id)` where not null.

**Rules**
1. The three stock routes and `POST /returns` accept an optional `request_id`. Without it they work as today, so old tills and pages keep working.
2. The same `request_id` again returns the first answer with the same status and writes nothing. The same id with another product, quantity, type, branch or invoice is 409, with the message `request_id_used` gives now.
3. Look for the earlier row after the product lock (stock) or the invoice lock (return), so two equal requests at the same moment take turns. A unique violation is also answered as in rule 2, never with 500.
4. A transfer writes two rows; only the `transfer_out` row carries the id, because that is the id the route returns.
5. A return with `refund` keeps its present check on the refund's `request_id`. When both are sent, both must point to the same credit note, else 409.
6. Web: the id is made when the form opens, kept on a retry and renewed after success, as in S4.
7. Mobile: a new adjustment's local id is a random UUID (version 4, from `Random.secure()`), sent as `request_id`. Rows already waiting with an old id are sent without one. The local schema stays as it is.

**Tests:** each stock route and a return without refund, sent twice with one id: one movement, the same answer. Two equal requests at once: one movement. The same id with another quantity: 409. No id, sent twice: two movements, as now. Another shop may use the same id. Web: one id across a failed and a retried submit. Mobile: a lost answer and a second sync send the same id; an old waiting row sends none.

---

## S12. API+web: a repeated expense, supplier payment, supplier return or transfer counts once

Added 2026-12-24 (user). Left open by S11. Before T1, so the ledger never posts a doubled payment.

**Needs:** S9. **Files:** new `database/migrations/<MIG>_money_request_id.sql` and its static test; `apps/api/routers/expenses.py`, `procurement.py`, `suppliers.py`, `accounts.py`; `apps/api/schemas/admin_ops.py`, `procurement.py` and the schema of `PurchaseReturnCreate`; `docs/openapi.json`; `apps/api/tests/integration/test_repeated_requests.py`; web `features/expenses/expenses-page.component.ts`, `features/procurement/procurement-page.component.ts`, `features/accounting/accounting-page.component.ts` and their specs.

**Facts (read on 2026-12-24):** `POST /expenses`, `/procurement/payments`, `/suppliers/returns` and `/accounts/transfer` take no request id. An expense, a return (within what the order has left) and a transfer sent twice count twice. A supplier payment sent twice is refused, because `payment_no` is unique per shop, but the user sees an error for a payment that was saved. The mobile app calls none of these routes. `request_id_conflicts()` in `services/stock.py` turns every unique violation into "request id used", also one on `payment_no`.

**Migration:** `expenses`, `supplier_payments`, `debit_notes` and `account_transfers` each gain `request_id UUID NULL`, unique per `(tenant_id, request_id)` where not null, as in 046.

**Rules**
1. The four routes accept an optional `request_id`; without it they work as today.
2. The same id again returns the first answer with the same status and writes nothing. The same id with another amount, category, supplier, order, account, method or items is 409 `request_id_used`.
3. Look for the earlier row first: before the balance check of a payment and the "left to return" check of a return, after the order's row lock where there is one. Otherwise a repeat of a full payment is refused.
4. Two equal requests at the same moment: the one that meets the unique index reads the saved row in a new transaction and answers as in rule 2, never with 500. A clash on `payment_no` keeps its present message.
5. Web: the id is made when the form opens, kept on a retry and renewed after success, as in S11.

**Tests:** each route sent twice with one id: one row, one set of ledger lines, the same answer; two at once; the same id with another amount 409; no id sent twice: two rows, as now; a repeated payment that cleared the order; another shop may use the same id. Web: one id across a failed and a retried submit, on each form.

---

## T1. DB+API: ledger posting service, sales side

**Needs:** S12. T1, T2 and T3 are released together: between them the books are half filled. **Files:** new `database/migrations/<MIG>_ledger_posting.sql`; new `apps/api/services/ledger.py`; `apps/api/routers/invoices.py`, `pos.py`, `customers.py`, `payments.py`, `storefront.py`; `apps/api/services/payment_settlement.py`; new `apps/api/tests/unit/test_ledger.py`; new `apps/api/tests/integration/test_ledger_sales.py`.

**Migration:** `ledger_entries` gains `journal_id UUID`, `entry_date DATE NOT NULL DEFAULT CURRENT_DATE` (old rows: the Dhaka date of `created_at`), `branch_id UUID`, `created_by UUID` and an index on `(tenant_id, entry_date, account_code)`. `provision_system_accounts` adds and backfills: `1002` Mobile wallet (asset), `1003` Card and gateway clearing (asset), `1200` Inventory (asset), `1300` Input VAT (asset), `2200` VAT payable (liability), `2300` Customer advances (liability), `1900` Between branches (asset), `5002` Stock loss and gain (expense). Drop `trg_customer_collection_ledger` and its function.

**Service:** `post(conn, ctx, *, ref_type, ref_id, entry_date, lines, branch_id=None, created_by=None)`. `lines` is `(account_code, debit, credit, description)`, with an optional fifth value, the line's own branch; when the branches differ, `post` adds lines on `1900` so that each branch balances (user, 2026-12-24). It raises when debits and credits differ, when a line has both or neither, or when an account is missing; writes one `journal_id`; drops zero lines. Only this function writes `ledger_entries`; T2 adds the unit test that greps for other writers, after it moves the last two (`expenses.py`, `accounts.py`). `money_account(method)`: cash, other `1000`; bank, check `1001`; bkash, nagad, rocket `1002`; card, sslcommerz `1003`.

| Event | Debit | Credit |
|---|---|---|
| Invoice issued or till sale | 1100 total | 2200 VAT; 4000 total - VAT |
| Its cost (sum of qty x `unit_cost` of its `out` movements) | 5000 | 1200 |
| Payment, collection, gateway completed | money account | 1100 |
| Refund (counter or gateway) | 1100 | money account |
| Credit note | 2200 VAT; 4000 total - VAT | 1100 total |
| Its cost (its `in` movements) | 1200 | 5000 |
| Cancel of an issued invoice | reverse of the issue and of its cost | |

Sales income is always total less VAT: the till may send a total 0.01 away from its parts, and posting the parts would make the entry unequal and refuse the sale. A gateway payment on a **cancelled** invoice credits `2300`, and its refund debits `2300`. So does one without an invoice (user, 2026-12-24). An overpayment credits `1100` like any payment, so it shows as money owed to the customer. Applying an old collection (S3) posts nothing: its cash was posted when collected. `entry_date` is the sale date for sales and `shop_today()` otherwise.

**Tests:** one per table row with VAT and discount; a rejected till order posts nothing (savepoint); a replayed order or IPN posts once; a till sale whose total is 0.01 off posts and balances; after a mixed run, with an unapplied and then an applied old collection, `1100` equals what customers owe ("Shared rules").

---

## T2. API: ledger posting, purchase, stock and expense side

**Needs:** T1. **Files:** new `database/migrations/<MIG>_money_methods.sql` (`expenses.payment_method TEXT NOT NULL DEFAULT 'cash'`, `supplier_payments.is_advance BOOLEAN NOT NULL DEFAULT false`, `stock_transactions.paid_by TEXT NULL`) and its static test; `apps/api/schemas/procurement.py`; `apps/api/routers/procurement.py`, `suppliers.py`, `inventory.py`, `products.py`, `expenses.py`, `accounts.py`; `apps/api/schemas/admin_ops.py`; `apps/shopper-web/src/app/features/expenses/expenses-page.component.ts`; `features/inventory/inventory-page.component.ts` and its spec; `en.json`, `bn.json`; new `apps/api/tests/integration/test_ledger_purchases.py`; `docs/openapi.json`.

| Event | Debit | Credit |
|---|---|---|
| Purchase order received | 1200 line total | 2100 |
| Supplier payment | 2100 | money account |
| Return to supplier (PO cost P, FIFO cost F) | 2100 P; 5002 F - P when positive | 1200 F; 5002 P - F when positive |
| Stock out: damage, expired, gift, count shortage | 5002 | 1200 |
| Stock in: gift, count surplus | 1200 | 5002 |
| Opening stock of a new product; stock total raised on the product form | 1200 | 3000 |
| Goods received without a purchase order, paid by cash, bank or wallet (D14) | 1200 | money account |
| The same, owner's money (default) | 1200 | 3000 |
| The same, on supplier credit | 1200 | 2100 |
| Expense | 5001 | money account |
| Account transfer | to account | from account |

**Rules:** `POST /inventory/receive` takes `paid_by: cash|bank|wallet|supplier_credit|owner` (default `owner`, so older clients keep working) for type `receive`; gifts and returns do not ask. Any choice but `owner` needs a unit cost: 422 without. `supplier_credit` also needs `supplier_id`, and creates a received purchase order `DR-<yyMMdd>-<6 hex>` with that one line, so dues, supplier payments and returns work as for any order; the stock movement refers to it and is posted once. These goods are never posted to 5002, which would show each delivery as profit. Supplier payments also take bkash, nagad and rocket. Branch transfers post nothing. Expense gains `payment_method` (default `cash`) and `expense_date` (default today). `accounts/transfer` only between `1000`, `1001`, `1002`, `1003` and `3000`; anything else 422. A supplier payment without a PO may not exceed what the shop owes that supplier plus an advance flag `is_advance: true`. Move `create_expense` and `transfer_funds` to `ledger.post`.

**Tests:** one per row; no other writer of `ledger_entries` (grep test); goods received with each `paid_by`, and on supplier credit then paid from the supplier page to 0; paying an order in full and then returning goods leaves a debit on `2100`; after a mixed run `1200` equals the sum of `quantity_remaining * unit_cost` over `cost_layers`, and `2100` equals what the shop owes suppliers ("Shared rules"). For `1200` allow 0.00005 per unit moved out: movement cost is stored to 4 decimals.

---

## T3. DB+API+web: opening balances (D9)

**Needs:** T2. **Files:** new `database/migrations/<MIG>_opening_balances.sql`; `apps/api/routers/accounts.py`; schemas; web `features/accounting/*`; `en.json`, `bn.json`; new `apps/api/tests/integration/test_opening_balances.py`; `docs/DEPLOY.md`.

**Migration, once per existing shop, skipped when it already has `reference_type = 'opening'`:** set targets `1200` = value of `cost_layers`; `1100` = what customers owe; `2100` = what the shop owes suppliers (as a credit); both as defined in "Shared rules", so old unapplied collections and advances are counted once. Post target minus the current balance for each, the other side to `3000`. This also corrects the partial entries written before T1. Then recompute `accounts.current_balance` from the ledger.

**Route:** `POST /v1/tenant/accounts/opening` (AdminDep) `{cash, bank, wallet, as_of}`: posts the difference to `3000`, may be sent again, and only the change is posted. The accounting page asks the owner for these once. `DEPLOY.md`: back up first, stop the API, migrate, start, enter cash and bank.

**Tests:** on a shop with history the three accounts match their sources; running it twice changes nothing; a new shop gets no opening entry.

---

## S13. API+web: sales by day, for any date range (D22)

**Needs:** S8, T3. **Files:** `apps/api/routers/reports.py`; `apps/api/schemas/report.py`, `__init__.py`; web new `features/reports/sales-by-day.component.ts` and `.spec.ts`; new `shared/components/date-range.component.ts` and `.spec.ts`; `features/reports/reports-page.component.ts`; `en.json`, `bn.json`; `apps/shopper-web/e2e/fixtures.ts`; `apps/api/tests/integration/test_reports_and_admin.py`; the lists of `test_role_matrix.py`; `docs/openapi.json`.

**Facts (2026-12-24):** `GET /reports/summary` already gives the totals of any date range, but only the home page calls it, always for this month. No route gives the days one by one, and the Reports page has no sales tab.

**Rules**
1. `GET /v1/tenant/reports/sales-by-day?date_from&date_to` (AccountantDep), at most 366 days, 422 above. One row per Bangladesh day, days without sales included: sales count, sales, returns, net, VAT, received, refunded, due. The totals row equals `/reports/summary` for the same dates: use the same SQL parts, do not write them again.
2. `format=xlsx` gives the same rows as a file, made like the 6.3 export.
3. Web: a "Sales" tab, first on the Reports page. The date range control has two dates and the quick ranges Today, Yesterday, This week (from Saturday), This month, Last month; it starts at this month, from `shopToday()`. The VAT and 6.1 tabs use the same control. A day opens the invoice list filtered to that day. Check at 360 px in Bangla.

**Tests:** a late till sale counts on its own day; a return and a refund on theirs; the totals equal the summary; a cancelled invoice and a draft are left out; one day, an empty range and 367 days; the file holds the same totals; cashier 403; each quick range on 1 January and on a Saturday.

---

## S14. API+web: small faults of the back office

**Needs:** S13 (its date range control). **Files:** `apps/api/routers/expenses.py`, `inventory.py`; `apps/api/schemas/admin_ops.py`; web `features/expenses/expenses-page.component.ts`, `features/inventory/inventory-page.component.ts` and `expiry-panel.component.ts`, `features/invoices/invoices-page.component.ts` and `invoice.service.ts`, `features/customers/customers-page.component.ts`, and their specs; `en.json`, `bn.json`; `apps/shopper-web/e2e/fixtures.ts`, `layout.spec.ts`; `apps/api/tests/integration/test_reports_and_admin.py`; `docs/openapi.json`.

**Facts (2026-12-24):** `GET /expenses` returns every expense ever, and the page calls their sum "Spent this month". The expiry panel and the new invoice number take the UTC date, and `GET /inventory/batches/expiring` uses `CURRENT_DATE`, so before 6:00 in Bangladesh they are a day behind. The stock forms show `damage`, `gift_in` and so on as they are stored, and the branch list says "Main", in both languages. The two collection pickers call `unpaid()`, which gives the newest 100; the API already searches with `q`.

**Rules**
1. `GET /v1/tenant/expenses?date_from&date_to&limit&offset`; without dates it stays as it is. The answer gains `total`, the sum over the whole range and not of one page, and `by_category`. The page starts at this month (`shopToday()`), uses the date range control of S13, and shows both from the API, not from the rows.
2. Expiry uses `shop_today()` in the API and `shopToday()` on the web; so does the new invoice number.
3. Stock types, "Main" and the types and reasons in the stock movement log come from `en.json` and `bn.json`. An unknown type is shown as stored. The API values do not change.
4. Both collection pickers get a search field: from 2 letters, 300 ms after the last key, `q` with `unpaid=true`; an older answer never replaces a newer one. When 100 rows come back, a line asks to search.

**Tests:** expenses of last month are not in this month's total; the total covers more rows than one page; at 01:00 in Bangladesh the expiry and the invoice number use the new day (time injected); every type has a text in both languages; due invoice number 101 is found by its number and collected; 360 px in Bangla.

---

## T4. API+web: trial balance, profit and loss, balance sheet, cash book

**Needs:** T3. **Files:** new `apps/api/routers/books.py`; `apps/api/main.py`; schemas; web new `features/reports/books.component.ts` and `.spec.ts`; `features/reports/reports-page.component.ts`; `en.json`, `bn.json`; new `apps/api/tests/integration/test_books.py`; `docs/openapi.json`.

**Rules:** `GET /v1/tenant/books/{trial-balance|profit-loss|balance-sheet|ledger}` (AccountantDep) with dates, optional branch, and `format=xlsx`. All from `ledger_entries` by `entry_date`. Profit and loss: 4000, less 5000, gives gross profit; less 5001 by expense category and 5002, gives net profit. Balance sheet shows the period's profit under equity. The ledger view is the cash book for `1000`: opening, lines, closing. The `ledger-reconcile` route stays.

**Tests:** trial balance sums to zero; balance sheet balances; both on the T1 and T2 mixed run; a profit and loss worked by hand.

---

## T5. API+web: customer and supplier statements, credit limit

**Needs:** T4. **Files:** new `database/migrations/<MIG>_party_credit.sql`; `apps/api/routers/customers.py`, `suppliers.py`, `pos.py`, `invoices.py`; schemas; web customers and suppliers pages; new integration test. Covers the credit parts of R1 and R2.

**Rules:** customers gain `credit_allowed BOOLEAN DEFAULT true`, `credit_limit NUMERIC(18,4) NULL` (null means no limit), `opening_due`; suppliers gain `opening_due`, `payment_terms_days`; invoices and purchase orders gain `is_opening BOOLEAN NOT NULL DEFAULT false`. Every sales, VAT, Mushak and summary query leaves out `is_opening` rows. An opening due becomes an issued invoice or received PO marked as opening with no stock, VAT or sales posting (1100 or 2100 against 3000), so S3 and supplier payments can clear it. Statement = opening, invoices, returns, payments, running balance, for a date range, as JSON and PDF in both languages. List shows total due and oldest due date. On the web, issuing above the limit is 409 with a manager override. A till sale is never refused for the limit (it already happened): it syncs and is flagged in the summary.

**Decided by the user (D29 to D31), and it wins over the text above:** (1) `POST /v1/tenant/invoices/{id}/issue` may carry a payment and a `request_id`, saved together or not at all; only the unpaid part counts against the limit. The work is in `issue_draft` (`routers/invoices.py`), so U4 can call it in its own transaction. (2) `tenant_settings.default_credit_limit` is the limit of customers without their own; null is "no limit". `customers.credit_unlimited` means "no limit" whatever the shop's default is. (3) Credit terms and opening dues are ManagerDep.

**As built:** `opening_due` is not a column: it is the total of the one `is_opening` row, set with `POST /v1/tenant/customers|suppliers/{id}/opening-due`. What is owed is read in `services/party.py` only. The customer row is locked `FOR NO KEY UPDATE` after the invoice and before the products, so two invoices issued at once cannot both pass the limit.

**Tests:** statement closing equals the sum of balances; limit and override; opening due is not in sales or VAT reports.

---

## T6. Gate: the books always balance

**Needs:** T5. **Files:** new `apps/api/scripts/check_books.py`; new `apps/api/tests/integration/test_check_books.py`; `apps/api/tests/integration/test_shop_day.py`, `test_own_database.py`; docs: `docs/DEPLOY.md`, `docs/ARCHITECTURE_MAP.md`, `docs/ShopperRequirements.md` section 11, `spec.md`, `tasks.md`, `README.md`, `docs/README.landing.md`, the recorded counts in `AGENTS.md`. No migration, no route, no web or mobile change.

**Facts (read from the code 2026-12-24, after T5)**
- The checks exist only inside tests: `_check_books` and `_owed` (`test_ledger_sales.py`), `_check_sources` (`test_ledger_purchases.py`). Migration 051 holds the same sources in SQL, for `2300` too.
- Lines from before 049 have no `journal_id`. 051 gave them their other side (type `legacy`), so together they balance per shop, not one by one.
- `reference_type = 'opening'` is written by 051 and also by `POST /accounts/opening` (every shop, any day). So it does not tell when the books of a shop began.
- `2200` was not opened by 051: VAT on sales from before 049 is in the register (`vat_sales_register_lines`) but not in the books. The register is only added to: an issue, a cancel (negative) and a credit note (6.7, negative) write their lines in the same transaction as their journal, so both have the same `created_at`.
- A shop that moved to its own database (`platform.tenants.dedicated_database_name`) keeps its old rows in the shared one, where they no longer change.
- `ledger_entries` forces row-level security: a role that may not bypass it sees no rows, and an empty shop always balances.
- The shop day already has a damage. A purchase order, a supplier payment and an expense are missing.
- `POST /maintenance/ledger-reconcile` rewrites the stored account balances from the ledger. It can hide a fault, so the tests must not call it.
- The API images contain `apps/api/scripts`; `services/migration_service.py` has `_target_admin_dsn(db_name)`.

**The script**
1. `python scripts/check_books.py [--shop <subdomain>]`, from `apps/api`, with `MIGRATE_DATABASE_URL`. It never falls back to `DATABASE_URL`. Missing setting, no connection, unknown shop: exit 2. A difference: exit 1. All equal: exit 0.
2. It only reads and never repairs: per database one transaction, `REPEATABLE READ, READ ONLY`, with `SET LOCAL row_security = off`, so a role that would be filtered gets an error (exit 2) and not a false "all equal". One snapshot, so it may run while shops sell.
3. Every shop of `platform.tenants`, whatever its status. A shop with its own database is checked there and only there. One database that cannot be opened is reported, the others are still checked, and the exit code is 2.
4. `async def check_shop(conn, tenant_id) -> list[str]` returns one line of text per difference: the check, the account, the amount in the books, the amount it should be, and the journal ids when it is about journals (at most 10, then the number left). The tests import it. The output shows shop codes, accounts, ids and amounts, never a customer's or supplier's name or phone, and never a connection string.

| Check | Must equal |
|---|---|
| Each journal (`journal_id` set), and each branch inside it | debits = credits |
| Lines without `journal_id` plus type `legacy` | debits = credits per shop |
| `accounts.current_balance` | the sum of its lines |
| `1100` | what customers owe ("Shared rules"; opening dues count) |
| `2100` | minus what the shop owes suppliers ("Shared rules"; opening dues count) |
| `1200` | sum of `quantity_remaining * unit_cost` over `cost_layers`, give or take 0.00005 per unit moved `out` plus 0.0001 (T2) |
| `2300` | minus the money held as advances: the three `2300` sources of 051 |
| `2200` | minus the register's VAT, from the lines with `created_at` not before the shop's first line with a `journal_id`; skip a shop without journals |
| `1900` over all branches | 0 |

All amounts but `1200` are compared exactly, with 4 decimals. A payment in another currency from before T1 is not in the books: the script reports it as a difference, it does not hide it.

**The shop day** (`test_shop_day.py`): add a third product `OIL` that is only bought, never sold, so the amounts worked out by hand for the sales stay as they are. The manager orders and receives 10 at 120, pays the supplier 700 of the 1,200 by bank, sends 1 back, books an expense of 250 in cash, and damages 1 `OIL`. By hand afterwards: 8 `OIL` in stock, `2100` is -380, `5001` is 250, `5002` is 240 (2 `RICE` at 60 and 1 `OIL` at 120), and the stock value on the home page rises by 960. No opening due here: it is an invoice without a VAT line, and `_check_invoices` counts six. Then `check_shop` returns nothing.

**The random run** (`test_check_books.py`): 200 events through the API with `random.Random(20261224)`, at two branches, with VAT and discounts, some with dates of the last 5 days. Kinds: till sale (paid, part paid, credit), web invoice issued with and without a payment (D29), payment, collection, return, refund, cancel, purchase order received, supplier payment and advance, return to supplier, stock received with each `paid_by`, damage, gift, branch transfer, expense, account transfer, opening due set and corrected for a customer and a supplier. An event that is not possible now (nothing in stock, nothing due) is replaced by another, so 200 really happen, and each kind at least once: the test counts them. `check_shop` runs after every 25 events. A failure names the seed, the event's number and the last events. Use costs such as 33.3333, so the allowance on `1200` is really tested. It should take about a minute; it is a part of its own when the suite is split.

**Tests**
- A shop with sales from before 049 (made with the helpers of `test_opening_balances.py`), then 051, then a return of an old invoice and a new sale: no difference.
- `/accounts/opening` after sales with VAT: no difference on `2200`.
- Each check finds its fault, one at a time, in a transaction that is rolled back: a changed debit, a journal line at another branch, a stored balance, an invoice's `amount_paid`, a purchase order's total, a cost layer, a register line, a cancelled invoice's `amount_paid`. A fault that the database refuses to store is put in as the superuser with `session_replication_role = replica`.
- The script itself, as a subprocess: 0 for a sound shop, 1 for a faulty one, 2 for a role with row-level security and for an unknown shop; no name, phone or password in its output; every table has the same rows before and after.
- `test_own_database.py`: after the move and one more sale, the script checks the shop in its own database, and a fault put into its old rows in the shared one is not reported.

**If a check finds a real fault in the API:** that is what the gate is for. A fix inside one function goes into this session, with its own test, and the file is named in the Tracker row. Anything larger: set the row to `blocked` and describe it. Never widen an allowance to make the run pass.

**Docs:** `DEPLOY.md` gets the command (Compose and the Render shell), when to run it (after 049 to 052 are applied and the owner's opening money is entered, after restoring a backup, after moving a shop to its own database, then weekly) and what to do on exit 1: change nothing by hand, keep the output, look for the first journal of that day. Later sessions add their own sources here: U13 voids, V2 input VAT (`1300`), R3 salaries, R8 bank accounts.

**Verify:** API unit not below 614 passed; integration not below 309 passed, 0 skipped. Web and mobile are not rerun (no change there).

---

## U1. DB+API: decimal quantities by unit (D10)

**Needs:** S9. **Files:** new `apps/api/services/units.py`; `apps/api/routers/pos.py`, `products.py`, `inventory.py`, `invoices.py`, `procurement.py`, `receipts.py`; `apps/api/schemas/product.py`; new `apps/api/tests/unit/test_units.py`; `apps/api/tests/integration/test_pos_e2e.py`.

**Facts:** the database already stores `NUMERIC(18,4)`. Only `OfflinePunchLine.quantity` (strict int) and `int(line['qty'])` in both receipts block decimals.

**Found in T6 (2026-12-24), to settle before this session:** 1.255 x 99.99 has 5 decimals. The ledger keeps 4, the cost layer keeps the quantity and the cost, so each such receipt can move `1200` up to 0.00005 away from the stock. Tried: after the third receipt of 1.255 at 99.99, `scripts/check_books.py` reports a difference of 0.0001 that is no fault. Its allowance counts only units moved out. Proposed: also allow 0.00005 for each journal line on `1200`, which is the most one rounding can be; add `scripts/check_books.py` and `tests/integration/test_check_books.py` (quantities with 3 decimals in the random run) to the Files. Today the web forms allow at most 2 decimals in a quantity and 2 in a cost, so a receipt is exact.

**Rules:** weighed units are `kg, g, gm, gram, ltr, l, litre, liter, ml, m, meter, metre, ft, feet, yard, goj` (any case): up to 3 decimals. All others: whole numbers. `check_qty(unit, qty)` is used by every route that takes a quantity; 422, or a per-order rejection at the till. `/pos/sync` adds `allow_decimal` per product. `quantity` accepts numbers and strings. Line money is rounded half up to 2 decimals per line, the same way in API, web and till; the 0.01 tolerance stays. Receipts print `1.5`, not `1`, and `2`, not `2.000`.

**Tests:** 1.5 kg sells, prints and returns in part; 1.5 pieces refused; 0.333 kg x 89.50 gives the same total in the API and in a value table that U3 and U4 reuse.

## U2. DB+API+web: buy by box, sell by piece (D10)

**Needs:** U1. **Files:** new `database/migrations/<MIG>_product_packs.sql`; `products.py`, `procurement.py`, `inventory.py`, `invoices.py`, `pos.py`, `migration_service.py`; schemas; web `product-edit.component.*`, purchase and invoice forms; new integration test.

**Rules:** new `product_packs(id, tenant_id, product_id, name_en, name_bn, factor NUMERIC(18,4) CHECK (> 1), sell_price NULL, barcode NULL, is_active)`, unique name per product, and a barcode unique per shop across products and packs. Stock, cost layers and movements stay in the base unit only. Lines gain `pack_id, pack_qty, pack_factor`; `qty = pack_qty * factor` and `unit_cost = pack cost / factor` at 4 decimals, with the line total kept exact. The factor is copied to the line, so a later change does not alter old papers. A factor cannot change once used; make a new pack. Returns are in pieces. Papers print "2 box (24 pcs)".

The same migration adds the invoice number counter that U4 uses: `invoice_counters(tenant_id, day DATE, last_no INT, PRIMARY KEY (tenant_id, day))`.

**Tests:** buy 2 boxes of 24, sell 1 box and 5 pieces: 19 left and the cost is right; return 3 pieces from a box line; changing a used factor 409.

**Found in U1 (2026-12-24), settled by D32.** Purchase lines were not rounded to paisa, and three things follow:
- An exact line total and a unit cost of 4 decimals do not agree: a box of 24 for 100 is 4.1667 a piece, so 24 pieces are 100.0008 in the cost layer and 100 in the books. `check_books.py` allows 0.00005 for a line on `1200`, so it would report this. From reading, not run.
- The same happens today with a unit cost of more than 4 decimals, which the API accepts. Run: 100 at 1.23456 leaves `1200` 0.0040 away. The web sends 2 decimals.
- An order of 1.255 kg at 99.99 is 125.4875. A payment has 2 decimals: 125.49 is refused, and 125.48 leaves 0.0075 owed for ever (run). 1.25 kg does the same, and that was so before U1.

Do (D32): round each purchase line to 2 decimals with `line_money`, refuse a unit cost with more than 4, and post the small rest between the line and its cost layer to `5002`.

## U3. Mobile: decimals and packs

**Needs:** U1, U2, S2. **Files:** drift tables (schema 7; it is 6 since 2026-12-24) and `app_database.g.dart`; cart, order, product entities, repositories, use cases and blocs; cart, products, scan, inventory, checkout, VAT report and Business Analytics screens; `.arb`; `apps/api/routers/pos.py`; tests.

**Read first:** `routers/pos.py` (`OfflinePunchLine`, `parse_offline_punch_orders`, `pos_sync_data`, `pos_offline_punch`); `services/packs.py` (`check_line`, `find_pack`); mobile `app_database.dart` (the upgrade steps), `cart_bloc.dart`, `cart.dart`, `scan_screen.dart`. Test to copy: `shopper-mobile/test/data/sources/local/upgrade_test.dart`.

**Rules:** `orderItems.quantity`, `cartItems.quantity` and `products.stockQuantity` become real, with a tested upgrade from 6 to 7 that keeps unsynced sales. `orders` gains `soldBy` (staff id), sent as `soldBy`; the server stores it in `created_by` when it is a staff member of this shop, else the token's user, because another cashier may do the sync (`routers/pos.py` and its test). `toDouble(stock).round()` goes. Weighed goods open a number pad for quantity or amount ("৳50 worth" gives the quantity at 3 decimals); the plus and minus steps stay for pieces. Pack choice on the scan card and in the cart; a pack barcode selects the pack. Money uses the U1 rounding and value table: `apps/api/tests/unit/line_money.json` (`amount` is before VAT, `vat` is on the rounded amount; round half up on exact decimals, since a `double` gets 1.005 wrong). `/pos/sync` sends `unit` and `allow_decimal`; send `quantity` as text with at most 3 decimals. **Tests:** upgrade with one unsynced sale; value table; scan of a pack.

## U17. API: split `routers/invoices.py`

**Needs:** U2. **Files:** `apps/api/routers/invoices.py`; new `apps/api/routers/invoice_returns.py`, `apps/api/routers/invoice_payments.py`, `apps/api/services/invoice_lines.py`; `apps/api/main.py`; import lines only in `test_checkout_link.py`, `test_credit_note_vat.py`, `test_invoice_issue.py`, `test_product_invoice_core.py`, `test_units.py`; `docs/openapi.json`; `docs/README.landing.md`, `docs/ShopperRequirements.md`, `docs/ARCHITECTURE_MAP.md` where they name the file.

**Read first:** `grep -n "^def \|^async def \|^@router" apps/api/routers/invoices.py`, its imports, and the two lines in `main.py` that name `invoices`. Move by line range with a script; the bodies need no reading.

**Facts:** the file has about 1,360 lines, and U4, U6, U13, R5 and V15 all open it. Only `main.py` and the five tests import it.

**Rules:** a pure move. Function names, bodies, SQL, routes, roles and answers do not change; nothing is renamed, tidied or fixed (a fault found goes into the plan). Each router uses `prefix="/v1/tenant/invoices"` and `tags=["invoices"]`, and `main.py` includes all three. Routers do not import each other.
- `services/invoice_lines.py` (used by more than one router): `_money`, `_line_subtotal`, `_calculate_invoice_totals`, `_split_discount`, `_lines_vat`, `_write_sales_vat_lines`, `_restock_at_sale_cost`, `_earlier_refund`, `_insert_refund`, `_read_invoice`, `_row_to_out`.
- `routers/invoice_returns.py`: `create_sales_return`, `_earlier_return`, `_allocate_return_item`, `_apply_return_discount`, `_write_credit_note_vat_lines`, `_TOTAL_SLACK`.
- `routers/invoice_payments.py`: `take_payment`, `refund_invoice`, `_check_payable`, `create_checkout_link`, `get_invoice_qr`, `get_invoice_mushak_pdf`.
- `routers/invoices.py` keeps the rest: create, list, read, issue, cancel, `set_missing_buyer` and their helpers. A helper that U2 added goes where it is used; if two files use it, into the service.

**Tests:** no new test file. The full unit and integration suites pass with the same counts as before the split. A script compares the source of every function (`ast.get_source_segment`) in `git show HEAD:apps/api/routers/invoices.py` with the new files: all present once, all equal. If the file has uncommitted changes at the start, keep a copy of it outside the repository and compare with that. After `export_openapi.py`, `docs/openapi.json` has the same paths and schemas; only the order may differ.

**Result (2026-12-25):** all 34 top-level names are present once and equal; the OpenAPI export is identical. In Docker, `8c4fd1a` (with the test fix below) and the split give the same counts: API unit 706 passed, 12 skipped; integration 329 passed, 0 skipped, run in two halves, each on its own scratch server.

**Fault found, not caused by the split, fixed 2026-12-25:** 4 tests in `tests/unit/test_pos_offline_validation.py` (`test_offline_sync_*`) failed on a clean `8c4fd1a` too: "Unexpected fetch query: SELECT id FROM tenant_data.staff ...". `9285e1a` added that query to `routers/pos.py`; the fake `fetch()` in the test did not answer it. The fake now does; the router is unchanged. Unit on Windows: 705 passed, 13 skipped.

## U18. DB+API+web: rounding as a shop setting (D33)

**Needs:** U2, U17. **Files:** new `database/migrations/<MIG>_rounding.sql` and its static test; `apps/api/services/units.py`, `invoice_lines.py`, `ledger.py`; `routers/settings.py`, `invoices.py`, `invoice_returns.py`, `invoice_payments.py`, `pos.py`, `procurement.py`, `inventory.py`, `receipts.py`, `books.py`; `schemas/tenant.py`, `invoice.py`, `procurement.py`; `line_money.json`; web settings page, tenant settings service, invoice and purchase forms; `en.json`, `bn.json`; new `tests/integration/test_rounding.py`; `test_check_books.py`, `test_units.py`; `docs/openapi.json`.

**Read first:** `services/units.py`; `services/ledger.py` (`post_sale`, `post_receipt`); `routers/settings.py`; in `routers/pos.py` the class `OfflinePunchOrder`; in `invoice_returns.py` `create_sales_return` and `_TOTAL_SLACK`. Tests to copy: `test_sale_integrity.py`, `test_migration_052.py`.

**Facts (read 2026-12-25):** `line_money` always gives 2 decimals. An invoice's total is subtotal + VAT - discount, with no place for a rounding amount. `post_sale` books income as total less VAT, so a rounded total would change `4000` silently. The profit and loss reads its accounts by code.

**Rules**
1. `platform.tenant_settings` gains `sale_line_decimals`, `purchase_line_decimals` and `bill_total_decimals`, each `SMALLINT NOT NULL DEFAULT 2 CHECK (BETWEEN 0 AND 2)`. `invoices` gains `rounding NUMERIC(18,4) NOT NULL DEFAULT 0`. Managers and admins change the settings, like the others on that page.
2. `line_money(qty, price, decimals=2)`, half up. A line's VAT is taken on the rounded line and always keeps 2 decimals.
3. Bill: exact = subtotal + VAT - discount; total = exact rounded to `bill_total_decimals`; `rounding` = total - exact, which may be below 0. The credit limit, payment and buyer-number rules use the total.
4. A setting counts for new papers only. An invoice, order or draft keeps the amounts it was saved with.
5. Purchases: `purchase_line_decimals` on each line; the rest between the line and its cost layer goes to `5002`, as in U2. There is no bill rounding for purchases.
6. Till: an order may carry `lineDecimals`, `totalDecimals` and `rounding`. The server checks the order against what it carries, not against the present setting, because it may have been sold offline before a change. Without them they are 2, 2 and 0, so an old till's sale is never refused. `/pos/sync` sends `sale_line_decimals` and `bill_total_decimals`.
7. Returns: a partial return gives back its lines in 2 decimals. The return that empties the invoice also takes back `rounding`, so the total ends at 0. A cancel reverses it.
8. Books: new system account `5003` "Rounding" / "রাউন্ডিং", type expense, for new and existing shops. A rounding of +0.27 credits it, -0.27 debits it; `4000` stays total less VAT less rounding. Add it to the profit and loss. The VAT register and its lines do not contain the rounding.
9. Papers (text receipt, 6.3 PDFs) show "Rounding" only when it is not 0.
10. Web: three choices on the settings page (0, 1 or 2 decimals, with an example such as 34.27 to 34), and live totals in the invoice and purchase forms by the same rule.

**Tests:** the three settings at 2 give the same results as before (the existing suites pass with no changed amount); 34.27 at 0 decimals is 34 with -0.27 on `5003`, paid in full with 34, and 0 after a full return in one and in two parts; a cancelled invoice leaves `5003` at 0; a purchase line at 0 decimals can be paid off; an order from an old till passes in a shop with 0 decimals; an order sold before a change passes after it; a wrong `rounding` is rejected; 3 decimals 422; a cashier 403. `line_money.json` gains rows with `decimals` 0 and 1. The random run of `test_check_books.py` changes the settings between events.

## U19. Mobile: the shop's rounding at the till (D33)

**Needs:** U3, U18. **Files:** drift tables (the next schema) and `app_database.g.dart`; `app_preferences.dart`, `api_client.dart`; cart entity and repository, order repository, checkout; `.arb`; tests.

**Read first:** `api_client.dart` (where `default_vat_rate_pct` is saved, twice), `cart_repository_impl.dart`, `order_repository_impl.dart` (`syncOrders`). Test to copy: `test/data/sources/local/upgrade_test.dart`.

**Rules:** the two settings come with `/pos/sync` and are kept in the preferences like the default VAT; 2 until then. The cart rounds lines and the total as in U18, on exact decimals, and shows "Rounding" when it is not 0. An order stores `lineDecimals`, `totalDecimals` and `rounding` when it is sold and sends them, so a later change of the setting does not alter it. Change due uses the rounded total.

**From U18:** `shopper-mobile/test/core/money_test.dart` skips the rows of `line_money.json` that have `decimals`: take that skip out. The server checks an order against the three values it carries and takes 2, 2 and 0 when they are missing.

**Tests:** the rows of `line_money.json`, with `decimals`; a bill of 34.27 at 0 decimals; an unsynced sale from before the upgrade is sent with 2, 2 and 0; a sale made before a change of the setting is sent with the old values.

## V1. Tax numbers for customers and suppliers

**Needs:** S9. **Files:** new `database/migrations/<MIG>_party_tax.sql`; customers, suppliers, invoices, pos, receipts routers; schemas; web customer and supplier forms; tests. Covers the tax parts of R1 and R2.

**Rules:** customers expose `tin`, `nid`, `bin` (columns exist); suppliers gain `bin`, `tin`, `nid`. BIN is 13 digits, NID 10, 13 or 17, TIN 12; Bangla digits are converted first. Invoices store the buyer's name, address and BIN or NID at issue, so later edits do not change old papers. Inline customer creation takes them too. Issue checks the 200,000 rule again. A till sale of 200,000 or more without a number is accepted and listed as "buyer number missing", to be filled in on the web before 6.10. The till warns first.

## V4. CI runs everything

**Needs:** none. **Files:** `.github/workflows/ci.yml`; `AGENTS.md`. Add a job with a `postgres:16-alpine` service, database `shopper_verify`, all migrations applied once, then 024 and later applied again (003 to 006, 011, 013 to 015 and 020 to 023 cannot be rerun; checked 2026-12-23), then the integration suite, failing if any test is skipped. Add `npm run e2e` to the web job. `docker-build-push` needs both.

## V5. Backup and restore

**Needs:** none. **Files:** new `infra/backup/Dockerfile`, `backup.sh`, `restore-check.sh`; `docker-compose.yml`; `.env.example`; `docs/DEPLOY.md`. A nightly `pg_dump -Fc` of the main and every dedicated database, 7 daily and 4 weekly copies, optional copy to S3-compatible storage (encrypted, off by default). `restore-check.sh` restores the newest file to a throwaway database and compares row counts per table. `/health` is unchanged; the script exits 1 and logs an error when the newest backup is over 26 hours old. Test: back up, drop and restore a scratch database.

## K2. Cleanup left over from K1 and the browser check

Contract form, as S to V (see "Contract form" and "Shared rules"). Not part of any stage.

**Needs:** S2 (it changes the same register screen and `.arb` files). **Files:** `shopper-mobile/lib/widgets/common.dart`; `lib/screens/daily_sales_register_screen.dart`, `vat_report_screen.dart`, `home_screen.dart`; `lib/l10n/app_en.arb`, `app_bn.arb` and generated files; their widget tests; `database/seed_from_json.py`; new `apps/api/tests/unit/test_seed_from_json.py`; `apps/shopper-web/e2e/fixtures.ts`, `layout.spec.ts`; web `features/products/*` only where the 360 px check finds a fault.

**Facts:** `common.dart` has `'Theme'`, `'Choose your preferred theme'`, `'Light'`, `'Dark'`, `'System'` and `'Out of Stock'` written in the code. The sync buttons on the register and VAT report use `l10n.syncing` as tooltip. The VAT report title is written in the code. The browser check saw the first tab label and the "Stock adjustment" home label cut off. `seed_from_json.py` inserts suppliers into `name`, `contact_name` with `ON CONFLICT (tenant_id, name)`; the table (019) has `code, name_en, name_bn, contact_person` and is unique on `(tenant_id, code)`. `seed_db.py` and `utils/seed_loader.py` read `database/full_test_data.json`, so the JSON keys stay. The e2e tests use empty product lists, so the product edit, variant and tag controls have never been looked at.

**Rules**
1. Every string named above comes from the `.arb` files, in English and Bangla. The sync tooltip gets its own key ("Sync now"); "Syncing..." shows only while a sync runs.
2. No label is cut at 360 px in Bangla: let it wrap onto two lines, do not shorten the Bangla.
3. The seed script fills the real supplier columns: `code` made from the name (same result on every run), `name_en` and `name_bn` from `name`, `contact_person` from `contact_name`. Run it twice on `shopper_verify` with `sample_data.json` and with `full_test_data.json`; fix any other insert that fails, and nothing else.
4. The e2e mock returns two products with long Bangla names, one with variants. At 360 px in Bangla, open the edit form, the variants panel and tag printing: no sideways scroll, every button reachable.

**Tests:** widget test that the theme card and the out-of-stock text are Bangla under the `bn` locale; a static test that the seed script's supplier columns exist in 019; the e2e case of rule 4.

---

## D1. Tests: DB-backed product, invoice, return and refund flows

Closes "Run database-backed integration tests for product, invoice, return, and POS flows".

**Files:** new `apps/api/tests/integration/test_commerce_flows.py` (uses `seed.py` from A4 and the same lifespan/AsyncClient setup).

**Cases** (each its own test, own seeded tenant, cleanup in `finally`):
1. Product create with `stock_quantity` 10 → `stock_levels` for the main branch is 10, `products.stock_quantity` is 10, one `stock_transactions` row with `reason_code = 'opening'`.
2. Invoice draft → issue → stock drops by the line qty, Mushak 6.3 lines exist, status `issued`. Cancel → stock back, reversing VAT lines, status `cancelled`.
3. Issue with qty above stock → 409, nothing changed.
4. Sales return of part of a line → credit note with form 6.7 negative VAT lines, stock back, a second return above the unreturned balance → 4xx.
5. Gateway-free refund: insert a completed payment with the migrate role, POST a refund as manager → invoice balance goes back up; two refunds above the payment amount → 409.

Use the exact routes from the API (`/v1/tenant/invoices`, `/{id}/issue`, `/{id}/cancel`, `/invoices/returns`, `/payments/{id}/refunds`) and body shapes from `apps/api/schemas/invoice.py` and `payment.py`.

**Verify:** integration suite (+5), unit suite unchanged.

---

## D2. Tests: marketplace search and suspended tenant on a real DB

**Files:** new `apps/api/tests/integration/test_public_and_lifecycle.py`.

**Cases**
1. Two tenants, each with one product `marketplace_enabled = true` and one `false`. `GET /v1/marketplace/search?q=<common word>` (no tenant host) returns exactly the two opted-in products, each with its own tenant's name, never the opted-out ones.
2. Set tenant A `status = 'suspended'` (migrate role). Login on A → 404 "Unknown or inactive tenant" (core/tenant_context.py). Same for `canceled` and `pending`. `trialing` and `past_due` → login 200.
3. `GET /v1/storefront/products` on A's host lists only A's opted-in products.

Closes the REQ-BR-009 "non-empty marketplace results" check and REQ-BR-010 "suspended tenants cannot transact".

**Verify:** integration suite.

---

## D3. DB: marketplace search lists trialing and past_due shops

**Bug fixed:** `platform.search_public_marketplace_products` (migration 026) filters `t.status = 'active'`. Login allows `active`, `trialing` and `past_due` (`TRANSACTING_TENANT_STATUSES` in core/tenant_context.py), so a trialing or past-due shop can sell but its opted-in products are hidden from the marketplace. Found in D2; the user chose to list them (2026-11-27).

**Files:** new `database/migrations/035_marketplace_status.sql`, new `apps/api/tests/unit/test_migration_035.py`, `apps/api/tests/integration/test_public_and_lifecycle.py`.

**Steps**
1. 035: one `BEGIN; ... COMMIT;`. `CREATE OR REPLACE FUNCTION` with the same signature, body and `SECURITY DEFINER` / `search_path` as 026, but `t.status IN ('active', 'trialing', 'past_due')`. Repeat the `OWNER TO shopper_migrate`, `REVOKE ... FROM PUBLIC` and `GRANT EXECUTE ... TO shopper_app` lines. Safe to rerun.
2. Static test: the file has one BEGIN/COMMIT, the three statuses, `SECURITY DEFINER`, and the grant.
3. Integration: in `test_blocked_tenant_statuses_cannot_log_in_or_list`'s sibling for trialing and past_due, also assert shop A's listed product is in marketplace search.
4. Apply 035 twice on shopper_verify (asyncpg as postgres).

**Verify:** unit suite (+1 file), integration suite.

---

## U7. Receipts with the shop's name

**Needs:** U3, U19. **Files:** `apps/api/routers/pos.py`, `receipts.py`; mobile receipt builder (one function used by checkout and register), printer service, settings cache; `.arb`; tests.

**Read first:** `services/shop_print.py` (`header_lines`, `footer_text`, `draw_logo`); `routers/receipts.py` (`get_thermal_receipt`); `services/statement_pdf.py` (`_fonts`, `_marked`); `routers/pos.py` (`pos_sync_data`); mobile `printer_service.dart`. Test to copy: `test_shop_print.py`.

**Rules:** `/pos/sync` sends the shop header, footer, payment lines and BIN from `services/shop_print.py`. The till caches them and prints: shop name, address, BIN, invoice number, date, cashier, customer, lines with unit, subtotal, discount, VAT, total, received, change, due. No "SHOPPER POS". 58 mm and 80 mm widths. Bangla prints as an image when the printer has no Bangla font. API receipts gain discount, received and cashier. Reprints say "Copy". The Bangla PDF in `routers/receipts.py` uses a font without Latin letters and does not join Bangla letters (seen in T5): use the font helpers of `services/statement_pdf.py`. The text receipt prints prices and line totals without paisa, so 0.333 kg at 89.50 reads 90 and 30, and a quantity of 6 characters or more moves its row (seen in U1): print 2 decimals and make room. The till's receipt lines (`_formatOrderReceipt` in `checkout_screen.dart`, `_formatReceipt` in `daily_sales_register_screen.dart`) print `item.total`, which includes VAT, after quantity x price: with 15% VAT a line reads "1 x 100.00 = 115.00" and the lines do not add up to the printed subtotal (older than U3, seen while checking it): print the line amount without VAT, and test it with a VAT product.

---

## R1. Customers: type, delivery address, custom fields

**One session with R2 (D34):** read both sections first; customers first, then suppliers. **Needs:** V1, T5. **Files:** new `database/migrations/<MIG>_party_details.sql` (customers and suppliers) and its static test; `apps/api/routers/customers.py`; `apps/api/schemas/customer.py`; web customers page; `en.json`, `bn.json`; an integration test; `docs/openapi.json`.

**Read first:** `routers/customers.py` (`create_customer`, `update_customer`, `_row_to_out`); `schemas/product.py` (`_attributes`); the edit form in web `customers-page.component.ts`. Test to copy: `test_party_tax.py` (one test).

**Rules:** customers gain `customer_type TEXT NOT NULL DEFAULT 'retail'` (`retail`, `wholesale`), `delivery_address`, and `attributes JSONB` with the limits of products (`_attributes` in `schemas/product.py`; move it to a shared place). The type is a label and a list filter: it changes no price. **Tests:** old rows read as retail; filter; 21 custom fields 422.

## R2. Suppliers: bank and wallet details, custom fields

**One session with R1 (D34).** **Needs:** V1, T5. **Files:** the migration of R1, `<MIG>_party_details.sql`, and its static test; `apps/api/routers/suppliers.py`; supplier schemas; web supplier form and payment form; `en.json`, `bn.json`; an integration test; `docs/openapi.json`.

**Read first:** `routers/suppliers.py` (`create_supplier`, `update_supplier`); `schemas/product.py` (`_attributes`), and what R1 made for customers; the edit form in web `suppliers-page.component.ts`. Test to copy: the one R1 adds.

**Rules:** suppliers gain `trade_license_no`, `bank_name`, `bank_branch`, `bank_account_name`, `bank_account_no`, `bank_routing_no`, `wallet_type` (bkash, nagad, rocket), `wallet_no`, `attributes`. The payment form shows the account or wallet that fits the chosen method. Only roles that may open suppliers now see them. **Tests:** save, read back, clear a field; cashier 403.

Done 2026-12-26 (one session, D34), migration `056_party_details.sql`. API unit 752 passed, 12 skipped; integration 347 passed, 0 skipped; web 294 unit and 68 e2e passed, `ng build` passes; `docs/openapi.json` exported. Decided here: every new text field is trimmed, at most 300 characters, and empty means none; custom fields have the limits of products and share their check (`schemas/common.py`) and, on the web, one component (`custom-fields.component.ts`); the customer type filter is `?customer_type=` on the list; a cashier may set a customer's type. One old e2e assertion (cashier sees no `select` in the customer form) now names the credit field only.

---

## Moved from the master plan on 2026-12-26

### Tracker rows of finished sessions

| ID | Session | Needs | Status | Result |
|---|---|---|---|---|
| P0 | Commit pending work, LF line endings, sync docs and agent memory | none | done | 2026-11-13 |
| A1 | API: tenant settings readable by all staff | none | done | 2026-11-22 |
| A2 | API+web: gateway return and IPN URLs | none | done | 2026-11-22 |
| A3 | API: typed bodies and roles for money and staff endpoints | none | done | 2026-11-22 |
| A4 | API: make test_pos_e2e run against the scratch DB | none | done | 2026-11-27 |
| B1 | Web: tenant settings store, theme and language after login | A1 | done | 2026-11-22 |
| B2 | Web: nav by role and module, module guard, module switches | B1 | done | 2026-11-22 |
| B3 | Web: warn before leaving /settings with unsaved changes | none | done | 2026-11-22 |
| B4 | Web: translate home, accounting, customers, expenses | none | done | 2026-11-22 |
| B5 | Web: translate inventory, invoices, procurement, staff, suppliers | B4 | done | 2026-11-22 |
| B6 | Web: Playwright checks (settings 360 px Bangla) and page look-over | B2, B3, B5 | done | 2026-11-22 |
| B7 | Web: Bangla letter-spacing and pale tints | B6 | done | 2026-11-22 |
| C1 | DB: migration 032, tenant-qualified foreign keys | none | done | 2026-11-27 |
| C2 | DB: apply 032 on scratch, cross-tenant FK integration tests | C1 | done | 2026-11-27 |
| D1 | Tests: DB-backed product, invoice, return and refund flows | A4, C2 | done | 2026-11-27 |
| D2 | Tests: marketplace search and suspended tenant on a real DB | A4 | done | 2026-11-27 |
| D3 | DB: marketplace search lists trialing and past_due shops (migration 035) | D2 | done | 2026-11-27 |
| E1 | Mobile: API URL, shop code and request headers | none | done | 2026-12-11 |
| E2 | Mobile: login matches the API | E1 | done | 2026-12-11 |
| E3 | Mobile: products from /pos/sync, remove dead calls | E1 | done | 2026-12-11 |
| E4 | Contract check: openapi.json and a mobile path test | E2, E3 | done | 2026-12-11 |
| F1 | Web: branches screen | B2 | done | 2026-12-11 |
| F2 | DB+API: branch on invoices and POS sales (migration 034) | C2, D1 | done | 2026-12-11 |
| G1 | CI: run on dev, dev2, dev_gStudio, add web unit tests and Flutter | none | done | 2026-12-11 |
| G2 | Repo: remove one-off scripts, mark old docs historical | none | done | 2026-12-11 |
| F3 | DB: reapply the changed 034 on shopper_verify, rerun integration | F2 | done | 2026-12-18 |
| H3 | Web: settings page styles under 2 kB | none | done | 2026-12-19 |
| I0 | Owner login (web+mobile), shop delete, `run_local.bat` | none | done | 2026-12-18 |
| I1 | DB+API+web: shop deletion record, owner-only delete (migration 036) | none | done | 2026-12-19 |
| I2 | OpenResty login rate limit, bcrypt off the event loop | I1 | done | 2026-12-19 |
| I3 | Mobile: owner login and offline messages, picker Close | none | done | 2026-12-19 |
| I4 | Mobile: home shows today's local numbers, fix action overflow | I3 | done | 2026-12-19 |
| G3 | Docs close-out (README, DEPLOY, ARCHITECTURE_MAP, spec, tasks, AGENTS) | F3, H3, I1, I2, I3, I4 | done | 2026-12-19 |
| H1 | Requirements: fold the root `ShopperRequirments.txt` into `docs/ShopperRequirements.txt` | user decision | done | 2026-12-11 |
| H4 | Repo: remove stray untracked copies | user decision | done | 2026-12-11 |
| M1 | Repo: merge dev_gStudio (incl. dev2) into dev, keep dev's own features | none | done | 2026-12-22 |
| M2 | DB: apply 037 on shopper_verify, run integration incl. `test_reports_and_admin.py` | M1 | done | 2026-12-23 |
| H2 | CI: commit the work and watch the first CI run | G3, H1, H4, M2, user commit | done | 2026-12-23 |
| N1 | CI: publish images from `dev`, after the tests pass | H2 | done | 2026-12-23 |
| N2 | Repo: group Dependabot minor and patch updates | H2 | done | 2026-12-23 |
| N3 | CI: first run of the link check | H2 | done | 2026-12-23 |
| N4 | Runtime check of the I2 login rate limit | I2 | done | 2026-12-23 |
| N5 | Docs: bring `spec.md` and `tasks.md` up to date | N1, N2, N3, N4 | done | 2026-12-23 |
| N6 | CI: commit and push N1 to N5, watch the run | N5, user commit | done | 2026-12-23 |
| K1 | Product catalog import, shop profile and logo on papers, price tags, mobile scanning, linked variants, more product fields, batch and expiry (migrations 038 to 040) | none | done | 2026-12-23 |
| S1 | API: sale date, order number clash, Bangladesh dates | none | done | 2026-12-23 |
| V4 | CI runs everything | none | done | 2026-12-23 |
| S10 | API: full returns, money to 2 decimals, sync deadlock, who sold | S1 | done | 2026-12-23 |
| S2 | Mobile: honest sync, automatic sync, change due | S1 | done | 2026-12-23 |
| S5 | API: check staff on every request, reset passwords | none | done | 2026-12-23 |
| S3 | DB+API: pay, collect and refund on an invoice | S10 | done | 2026-12-23 |
| S4 | Web: take payment, collect a due, refund | S3 | done | 2026-12-23 |
| S6 | Web and mobile: show each role only what it may do | S5 | done | 2026-12-23 |
| S7 | API: enforce the roles | S6 | done | 2026-12-23 |
| S8 | API+web: find any invoice, true home totals, marketplace | S4 | done | 2026-12-23 |
| S9 | Gate: one shop day, end to end | S2, S3, S4, S5, S6, S7, S8, S10 | done | 2026-12-24 |
| S11 | API+web+mobile: a repeated stock change or return counts once | S9 | done | 2026-12-24 |
| V5 | Backup and restore | none | done | 2026-12-24 |
| V1 | Tax numbers for customers and suppliers | S9 | done | 2026-12-24 |
| S12 | API+web: a repeated expense, supplier payment, supplier return or transfer counts once | S9 | done | 2026-12-24 |
| T1 | DB+API: ledger posting service, sales side | S12 | done | 2026-12-24 |
| T2 | API: ledger posting, purchase, stock and expense side | T1 | done | 2026-12-24 |
| T3 | DB+API+web: opening balances | T2 | done | 2026-12-24 |
| S13 | API+web: sales by day, for any date range | S8, T3 | done | 2026-12-24 |
| S14 | API+web: small faults of the back office (month total, dates, stock types, invoice search) | S13 | done | 2026-12-24 |
| T4 | API+web: trial balance, profit and loss, balance sheet, cash book | T3 | done | 2026-12-24 |
| T5 | API+web: customer and supplier statements, credit limit | T4 | done | 2026-12-24 |
| T6 | Gate: the books always balance | T5 | done | 2026-12-24 |
| U1 | DB+API: decimal quantities by unit | S9 | done | 2026-12-24 |
| U2 | DB+API+web: buy by box, sell by piece | U1 | done | 2026-12-25 |
| U3 | Mobile: decimals and packs | U1, U2, S2 | done | 2026-12-25 |
| U17 | API: split `routers/invoices.py` | U2 | done | 2026-12-25 |
| U18 | DB+API+web: rounding as a shop setting | U2, U17 | done | 2026-12-25 |
| U19 | Mobile: the shop's rounding at the till | U3, U18 | done | 2026-12-25 |
| U7 | Receipts with the shop's name | U3, U19 | done | 2026-12-26 |
| R1 | Customers: type, delivery address, custom fields | V1, T5 | done | 2026-12-26 |
| R2 | Suppliers: bank and wallet details, custom fields | V1, T5 | done | 2026-12-26 |
| U4 | Web: full invoice and counter sale | S8, U2, U17, U18 | done | 2026-12-26, no migration. With the user's approval also the API: a blank `invoice_no` is numbered from `invoice_counters` (`schemas/invoice.py`, `routers/invoices.py`). `newInvoiceNumber` removed. API unit 752 passed, 12 skipped; integration 348; web 301 unit, 68 e2e, build passes. A scanner was tried only as typed text with Enter. |
| U5 | Till: discount, customer, price limits | U3, U19, T5 | done | 2026-12-26: migration 057 (`till_limits`), with its static and integration tests; API unit 754 passed, 12 skipped, integration 353; web 304 unit, 68 e2e; mobile 176, analyze clean. Any sale with a due needs a customer. Beyond the Files list: `customers.py`, `invoices.py`, `reports.py`, the web home and invoices pages. Not tried on a phone |
| U6 | Shifts and day-end | T6, U5, U17 | done | 2026-12-26: migration 058 (`shifts`), applied twice on `shopper_verify`; API unit 757 passed, 12 skipped; integration 365 passed, 0 skipped; web 306 unit, 72 e2e, build ok; mobile 180, analyze clean (drift schema 10). Decided here: a cashier without an open shift is not refused (the record has no shift); the till sends a shift before its sales and closes it after them; an offline sale another cashier sends can lose its shift link. Not tried on a phone or a printer. |
| U11 | Excel import: products, customers, suppliers | V1, T5, U2 | done | 2026-12-26 |
| U12 | Change log screen for the owner | S5, T6 | done | 2026-12-26: migration 060 |
| R4 | Branches: address and phone on papers | U7 | done | 2026-12-27: migration 061 |
| R3 | Staff: contact details, salary and salary payments | U6, U12 | done | 2026-12-27: migration 062 |
| K2 | Cleanup: untranslated and cut-off app text, sync tooltip, seed script, product forms at 360 px | none | done | 2026-12-23 |

## U4. Web: full invoice and counter sale

**Needs:** S8, U2, U17, U18. **Files:** new `features/invoices/invoice-form.component.ts`, `.html`, `.spec.ts`; `invoices-page.component.ts` (its inline form goes); `en.json`, `bn.json`; e2e.

**Read first:** web `invoice.service.ts`, and in `invoices-page.component.ts` only the inline form; `routers/invoices.py` (`create_invoice`, `issue_draft`). Tests to copy: `invoices-page.component.spec.ts`; the invoice part of `apps/shopper-web/e2e/layout.spec.ts`.

**Rules:** many lines; add by search or by scanner (types and presses Enter); quantity by unit or pack; line prices; one invoice discount in taka or percent, sent as taka; live subtotal, VAT, rounding and total by the U1 table (`apps/api/tests/unit/line_money.json`) with `lineTotals` in `src/app/shared/line-money.ts` (U18; one line so far, shown by `form-totals.component.ts`); customer or walk-in; notes. Two ways to finish: "Save draft", or "Sell and take payment". Issuing and paying are one step since T5 (D29): reuse `issue_draft` in `routers/invoices.py` and the `issue` mode of `invoice-money.component.ts`, with the credit limit and its 409. If issuing fails, the draft stays and the page says so. The invoices page still has fixed English "Walk-in" and "Custom item" (seen in T5): translate them. The invoice number comes from the server when blank: `INV-<yyMMdd>-<running number>` per shop from the locked `invoice_counters` row (U2's migration). This is the web counter; no separate web POS is planned.

## U5. Till: discount, customer, price limits

**Needs:** U3, U19, T5. **Files:** new `database/migrations/<MIG>_till_limits.sql` (the setting, and `invoices.review_flags JSONB`) and its static test; `apps/api/routers/pos.py`; settings schema, router and page; mobile cart, checkout, customer cache; tests on all three.

**Read first:** `routers/pos.py` (`parse_offline_punch_orders`, `pos_sync_data`, `pos_offline_punch`); `routers/settings.py` (`update_tenant_settings`); mobile `cart_bloc.dart`, `checkout_screen.dart`. Tests to copy: `test_party_credit.py` (`test_a_till_sale_is_never_refused_but_flagged`), `shopper-mobile/test/screens/checkout_change_test.dart`.

**Found in U3 (2026-12-25, from reading):** `CartItem.subtotal` already takes the discount off and `Cart.total` takes it off again; the server wants `subtotal` before the discount. No screen sets a discount yet, so nothing is wrong today. Settle it here.

**Rules:** invoice discount in taka or percent. `/pos/sync` sends customers (id, code, names, phone, due). Checkout picks a customer or adds one by name and phone; credit needs a customer. `customerId` goes with the order; the server already takes it, checks it is this shop's and flags a sale above the credit limit (`over_credit_limit`, T5). A cashier can still avoid the limit by selling to a walk-in and linking the customer later through a collection (seen in T5): flag that sale when it is linked. New setting `cashier_discount_limit_pct` (default 5): above it the till asks for a manager's login while online; offline it is refused. The server accepts the sale but flags a price below list or a discount above the limit, shown to managers in S8's summary. The till receives no buying price. The cart's plus button stops at 99 (`maxQuantity` of `ShopperQuantitySelector` in `common.dart`), though the cart accepts 9999 and scanning goes past 99, and a count of pieces or packs cannot be typed (older than U3, seen while checking it): use the cart's own limit and let a tap on the count open the number pad in whole numbers.

## How a session is written (so every agent does the same thing)

Any agent, of any make, that follows a session must end with the same files and the same results. So each session from F3 on has these parts, and nothing in them is left to the agent's taste:

- **Needs:** the sessions that must be `done` first.
- **Files:** the closed list of files the session may create, change or delete. Touch no other file.
- **Read first:** the functions to read before editing, and one test to copy. API paths start at `apps/api`; a test without a path is under `apps/api/tests`. If a name is gone, search for it. Whoever changes a session keeps this line right.
- **Steps:** numbered. Each step is one of: full code for a new file; an exact edit (old text → new text, copied from the file); or an exact command. Never "find", "e.g.", "if needed", "where possible", "or similar", or a choice between two ways. The plan makes every decision.
- **Verify:** exact commands, each with the result it must give (a count, `0`, "no output", "exit 0").
- **Done when:** what the Tracker row gets, word for word apart from the counts and the date.
- **Out of scope:** things the agent may notice but must not change. Report them in the row instead.

Sessions S1 to V7 use a shorter **contract form**; its rules are in "Stages S to V".

Placeholders are written `<NAME>`. A step says where each value comes from (for example "`<U_PASS>`: the passed count printed by Verify 1"). Fill them in exactly; do not reword the text around them.

If the tree does not match a step (an old text is missing, a count differs from the one the plan expects, a command fails), stop. Do not adapt the step. Set the row to `blocked` and write what you found. The next planning pass fixes the session.

A new session is added in this same form. If writing it needs a decision, ask the user first (question dialog, options explained, recommended first) and write the answer into the session.

Old order notes

Order when one person works alone: A1, A2, A3, B1, B2, B3, B4, B5, C1, C2, A4, D1, D2, D3, E1, E2, E3, E4, B6, F1, F2, G1, G2, F3, H3, I1, I2, I3, I4, G3, H1, H4, M1, M2, H2, N1, N2, N3, N4, N5, N6. H1 and H4 wait for the user's answer and may run any time after it.
Then, for the stages added on 2026-12-23: S1, V4, S10, S2, S5, S3, S4, S6, S7, S8, S9, S11, V5, V7, V1, S12, T1, T2, T3, S13, S14, T4, T5, T6, U1, U2, U3, U17, U18, U19, U7, R1 + R2, U4, U5, U6, U8, U9, U11, U12, R4, R3, R7, R8, R5, U13, U14, V8, U15 + V17, U16, U10, V2, V9, V10, V11, V12, V13, V14, V15, V16, V6. A plus sign means one session (D34). R6 is inside V2. The Tracker rows are in this same order, so "first `todo` row" and this list agree. V4 comes first so CI guards every later session; S10 comes before S2 because automatic sync makes its deadlock more frequent; V1 comes early because a sale of 200,000 or more cannot be invoiced on the web until then.

## Stages S to V: complete business operations (added 2026-12-23)

From the product review of 2026-12-23. Work top to bottom. A stage is finished only when its gate session (S9, T6, U10, V6) is `done`.

### Second review (2026-12-23)

The plan was checked again against the code, and the main doubts were run on a scratch database. Reproduced: a full return of a till sale is refused when its VAT was rounded down; web invoices store 4 decimals (96.6425), which a 2-decimal payment can never clear; two tills syncing at once deadlock; an order paid 500 with 200 sent back shows 0 owed instead of -200; 12 old migrations cannot be applied twice. From the code: no invoice records who sold it. S10 is new; S2, S3, S5, S6, S8, T1 to T3, T5, T6, U2, U3, U5, U6, U9 and V4 were corrected.

### Report and action check (2026-12-24)

Every report and write route was compared with what a shop and the platform admin do daily (read from the code, nothing run). Most missing shop reports were already in T4, T5, U6, U8, U9, U12 and V2. U13 to U16 cover the rest. Fixed at once: the VAT and 6.1 reports on the web started on the last day of the previous month.

### Coverage: every review finding and its session

| Finding | Session |
|---|---|
| Tendered cash above the total is rejected; app says "sync complete" on rejection; sync only by button | S2 |
| Till order numbers repeat (last 6 digits of the clock), so a sale is refused forever | S1 (server), S2 (till) |
| Late sales dated on the sync day; UTC used as the business date | S1 |
| Full return refused, payment cannot clear a 4-decimal total, two tills deadlock, seller not recorded | S10 |
| Till signs the cashier out every 60 minutes | S5 (12 hours), S2 (automatic sync never signs out) |
| No cash payment on an invoice; collection does not clear a due; no record of cash refunds | S3, S4 |
| Cashier can change price and stock, delete, cancel, see cost; disabled staff keep access; no password reset | S5, S6, S7 |
| Invoice list stops at 10; home totals from 100 invoices; marketplace always empty | S8 |
| Sales, cost, purchases, payments and refunds never reach the ledger | T1, T2, T3 |
| No profit and loss, trial balance, cash book | T4 |
| No statements, credit limit, opening dues | T5 |
| No fractional quantity; receipt cuts 1.5 to 1; no box and piece | U1, U2, U3 |
| Web invoice has one line, no discount, no sell-and-pay | U4 |
| Till has no discount, change due or customer picker | S2 (change), U5 |
| No shift, cash count or day-end | U6 |
| Till receipt says "SHOPPER POS" | U7 |
| No low-stock list, no stock count, receiving without cost halves the average | U8 |
| No sales by product, category, cashier | U9 |
| No sales by day for a chosen date range (2026-12-24) | S13 |
| "Spent this month" adds up every expense; two dates in UTC; stock types in English; a due invoice past the newest 100 cannot be picked (2026-12-24) | S14 |
| The API, web and Render containers run as root (2026-12-24) | V13 |
| Sent sales stay on the phone for ever (2026-12-24) | V14 |
| No purchase, expense or stock movement report; stock history stops at 100 rows; only the 6.3 register exports, and nothing as PDF (2026-12-24) | U14 |
| Stock aging counts days since any movement; the home page and Reports value stock differently (2026-12-24) | U14 |
| A wrong expense, collection, payment or purchase order cannot be cancelled; expense categories cannot be added; staff cannot change their own password (2026-12-24) | U13 |
| No trial has an end date, so the trial check never acts; no subscription payment is recorded (2026-12-24) | U15 |
| The platform admin has no reports (2026-12-24) | U16 |
| Customer and supplier tax numbers; 200,000 rule skipped at the till | V1 |
| Mushak 6.1 lists unreceived orders and guesses VAT | V2 |
| VAT before or after discount, form layouts | V3 |
| CI skips integration and e2e; no automatic backup | V4, V5 |
| A new shop must type in every product, customer and supplier | U11 |
| App signed with a test key; a later change deletes unsynced sales | V7 |
| Change log says "system" for every shop change, and no one in the shop can see it | S5 (names), U12 (screen) |
| Goods received without a purchase order are not tied to money or a supplier | T2 |
| A stock change or a return sent again after a lost answer counts twice | S11 |
| An expense, supplier return or account transfer sent again counts twice | S12 |
| bKash, Nagad, Rocket; SSLCommerz live | X1, X4 (unchanged) |

## Plan review (2026-11-13)

Checked while writing this plan, so the sessions do not open new defects:
- A1 widens read access to settings. `TenantSettingsOut` has no gateway secrets (they are only in `TenantSettingsInternalOut`).
- A2 relies on openresty stripping `/api/` on the tenant host (`infra/openresty/nginx.conf`) and on the IPN route accepting a tenant-less host with `?tenant=` (main.py middleware). Path-style base URLs would break it; G3 documents that.
- A3 changes roles. The web hides the forms for roles that now get 403, so no page shows a button that always fails.
- B1/B2 guards allow the route while settings are loading or failed, so an API hiccup cannot lock staff out; the API keeps enforcing roles.
- B2 keeps `/admin/tenants` reachable by URL, so the platform admin flow is unchanged.
- C1 keeps each link's delete rule. `SET NULL (col)` is required for composite FKs (else `tenant_id` would be nulled) and needs PostgreSQL 15+. A failed precheck stops the migration (it is one transaction), so nothing is half applied.
- C1 drops the 025/026 composite FKs that used NO ACTION next to a CASCADE/SET NULL one-column FK; deleting a category with products or an invoice with payments could fail on those. C2 tests both deletes.
- A4 and D1 use their own random tenants and clean up, so they never touch other data in the scratch DB.
- E2 removes refresh: the API has no refresh endpoint, so the app logs out on expiry instead of looping.
- E3 keeps orders local-first through offline-punch, which already exists and is tested.
- F2 makes cancel return stock to the invoice's own branch, not the caller's.
- Web unit tests could not be rerun on 2026-11-13. The first web session runs them first and records the baseline in its row before editing.

## U8. Low stock, stock count, cost rules

**Needs:** T6, U2. **Files:** new `database/migrations/<MIG>_stock_counts.sql`; `apps/api/routers/inventory.py`; `migration_service.py`; web inventory page and new count page; tests.

**Read first:** `routers/inventory.py` (`stock_adjust`, `list_expiring`); `services/stock.py` (`lock_products`, `lock_levels`, `change_stock`, `record_movement`); `services/ledger.py` (`post_stock`). Tests to copy: `test_repeated_requests.py` (one test); `test_migration_052.py`.

**Rules:** `reorder_level` exists (039) and the web product list already has a low-stock badge: add `GET /inventory/low-stock` per branch with a suggested quantity, and a home card. Stock count: start (snapshot), enter counts, review differences, approve (manager), which writes `out` and `in` movements with reason `count` and posts per T2; movements since the snapshot are allowed for. Today an incoming movement without a cost makes a cost layer of 0 (033, 040). Receiving stock without a cost uses the current average (`products.wac_cost`), then `buy_price`; if both are missing, 422 asks for a cost. Zero is allowed only when typed.

Decided here (2026-12-26): low is a tracked product with a reorder level above 0 and at most that much at the branch; suggested quantity is twice the level less what is there; a count is one open per branch, over the goods the branch has a stock row for; movements after a line is entered are allowed for by comparing with the stock at entry; approving needs a manager; one journal per count, so check_books.py is unchanged. Migration 059.

## U9. Sales reports

**Needs:** T6, U5. **Files:** `apps/api/routers/reports.py`; schemas; web reports page; integration test.

**Read first:** `routers/reports.py` (`_check_range`, `sales_by_day`, `_inventory_turnover`); web `sales-by-day.component.ts`. Test to copy: one report test in `test_reports_and_admin.py`.

**Rules:** sales by day, product, category, brand, cashier, branch and payment method: quantity, net sales, VAT, cost, profit, returns. The cashier is `invoices.created_by` (S10); older sales show as "Unknown". Cost from stock movements. Every report takes any date range and a branch, with the quick ranges of S13; Excel. The by-day report is S13's, with cost, profit and the branch filter added. A due list by age (0 to 30, 31 to 60, 61 to 90, over 90 days). Net sales is total less VAT, so line breakdowns share the bill discount and rounding to add up to the bill. Opening dues (`is_opening`) are left out. A cancelled invoice counts back on the day it was cancelled, as the books do. Each report's net sales equals account `4000` for the same dates; the test checks this.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/reports.py: `routers/reports.py`, `_check_range`, `sales_by_day`, `_inventory_turnover`
- apps/shopper-web/src/app/features/reports/sales-by-day.component.ts: `sales-by-day.component.ts`
- apps/api/tests/integration/test_reports_and_admin.py: `test_reports_and_admin.py`

**Done (2026-12-26).** Decided here: net sales, VAT and cost totals come from the ledger (`4000`, `2200`, `5000`), so they match the books, and the stock movements split the cost by product; by payment method there is no quantity; the due list is as of today (no date range), and money tied to no invoice pays the oldest first. No migration.

## U6. Shifts and day-end

**Needs:** T6, U5, U17. **Files:** new `database/migrations/<MIG>_shifts.sql`; new `apps/api/routers/shifts.py`; `pos.py`, `invoice_payments.py`, `invoice_returns.py`, `services/invoice_lines.py`, `customers.py`, `expenses.py`, `invoices.py` (web sale paid at the counter), `procurement.py` (`create_supplier_payment`), `inventory.py` (`stock_receive` paid in cash), `accounts.py` (drop to bank), `migration_service.py`; web shift page; mobile shift screen; tests.

**Read first:** `routers/pos.py` (`pos_offline_punch`); `routers/invoice_payments.py` (`take_payment`, `refund_invoice`); `services/invoice_lines.py` (`_insert_refund`); `routers/customers.py` (`create_collection`); `routers/expenses.py` (`create_expense`, `_save_expense`); `services/migration_service.py` (`TENANT_EXPORT_TABLES`). Test to copy: `test_repeated_requests.py` (`test_a_repeated_money_entry_counts_once`); for the migration, `test_migration_052.py`.

**Rules:** `shifts(id, tenant_id, branch_id, staff_id, opened_at, opening_cash, closed_at, counted_cash, expected_cash, difference, note, closed_by)`; one open shift per staff member. Payments, refunds, collections, expenses, web and till sales, supplier payments, goods received for cash and money transfers store `shift_id` (null is allowed for old tills and for managers). Expected cash = opening + cash in - cash refunds - cash expenses - goods bought with cash (`paid_by` = cash) - supplier payments in cash - drops to bank (a transfer out of `1000`). Every route that posts cash calls `post_money` or `post_pair` with `1000`; search those two before writing. Close posts a difference to `5002` against `1000`. A late sale for a closed shift is kept, the shift is marked "changed after close" and the closing figures are kept beside the new ones. Day-end report per branch and per cashier: sales, returns, by method, due, discount, expected, counted, difference; print and Excel. The till can open and close offline; closing asks to sync first.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/pos.py: `pos.py`, `routers/pos.py`, `pos_offline_punch`
- apps/api/routers/invoice_payments.py: `invoice_payments.py`, `routers/invoice_payments.py`, `take_payment`, `refund_invoice`
- apps/api/routers/invoice_returns.py: `invoice_returns.py`
- apps/api/services/invoice_lines.py: `services/invoice_lines.py`, `_insert_refund`
- apps/api/routers/customers.py: `customers.py`, `routers/customers.py`, `create_collection`
- apps/api/routers/expenses.py: `expenses.py`, `routers/expenses.py`, `create_expense`, `_save_expense`
- apps/api/services/migration_service.py: `migration_service.py`, `services/migration_service.py`
- apps/api/tests/integration/test_repeated_requests.py: `test_repeated_requests.py`, `test_a_repeated_money_entry_counts_once`
- apps/api/tests/unit/test_migration_052.py: `test_migration_052.py`

## U11. Excel import: products, customers, suppliers (D11)

**Needs:** V1, T5, U2. **Files:** new `apps/api/services/excel_import.py`; new `apps/api/routers/imports.py`; `apps/api/main.py`; schemas; web new `features/settings/import-page.component.ts` and `.spec.ts`; `app.routes.ts`, `nav-items.ts`; `en.json`, `bn.json`; new `apps/api/tests/integration/test_excel_import.py`; the exception or matrix list of `test_role_matrix.py`; `docs/openapi.json`.

**Read first:** `routers/catalog.py` (`_pick`, `import_catalog`); `routers/products.py` (`create_product`, `_check_barcode_free`); `services/party.py` (`set_opening_due`); `services/buyer.py` (`buyer_number`); web `catalog-page.component.ts`. Test to copy: `test_catalog_import.py`.

**Facts:** `openpyxl` and `python-multipart` are already installed. The gateways differ: OpenResty has no `client_max_body_size` (1 MB), Render's `infra/render/nginx.conf` allows 10 MB, so the API enforces the 1 MB of rule 1 itself. The shared catalog import (`routers/catalog.py`) shows the category and product inserts to follow.

**Rules**
1. ManagerDep. `GET /v1/tenant/import/template` gives one workbook with sheets Products, Customers and Suppliers, headers in English and Bangla, and one example row that the import ignores. `POST /v1/tenant/import?dry_run=true|false` takes the file: `.xlsx`, at most 1 MB and 2,000 rows a sheet, opened with `read_only=True, data_only=True`.
2. Products: SKU, names, category (made if new), unit, buying price, selling price, VAT rate, barcode, reorder level, opening stock, branch (blank: main). Customers and suppliers: code, names, phone, address, BIN, opening due.
3. The page always runs the dry run first and shows counts and each error with sheet, row and column. Import saves all or nothing in one transaction; the server checks everything again.
4. A SKU or code the shop already has is skipped and counted, never changed, so sending a file twice adds nothing. The same key twice in the file is an error.
5. Reuse the rules that exist: `check_qty` (U1), BIN check and Bangla digits (V1), opening dues (T5). Opening stock goes through `record_movement` with the buying price as cost, 422 when stock has no buying price, and posts one journal 1200 against 3000 for the file.
6. Excel drops the leading 0 of a phone and shows long barcodes as `8.9E+12`: a 10-digit phone starting with 1 gets its 0 back; a barcode in that form is an error that says to format the column as text.

**Tests:** the template itself imports nothing and passes; 500 products with stock, then `check_books.py` passes; the same file again adds 0; one bad row saves nothing; the phone and barcode cases; an opening due can be collected; cashier 403; a second shop sees none of it.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/shopper-web/src/app/app.routes.ts: `app.routes.ts`
- apps/shopper-web/src/app/core/nav/nav-items.ts: `nav-items.ts`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/tests/integration/test_role_matrix.py: `test_role_matrix.py`
- apps/api/routers/catalog.py: `routers/catalog.py`, `import_catalog`
- apps/api/routers/products.py: `routers/products.py`, `create_product`, `_check_barcode_free`
- apps/api/services/party.py: `services/party.py`, `set_opening_due`
- apps/api/services/buyer.py: `services/buyer.py`, `buyer_number`
- apps/shopper-web/src/app/features/products/catalog-page.component.ts: `catalog-page.component.ts`
- apps/api/tests/integration/test_catalog_import.py: `test_catalog_import.py`
- apps/api/schemas/product.py, apps/api/services/units.py, apps/api/tests/unit/test_units.py: `check_qty`
- apps/api/services/stock.py: `record_movement`
- apps/api/scripts/check_books.py: `check_books.py`

**Done.** Decided here (2026-12-26): headers are "English / বাংলা", matched by the English part in any order; the example row (SKU/code EXAMPLE) is ignored; a SKU or code the shop has is skipped before validation, a repeat inside the file is an error; error texts are English; a file is at most 1 MB, 30 MB unpacked and 2000 rows a sheet; branch by name or code, blank is the main branch; opening stock needs a buying price; a category is matched by name or created; one stock_opening journal per file, so check_books.py is unchanged

## U12. Change log screen for the owner (D13)

**Needs:** S5, T6. **Files:** new `database/migrations/<MIG>_change_log.sql` and its static test; new `apps/api/routers/audit.py`; `apps/api/main.py`; schemas; web new `features/settings/change-log.component.ts` and `.spec.ts`; `app.routes.ts`, `nav-items.ts`; `en.json`, `bn.json`; new `apps/api/tests/integration/test_change_log.py`; `docs/openapi.json`.

**Read first:** `core/dependencies.py` (`has_role`); `routers/books.py` (`ledger_view`) for a paged list; `apps/shopper-web/src/app/core/nav/nav-items.ts`. Test to copy: one test in `test_staff_access.py`.

**Facts:** triggers already log products, stock movements, payments, settlements, refunds and ledger entries. Staff, customers, suppliers, invoices and shop settings are not logged. The log is append-only with a hash chain: never update or delete a row.

**Rules**
1. Migration: index `(tenant_id, changed_at DESC, id DESC)`; triggers on `staff`, `customers`, `suppliers`, `branches`, `expenses`, `customer_collections`, `supplier_payments`, `purchase_orders`, `account_transfers` and both category tables (D21: every edit is logged), on `invoices` only when `status` becomes `cancelled` or a stored buyer number is corrected (allowed for managers since S12), and on `platform.tenant_settings` updates. The staff and settings triggers use their own function that removes `password_hash` and every gateway key or secret before saving. Changes to `updated_at` alone are not logged.
2. `GET /v1/tenant/audit` (AdminDep), 25 a page: filters for staff, kind (price, stock, payment and refund, cancelled invoice, staff, customer and supplier, settings), text (SKU, invoice number, name) and dates. Ordinary sales and ledger rows are left out unless asked for. The staff name comes from `changed_by`; `system` shows as "System", and rows before S5 as "Not recorded".
3. The page shows time, person, what, old value and new value for changed fields only, in plain words, not raw JSON.

**Tests:** a price change, manual stock change, cancel, role change and refund each show the right person and values; no response or stored row holds a password hash or gateway secret; manager 403; another shop's rows never show; paging with equal times has no repeat or gap.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/shopper-web/src/app/app.routes.ts: `app.routes.ts`
- apps/shopper-web/src/app/core/nav/nav-items.ts: `nav-items.ts`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/core/dependencies.py: `core/dependencies.py`, `has_role`
- apps/api/routers/books.py: `routers/books.py`, `ledger_view`
- apps/api/tests/integration/test_staff_access.py: `test_staff_access.py`
- apps/api/utils/seed_loader.py: `supplier_payments`, `purchase_orders`

**Done.** 2026-12-26: migration 060, `GET /v1/tenant/audit`, web page. Also changed: customer, supplier and branch row locks are now `FOR NO KEY UPDATE`, invoices and receiving lock products before the audited insert, and registration sets the tenant before its inserts (the new triggers need both)

## R4. Branches: address and phone on papers (D17)

**Needs:** U7. **Files:** new `database/migrations/<MIG>_branch_details.sql` and its static test; `apps/api/routers/branches.py`, `pos.py`, `receipts.py`; `apps/api/services/shop_print.py`; web branches page; mobile settings cache and receipt builder; `en.json`, `bn.json`; tests; `docs/openapi.json`.

**Read first:** `routers/branches.py` (`create_branch`, `update_branch`); `services/shop_print.py` (`header_lines`); `routers/receipts.py` (`get_thermal_receipt`); `routers/pos.py` (`pos_sync_data`); web `branches-page.component.ts`. Test to copy: `test_shop_print.py`.

**Rules:** branches gain `address_en`, `address_bn`, `phone`, `manager_id` (active staff of this shop). Receipts, invoices and the till's receipt show the selling branch's address and phone when filled, else the shop's. BIN, TIN and trade licence are always the shop's. Mushak forms keep the shop's registered address, with the branch on a line of its own, until V3 says otherwise. **Tests:** a branch with and without an address; an old invoice without a branch; the till prints its own branch.

Asked for on 2026-12-23; written as sessions on 2026-12-24, after the user chose to have them before the pilot (D15 to D18). Contract form and "Shared rules" as S to V. R6 (purchases) is V2. Run them in Tracker order. Every new text field is optional, trimmed, and empty on old rows; every form is checked at 360 px in Bangla.

Left out on purpose: discount per line (U4 has line prices and one invoice discount), batch and expiry per branch (stays shop-wide), a BIN per branch (D17), staff NID (D16).

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/pos.py: `pos.py`, `routers/pos.py`, `pos_sync_data`
- apps/api/routers/receipts.py: `receipts.py`, `routers/receipts.py`, `get_thermal_receipt`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/routers/branches.py: `routers/branches.py`, `create_branch`, `update_branch`
- apps/api/services/shop_print.py: `services/shop_print.py`, `header_lines`
- apps/shopper-web/src/app/features/branches/branches-page.component.ts: `branches-page.component.ts`
- apps/api/tests/unit/test_shop_print.py: `test_shop_print.py`

**Done.** 2026-12-27: migration 061, setting `mushak_branch_line` (default on, asked of the user). Also changed beyond Files: `routers/invoice_payments.py`, `routers/settings.py`, `schemas/tenant.py`, the web settings page. No mobile change: the till prints the server's header lines

## R3. Staff: contact details, salary and salary payments (D16)

**Needs:** U6, U12. **Files:** new `database/migrations/<MIG>_staff_pay.sql` and its static test; `apps/api/routers/staff.py`, `expenses.py`; staff schemas; `services/migration_service.py` if a table is added; web staff page; `en.json`, `bn.json`; new `apps/api/tests/integration/test_staff_pay.py`; the lists of `test_role_matrix.py`; `docs/openapi.json`.

**Read first:** `routers/staff.py` (`create_staff`, `update_staff`); `routers/expenses.py` (`create_expense`, `_save_expense`); web `staff-page.component.ts`. Tests to copy: `test_staff_access.py`, `test_repeated_requests.py` (one test each).

**Facts:** `GET /staff` is open to managers. `GET /expenses` is open to all staff, so a salary saved as an ordinary expense would be seen by every cashier.

**Rules**
1. Staff gain `phone`, `email`, `address`, `joined_on`, `emergency_contact` (managers and admin) and `monthly_salary NUMERIC(18,4)` (admin only: left out of the answer for a manager, not sent as null).
2. A payment is an expense row with `paid_staff_id`, `pay_month` (first day of the month) and `pay_kind` (`salary`, `advance`), in the category Salary (made if missing), posted like any expense (5001 against the money account), with `request_id` (S12) and the shift when paid in cash (U6). AdminDep.
3. For each person and month the page shows salary, paid so far (advances count) and what is left. Paying more than is left asks to confirm; it is not refused.
4. Only an admin sees these rows in the expense list and export. Others get one line per day, "Salary", with the total and no name, so the list still adds up to the cash that left.
5. The journal line of a salary reads "Salary" only, never a name or typed text: `books.py` `ledger_view` and its export are open to accountants and managers, and the expense route uses the description as that text.
6. No attendance, overtime, payslip or NID field.

**Tests:** advance then the rest leaves 0; profit and loss holds the payment once; manager and cashier never receive a salary or a name with an amount, in any route; `check_books.py` passes.

Asked for on 2026-12-23; written as sessions on 2026-12-24, after the user chose to have them before the pilot (D15 to D18). Contract form and "Shared rules" as S to V. R6 (purchases) is V2. Run them in Tracker order. Every new text field is optional, trimmed, and empty on old rows; every form is checked at 360 px in Bangla.

Left out on purpose: discount per line (U4 has line prices and one invoice discount), batch and expiry per branch (stays shop-wide), a BIN per branch (D17), staff NID (D16).

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/expenses.py: `expenses.py`, `routers/expenses.py`, `create_expense`, `_save_expense`
- apps/api/services/migration_service.py: `services/migration_service.py`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/tests/integration/test_role_matrix.py: `test_role_matrix.py`
- apps/api/routers/staff.py: `routers/staff.py`, `create_staff`, `update_staff`
- apps/shopper-web/src/app/features/staff/staff-page.component.ts: `staff-page.component.ts`
- apps/api/tests/integration/test_staff_access.py: `test_staff_access.py`
- apps/api/tests/integration/test_repeated_requests.py: `test_repeated_requests.py`
- apps/api/scripts/check_books.py: `check_books.py`

**Done.** 2026-12-27: migration 062, `GET /v1/tenant/staff/pay`, `POST /v1/tenant/staff/{id}/payments`. Salary and advances are expenses; only the admin sees names and salaries

## R7. Expenses: payee, reference, receipt photo, repeating (D18)

**Needs:** U6. **Files:** new `database/migrations/<MIG>_expense_details.sql` and its static test; `apps/api/routers/expenses.py`; expense schemas; `services/migration_service.py`; web expenses page; `en.json`, `bn.json`; new `apps/api/tests/integration/test_expense_details.py`; the lists of `test_role_matrix.py`; `docs/openapi.json`.

**Read first:** `routers/expenses.py` (`list_expenses`, `create_expense`, `_save_expense`); `services/migration_service.py` (`copy_tenant_rows`, `export_tenant_rows`); web `expenses-page.component.ts`. Test to copy: `test_repeated_requests.py` (one test).

**Rules**
1. Expenses gain `payee` and `reference_no`. Date and method are T2's.
2. `expense_receipts(expense_id, tenant_id, mime, data BYTEA)`, one per expense. The page shrinks the photo to about 200 kB; the server takes JPEG, PNG or WebP, checked by content, up to 300 kB, else 422. It has its own route, with `nosniff`; the list only says that there is one. The export and the move to a shop's own database must carry it: check how they write `BYTEA`.
3. `expense_templates(category, amount, payee, method, day_of_month, is_active)`. Nothing is saved by itself: the page lists what is due this month, and one press makes the expense with the amount open to change. `(template_id, month)` is unique, so it cannot be made twice. Day 29 to 31 falls on the last day of a short month.

**Tests:** a file that only claims to be a JPEG 422; another shop's photo 404; export and move keep the bytes; a template pressed twice makes one expense.

Asked for on 2026-12-23; written as sessions on 2026-12-24, after the user chose to have them before the pilot (D15 to D18). Contract form and "Shared rules" as S to V. R6 (purchases) is V2. Run them in Tracker order. Every new text field is optional, trimmed, and empty on old rows; every form is checked at 360 px in Bangla.

Left out on purpose: discount per line (U4 has line prices and one invoice discount), batch and expiry per branch (stays shop-wide), a BIN per branch (D17), staff NID (D16).

**Done.** 2026-12-27: migration 063. Templates are set up by managers, recorded by all staff; only a manager replaces a receipt photo. Aggregated salary rows offer no photo.

# R8. Size and colour on the scan card, more than one bank account

**Needs:** U4, U6. **Files:** new `database/migrations/<MIG>_bank_accounts.sql` and its static test; `apps/api/services/ledger.py`; `apps/api/routers/accounts.py` and the routes that take a payment method; `pos.py`; `services/migration_service.py`; `scripts/check_books.py`; web accounting page and payment forms; mobile product entity, local table and scan screen; tests; `docs/openapi.json`.

**Read first:** `services/ledger.py` (`money_account`, `post_money`); `routers/accounts.py` (`list_accounts`, `transfer_funds`, `_save_transfer`); `routers/pos.py` (`pos_sync_data`); mobile `scan_screen.dart`. Test to copy: `test_ledger_sales.py` (one test).

**Rules:** `/pos/sync` sends `size` and `color` (it does not yet, 2026-12-26); the scan card shows them, and the choice between linked variants uses them. `bank_accounts(id, tenant_id, name, bank_name, account_no, account_code, is_default, is_active)`: the first is `1001`, each new one gets its own asset account from `1011` on. A payment by bank, check or card may name a `bank_account_id`; without one it goes to the default, so old tills keep working. Transfers (T2) allow these accounts. An account with entries can be switched off, not deleted. Trial balance and balance sheet show each one. If this is more than one sitting, do the scan card first and split the rest into R9.

**Tests:** a payment to the second bank, a transfer between banks, then `check_books.py`; an old payload without an account; the local upgrade keeps an unsynced sale.

Asked for on 2026-12-23; written as sessions on 2026-12-24, after the user chose to have them before the pilot (D15 to D18). Contract form and "Shared rules" as S to V. R6 (purchases) is V2. Run them in Tracker order. Every new text field is optional, trimmed, and empty on old rows; every form is checked at 360 px in Bangla.

Left out on purpose: discount per line (U4 has line prices and one invoice discount), batch and expiry per branch (stays shop-wide), a BIN per branch (D17), staff NID (D16).

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/pos.py: `pos.py`, `routers/pos.py`, `pos_sync_data`
- apps/api/services/migration_service.py: `services/migration_service.py`
- apps/api/scripts/check_books.py: `scripts/check_books.py`, `check_books.py`
- apps/api/services/ledger.py: `services/ledger.py`, `money_account`, `post_money`
- apps/api/routers/accounts.py: `routers/accounts.py`, `list_accounts`, `transfer_funds`, `_save_transfer`
- shopper-mobile/lib/screens/scan_screen.dart: `scan_screen.dart`
- apps/api/tests/integration/test_ledger_sales.py: `test_ledger_sales.py`

**Done.** 2026-12-27: migration 064; `/pos/sync` sends size, colour and variant group (till DB version 11). Adding and editing bank accounts is manager-only. No R9 split.

# R5. Sales: delivery challan, salesperson, terms

**Needs:** U4, U7, U17, R1, R4. **Files:** new `database/migrations/<MIG>_invoice_delivery.sql` and its static test; `apps/api/routers/invoices.py`, `receipts.py`; `apps/api/schemas/invoice.py`; web invoice form and list; `en.json`, `bn.json`; an integration test; `docs/openapi.json`.

**Read first:** `routers/invoices.py` (`create_invoice`, `list_invoices`); `services/invoice_lines.py` (`_row_to_out`); `routers/receipts.py` (`get_pdf_receipt`); `services/shop_print.py` (`draw_fitted`); web invoice form (from U4). Test to copy: `test_invoice_money.py` (one test).

**Rules:** invoices gain `delivery_address` (filled from the customer, can be changed), `delivered_by`, `salesperson_id` (staff of this shop; `created_by` stays the cashier) and `terms` (default from a new shop setting). The challan is a PDF in both languages: shop and branch header, customer, delivery address, lines with unit, pack and quantity, two signature lines, **no prices**. It is a delivery paper, not a VAT form, moves no stock, and is offered only for issued invoices. U9's report by cashier gains "by salesperson". **Tests:** the challan holds no amount; a later change of the customer's address does not change it; another shop's staff id is refused.

Asked for on 2026-12-23; written as sessions on 2026-12-24, after the user chose to have them before the pilot (D15 to D18). Contract form and "Shared rules" as S to V. R6 (purchases) is V2. Run them in Tracker order. Every new text field is optional, trimmed, and empty on old rows; every form is checked at 360 px in Bangla.

Left out on purpose: discount per line (U4 has line prices and one invoice discount), batch and expiry per branch (stays shop-wide), a BIN per branch (D17), staff NID (D16).

**Done.** 2026-12-27: migration 065; `GET /invoices/salespeople` and `/receipts/{id}/challan`. Terms is one setting (not per language, max 300), printed on the A4 invoice; delivery details are set when the invoice is created; till sales have no salesperson or terms.

# U14. API+web: purchase, expense and stock reports; Excel and PDF for every report (D19)

**Needs:** U9, U13, R4. **Files:** new `apps/api/services/report_files.py`; new `apps/api/routers/activity_reports.py`; `apps/api/main.py`; `apps/api/routers/reports.py`, `books.py`, `inventory.py`; schemas; web new `features/reports/activity-reports.component.ts` and `.spec.ts`; `reports-page.component.ts`, `books.component.ts`; `features/accounting/accounting-page.component.ts`; `en.json`, `bn.json`; new `apps/api/tests/integration/test_activity_reports.py`; `docs/openapi.json`; `docs/ARCHITECTURE_MAP.md`.

**Read first:** `routers/reports.py` (`_check_range`, `_workbook`, `_xlsx`); `services/statement_pdf.py` (`StatementChoice`, `answer_statement`, `statement_pdf`); web `reports-page.component.ts`. Test to copy: `test_books.py` (`test_the_files_hold_the_same_numbers`).

**Facts (2026-12-24):** `GET /inventory/history` returns the newest 100 rows without filters. Only `/reports/vat-register/export/excel` makes a file. `inventory-aging` counts days since the last movement of any kind and lists products with no stock. `stock-valuation` uses `products.wac_cost`, while the home page uses `cost_layers`.

**Rules**
1. All under `/v1/tenant/reports`, AccountantDep, with dates (at most 366 days) and an optional branch where the rows have one:
   - `purchases`: received orders by day, supplier, product or category: quantity, value, returns, net. Orders not yet received are a separate total.
   - `expenses`: by day, category, branch or payment method, with the rows behind each total. Salaries follow R3 rule 4.
   - `stock-movements`: opening, in, out and closing per product, and its lines by reason; filters for product, reason and staff.
   - `stock-losses`: damage, expired, gift and count differences: quantity and cost.
   - `collections`: customer collections and supplier payments by day and method.
2. Lists are paged, 50 rows a page. A file holds every row, up to 20,000; above that 422 asks for a shorter period.
3. `format=json|xlsx|pdf` and `lang=en|bn` on these, U9's, T4's and every older report. One helper, `report_files.py`, makes both kinds: shop name, address and BIN from `services/shop_print.py`, title, period, printed at and by, totals, page numbers. It uses the Bangla font of the receipts and runs in a thread pool. In Excel, text that starts with `=`, `+`, `-` or `@` is stored as text. The old 6.3 export address stays. These are working papers, not the official Mushak forms (V3).
4. Stock value comes from `cost_layers` everywhere, so home, Reports and account `1200` agree. Aging puts the remaining quantity of each cost layer in a bucket by its own date and leaves out products with no stock; "days since last sale" is a separate column.
5. Web: the reports are grouped as Sales, Purchases, Stock, Money and VAT, with one shared date and branch filter that starts from `shopToday()` (`core/shop-date.ts`). The four totals on the stock page come from `stock-losses` for this month, not from the newest 100 movements (seen in S14). Check at 360 px in Bangla.
6. (seen in T4) The cash book says "Payment from customer" but not which one: add the invoice number and the customer or supplier to its lines and its file. Descriptions the API writes itself ("Business Expense", "Transfer from 1000 to 1001", "received (cash)") are English in the Bangla view: show them from `en.json` and `bn.json`.
7. (seen in T4) The account choices of the transfer form on the accounting page show the English names in Bangla too.

**Tests:** purchases equal the debits to `1200` from orders for the same dates; expenses equal `5001`; losses equal the `5002` movements; closing stock equals `stock_levels`; the three stock values are equal; more than 100 movements page without a repeat or gap; each file opens and its total equals the JSON; a customer named `=1+1` stays text; cashier 403; another shop's rows never show.

**Added (D39, D41), with a migration `<MIG>`:**
8. Shop setting, set by the admin: sales reports and the home totals show sales before returns (default) or after them. Lists, files and totals follow the same choice and say which it is.
9. An invoice made by an edit (`replaces_id`, U13) shows the old invoice's number with a link, and the old one links to the new. The list and the printed pages of the old one already say it is cancelled; add no other change to them.
Also in Files: the settings router, schema and web page, `routers/invoices.py`, `features/invoices/`. Tests: both settings of rule 8 against one return; the two links; another shop's invoice never shows.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/books.py: `books.py`
- apps/api/routers/inventory.py: `inventory.py`
- apps/shopper-web/src/app/features/reports/reports-page.component.ts: `reports-page.component.ts`
- apps/shopper-web/src/app/features/reports/books.component.ts: `books.component.ts`
- apps/shopper-web/src/app/features/accounting/accounting-page.component.ts: `features/accounting/accounting-page.component.ts`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/routers/reports.py: `routers/reports.py`, `_check_range`, `_workbook`
- apps/api/services/statement_pdf.py: `services/statement_pdf.py`, `StatementChoice`, `answer_statement`, `statement_pdf`
- apps/api/tests/integration/test_books.py: `test_books.py`, `test_the_files_hold_the_same_numbers`
- apps/api/services/shop_print.py: `services/shop_print.py`
- apps/shopper-web/src/app/core/shop-date.ts: `core/shop-date.ts`

**Done.** 2026-12-28: migration 067 (`sales_after_returns`); `GET /reports/purchases`, `/expenses`, `/stock-movements`, `/stock-losses`, `/collections`; every report as Excel and PDF (`services/report_files.py`); web activity reports; the shop setting of rule 8 and the invoice links of rule 9. API unit 792 passed, 12 skipped without `tests/integration`; integration 454; web 342 unit, 82 e2e, build ok; 360 px Bangla looked at. Phone check not run.

Changed outside **Files**: inventory page (its four totals) and the sales-by-day, sales-breakdown and due-ages components (shared branch filter), both approved by the user; then the home page and tenant settings service, `services/invoice_lines.py`, migration 067 and its test, `AGENTS.md`, and specs that the changes made necessary. The web tests of rules 1 to 7 were not seen failing before the code.

# V8. API+web+mobile: error reports and an outside check (D23, D24)

**Needs:** S9. **Files:** new `database/migrations/<MIG>_error_reports.sql` and its static test; new `apps/api/services/error_reports.py`, `apps/api/routers/error_reports.py`; `apps/api/main.py`; `services/tenant_delete.py`; `infra/openresty/nginx.conf`, `infra/render/nginx.conf`; web new `core/errors/error-reporter.ts` and `.spec.ts`, `app.config.ts`, `features/admin/*`; mobile `lib/main.dart`, `lib/data/sources/remote/api_client.dart`, new `lib/core/error/error_reporter.dart` and its test; `en.json`, `bn.json`; `docs/DEPLOY.md`; new `apps/api/tests/integration/test_error_reports.py`; `docs/openapi.json`.

**Read first:** `main.py` (`lifespan`, `tenant_context`, `health`); `routers/admin.py` (`require_platform_admin`); `services/tenant_delete.py` (`PLATFORM_CHILD_TABLES`); web `app.config.ts`; mobile `main.dart`. Test to copy: one admin test in `test_reports_and_admin.py`.

**Facts (2026-12-24):** API errors go only to the container's log. The web app has no `ErrorHandler` and the phone has no `FlutterError.onError`, so their crashes are seen by nobody. `/health` answers 503 when the database is down, but nothing asks it. On Render, `/healthz` runs no query so that Neon can sleep.

**Rules**
1. Table `platform.error_reports`: source (`api`, `web`, `mobile`), app version, place (route template or screen), error type, message, stack (at most 8 kB), shop id, `trace_id`, first seen, last seen, count. The same source, place and type is one row whose count goes up.
2. Never stored: request bodies, headers, tokens, query strings, names, phone numbers, amounts. A test sends each of them.
3. The API stores each unhandled error and each 503 made by its time limits, on its own connection after the request's transaction has ended. If storing fails, the error is only logged and the answer to the user stays the same.
4. `POST /v1/tenant/errors` (StaffDep) takes web and phone errors, at most 10 a minute per visitor at the gateway. The phone keeps up to 20 while offline and sends them after the next sales sync. A failed report is dropped without a message, and never reports itself.
5. `GET /v1/admin/errors` and `POST /v1/admin/errors/{id}/done` (PlatformAdminDep), and a list on the platform admin page: newest first, with the number not done. A finished error that comes back is open again. Rows not seen for 90 days are deleted when a new one is stored.
6. `docs/DEPLOY.md`: how the user sets up a free outside check with e-mail alerts on `/health` (VPS) or `/healthz` (Render), and what each one does and does not notice. The agent creates no account.

**Tests:** the same error twice is one row with count 2; rule 2; a failing store leaves the first answer unchanged; an error inside a rolled back sale is stored; web and phone reporters send once and do not loop; cashier 403 on the admin routes; deleting a shop deletes its rows.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/services/tenant_delete.py: `services/tenant_delete.py`, `PLATFORM_CHILD_TABLES`
- apps/shopper-web/src/app/app.config.ts: `app.config.ts`
- shopper-mobile/lib/main.dart: `lib/main.dart`, `main.dart`
- shopper-mobile/lib/data/sources/remote/api_client.dart: `lib/data/sources/remote/api_client.dart`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/main.py: `main.py`, `tenant_context`
- apps/api/routers/admin.py: `routers/admin.py`, `require_platform_admin`
- apps/api/tests/integration/test_reports_and_admin.py: `test_reports_and_admin.py`

**Done.** 2026-12-28: migration 068 (`error_reports`), API, gateway, web and phone as above. Changed outside **Files**: `test_role_matrix.py` (the new write route). The cleaner removes quoted text, numbers, non-English text, tokens and e-mail addresses; an unquoted English name inside an exception message cannot be recognised. Phone checks not run.

# U15. DB+API+web: platform billing: trial end and subscription payments (D19, D20)

**One session with V17 (D34):** read both sections first. **Needs:** S9, V8. **Files:** new `database/migrations/<MIG>_platform_billing.sql` (also holds V17's `closed_at`) and its static test; new `apps/api/routers/platform_billing.py`; `apps/api/main.py`; `apps/api/routers/admin.py`, `registration.py`; `apps/api/core/config.py`; `services/tenant_delete.py`; web `features/admin/*`; `en.json`, `bn.json`; `.env.example`, `docs/DEPLOY.md`; new `apps/api/tests/integration/test_platform_billing.py`; `docs/openapi.json`.

**Read first:** `routers/admin.py` (`require_platform_owner`, `_tenant_row`, `run_dunning_cron`); `routers/registration.py` (`register_tenant`); `services/tenant_delete.py` (`PLATFORM_CHILD_TABLES`); web `admin-platform.service.ts`. Test to copy: `test_admin_delete_tenant.py`.

**Facts (2026-12-24):** registration makes a shop `trialing` but sets no `trial_ends_at`, and no route sets it, so `/cron/dunning` never finds an ended trial. A shop set to `past_due` by hand gets no `last_payment_failed_at`, so it is never suspended. `platform.subscriptions` and `platform.billing_transactions` (007) are never written, and both go when the shop is deleted. Dunning runs only when the admin presses the button.

**Rules**
1. New setting `TRIAL_DAYS`, empty by default: a trial then has no end, as now. With a number, new shops get `trial_ends_at`. Shops that exist get no date from the migration, so no shop stops because of an update.
2. `PATCH /v1/admin/tenants/{id}/billing`: plan name, monthly fee, trial end. One active subscription per shop (unique index); `expires_at` is paid until.
3. `POST /v1/admin/tenants/{id}/payments`: amount, method, reference, date, months, `request_id`. It writes a billing row, moves `expires_at` on from the later of today and its old value, and makes a `trialing` or `past_due` shop `active`. A `suspended` shop becomes active only when the admin ticks it. A wrong payment is cancelled with a reason, not deleted.
4. Dunning also takes an `active` shop to `past_due` when `expires_at` has passed, but never a shop without one. Setting `past_due` by hand sets `last_payment_failed_at`. The admin page first shows which shops a run would change (`dry_run=true`) and asks to confirm.
5. Money already received must outlive the shop: the payment row keeps the shop code, and deleting a shop keeps its payments (change the foreign key and `PLATFORM_CHILD_TABLES`).
6. Every change writes an audit row, as `set_tenant_status` does. Lock the shop row with `FOR NO KEY UPDATE` first.
7. The shop's own admin sees plan, paid until and days left on the settings page, and a notice from 7 days before the end. Other staff do not.

**Tests:** a new shop with and without `TRIAL_DAYS`; an old shop without dates never changes in a run; ended trial, then past due, then suspended after 14 days; a payment sent twice counts once; a cancelled payment moves the date back; dry run changes nothing; delete keeps the payments; staff token 401 or 403 on every route.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/registration.py: `registration.py`, `routers/registration.py`, `register_tenant`
- apps/api/services/tenant_delete.py: `services/tenant_delete.py`, `PLATFORM_CHILD_TABLES`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/routers/admin.py: `routers/admin.py`, `require_platform_owner`, `_tenant_row`, `run_dunning_cron`, `set_tenant_status`
- apps/shopper-web/src/app/features/admin/admin-platform.service.ts: `admin-platform.service.ts`
- apps/api/tests/unit/test_admin_delete_tenant.py: `test_admin_delete_tenant.py`

**Done.** 2026-12-28, one session with V17: migration 069 (`platform_billing`), API, admin page and settings panel as above. Changed outside **Files**: `features/settings/settings-page.component.{ts,html}` (rule 7, owner approved) and `docker-compose.yml` (`TRIAL_DAYS`).

# V17. DB+API+web: reminder to delete a closed shop's data (D28)

**One session with U15 (D34):** it changes the same status route and admin page. **Needs:** V8 (its count sits on the same page). **Files:** the migration of U15, `<MIG>_platform_billing.sql`, and its static test; `apps/api/routers/admin.py`; schemas; web `features/admin/*`; `en.json`, `bn.json`; `docs/DEPLOY.md`; new `apps/api/tests/integration/test_closed_shops.py`; `docs/openapi.json`.

**Read first:** `routers/admin.py` (`_tenant_row`, `list_tenants`, `set_tenant_status`, `delete_tenant`); web `admin-platform.service.ts`. Test to copy: `test_admin_delete_tenant.py`.

**Facts (2026-12-24):** the approved terms promise that a closed shop's data is kept for 90 days and then deleted. Nothing records when a shop closed: `platform.tenants` has only `status` and `updated_at`, which any later change moves. Deleting is by hand (`DELETE /v1/admin/tenants/{id}`) and refuses a shop with its own database. The API cannot send e-mail.

**Rules**
1. A shop is closed when its status is `canceled` or `deleted`. `suspended` is not closed: it may still pay and come back.
2. New column `platform.tenants.closed_at`. Every route that changes the status sets it when a shop becomes closed, keeps it between `canceled` and `deleted`, and clears it when the shop opens again. For shops closed before the migration it is the time of the latest change to a closed status in `audit_log`, or the time of the migration if there is none.
3. The 90 days are one constant in the API, not a setting: they are a promise in the approved text, so a change needs a new text and a new approval. A test compares the constant with the number in `en.json` and `bn.json`.
4. The admin's shop list gives `closed_at` and `delete_due`, a Bangladesh date. The platform admin page shows above the list how many shops are due within 14 days and how many are overdue, and each of them with its days left or days late, oldest first.
5. Each reminder has the existing export and delete buttons. A shop with its own database points to the steps in `docs/DEPLOY.md` instead, which this session writes. The page also says that the data stays in backups until those run out.
6. Nothing is deleted automatically. The reminder goes away only when the shop is deleted or opened again; it cannot be hidden.
7. The reminder is seen only by someone who opens the admin page. `docs/DEPLOY.md` tells the owner to look at it once a week.

**Tests:** closing sets the date, `canceled` to `deleted` keeps it, opening clears it, closing again starts from zero; a suspended shop is never listed; day 75 not shown, day 76 due, day 90 due today, day 91 overdue, around midnight in Dhaka; an old closed shop with and without an audit row; the migration twice; a deleted shop leaves the list; staff token refused; the notice at 360 px in Bangla.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/routers/admin.py: `routers/admin.py`, `_tenant_row`, `list_tenants`, `set_tenant_status`, `delete_tenant`
- apps/shopper-web/src/app/features/admin/admin-platform.service.ts: `admin-platform.service.ts`
- apps/api/tests/unit/test_admin_delete_tenant.py: `test_admin_delete_tenant.py`

**Done.** 2026-12-28, one session with U15: `closed_at`, the 90-day constant, the reminder on the admin page and the steps in `docs/DEPLOY.md`. Checked at 360 px in Bangla with a mocked API.

# U16. API+web: platform admin reports (D19, D20)

**Needs:** U14, U15. **Files:** new `apps/api/routers/platform_reports.py`; `apps/api/main.py`; schemas; web new `features/admin/admin-reports.component.ts` and `.spec.ts`; `app.routes.ts` (`/admin/reports`); `en.json`, `bn.json`; new `apps/api/tests/integration/test_platform_reports.py`; `docs/openapi.json`.

**Read first:** `routers/admin.py` (`require_platform_admin`, `list_tenants`); web `admin-platform.service.ts`. Test to copy: one admin test in `test_reports_and_admin.py`.

**Rules**
1. All under `/v1/admin/reports`, PlatformAdminDep, on the migrate pool, read only, with `format=json|xlsx` from `report_files.py` under the platform's name:
   - `shops`: count by status; new, suspended and deleted per month (`tenants`, `audit_log`, `tenant_deletions`).
   - `billing`: income per month and plan, expected monthly fees, trials that end within 14 days, shops past due with days overdue and the date they will be suspended.
   - `activity`: per shop, last sale, invoices in the last 30 days, active staff, branches, products, and own or shared database.
   - `changes`: status changes and deletions, with who and when.
2. No sales amounts, customers, prices, costs or stock of a shop in any answer. The monthly sales total (D20) is added by V12, because a shop must agree to it first.
3. A shop with its own database is read there through `admin_connection`, at most 4 at a time with a 5 second limit; one that does not answer shows "not available", never 0. The rows left in the shared database are old and are not counted.
4. Months and days are Bangladesh dates.

**Tests:** counts on shops in each status; a deleted shop still counts in its month; an own database is read there, and one that is down does not fail the report; no answer holds an amount from a shop; no key 401, staff token refused.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/shopper-web/src/app/app.routes.ts: `app.routes.ts`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/routers/admin.py: `routers/admin.py`, `require_platform_admin`, `list_tenants`
- apps/shopper-web/src/app/features/admin/admin-platform.service.ts: `admin-platform.service.ts`
- apps/api/tests/integration/test_reports_and_admin.py: `test_reports_and_admin.py`
- apps/api/services/migration_service.py: `admin_connection`

**Done.** 2026-12-28: `routers/platform_reports.py` and `/admin/reports`. Outside Files: a link to the page on `admin-tenants.component.{ts,html}` (the user approved). The web spec was written with the component and not seen failing. Checked at 360 px in Bangla with a mocked API.

# V2. Purchases with supplier invoice and input VAT

**Needs:** V1, T6, U13, U14. **Files:** new `database/migrations/<MIG>_purchase_vat.sql`; procurement, suppliers, reports routers (including U13's purchase-order cancel and U14's purchase report); schemas; web procurement page; tests. Covers R6.

**Read first:** `routers/procurement.py` (`create_purchase_order`, `receive_po`, `_po_row_to_out`); `routers/suppliers.py` (`_save_purchase_return`); `routers/reports.py` (`mushak_6_1_report`); `core/tax_numbers.py` (`tax_number`). Tests to copy: `test_ledger_purchases.py`, `test_party_tax.py` (one test each).

**Rules:** on receive, enter the supplier's invoice number and date, input VAT per line (rate and amount), other cost (transport, labour), batch and expiry. Other cost is shared over lines by value into `unit_cost`. Post: 1200 goods and other cost, 1300 VAT, credit 2100. Partial receiving: `received_qty` per line; status `partially_received`. 6.1 and 6.10 part A read only received purchases, by supplier invoice date, with the entered VAT. Old orders without VAT show 0 and "VAT not entered", never a guess. A `partially_received` order cannot be cancelled (U13), but the rest of it can be closed. U14's purchase report then counts `received_qty`, uses the supplier's invoice date, and gains input VAT and other cost.

**Added (D38, D40):**
- Shop setting "VAT registered" (admin): the migration turns it on for shops with a BIN, off otherwise. Off: no input VAT fields are needed, and any VAT paid is part of `unit_cost`, posted to 1200, nothing to 1300. On: as above.
- Shop setting "default profit": none (default), percent of cost, or an amount per unit. On purchase and stock receiving the web suggests the sale price (cost plus profit) beside the line; it is saved only if the user keeps or edits it and confirms. Unit cost stays required (D40).
Also in Files: the settings router, schema and web page; `routers/inventory.py` and the web receive form. Tests: both VAT settings post as said and the books check passes; suggestion from percent and amount; no price changes without confirming.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/procurement.py: `routers/procurement.py`, `create_purchase_order`, `receive_po`, `_po_row_to_out`
- apps/api/routers/suppliers.py: `routers/suppliers.py`, `_save_purchase_return`
- apps/api/routers/reports.py: `routers/reports.py`, `mushak_6_1_report`
- apps/api/core/tax_numbers.py: `core/tax_numbers.py`
- apps/api/core/tax_numbers.py, apps/api/tests/unit/test_tax_numbers.py: `tax_number`
- apps/api/tests/integration/test_ledger_purchases.py: `test_ledger_purchases.py`
- apps/api/tests/integration/test_party_tax.py: `test_party_tax.py`

**Done.** 2026-12-28: migration 070, `services/purchase_receipts.py`, part deliveries, the receive form and the suggested sale price. Outside Files: `services/purchase_receipts.py`. The field labels of the activity page in `en.json` and `bn.json` were sorted by name as a side effect. Not covered by a test: changing the SKU on the inventory page clears the price. Checked at 360 px in Bangla for a shop registered for VAT only.

# V9. API+infra: security headers and a limit per account (D23, D24)

**Needs:** U13 (it changes `auth.py` and the sign-in limits). **Files:** new `database/migrations/<MIG>_login_attempts.sql` and its static test; new `apps/api/services/login_limit.py`; `apps/api/routers/auth.py`, `admin.py`, `staff.py`; `services/tenant_delete.py`; `infra/openresty/nginx.conf`, `infra/render/nginx.conf`, `infra/render/smoke.sh`; `apps/shopper-web/angular.json`; web and mobile sign-in pages and texts; new `apps/shopper-web/e2e/csp.spec.ts`; new `apps/api/tests/integration/test_login_limit.py`; `docs/DEPLOY.md`; `docs/openapi.json`.

**Read first:** `routers/auth.py` (`login`); `routers/admin.py` (`platform_login`); `core/superuser.py` (`is_superuser_login`); `infra/render/smoke.sh`. Test to copy: `test_config_security.py`.

**Facts (2026-12-24):** both gateways limit sign-in to 10 a minute per address and send `X-Frame-Options`, `X-Content-Type-Options` and `Referrer-Policy`, but no HSTS and no CSP. An `add_header` inside a `location` drops the ones above it. The production `index.html` loads its styles with an inline `onload` (Angular's critical CSS), which a strict CSP blocks. Logos, QR codes and PDFs are shown from `blob:` or `data:` addresses. The API does not get the visitor's address.

**Rules**
1. HSTS `max-age=31536000`, without `preload`: in the 443 server of openresty only, and on Render.
2. CSP: `default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-src 'self' blob:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'`. Set `inlineCritical` to `false` in `angular.json`, so scripts need no exception. Both gateways answer 404 for `/api/docs`, `/api/redoc` and `/api/openapi.json`, which are open today; `/healthz` on Render asks the API directly and keeps working.
3. Both gateways send the visitor's address as `X-Real-IP` and overwrite one sent by the visitor.
4. After 5 wrong passwords for one account from one address within 15 minutes, that address waits 15 minutes for that account. After 50 from all addresses within an hour, the account waits 15 minutes everywhere. One address alone can therefore not lock the owner out. The answer is 429 with `Retry-After`, the same for a user name that does not exist.
5. A right sign-in clears the count of its address. An admin's password reset (`update_staff`) clears the account's. The platform login follows the same rules. Attempts are stored outside the request's transaction, because a 401 rolls it back.
6. The web and the phone say how many minutes to wait, in English and Bangla.

**Tests:** the 6th try is 429 also with the right password; another address still signs in; an unknown name behaves the same; the wait ends (time injected); reset clears it; two tries at once both count. Both nginx files pass `-t`, and `curl -I` shows each header on `/`, `/assets/`, a hashed file, `/api/` and an error. The e2e opens every page, a PDF, a QR code and a logo under the CSP with no violation in the console.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/auth.py: `auth.py`, `routers/auth.py`
- apps/api/routers/admin.py: `admin.py`, `routers/admin.py`, `platform_login`
- apps/api/routers/staff.py: `staff.py`, `update_staff`
- apps/api/services/tenant_delete.py: `services/tenant_delete.py`
- apps/api/core/superuser.py: `core/superuser.py`, `is_superuser_login`
- apps/api/tests/unit/test_config_security.py: `test_config_security.py`
- apps/shopper-web/src/index.html, shopper-mobile/web/index.html: `index.html`
- apps/shopper-web/angular.json: `angular.json`

**Done.** 2026-12-28: migration 071, `services/login_limit.py`, the headers in both gateways, and the waiting time on the web and the phone. Attempts older than about 2 hours are deleted when the next wrong sign-in is recorded. Outside Files: `test_superuser.py` and the phone's API client and order repository. `check_logo` (`schemas/tenant.py`) still accepts an `http(s)://` logo, which the CSP blocks; the web only saves uploaded images. Compose publishes the API on port 8000, where `X-Real-IP` can be forged (`docs/DEPLOY.md`). The phone check has not run.

# V12. API+web: privacy and terms pages, consent, sales total for the platform (D20, D23, D25)

**Needs:** V8 (the page names what is stored), U16 (rule 6 adds to its report), and the user's answers to rule 3 (given). **Files:** `apps/api/routers/platform_reports.py`, `settings.py`; schemas; `features/admin/admin-reports.component.ts` and its spec; `features/settings/*`; `tests/integration/test_platform_reports.py`; web new `features/legal/legal-page.component.ts` and `.spec.ts`; `app.routes.ts`; `register-page.component.ts`, `login-page.component.ts`, `checkout-page.component.ts`; `en.json`, `bn.json`; new `database/migrations/<MIG>_terms_accepted.sql` and its static test; `apps/api/routers/registration.py`; `infra/render/smoke.sh`; `tests/unit/test_no_hang.py`, `test_tenant_onboarding.py`; `apps/shopper-web/e2e/layout.spec.ts`; `docs/openapi.json`.

**Read first:** `routers/registration.py` (`register_tenant`); `routers/settings.py` (`update_tenant_settings`); web `legal-page.component.ts`, `register-page.component.ts`. Tests to copy: `test_tenant_onboarding.py`, `apps/shopper-web/e2e/legal.spec.ts`.

**Facts (2026-12-24):** shops store names, phones, addresses and BIN, NID or TIN of customers and suppliers. Registration asks for no consent. A shop's data can be exported and deleted by the platform admin, and the platform account can sign in to every shop as its admin (`core/superuser.py`), which the privacy page says. **Built early on 2026-12-24 at the user's wish:** both pages (rules 1 to 4) as a draft in `features/legal/`, with the owner's details in `legal-info.ts`, the links (`shared/components/legal-links.component.ts`), their unit tests and `e2e/legal.spec.ts`. Left for this session: error reports and the sales total in the privacy text, and rules 5 and 6. The owner approved both texts on 2026-12-24 (D28), so `LEGAL_DRAFT` is `false`; the sentences this session adds need a new approval before release. The owner's answers are in the texts: requests answered within 30 days; a closed shop's data deleted after 90 days (by hand; V17 adds a reminder); 30 days' notice before a fee change or the end of a service; unused full months refunded; no court named, Bangladeshi law applies. Support hours are a setting (`supportHours`, hidden while empty) and are not chosen yet.

**Rules**
1. `/privacy` and `/terms`, open without signing in, in English and Bangla, linked from sign-in, registration and online checkout.
2. The privacy page says only what the code does: what is stored and why, who sees it, where it is hosted, how long backups are kept, SSLCommerz for online payments, error reports (V8), that the platform owner sees the shop's activity and monthly sales total (D20), and how to ask for a copy or deletion. Hosting is Render and Neon in Singapore (D25), so the page says that data is kept outside Bangladesh.
3. The user gives: legal name, address, contact e-mail and phone, and who answers requests. Without them the row is `blocked`. No invented details.
4. The agent writes a draft. It is marked as a draft on the page until the user says that a lawyer or they themselves approved it, and V6 does not start before that.
5. Registration has a tick box that starts empty. The API needs `terms_version`, and stores it with the time on the shop. Shops that exist are not blocked: their admin sees a notice and can agree on the settings page (AdminDep).
6. `/v1/admin/reports/activity` gets the sales total: the net sales figure of U9, by Bangladesh month, one number per shop and month. Opening dues (`invoices.is_opening`, T5) are not sales. A shop that has not agreed shows "not agreed"; its total is not read from the database and is not part of any sum.

**Tests:** both pages in both languages at 360 px without sideways scroll; registration without consent 422, with it the version and time are stored; an old shop still signs in; the total equals U9's for the same month, also for a shop with its own database; a shop that has not agreed gives no amount in JSON or Excel; a cashier or manager cannot agree for the shop.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/settings.py: `settings.py`, `routers/settings.py`, `update_tenant_settings`
- apps/shopper-web/src/app/app.routes.ts: `app.routes.ts`
- apps/shopper-web/src/app/features/onboarding/register-page.component.ts: `register-page.component.ts`
- apps/shopper-web/src/app/features/login/login-page.component.ts: `login-page.component.ts`
- apps/shopper-web/src/app/features/checkout/checkout-page.component.ts: `checkout-page.component.ts`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- apps/api/tests/unit/test_no_hang.py: `tests/unit/test_no_hang.py`
- apps/api/tests/unit/test_tenant_onboarding.py: `test_tenant_onboarding.py`
- apps/api/routers/registration.py: `routers/registration.py`, `register_tenant`
- apps/shopper-web/src/app/features/legal/legal-page.component.ts: `legal-page.component.ts`, `supportHours`
- apps/api/core/superuser.py: `core/superuser.py`
- features/legal/: 
- apps/shopper-web/src/app/features/legal/legal-info.ts: `legal-info.ts`
- apps/shopper-web/src/app/shared/components/legal-links.component.ts: `shared/components/legal-links.component.ts`
- apps/shopper-web/e2e/legal.spec.ts: `e2e/legal.spec.ts`

**Done.** 2026-12-28: migration 072, the tick box at registration, `POST /v1/tenant/settings/terms`, the notice in the settings, and the sales total in the activity report. Outside Files: `test_role_matrix.py`, `e2e/fixtures.ts`. The user approved the new sentences on 2026-12-28, so `LEGAL_DRAFT` is `false`, and chose to keep the support hours hidden; the terms version is `2026-12-28`. The sales columns of `/admin/reports` were not looked at at 360 px.

# V11. CI: known security faults and code checks (D23)

**Needs:** none. **Files:** `.github/workflows/ci.yml`; new `.github/workflows/audit.yml`; new `apps/api/ruff.toml`, `apps/api/requirements-dev.txt`; `apps/shopper-web/package.json`, `package-lock.json`, new `eslint.config.js`; `CONTRIBUTING.md`; `AGENTS.md` (Commands).

**Read first:** `.github/workflows/ci.yml`: search for the job names first, then read only the job to change. No example test.

**Facts (2026-12-24):** CI runs tests, builds and CodeQL. Dependabot suggests updates, but nothing fails on a known security fault. Only the phone app has a code check (`flutter analyze`). bcrypt stays below 5, and Flutter 3.41.5 holds some packages back.

**Rules**
1. `audit.yml` runs on a change of a dependency file and once a week: `pip-audit` for the API, `npm audit --omit=dev --audit-level=high` for the web, and a scan of the `shopper-render` image for high and critical faults that have a fix. The weekly run does not stop a release.
2. A fault that cannot be fixed yet goes on a list in the workflow with its reason and an end date of at most 90 days. After that date the check fails again.
3. `ruff check` with rules `E9`, `F` and `B`, and ESLint with the recommended Angular rules and the template accessibility rules, run in `ci.yml`. No formatter and no mass rewrite: a rule with more than 20 hits is switched off and named in the Tracker row.
4. Actions in `audit.yml` are pinned to a commit. The workflow has read-only permissions.

**Tests:** on a throwaway branch or locally, an old package with a known fault, an unused import and an input without a label each make their check fail; the clean tree passes. The whole suite still passes after the lint fixes.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/shopper-web/package-lock.json: `package-lock.json`
- .github/workflows/ci.yml: `ci.yml`

**Done.** 2026-12-28: `ruff check` and `npm run lint` in `ci.yml`; `audit.yml` with `pip-audit`, `npm audit` and a Trivy scan of the `shopper-render` image. Switched off: B904 (50 hits). F401 had 26 hits but was fixed, not switched off, because the unused-import test needs it. 15 faults are on the exception list until 2027-03-28: one in Pillow without a fix, 14 in Angular that need version 19 or later (V28). Outside Files: small lint fixes in API routers, services, schemas and tests, and labels in five web pages and components. An old package, an unused import, an input without a label and an expired or too long exception each failed locally; the workflows themselves have not run on GitHub.

# V10. DB+API+web+mobile: say when prices are old; change a price at the till (D23, D42, D43)

**Needs:** U5, U6 (they change the same screens). **Files:** `shopper-mobile/lib/data/sources/local/preferences/app_preferences.dart`; `lib/data/repositories/product_repository_impl.dart`; `lib/core/bloc/products/products_bloc.dart`; `lib/screens/products_screen.dart`, `scan_screen.dart`, `checkout_screen.dart`; new `lib/widgets/catalog_age_notice.dart` and its test; `.arb` files and generated files; `test/core/bloc/products_bloc_test.dart`.

**Read first:** mobile `app_preferences.dart`, `products_bloc.dart`, `scan_screen.dart`; in `product_repository_impl.dart` only the sync part. Tests to copy: `shopper-mobile/test/core/bloc/products_bloc_test.dart`, `shopper-mobile/test/screens/scan_screen_test.dart`.

**Facts (2026-12-24):** saved products are shown first, then the server is asked. When it does not answer, `getProducts` returns the saved list as a normal success, so the cashier cannot see that prices and stock may be old.

**Rules**
1. The time of the last complete catalog download is stored per shop, only after the products are saved. Signing out or changing shop clears it.
2. Older than 1 hour: a quiet line, "Prices from <time>". Older than 24 hours, or never: a warning with a Refresh button. It appears on products, scan and checkout.
3. A sale is never blocked. Selling offline stays possible.
4. While the server is asked, the saved list stays usable and a small progress line shows. When it fails, the line says so and the list stays.
5. The time is shown in Bangladesh time and, under `bn`, in Bangla digits. Check at 360 px in Bangla.

**Tests:** fresh, 2 hours, 2 days and never (time injected); a failed download keeps the old time; a download that fails while saving keeps the old time; the warning does not disable the pay button; change of shop clears it.

**Added (D42, D43), with a migration `<MIG>`:**
6. The 1 hour and 24 hours of rule 2 are shop settings (admin, web settings page), with those defaults; the first must be less than the second. The till gets them with its settings and keeps the last ones when offline.
7. On the till cart any staff may change a line's price (piece or pack) to any price above 0; no limit. Totals go through `lib/core/money.dart`. The product's price does not change. The server already marks such a sale `price_below_list`; keep that mark, never refuse. The web counter sale already allows it. The bill discount limit stays.
Also in Files: settings router and schema, `routers/pos.py`, web settings page, `en.json`, `bn.json`, `screens/cart_screen.dart` and the cart use cases. Tests: own times are used and kept offline; an edited price reaches the synced sale with the right totals, for a piece and a pack.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- shopper-mobile/lib/data/repositories/product_repository_impl.dart: `lib/data/repositories/product_repository_impl.dart`, `product_repository_impl.dart`
- shopper-mobile/lib/core/bloc/products/products_bloc.dart: `lib/core/bloc/products/products_bloc.dart`, `products_bloc.dart`
- shopper-mobile/lib/screens/products_screen.dart: `lib/screens/products_screen.dart`
- shopper-mobile/lib/screens/scan_screen.dart: `scan_screen.dart`
- shopper-mobile/lib/screens/checkout_screen.dart: `checkout_screen.dart`
- shopper-mobile/test/core/bloc/products_bloc_test.dart: `test/core/bloc/products_bloc_test.dart`
- shopper-mobile/lib/data/sources/local/preferences/app_preferences.dart: `app_preferences.dart`
- shopper-mobile/lib/data/repositories/product_repository_impl.dart, shopper-mobile/lib/domain/repositories/product_repository.dart: `getProducts`

**Done.** 2026-12-29: migration 073 (`catalog_note_hours`, `catalog_warn_hours`; 1 to 720, the first below the second). An edited price stays when the same product is added again, and it is kept with the saved cart. A price of 0 or less is refused. Outside Files: `api_client.dart`, `injection.dart`, `quantity_pad.dart`, `pack_json.dart`. The tests were written before the code but not run to see them fail. The notice is tested at 360 px in Bangla by a widget test; not checked on a phone.

# V14. DB+API+web+mobile: how long sent sales stay on the phone, set per shop (D26)

**Needs:** U3, U5, U6 and V10 (they change the same database and screens). **Files:** new `database/migrations/<MIG>_phone_sale_days.sql` and its static test; `apps/api/routers/settings.py` and the settings schema; `apps/api/routers/pos.py` and its sync test (rule 1); `services/migration_service.py` if it names the columns; web `features/settings/settings-page.component.*`; `en.json`, `bn.json`; `docs/openapi.json`; `shopper-mobile/lib/data/sources/remote/api_client.dart`; `lib/data/sources/local/preferences/app_preferences.dart`; `lib/data/sources/local/database/app_database.dart`; `lib/data/repositories/order_repository_impl.dart`; `lib/domain/repositories/order_repository.dart`; `lib/core/bloc/orders/orders_bloc.dart`; `lib/screens/business_analytics_screen.dart` and the VAT report screen; `.arb` files and generated files; `test/data/order_sync_test.dart` and a new test of the clean-up.

**Read first:** `routers/settings.py` (`_row_to_out`, `update_tenant_settings`); mobile `app_preferences.dart`, `app_database.dart` (the upgrade steps); in `order_repository_impl.dart` only what the rules below name. Tests to copy: `test_tenant_settings_router.py`, `shopper-mobile/test/data/order_sync_test.dart`.

**Facts (2026-12-24):** a sale gets `isSynced` when the server has it, and stays in the phone's database for ever. `watchLocalOrders` loads all sales again after every change. The server keeps every sale, so nothing is lost by removing a copy. The phone already reads `GET /tenant/settings`. No sale on the phone has a server id today: the answer of `/pos/sync` is only `synced_local_ids`, `rejected` and `status`, and nothing sets `serverInvoiceId` (2026-12-26).

**Rules**
0. `platform.tenant_settings.phone_sale_days INTEGER NOT NULL DEFAULT 30`, one of 30, 90, 365 or 0 (0 means never remove), with a CHECK; any other value is 422. A manager or admin sets it on the settings page, with a line that says what it does. The phone stores the last value it read, per shop. Before it has read one it removes nothing. A shorter time takes effect at the next clean-up; a longer one does not bring removed sales back.
1. A sale is removed with its items, in one transaction, only when all three hold: `isSynced`, it has the server's invoice id, and it is older than the shop's setting by its sale date in Bangladesh. The sync answer therefore also gives `server_ids` (phone id to invoice id, for sales it had already received too), and the phone stores them. A sale sent before this change has none and is kept.
2. Never removed: an unsent or refused sale, whatever its age, and a sale of a shift that is still open or not yet sent (U6).
3. It runs after a sync without errors, at most once a day, 500 sales at a time, and never while a sale is being saved. When the phone's clock is behind the newest sale, or more than a day away from the server's time, it does nothing.
4. Screens load sales by date range or page, never all of them. Reports on the phone say "Last N days on this phone" with the shop's number and point to the web for older ones; a range that starts earlier says it is incomplete.
5. An older sale is reprinted or returned on the web. The phone says so when a search finds nothing.

**Tests:** each setting, and 7 refused; 0 removes nothing; a phone that never read the setting removes nothing; a cashier cannot change it; one day before, on and after the limit; an unsent and a refused sale of 60 days stay; a sent sale without a server id stays; a stop halfway leaves no items without a sale; a wrong phone clock removes nothing; the totals of the days that are kept are the same before and after; 20,000 sales are cleaned up without blocking a sale.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/services/migration_service.py: `services/migration_service.py`
- apps/shopper-web/src/assets/i18n/en.json: `en.json`
- apps/shopper-web/src/assets/i18n/bn.json: `bn.json`
- shopper-mobile/lib/data/sources/local/preferences/app_preferences.dart: `lib/data/sources/local/preferences/app_preferences.dart`, `app_preferences.dart`
- shopper-mobile/lib/data/sources/local/database/app_database.dart: `lib/data/sources/local/database/app_database.dart`, `app_database.dart`
- shopper-mobile/lib/data/repositories/order_repository_impl.dart: `lib/data/repositories/order_repository_impl.dart`, `order_repository_impl.dart`
- shopper-mobile/lib/domain/repositories/order_repository.dart: `lib/domain/repositories/order_repository.dart`
- shopper-mobile/lib/core/bloc/orders/orders_bloc.dart: `lib/core/bloc/orders/orders_bloc.dart`
- shopper-mobile/lib/screens/business_analytics_screen.dart: `lib/screens/business_analytics_screen.dart`
- shopper-mobile/test/data/order_sync_test.dart: `test/data/order_sync_test.dart`
- apps/api/routers/settings.py: `routers/settings.py`, `update_tenant_settings`
- apps/api/tests/unit/test_tenant_settings_router.py: `test_tenant_settings_router.py`

**Done.** 2026-12-29: migration 074. A refused sale is not a sync error: the clean-up still runs then, but not when the sync itself stopped. The app has no sales search, so rule 5 is a text at the end of the sales list and in the empty list. With "never remove", reports on the phone read at most 365 days. `getLocalOrders` and `watchLocalOrders` had no callers and are removed. Outside Files: `daily_sales_register_screen.dart`, `get_orders_usecase.dart`, new `core/phone_sales.dart` and `widgets/phone_sales_note.dart`, `widgets/index.dart`, `tenant-settings.service.ts`, `api_client_auth_test.dart`, `order_repository_test.dart`, new `phone_sales_text_test.dart`. The clean-up tests were seen failing first; the integration and screen tests were first run after the code. Not checked on a phone.

# V16. API+web+mobile: operator's details and the buyer-number limit from the server (D27)

**Needs:** V12 (the legal pages and the user's final details) and U5 (it changes the checkout screen). **Files:** `apps/api/core/config.py`; new `apps/api/routers/platform_info.py` and its schema; `main.py`; `routers/pos.py`; web `features/legal/legal-info.ts`, `legal-page.component.ts` and specs; `e2e/legal.spec.ts`, `fixtures.ts`; mobile `lib/screens/checkout_screen.dart`, `lib/data/sources/remote/api_client.dart`, `lib/data/sources/local/preferences/app_preferences.dart`, `.arb` files and tests; `render.yaml`; `docker-compose.yml`; `.env.example`; `docs/DEPLOY.md`; `docs/openapi.json`.

**Read first:** `core/config.py` (`Settings`); `core/tax_numbers.py` (`HIGH_VALUE`); `routers/pos.py` (`pos_sync_data`); web `legal-info.ts`, `legal-page.component.ts`. Tests to copy: `apps/shopper-web/e2e/legal.spec.ts`, `shopper-mobile/test/screens/checkout_change_test.dart`.

**Facts (2026-12-24):** `legal-info.ts` holds the owner's name, address and e-mail, so another operator of this MIT-licensed code would show them as its own, and a change needs a new build. The limit of 200,000 taka is `HIGH_VALUE` in `core/tax_numbers.py`, and once more in the app (`_buyerNumberFrom` in `checkout_screen.dart`) and in the texts of the web and the app.

**Rules**
1. Settings `OPERATOR_BRAND`, `OPERATOR_NAME`, `OPERATOR_ADDRESS`, `OPERATOR_EMAIL`, `OPERATOR_PHONE`, `OPERATOR_SUPPORT_HOURS_EN`, `OPERATOR_SUPPORT_HOURS_BN` (the user wants the hours configurable), given by `GET /v1/platform-info` without signing in. Nothing else is in that answer. The legal pages read them from there; an empty one is left out, and without name and e-mail the page says that the operator has not given its details.
2. `LEGAL_DRAFT` stays in the code: approval belongs to one version of the text.
3. The buyer-number limit is law, not a setting: it stays one constant in the API. `GET /tenant/pos/sync` gives it as `buyer_number_from`; the phone stores it and uses 200,000 until it has read one. Texts take the amount as a parameter, with Bangla digits in Bangla.

**Tests:** the legal pages with all details, without a phone and without any; the answer holds only the seven fields; 360 px in Bangla; a phone with a changed limit asks from the new amount, also offline after a restart; the OpenAPI file is current.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/main.py: `main.py`
- apps/api/routers/pos.py: `routers/pos.py`, `pos_sync_data`
- apps/shopper-web/src/app/features/legal/legal-info.ts: `features/legal/legal-info.ts`, `legal-info.ts`
- apps/shopper-web/src/app/features/legal/legal-page.component.ts: `legal-page.component.ts`
- apps/shopper-web/e2e/legal.spec.ts: `e2e/legal.spec.ts`
- apps/shopper-web/e2e/fixtures.ts: `fixtures.ts`
- shopper-mobile/lib/screens/checkout_screen.dart: `lib/screens/checkout_screen.dart`, `checkout_screen.dart`
- shopper-mobile/lib/data/sources/remote/api_client.dart: `lib/data/sources/remote/api_client.dart`
- shopper-mobile/lib/data/sources/local/preferences/app_preferences.dart: `lib/data/sources/local/preferences/app_preferences.dart`
- apps/api/core/config.py: `core/config.py`
- apps/api/core/tax_numbers.py: `core/tax_numbers.py`, `HIGH_VALUE`

**Done.** 2026-12-29, no migration. The limit is also in the answer of the shop's settings, because the web has no till sync. The e2e tests answer `/platform-info` with made-up details. Outside Files: `schemas/tenant.py`, `locale.service.ts`, `tenant-settings.service.ts`, `invoice-buyer.component.ts`, `lib/core/money.dart`, `till_desk.dart`. A server without `OPERATOR_*` shows no details on its legal pages. Not checked on a phone.

# V18. API: checks at the start and at sign-in

**Needs:** U13 (it changes `auth.py`). **Files:** `apps/api/core/config.py`, `core/dependencies.py`, `main.py`; `routers/auth.py`, `admin.py`; `services/checkout_link.py`; `.env.example`; `docs/DEPLOY.md`; new `apps/api/tests/unit/test_hardening.py`; `docker-compose.yml` and `docs/ARCHITECTURE_MAP.md` (added 2026-12-29 with the owner's OK).

**Read first:** `core/config.py` (`assert_safe_for_runtime`); `core/dependencies.py` (`has_role`, the JWT decode); `services/checkout_link.py`. Test to copy: `test_config_security.py`.

**Facts (2026-12-26):** `TESTING=true` alone turns on a guest with the admin role and skips every start check, and nothing refuses it on a server. A token without `exp` is accepted. An unknown user name skips bcrypt, so its answer is faster. The sign-in password has no length limit. The JSON log line is a text template that does not escape the message. No request size limit in the API. Printed checkout links are signed with the JWT secret itself.

**Rules**
1. `TESTING` is refused when `PLATFORM_ROOT_DOMAIN` is a real domain (not empty, not `localhost`).
2. Outside tests the start also refuses: `SHOPPER_ADMIN_API_KEY` set and under 32 characters; CORS `*` or `ALLOW_TENANT_OVERRIDE` with a real root domain. First check `render.yaml` and Compose, so no working setup stops.
3. A token must carry `exp`, `sub` and the tenant.
4. Sign-in runs one bcrypt check also for an unknown name. Passwords and names have a length limit of 128 on both sign-ins.
5. Log lines are written with `json.dumps`.
6. A body over 2 MB is refused with 413 (the import keeps its 1 MB).
7. Checkout links are signed with a key derived from the secret for this use only. Links already printed (30 days) stay valid: the old signature is accepted until they can have run out, with a dated comment.

**Tests:** each refusal at the start; a token without `exp` is 401; an unknown name calls the password check once; a newline and a quote in a message give one valid JSON line; 413; an old and a new checkout link both work.

## Where things are

- apps/api/core/config.py: `assert_safe_for_runtime`
- apps/api/core/dependencies.py: `has_role`
- apps/api/routers/auth.py: `LoginBody`, `login`
- apps/api/routers/admin.py: `PlatformLoginBody`, `platform_login`
- apps/api/services/checkout_link.py

**Done.** 2026-12-29, no migration. `CORS_ALLOW_ORIGINS` is now empty by default, in the API and in Compose: with a real root domain that allows no other site, without one it allows all. A `*` anywhere in the list is refused with a real domain. A token without `tid` is still 403, from the tenant check, not 401. The old checkout-link signature is accepted until 2028-01-31. Outside Files: `sub` in the tokens of `tests/conftest.py`, `tests/api/test_api_smoke.py` and `tests/integration/test_rls_isolation.py`, and `docs/openapi.json`.

# V23. DB+API: long lists in pages, no query per row, indexes

**Needs:** U13, U14 (they change these lists). Released together with V24 and V25. **Files:** new index migration and static test; `apps/api/routers/procurement.py`, `customers.py`, `suppliers.py`, `products.py`, `pos.py`; `main.py`; new `apps/api/scripts/seed_large.py` (scratch database only); `tests/integration`; `docs/openapi.json`.

**Read first:** `routers/invoices.py` (the list: the paging to copy); `procurement.py` (`list_purchase_orders`). Test to copy: the invoice list test.

**Facts (2026-12-26):** only invoices and a few reports are paged. Products, customers, suppliers, purchase orders, supplier payments, returns, collections and `/pos/sync` return every row; purchase orders also run one query per order. Search uses `ILIKE` without a trigram index. The API sends no gzip itself (the gateways do).

**Rules**
1. Measure first: seed 20,000 products, 5,000 customers, 100,000 invoices; record time and size of each list and report, and `EXPLAIN` the ones over 500 ms. Numbers go into the finished-sessions note.
2. These lists take `limit` (default 100, at most 500), `offset` and `q`, and send `X-Total-Count`. The body stays an array.
3. Purchase order lines are read in one query.
4. Add indexes only where `EXPLAIN` shows the need; candidates: tenant and date on invoices, purchase orders, payments, expenses, collections; `po_lines(po_id)`; `invoice_lines(product_id)`; `pg_trgm` for names (check Neon and Compose have the extension).
5. `/pos/sync` takes `since` and then returns only rows changed or removed since it, with the server time to send next; without `since` it answers as now. Needs `updated_at` on those tables: add where missing.

**Tests:** paging and totals; search; one query for 50 orders' lines; sync after a change, a removal and nothing. Times of rule 1 again after.

## Where things are

- apps/api/routers/procurement.py, customers.py, suppliers.py, products.py, pos.py (`pos_sync_data`), invoices.py

**Done.** 2026-12-29, migration 076. Lists take `limit`/`offset`/`q` and send `X-Total-Count` (`core/paging.py`); `/pos/sync` takes `since` and returns `server_time` and, with `since`, `removed`. Also touched: `core/paging.py` (new), `services/party.py`, `test_pos_sync.py`, `test_migration_076.py`. Measured on 20,000 products, 5,000 customers, 500 suppliers, 100,000 invoices, 5,000 POs (ms/kB, before -> after): products 911/15224 -> 64/76; customers 2109/2851 -> 476/57; suppliers 167/346 -> 134/69; purchase orders 26526/5405 -> 121/108; supplier payments 118/2061 -> 27/41; supplier returns 23/105 -> 18/21; collections 243/3164 -> 55/32; full pos/sync 3133/8629 -> 1786/8629; sync since now 581/1; invoices page 123 -> 28. Not changed: sales report about 6 s (mostly Python), full sync 1.8 s.

# V28. Web: Angular 19 or later

**Needs:** V11 (the audit and its exception list). **Files:** `apps/shopper-web/package.json`, `package-lock.json`, `angular.json`, `eslint.config.js`; the files the Angular migrations change; `.github/workflows/audit.yml`; `README.md`, `docs/ARCHITECTURE_MAP.md`, `AGENTS.md` (version).

**Read first:** `EXCEPTIONS` in `.github/workflows/audit.yml`; `package.json`. No example test.

**Facts (2026-12-28):** the web runs on Angular 17. 14 known faults are fixed only in version 19 or later. They are in parts the web does not use, so they are accepted in `audit.yml` until 2027-03-28; after that day the audit fails.

**Rules**
1. One major version at a time with `ng update`; build and unit tests pass before the next one. Stop at the lowest supported version that clears the 14 faults.
2. Only what the upgrade needs: no switch to new template syntax or other rewrites.
3. Remove the 14 Angular lines from `EXCEPTIONS`. If one cannot go, it keeps a reason and gets a new date.
4. The content security policy of V9 still holds (`e2e/csp.spec.ts`), and component styles stay in their limits.

**Tests:** unit tests, `ng build`, `npm run lint` and e2e with no lower counts; `npm audit --omit=dev --audit-level=high` is clean without the Angular exceptions; main pages at 360 px in Bangla.

**Done.** 2026-12-29, Angular 21 (19 leaves advisories up to 19.2.25 open, and versions before 21 are out of support). One `ng update` per major version; the template and `standalone` rewrites were reverted (rule 2), and `provideZoneChangeDetection()` added. The 14 lines left `audit.yml`. `package-lock.json` is written by npm 10, as Node 20 in Docker and CI reads it. 382 unit and 115 e2e tests, build and lint pass; initial bundle 437 -> 477 kB (warning at 500). Three moderate audit findings remain under transloco. `eslint.config.js`, `@angular-eslint` 17 and `README.md` were not changed.

# V24. Web: paged lists and search on the server

**Needs:** V23. Released together. **Files:** the pages that read the lists of V23 and their services; `angular.json` only if a budget changes; `en.json`, `bn.json`; `e2e`.

**Read first:** the invoice list page (paging to copy); the product list page. Test to copy: its spec.

**Facts (2026-12-26):** list pages fetch every row and filter in the browser. Routes are already lazy. Few components use `OnPush`; some `@for` have no useful `track`.

**Rules**
1. One shared pager and search box; search waits 300 ms and cancels the earlier request.
2. Pickers (product, customer, supplier) ask the server with `q`; none loads the whole list.
3. Every `@for` tracks an id.
4. Record the initial bundle size before and after; do not raise the budgets.

**Tests:** unit tests for pager and picker; e2e with more than one page of products; `ng build`; 360 px in Bangla.

## Where things are

- apps/shopper-web/src/app: the list pages and their services

**Done.** 2026-12-29. `shared/paged-list.ts`, `picker` and `list-controls` components; list pages and pickers page and search on the server. API additions the pages needed: products `code`/`ids`/`sellable`/`with_packs` and `packs`, `customer_name` on invoices, `GET` one customer or supplier, names on collections, orders and payments, `po_no` on debit notes. Initial bundle 476.60 -> 477.49 kB (warning at 500). Found: two identical inline `styles` in one file made `ng build` never exit. Price tags cover the shown page when nothing is ticked. Fixed after the session: the collection, supplier payment, expense and transfer lists and the stock history no longer return a replaced row as its own row; each row carries what it replaced in `earlier`, so an edit cannot show twice across pages.

# V30. DB+API+web+mobile: VAT after the bill discount

**Needs:** V10 (it changes the same price code). Before the first VAT-registered shop. **Files:** `apps/api/services/invoice_lines.py`, `routers/invoice_returns.py`, `routers/pos.py`, `routers/reports.py`, `scripts/check_books.py`; web `features/invoices/invoice-form.component.ts`; till `lib/core/money.dart`, `lib/core/receipt.dart`, `lib/domain/entities/cart.dart`, `lib/screens/checkout_screen.dart`; `apps/api/tests/unit/line_money.json`.

**Read first:** `_calculate_invoice_totals` in `invoice_lines.py`; `_apply_return_discount` in `invoice_returns.py`; "Contract form" in `rules.md` (old tills). One example test: `test_credit_note_vat.py`.

**Facts (2026-12-29):** today VAT is worked out on each line's full price and the bill discount is taken off afterwards, so a discounted bill carries too much VAT: goods 1,000, discount 100, VAT 15% gives 150 VAT and a total of 1,050. It should be 135 and 1,035 (D44). `routers/pos.py` refuses a till sale whose line VAT differs from quantity x price x rate by more than 0.01, so that check must know both rules.

**Rules**
1. Share the bill discount over the lines by their value before VAT, to 2 decimals; the last paisa goes to the largest line, so the shares add up to the discount. VAT of a line = (value - its share) x rate.
2. Store each line's share, so papers, registers and returns read it and never work it out again. This needs a migration (next free number).
3. Saved invoices do not change. A return of an old invoice gives back the VAT that invoice charged.
4. A till that is not updated sends totals of the old rule. Its sale is accepted and kept at the total the customer paid; it is never refused or changed.
5. 6.3, the VAT register, 6.10 and 6.7 show the value after the discount. The rounding of the bill stays as it is.
6. A bill with no discount, or with no VAT, comes out exactly as before.
7. API, web and till give the same figures from one shared table of values, with discounts and mixed VAT rates in it.

**Tests:** the shared table in all three; whole and partial returns with a discount; an old till's sale; `check_books.py` clean on old and new invoices. Tests that fix the old rule are changed with the reason: `test_product_invoice_core.py`, `test_check_books.py`, `test_shop_day.py`, `test_till_limits.py`, `test_ledger_sales.py`, `test_invoice_issue.py`, `test_credit_note_vat.py`, `test_receipts.py`, `invoice-form.component.spec.ts`.

**Done.** 2026-12-30. Migration 077 stores each line's share (`discount_share`; NULL on older invoices). API, web and till agree on `tests/unit/discount_vat.json`. A till says it used the new rule with `vatAfterDiscount`; without it the sale is accepted at the till's total. `scripts/check_books.py` needed no change. The till's receipt and checkout screen needed none; the receipt's value-without-VAT particulars are V31's. Till database schema 12.

# V29. API: "Mushak 6.3" only on a VAT-registered shop's papers

**Needs:** V2. Before the pilot (V6): the pilot shop is not registered for VAT. **Files:** `apps/api/routers/receipts.py`; `docs/ShopperRequirements.md` section 11.

**Read first:** `receipt_text` and the A4 title in `receipts.py`; `is_vat_registered` in `services/purchase_receipts.py`. One example test: `test_receipts.py`.

**Facts (2026-12-29):** the 80 mm receipt and the A4 invoice print "Mushak 6.3 - Tax Invoice" for every shop, whatever its "VAT registered" setting. The 80 mm receipt has no VAT rate, and it shows the branch's address in place of the registered one. The till's own receipt does not name Mushak. Under s. 75 of the Act, a seller who is not registered and gives out a paper that looks like a tax invoice can be charged VAT on that sale as if registered.

**Rules**
1. Shop not registered: the A4 paper is titled "Invoice" / "চালান" and the 80 mm one "Receipt" / "রসিদ". No paper of a sale names Mushak.
2. Shop registered: the A4 paper stays Mushak 6.3. The till's receipt and the 80 mm one are plain receipts until V31 gives them the missing particulars (D47).
3. Search the web for other places that call the paper 6.3 (`mushak63` in the i18n files): for a shop that is not registered the button says "Invoice".

**Tests:** both papers, in both languages, for a registered and an unregistered shop.

**Done.** 2026-12-30. The 80 mm paper is a plain receipt for every shop; the A4 title and the web button say Mushak 6.3 only for a VAT-registered shop. Left alone: the report and settings labels that name 6.3 (not papers of a sale).

# V31. DB+API+web+mobile: VAT forms, 6.3 on the receipt and its address, set per shop

**Needs:** V29, V30. Before the first VAT-registered shop. **Files:** a migration (next free number); `apps/api/routers/settings.py`, `schemas/tenant.py`, `routers/reports.py`, `services/shop_print.py`, `routers/receipts.py`; till `lib/core/receipt.dart` and the shop settings it downloads; web settings and reports pages, `en.json`, `bn.json`.

**Read first:** `_COLUMNS` and `_REQUIRED` in `settings.py`; `branch_line` and `at_branch` in `shop_print.py`; the 6.1 register in `reports.py`. No example test.

**Facts (2026-12-29):** Shopper makes 6.1, 6.3 with its register, 6.5, 6.7, 6.8 and 6.10. It has no 6.2.1, which a shop that resells goods without processing keeps in place of 6.1 and 6.2; no 6.6 and no 9.1. Today 6.3 keeps the registered address and names the branch on its own line (`mushak_branch_line`, on by default).

**Rules**
1. Setting "VAT forms" (D45): the shop's admin ticks the forms it uses, from those Shopper makes. It shows only when "VAT registered" is on. A form not ticked is hidden in the menus; its data is still kept, so ticking it later shows the past too.
2. Always on for a registered shop: 6.3 and 6.7. Ticked by default: 6.2.1 and 6.10.
3. Build 6.2.1: a purchase and sale book per product with opening stock, purchases, sales and closing stock, with Excel and PDF like the other reports. Take the columns from the NBR's form, not from memory.
4. Setting "Address on 6.3" (D46): the registered address with the branch on its own line (default), the registered address alone, or the branch's address. The first two replace `mushak_branch_line` with the same result for shops that have set it. The BIN is always the shop's.
5. Setting "Mushak 6.3 on the till receipt" (D47), shown only when "VAT registered" is on: the receipt is the 6.3 (default), or 6.3 on A4 only. When on, the 80 mm receipt and the till's receipt are titled Mushak 6.3 and carry every particular of s. 51: number, date and time; the seller's name, address by rule 4 and BIN; the buyer's name, address and BIN when the value is over Tk 25,000; goods and quantity; value without VAT, VAT rate, VAT, and the sum. If one is missing, the paper is a plain receipt. A sale made offline can be a 6.3 too: the till's own order number (`newOrderNumber`) becomes `invoice_no` when it is sent. Only a number another sale already has gets a suffix then (`_clash_number` in `routers/pos.py`); the invoice must still show the number that was printed. Order numbers are date, time and a random part, not a running series: ask the consultant whether that is enough for the 6.3's number.
6. 6.6 and 9.1 are not built here; list them only when they exist.

**Tests:** the static migration test; each address choice on 6.3; the receipt with the setting on, off, and with a particular missing, on the API and the till; 6.2.1 agrees with the stock; hidden forms for an unregistered shop; settings page at 360 px in Bangla.

**Done.** 2026-12-30. Migration 078 adds `vat_forms`, `address_on_63` and `till_receipt_63`; `services/purchase_sale_book.py` builds 6.2.1 (column 25 is stock at cost, the owner's choice). 6.8 has no menu of its own, so it is not tickable. The till has no buyer address or BIN, so over Tk 25,000 it prints a plain receipt. Left for the consultant (V3): the value of column 25, and whether a till order number is enough as the 6.3 number.

# V15. API+infra: server limits as settings, old owner accounts (D27)

**Needs:** V9 and V13 (they change the same nginx files and `auth.py`). **Files:** `apps/api/core/config.py`, `core/db.py`, `core/superuser.py`; `apps/api/main.py`; `routers/auth.py`, `invoices.py`; `services/payment_settlement.py`; `infra/openresty/nginx.conf`, `Dockerfile` and a new start script; new `database/migrations/<MIG>_owner_staff.sql` and its static test; `infra/render/nginx.conf`, `start.py`, `smoke.sh`; `docker-compose.yml`; `.env.example`; `docs/DEPLOY.md`; `tests/unit/test_config_security.py`, `test_no_hang.py`, `test_payment_ipn_replay.py`, `test_render_start.py`; `tests/integration/test_staff_access.py`.

**Read first:** `core/config.py` (`Settings`); `core/db.py` (`get_main_pool`, `get_tenant_pool`); `core/superuser.py` (`ensure_superuser_staff`); `routers/auth.py` (`create_access_token`); `services/payment_settlement.py` (`PENDING_PAYMENT_HOLD`); `routers/invoices.py` (`cancel_invoice`). Test to copy: `test_config_security.py`.

**Facts (2026-12-24):** written in the code: `STAFF_TOKEN_LIFETIME` 12 hours (`routers/auth.py`); pools of 10 and, for migrations and admin, 5 (`main.py`, `core/db.py`; each shop with its own database gets a pool of 10 more); `QUERY_TIMEOUT` 30 s; `PENDING_PAYMENT_HOLD` 30 minutes; in both nginx files 30 requests a second and 10 sign-ins a minute. The gateway waits 100 s, the web 60 and 120 s, the phone 20 and 75 s. `redis_ipn_ttl_seconds` is read by nothing. When `SUPERUSER_USERNAME` changes, the staff row of the old name stays an active admin in every shop where the owner signed in, with its old password.

**Rules**
1. New settings, with today's value as default and a range that the API checks at the start: `STAFF_SESSION_HOURS` 12 (1 to 24), `DB_POOL_SIZE` 10 (2 to 50), `DB_QUERY_TIMEOUT_SECONDS` 30 (5 to 90, so always below the gateway's 100), `PAYMENT_HOLD_MINUTES` 30 (15 to 120). Nobody has to set them.
2. `API_RATE_PER_SECOND` 30 and `LOGIN_RATE_PER_MINUTE` 10 fill both nginx files at the start, the way `__PORT__` is filled on Render. A value that is not a whole number above 0 stops the start with its name.
3. Each one is in Compose, `.env.example` and DEPLOY.md. A test compares the fields of `Settings` with these three, so none is ignored without notice again; `TESTING`, `INTEGRATION_TEST`, `JWT_ALGORITHM` and `TENANT_ISOLATION_MODE` are the only exceptions.
4. The web and phone waiting times stay in the code: they depend on the gateway's, and a comment there says so. Remove `REDIS_IPN_TTL_SECONDS` and the unused IPN key functions, or use them; do not leave a setting that does nothing.
5. The owner's staff row is marked as such (a column, with a migration), not known by its name. At an owner's sign-in, other marked rows of that shop are switched off. First list what tells old rows apart: only `full_name` = "Platform Super User" does, and a shop could have typed that, so the migration marks a row only when the audit log does not show a staff member making it.

**Tests:** default, lowest, highest and refused value of each setting; a session ends after the set hours; a small pool still serves 20 requests at once; both nginx files pass `-t` with changed rates, and the changed sign-in rate gives 429; after a change of the owner's name the old name gets 401 in a shop where it had signed in; a normal admin named "Platform Super User" still signs in.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/api/routers/auth.py: `auth.py`, `routers/auth.py`, `create_access_token`, `STAFF_TOKEN_LIFETIME`
- apps/api/core/db.py: `core/db.py`, `get_main_pool`, `get_tenant_pool`, `QUERY_TIMEOUT`
- apps/api/core/superuser.py: `core/superuser.py`, `ensure_superuser_staff`
- apps/api/routers/invoices.py: `invoices.py`, `routers/invoices.py`, `cancel_invoice`
- apps/api/services/payment_settlement.py: `services/payment_settlement.py`, `PENDING_PAYMENT_HOLD`
- infra/render/start.py: `start.py`
- infra/render/smoke.sh: `smoke.sh`
- apps/api/tests/unit/test_config_security.py: `tests/unit/test_config_security.py`, `test_config_security.py`
- apps/api/tests/unit/test_no_hang.py: `test_no_hang.py`
- apps/api/tests/unit/test_payment_ipn_replay.py: `test_payment_ipn_replay.py`
- apps/api/tests/unit/test_render_start.py: `test_render_start.py`
- apps/api/tests/integration/test_staff_access.py: `tests/integration/test_staff_access.py`
- apps/api/core/config.py: `core/config.py`
- apps/api/main.py: `main.py`

**Done.** 2026-12-30. Six settings: STAFF_SESSION_HOURS, DB_POOL_SIZE, DB_QUERY_TIMEOUT_SECONDS, PAYMENT_HOLD_MINUTES, API_RATE_PER_SECOND, LOGIN_RATE_PER_MINUTE; REDIS_IPN_TTL_SECONDS and its unused functions removed. Migration 079 switches off old platform-owner staff rows, and `infra/openresty/start.sh` fills the request limits. Outside Files: `tests/unit/test_redis_client.py` deleted (it tested only a removed function) and one pinned rate in `tests/unit/test_superuser.py` updated. Unit 971 (tests/unit), integration 532, `openresty -t` and Render smoke.sh passed.

## V20. Infra: transport, gateway and Compose hardening

**Needs:** V13 (same files). **Files:** `infra/openresty/nginx.conf`, `infra/render/nginx.conf`, `infra/render/smoke.sh`; `docker-compose.yml`; `.env.example`; `docs/DEPLOY.md`.

**Read first:** both nginx files; `docker-compose.yml`. Test to copy: the checks in `smoke.sh`.

**Facts (2026-12-26):** OpenResty serves the app and sign-in on port 80 in clear text, shows its version, names no TLS versions and takes 1 MB bodies (Render: 10 MB). Render takes the visitor's address from `CF-Connecting-IP`. Access logs keep query strings, which carry checkout link signatures. Compose publishes Postgres 5432, Redis 6379 (no password) and the API 8000 on every address, and has default database passwords.

**Rules**
1. Port 80 only answers ACME and redirects to HTTPS. A local setup without a certificate keeps working: decide by whether the root domain is real.
2. `server_tokens off`; TLS 1.2 and 1.3 only; both gateways 2 MB bodies, as V18.
3. Access logs write the path without the query for checkout and IPN addresses.
4. First check what Render really sends; take the visitor's address only from a header the visitor cannot set.
5. Compose binds 5432, 6379 and 8000 to `127.0.0.1`. Redis: remove it if nothing needs it after V15, otherwise give it a password.
6. With a real root domain, Compose has no default passwords: an unset one stops the start.

**Tests:** both files pass `-t`; `curl -I` over 80 redirects; no version header; a signed link's signature is absent from the log; a forged address header does not change the limit key; the local stack starts and sells once.

**Done (2026-12-30).** Redis left Compose (rule 5). A `guard` service stops a real-domain start with unset or `change_me` database passwords. Gateways leave out the query of checkout and IPN addresses and of every referrer; D49 turned the API's own access log off (`infra/render/start.py`, `apps/api/Dockerfile`, outside Files; the Compose test in `test_config_security.py` changed with Redis). Rule 4: the Render gateway still takes `CF-Connecting-IP`; **what Render really sends is not checked live**: on the deployment, send a forged `CF-Connecting-IP` and confirm the logged limit address does not follow it. Error-log lines (`limiting requests`, `upstream`) can still hold the whole address. `render.yaml` still has its Redis.

## V26. API+infra: load check and server size

**Needs:** V23, V15 (pool and timeout settings). **Files:** new `apps/api/scripts/load_check.py`; `infra/render/start.py`, `core/config.py`, `core/db.py`; `docs/DEPLOY.md`.

**Read first:** `core/db.py` (the pools); `start.py`; V23's seed script. Test to copy: `test_render_start.py`.

**Facts (2026-12-26):** one API worker, 10 connections; each request resolves the shop and reads the staff row; own-database pools are never closed. No load check exists. The free Render plan sleeps and has little memory.

**Rules**
1. The script runs sign-in, product search, sale, sync and day end with 1, 10 and 50 users, only against a local server on the scratch database, and prints median, p95 and errors.
2. Target on the dev machine: p95 under 1 s at 10 users. Fix what misses it, the cause first.
3. Workers (`WEB_CONCURRENCY`, default 1) as a setting; DEPLOY.md says workers times pool must fit the database.
4. Own-database pools are closed when idle and their number is limited.

**Tests:** the pool limit; the script ends without errors at 10 users. Results in DEPLOY.md.

**Done (2026-12-30).** 10 users on the dev machine: every p95 under 1 s, no errors at 50 (figures in DEPLOY.md). Two causes fixed outside Files (D50): two bcrypt checks a sign-in, and every till sync working out all customers' dues. The script times a phone's first full sync alone, before the concurrent rounds. Not measured: the Render plan, and many phones doing a first sync at once.

# V7. Android app signed with the user's own key (D12)

**Needs:** none; the user makes the key. Do it before any shop installs the app. **Files:** `shopper-mobile/android/app/build.gradle.kts`; new `shopper-mobile/android/key.properties.example`; new `shopper-mobile/tool/build_release.sh`; `shopper-mobile/README.md`; `shopper-mobile/pubspec.yaml` (version only).

**Facts (2026-12-26):** built and committed in da4d5bb (see the tracker row): rules 1 to 5 are in the tree, so do not build them again. The row is `blocked` only on "Done when": the user makes the real key and copies it. `key.properties`, `*.jks` and `*.keystore` are ignored by git. Android refuses an update signed with another key, and uninstalling deletes unsynced sales.

**Rules**
1. The release build reads `key.properties` (`storeFile`, `storePassword`, `keyAlias`, `keyPassword`). Without that file it stops with a message that points to the README; it uses the debug key only when `SHOPPER_DEBUG_SIGNING=1` is set.
2. The README gives the `keytool` command (RSA 4096, 30 years). The user runs it and types the passwords. No agent makes, reads, prints or stores the key or a password. It says to keep two copies outside this computer: a lost key means every phone must reinstall.
3. `build_release.sh` needs an `https://` API address, refuses a dirty tree or a `versionCode` not above the last `app-v*` git tag, builds the APK, and prints its version, SHA-256 and signing certificate. It does not make the tag, commit or upload.
4. The application id `com.shopper.shopper_mobile` never changes.
5. README steps for phones that have the test build: sync, check that unsynced sales is 0, uninstall, install the signed one.

**Verify:** a release build without a key fails with the message; one with a throwaway key made for the test is signed by that key (`apksigner verify --print-certs`); `flutter test` and `flutter analyze`; `git status` shows no key file. **Done when** the user says that the real key exists and is copied.

**Done (2026-12-30).** The owner made the release key and backed it up. Signed APK 1.0.0+1 for `https://{tenant}.onrender.com/api`, certificate SHA-256 `e0b1ff5e887ae01a3cb7e1e3097f88665c2db72a34dbbdd59351668b01abc966`; every later release must show the same one. Not run on a phone, not tagged. Earlier build notes:

# U10. Gate: a grocery and a cloth shop

**Needs:** U4, U6, U7, U8, U9, U11, U12, U13, U14, U17, U18, U19, R1, R2, R3, R4, R5, R7, R8. **Files:** `test_shop_day.py`; new `apps/shopper-web/e2e/shop-day.spec.ts`; docs as in S9. Two scripted shops: a grocery (kg, packs, expiry, dues) and a clothes shop (variants, metres, discounts, returns). Each opens a shift, trades and closes it with no difference, then passes `check_books.py`.

**Read first:** `test_shop_day.py` (`test_one_shop_day`); `seed.py` (`seed_demo`); `apps/shopper-web/e2e/fixtures.ts`.

**Done (2026-12-30).** `test_a_grocery_day` and `test_a_cloth_shop_day` beside `test_one_shop_day`; five faults put into a copy of the API (expiry order, collections and refunds in the drawer, pack factor, VAT before discount) each fail one of them. `e2e/shop-day.spec.ts` sells through the web screens on a stubbed API, so it checks what the screens send and show, not the money in the database. Verify: API unit 1002, integration 537, ng test 402, e2e 118, ruff, lint and build clean. No product code changed.

# V13. Infra: containers do not run as root

**Needs:** V9 and V11 (they change the same files). **Files:** `apps/api/Dockerfile`; `apps/shopper-web/Dockerfile`, `docker-nginx.conf`; `infra/render/Dockerfile`, `start.py`, `nginx.conf`, `smoke.sh`; `infra/openresty/Dockerfile`, `nginx.conf`; `docker-compose.yml`; `.github/workflows/ci.yml`; `docs/DEPLOY.md`.

**Read first:** the Dockerfiles in **Files** (short); `infra/render/start.py`; `infra/render/smoke.sh`. Test to copy: `test_render_start.py`.

**Facts (2026-12-24):** only the backup image has a `USER` line. The API, the web image and the Render image run as root. OpenResty starts as root and its workers run as `nobody`. CI never checks the OpenResty configuration, and the gzip lines added on 2026-12-24 were not checked either.

**Rules**
1. The API and Render images run as a user of their own with a fixed number, without a password or a shell. The code belongs to root and cannot be changed by that user. `start.py` writes only under `/tmp`; the Render port is 10000, so it needs no root.
2. The web image listens on 8080 as the `nginx` user. Compose and the gateway follow; the outside address stays the same.
3. OpenResty needs ports 80 and 443: the master process keeps root and the workers stay `nobody`. Written down in DEPLOY.md, with the certificate folder that `nobody` must be able to write.
4. In Compose the API and web services get `security_opt: no-new-privileges:true` and `cap_drop: [ALL]`.
5. CI runs `openresty -t` in the built image, and `smoke.sh` fails when a process of the Render container runs as root.

**Tests:** `id -u` in the API, web and Render containers is not 0; writing to the code folder fails; `smoke.sh` passes; the whole Compose stack starts, signs in and sells once; a certificate folder from before the change is still readable.

## Where things are

Generated 2026-12-26; search by name, line numbers are left out on purpose.

- apps/shopper-web/docker-nginx.conf: `docker-nginx.conf`
- infra/render/start.py: `start.py`
- infra/openresty/nginx.conf, infra/render/nginx.conf: `nginx.conf`
- infra/render/smoke.sh: `smoke.sh`
- apps/api/tests/unit/test_render_start.py: `test_render_start.py`

# V19. DB+API+web: limits on the public pages (D35)

**Needs:** V9 (the visitor's address reaches the API, and its limit store). **Files:** new migration and static test; `apps/api/routers/registration.py`, `storefront.py`, `marketplace.py`, `admin.py`; `core/config.py`, `core/host_tenant.py`; `infra/openresty/lua/allow_domain.lua`; platform admin and registration pages, `en.json`, `bn.json`; `.env.example`; `docs/DEPLOY.md`; `docs/openapi.json`.

**Read first:** `routers/registration.py`; `routers/storefront.py` (the checkout pay route); `allow_domain.lua`; `services/login_limit.py` (from V9). Test to copy: V9's `test_login_limit.py`.

**Facts (2026-12-26):** shop creation is public, uses the pool that passes by RLS, has no limit, accepts names such as `www`, `api`, `admin`, and the shop can sign in at once. OpenResty asks for a certificate for any name under the root domain, so anyone can use up the Let's Encrypt limit. `/checkout/{id}/pay` calls the gateway (30 s) inside a transaction that locks the invoice; the pool has 10 connections. Storefront and marketplace search are public; the marketplace queries every own-database shop.

**Rules**
1. 3 new shops per address per day and a minimum time between tries (429 with `Retry-After`), both server settings.
2. A fixed list of reserved names (`www`, `api`, `admin`, `app`, `mail`, `static`, `shop`, `support`, the platform's own) is refused. Existing shops are untouched.
3. Server setting `REGISTRATION_APPROVAL` (default off): a new shop is `pending`, cannot sign in (a clear message, EN and BN) and is approved or refused on the platform admin page.
4. Certificates only for the root domain and shops that exist and are not refused; the answer is cached so TLS handshakes do not hit the database each time.
5. The gateway is called outside any transaction: read and check, call, then save in a second transaction that checks again.
6. Search text has `%` and `_` escaped and at most 100 characters; storefront offset at most 5,000; the marketplace asks at most a fixed number of own-database shops per search, several at once.
7. The public checkout answer lists its fields; no review flags, cost or staff data.

**Tests:** the 4th shop is 429; a reserved name; pending, approve, refuse; an unknown name gets no certificate; a slow gateway leaves other requests served and two pay clicks make one payment; the checkout fields.

## Where things are

- apps/api/routers/registration.py, storefront.py, marketplace.py, admin.py
- infra/openresty/lua/allow_domain.lua

# V21. API: encrypted gateway secrets and a fixed image (D36)

**Needs:** V11 (audit in CI), V13 (Dockerfiles). **Files:** new `apps/api/services/secrets_box.py`; `services/payment_gateway.py`, `routers/settings.py`; `core/config.py`; `apps/api/requirements.txt`, new `requirements-dev.txt` and lock file; `apps/api/Dockerfile`, `infra/render/Dockerfile`, new `apps/api/.dockerignore`; new `apps/api/scripts/encrypt_secrets.py`; `.github/workflows/ci.yml`; `render.yaml`, `.env.example`, `docs/DEPLOY.md`.

**Read first:** `services/payment_gateway.py` (where `TenantSettingsInternalOut` is filled); `routers/settings.py` (the update). Test to copy: `test_config_security.py`.

**Facts (2026-12-26):** `sslcommerz_store_password`, `bkash_app_secret`, `bkash_password` and `nagad_private_key` are plain text in the tenant settings, so also in dumps. Requirements are lower bounds only; test packages go into the server image; `apps/api` has no `.dockerignore`, so a local `.env` there would be copied in.

**Rules**
1. New setting `SECRETS_KEY`. The four values are saved as `enc1:` plus Fernet text and opened only where the gateway is called. A value without the prefix is still read.
2. A save without the key is refused. A missing or wrong key switches that shop's gateway off with a clear message; it never stops the API.
3. The script encrypts what is there; safe to run twice. DEPLOY.md says to keep the key apart from the backups.
4. The API never returns the four values, only whether each is set.
5. One lock file with hashes, used by both Dockerfiles; test packages only in `requirements-dev.txt`; `.dockerignore` excludes `.env*`, tests and caches.

**Tests:** stored value is not the plain one; the gateway gets the plain one; old plain values work; script twice; no key; settings answer has none of the four; the image has no `pytest` and no `.env`.

## Where things are

- apps/api/services/payment_gateway.py, routers/settings.py, schemas/tenant.py (`TenantSettingsInternalOut`)
- apps/api/requirements.txt, apps/api/Dockerfile, infra/render/Dockerfile

# V22. Mobile: data on the phone

**Needs:** V10. **Files:** `shopper-mobile/android/app/src/main/AndroidManifest.xml`, `android/app/build.gradle.kts`; `lib/core/config/api_config.dart`; the storage of till customers and shop papers; `shopper-mobile/README.md`.

**Read first:** `api_config.dart`; where `shared_preferences` keeps customers. Test to copy: the existing `api_config` test.

**Facts (2026-12-26):** the manifest has no `allowBackup="false"`, so Android can copy the app's data off the phone. Till customers (names, phones, dues) are plain in `shared_preferences`; the local database is not encrypted. Release builds are not obfuscated. The token is already in secure storage.

**Rules**
1. No Android backup or device transfer of app data.
2. A release build refuses an API address that is not `https`; debug builds keep `http`.
3. Customers move from `shared_preferences` to the local database, which is emptied of them at sign-out; unsent sales are never deleted. The database is not encrypted: Android's own storage encryption is relied on, and the README says so.
4. Release builds use `--obfuscate --split-debug-info`; the symbol files are kept with the release.

**Tests:** `flutter test` and `analyze`; the address check; the move keeps customers and runs once; sign-out keeps unsent sales. Build a release APK with a throwaway key only.

## Where things are

- shopper-mobile/lib/core/config/api_config.dart, android/app/src/main/AndroidManifest.xml

# V25. Mobile: a shop with many products

**Needs:** V23, V14, V22. **Files:** the local database and its migration; `product_repository_impl.dart`; the sync; product and customer screens.

**Read first:** `product_repository_impl.dart`; the sync download. Test to copy: the repository test.

**Facts (2026-12-26):** one method reads at most 1,000 products, filtering is done in memory, the local database has no index for name, barcode or SKU, and each sync downloads everything.

**Rules**
1. First check what the 1,000 limit hides and remove it.
2. Search, barcode and paging are queries in the local database, with indexes.
3. Long lists use `ListView.builder`.
4. Sync sends `since`; a full download happens on first use, at sign-in to another shop and on "refresh all". Unsent sales are not touched.

**Tests:** 5,000 products: all found, barcode found; changed and removed rows after sync; `flutter test` and `analyze`.

## Where things are

- shopper-mobile/lib/data/repositories/product_repository_impl.dart

# V27. API+web+infra: smaller audit findings

**Needs:** V9 (limit store, CSP), V18 (token checks). **Files:** new `apps/api/services/password_rules.py` and its word list; `routers/staff.py`, `registration.py`, `admin.py`, `auth.py`; `core/dependencies.py`; platform admin page in `apps/shopper-web`; `en.json`, `bn.json`; `infra/backup/backup.sh`, the restore script and `test.sh`; `docs/DEPLOY.md`.

**Read first:** `routers/admin.py` (`_require_admin`); `services/login_limit.py` (from V9); `admin-tenants.component.ts` (where the key is stored); `backup.sh`. Test to copy: `test_config_security.py`.

**Facts (2026-12-26):** staff passwords need only 8 characters and common ones are accepted. A wrong admin API key can be tried without limit. The web keeps the admin key and the sign-in token in `sessionStorage`. Local backup dumps are plain; only the off-site copy is encrypted. Tokens carry no `iss` or `aud`.

**Rules**
1. A new or changed password is refused when it is on a list of common ones, or equals the user name or shop address. Old passwords keep working. The message is in EN and BN.
2. Wrong admin keys count per address, with V9's limits (429 with `Retry-After`).
3. The web keeps the admin key in memory only; after a reload it is asked again. The sign-in token stays in `sessionStorage`, protected by V9's CSP; DEPLOY.md says so.
4. With a backup passphrase set, local dumps are encrypted too and restore reads both kinds. Without one, as now, with a warning.
5. Tokens get `iss` and `aud`, which are checked. A token without them is accepted for one staff session length after release, with a dated comment, so no one is signed out.

**Tests:** common, equal to name, good password; the key limit; reload asks for the key; `test.sh` restores an encrypted and a plain dump; wrong `aud` is 401, an old token works.

## Where things are

- apps/api/routers/admin.py: `_require_admin`
- apps/api/core/dependencies.py: the token checks
- apps/shopper-web/src/app: `admin-tenants.component.ts`
- infra/backup/backup.sh, test.sh

# V32. DB+API+web: VAT when an advance is received

**Done 2026-12-31** (D53, migration 082). The user decided to build before the consultant answers ([V3](sessions/V3.md)): money with no sale named gets no VAT. A different answer changes money posting and the books. **Needs:** V30, V31.

**Rules**
1. Only for shops with "VAT registered" on, and only for an advance against named goods; other shops see no change.
2. The advance counts as including VAT: VAT = amount x rate / (100 + rate). A 6.3 is issued for it.
3. The later invoice charges only the VAT that is left, so none is paid twice. Cancelling or giving back the advance reverses its VAT with a 6.7.
4. The new posting is added to `check_books.py` and to `KINDS` in `test_check_books.py`.

**Built**
- An advance is taken on a draft sale (that names the goods). A draft holding money cannot be cancelled; a manager gives the advance back first. An invoice an advance was used on cannot be edited, only returned.
- Issuing turns each held advance into a settlement (source `advance`) and a negative 6.3 line under the sale's number.

**Files:** `database/migrations/082_invoice_advances.sql`, `apps/api/services/advances.py`, `routers/advances.py`, `routers/invoices.py` (issue, cancel, correct), `scripts/check_books.py`, `apps/shopper-web/src/app/features/invoices/invoice-advances.component.ts`.
**Read first:** `services/advances.py`, `tests/integration/test_advances.py`.
**Tests:** `tests/integration/test_advances.py`, `tests/integration/test_check_books.py`, `tests/unit/test_migration_082.py`, `invoice-advances.component.spec.ts`.

# V34. Docs: bring status lines up to date

**Needs:** none. **Files:** `docs/ShopperRequirements.md`; `.specify/specs/shopper-platform/tasks.md`.

**Read first:** `grep -n "Implementation status"` and `grep -n "owner's key"` in the requirements; "Latest run" in `tasks.md`; the baselines in `rules.md`.

**Facts (2026-12-31):** the requirements say the owner's signing key does not exist (V7 made it, 2026-12-30). Several "Implementation status" lines are older than the finished sessions. The latest run in `tasks.md` is from V25 and names migration 079 as next.

**Rules**
1. Change a status only where a finished session or a test in the tree shows it. What waits for X1, X4, X7 or V3 stays partial.
2. Latest run: copy the baselines of `rules.md`; leave the migration number to `AGENTS.md`.

**Tests:** none (docs only).

**Done 2026-12-31:** requirement statuses, the signing-key line and the latest run brought up to date; the 2026-12-31 review moved to `docs/archive/`, with every review listed in `docs/archive/reviews.md`.

# V33. API: refuse schema mode, one lock per shop for web orders

**Needs:** none. **Files:** `apps/api/core/config.py`; `apps/api/core/tenant_context.py`; `apps/api/services/storefront_orders.py`; `apps/api/tests/unit/test_config_security.py`; `apps/api/tests/integration/test_storefront_orders.py`.

**Read first:** `tenant_transaction` in `tenant_context.py`; the validators in `config.py`; `place_order`. Test to copy: one refusal in `test_config_security.py`.

**Facts (2026-12-31):** `tenant_isolation_mode="schema"` sets only `search_path`, never `app.tenant_id`, and no per-shop schema is created, so RLS denies every shop query (fails closed, no leak). `place_order` takes an advisory lock per phone, so orders from different phones can pass `MAX_OPEN_PER_SHOP` together.

**Rules**
1. The API does not start unless `tenant_isolation_mode` is `rls`. Remove the schema branch.
2. The advisory lock in `place_order` is keyed by the shop, not the phone.

**Tests:** `schema` is refused at start; with 99 open orders, two at once from different phones give one order and one 429.

# V35. Mobile: button labels, tabs keep their state, offline and waiting sales

**Needs:** none. **Files:** `lib/navigation/app_router.dart`; the screens and widgets with an `IconButton`; `lib/data/sources/local/database/app_database.dart`; `lib/core/bloc/orders/orders_bloc.dart`; both `.arb` files; `test/screens/`, `test/widgets/` (all in `shopper-mobile/`); both user manuals.

**Read first:** `MainNavigation` in `app_router.dart`; the unsynced count in `app_database.dart`; how `orders_bloc.dart` ends a sync. Test to copy: one in `test/screens/`.

**Facts (2026-12-31):** several of the 17 `IconButton`s have no tooltip. `MainNavigation` builds only the selected screen, so search text, filters and scroll are lost on a tab change. The only banner is for offline-only sign-in; waiting and refused sales show only in the daily sales register.

**Rules**
1. Every icon-only button has a tooltip in both languages.
2. A tab is built at its first visit and then kept. A tab that loads data when opened still shows new data after a sale or a sync.
3. The main screen says when the server cannot be reached and how many sales wait to be sent. Tapping it starts a sync. With nothing waiting and the server reachable, nothing shows.
4. An automatic sync stays quiet: no dialog or snackbar is added.

**Tests:** each icon button has a tooltip; search text survives a tab change; the count shows with a waiting sale and goes after sync; `flutter test`, `flutter analyze`.

**Done 2026-12-31:** tooltips on all 9 icon buttons; tabs built at first visit and kept; a bar shows waiting sales and an unreachable server. Mobile 262 passed, analyze clean. The server is known to be down from the phone's network or a failed sync only: with nothing waiting and the server down, nothing shows. Phone check not run.

# V37. Mobile: a sale with less typing and fewer taps

**Needs:** V35 (tabs keep their state). **Files:** `screens/home_screen.dart`, `navigation/app_router.dart`, `screens/checkout_screen.dart`, `screens/scan_screen.dart`, `screens/products_screen.dart`, `screens/login_screen.dart`, `widgets/quantity_pad.dart`, `widgets/buttons.dart`; both `.arb` files; `test/screens/`, `test/widgets/` (all in `shopper-mobile/`); both user manuals.

**Read first:** `MainNavigation` in `app_router.dart`; the build method of one screen at a time. Test to copy: `test/screens/checkout_change_test.dart`.

**Facts (2026-12-31, from reading the code):** the home "New sale" chip has no `onTap`. Checkout shows customer, discount, payment, notes, then "Place order" at the end of the scroll; "amount received" holds the total, not selected. Scan needs "Add" for each item and has no way to the cart; `_add` clears `_last`, so the same tag is read again at once. Product search keeps its text after an add and has no scan button. `quantity_pad.dart` does not select an existing quantity and has no quick weights. Login fields have no keyboard next/done; `ShopperInputField` has no parameter for it.

**Parts (do one at a time)**
1. "New sale" opens the Products tab of the same main screen.
2. Checkout: payment first, "Place order" always visible; customer and notes folded, opened by itself when credit or a buyer number needs it. "Amount received" is selected on focus, with buttons for the exact total, 500 and 1000 (a button below the total is not shown).
3. Scan: a found product or pack is added at once (a weighed one opens the pad); one with several variants still waits for a choice. The camera does not add the same code again until it has not been seen for 2 seconds (so `_add` no longer clears `_last` for a camera read); a typed code is always added. A button with the cart total opens the cart.
4. Products: search clears after an add from search; a scan button beside it.
5. Quantity pad: an existing quantity is selected; for weighed units, 250 g, 500 g and 1 kg buttons (quantity mode only).
6. Login: Enter goes to the next field and the last one signs in; a show-password button.

**Rules:** money stays in `core/money.dart`. Sale rules do not change: the same checks and dialogs run. New strings in both languages; check large Bangla text does not push "Place order" off.

**Tests:** one for each part; `flutter test`, `flutter analyze`.

**Done 2026-12-31:** Built as written; 274 mobile tests passed, analyze clean. In Scan, a product with packs is added at once when there is nothing to choose (scan the pack's own barcode for a pack). Litre and metre units have no weight buttons. Not checked on a phone.

# V36. Web: a list that is loading does not say it is empty

**Needs:** none. **Files:** `shared/components/shopper-data-grid.component.ts`; the pages that use `<app-shopper-data-grid` (`grep -rl ShopperDataGridComponent`); `en.json`, `bn.json`; the grid's spec (in `apps/shopper-web/src/`).

**Read first:** the grid component; how one list page loads. Test to copy: one component spec.

**Facts (2026-12-31):** the grid has no loading input, so it shows "Nothing to show yet" while the first answer is on the way. 17 pages use it.

**Rules**
1. The grid takes `loading`; while true it shows a loading line and no empty message.
2. Every page that uses the grid sets it, also when the request fails.

**Tests:** loading shows no empty message; an empty answer does; `ng test`, `ng build`, `npm run e2e`; 360 px in Bangla.

**Done 2026-12-31:** Built. The grid takes `loading` and shows a loading line; set on the customers collections grid, products, payments and admin tenants. The other grid pages already show their own loading branch in place of the grid, so they do not set it. 418 web unit and 126 e2e tests passed.

# V38. Web: less typing in the counter sale and forms

**Needs:** none. **Files:** `customers/customers-page.component.ts`, `invoices/invoice-form.component.ts` and `.html`, `expenses/expenses-page.component.ts`, `login/login-page.component.ts` (all in `apps/shopper-web/src/app/features/`); `apps/api/schemas/customer.py` and the customer create route; `en.json`, `bn.json`; both user manuals.

**Read first:** `saveCustomer` and the add form in `customers-page.component.ts`; the product and customer search in `invoice-form.component.ts`; `CustomerCreate` in `schemas/customer.py`. Test to copy: the spec beside each component.

**Facts (2026-12-31, from reading the code):** a new customer needs a typed code (web check and API). The counter sale can only pick an existing customer. A click on a product suggestion leaves focus on the button. Only the counter sale's search has `autofocus`.

**Rules**
1. A customer code is optional on `POST /customers`: when it is left out, the server gives the next `C` number (one above the highest code that is `C` and digits only; till customers have `T…` codes), safe against two creates at once. A typed code works as now. Make it optional in `CustomerCreate` only: `CustomerBase` is also the invoice's `customer_data` (`routers/invoices.py`), which keeps requiring a code.
2. The add-customer form starts with name, then phone.
3. In the counter sale a new customer can be added with name and phone, without losing the lines, and is then selected. It is created with `POST /customers`, beside the `app-picker`, not with `customer_data`.
4. After a suggestion is picked, focus returns to the product search.
5. The add-customer, expense (amount) and login (username) forms focus their first field when opened.

**Tests:** API: create without a code, two creates, a typed duplicate still refused. Web: unit specs for rules 3 to 5; `ng test`, `ng build`, e2e; check 360 px in Bangla. If the routes' schema changes, rerun `export_openapi.py`.

**Done 2026-12-31:** Built as written. `POST /customers` without a code gives the next `C` number under an advisory lock; `docs/openapi.json` regenerated. 1015 unit and 556 integration tests passed, 418 web unit and 126 e2e; the counter with the new-customer block checked at 360 px in Bangla. Not checked on a phone.

# V39. Tighter spacing in every form, web and mobile

**Needs:** V37, V38 (same screens). **Files:** `apps/shopper-web/src/styles.scss` and the components with a `<form>` or form card (`apps/shopper-web/src/app/`); `shopper-mobile/lib/core/design_system.dart`, `core/theme_provider.dart`, `widgets/buttons.dart` and the form screens.

**Read first:** `.field`, `.savebar` and `.notice` in `styles.scss`; the form in `expenses-page.component.ts`; `inputDecorationTheme` in `theme_provider.dart`. Before changing anything, take screenshots at 360 px and desktop (agent-browser) of the counter sale, product, customer, expense and settings forms.

**Facts (2026-12-31, from reading the code, not from screenshots):** web forms repeat their own classes, often card `p-6` or `p-8` with `gap-4`; `.field` has a 6 px gap. Mobile screens mostly leave 16 px between blocks, the input theme sets no dense padding, and `ShopperInputField` (`widgets/buttons.dart`) sets its own `contentPadding` (16 by 12), which the theme does not override.

**Rules**
1. One shared class each for a form card, a form grid and its actions row in `styles.scss`; every form uses them. No per-form spacing.
2. Web: card padding 16 px (12 px at 360 px), field gap 12 px, label to input 4 px.
3. Mobile: 12 px between fields, 8 px inside a group; dense inputs from the theme, once (remove the widget's own `contentPadding`).
4. Touch targets stay at least 44 px on web and 48 px on mobile. Text sizes do not shrink.
5. No sideways scroll or clipped text at 360 px in Bangla, nor with large Bangla text on mobile.

**Tests:** `ng test`, `ng build` (style budgets), `npm run e2e`, `npm run lint`, `flutter test`, `flutter analyze`; the same screenshots after, compared with those before.

**Done 2026-12-31:** Web: `.form-card`, `.form-grid`, `.form-row`, `.form-actions` in `styles.scss`, used by the forms; `.field` gap 4 px; 418 unit and 126 e2e passed, build and lint clean; before and after screenshots at 360 px (Bangla) and 1280 px, no sideways scroll. The two-column outer form of settings keeps its own classes. Mobile: one dense padding and 48 px minimum in the input theme, 12 px between blocks, fixed heights of the search bar, dropdown and date picker made minimums so large text is not clipped; 276 tests passed, analyze clean. Mobile screens were not viewed by eye or on a phone.

## V40. Access checks and throttles

**Needs:** none. **Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `apps/api/routers/{invoice_payments,receipts,customers,auth}.py`, `infra/openresty/`.

1. Branch staff can open another branch's papers by ID: `get_invoice_mushak_pdf` (`invoice_payments.py:265`) and the thermal, PDF and challan routes (`receipts.py`, `_read_sale`). Call `branch.check_access` as `list_payments` does.
2. `void_collection`, `edit_collection` (`customers.py:379`) check the branch only through an applied invoice. Check the collection's own branch.
3. `POST /password` (`auth.py:129`) has no guess limit. Use `services/login_limit` (`start`, `succeeded`) as login does.
4. `infra/openresty/lua/allow_domain.lua:78`: lookups for any subdomain share the certificate dictionary. Own `lua_shared_dict` and a limit for unknown names, in both gateway configs.

**Verify:** API unit and integration suites; the gateway starts with both configs.

## Do first: one error report can freeze the API

`services/error_reports.py` `_EMAIL` (~24) and `_FRAME` (~28) backtrack quadratically, `stack` may be 100,000 characters (`routers/error_reports.py` ~24), and `clean_stack` runs on the event loop. `_EMAIL` took 3.5 s at 20k characters (about 90 s at 100k); any signed-in staff member can send it. Cut each line short before any regex, lower `max_length`, bound the quantifiers; test that a 100k line is cleaned quickly.

**Done 2027-01-01:** Items 1, 3, 4, 5 fixed with tests (receipt and payment branch checks, login limit, gateway certificate limit). Item 2 (collections branch check) did not reproduce: those routes are manager and admin only.

## V41. Edited invoices, payments and customer codes

**Needs:** none. **Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `apps/api/routers/{invoices,customers}.py`, `services/voids.py`, `scripts/check_books.py`, `schemas/customer.py`.

1. `invoices.py:144`: replacing a walk-in invoice of 200,000 or more, or one whose buyer number was added later, is refused. Carry the old buyer fields into `_create_invoice` before `require_number`; keep them over empty customer values.
2. `invoices.py:710`: `replace_invoice` leaves `storefront_orders.invoice_id` on the cancelled invoice. Update it in the same transaction.
3. `invoices.py:685`: `_BUYER` leaves out `buyer_address_bn`.
4. `customers.py:428`: editing a partly applied collection settles the full new amount. Settle the smaller of the old applied amount and the new amount.
5. `voids.py:199`: editing a payment into a deactivated bank account moves it to the default one. Keep the account, or refuse with a clear message.
6. `check_books.py` does not compare input VAT (`1300`) with receipts and debit notes. Add it.
7. `customers.py:96`: a code of spaces is stored empty; one very long `C<digits>` code makes later automatic codes too long. Strip before the length check; ignore implausible numbers in `_next_code`.

**Verify:** API unit and integration suites, including `test_check_books.py`.

**Done 2027-01-01:** All items fixed with tests: a replaced invoice keeps its buyer and its storefront order; editing a collection applies no more than before; money can be moved out of a closed bank account's old entry; `check_books.py` compares input VAT; customer codes are trimmed and limited.

## V42. Platform billing

**Needs:** none. **Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `apps/api/routers/platform_billing.py`.

1. Line 292: cancelling a shop's only payment leaves it active with no expiry, so it is never suspended. After a lapse, cancelling sets paid-until to the payment date. Restore the previous expiry, and the previous status when no payment remains.
2. Line 127: a longer trial for a `past_due` shop does not stop suspension. A never-paid shop with a future or empty trial end goes back to `trialing`.
3. Line 188: a reused `request_id` with another amount or months returns 200. Return 409.

**Verify:** API unit and integration suites.

**Done 2027-01-01:** All three fixed with tests. Migration 083 keeps the status a payment changed, so cancelling the last payment gives it back; the paid date is worked out again from the payments left. Payments made before 083 give no status back.

## V43. Till: selling and scanning

**Needs:** none. **Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `shopper-mobile/lib/`: `domain/entities/product.dart`, `screens/{scan_screen,cart_screen,checkout_screen}.dart`, `data/repositories/cart_repository_impl.dart`.

1. `product.dart:226,288`: checkout refuses a product with a reorder level and stock 0, or with negative stock. Sale validation checks only what the sale needs, not catalog fields.
2. `scan_screen.dart:157`: the camera adds items while the cart or checkout is on top. Ignore detections when the route is not current.
3. `scan_screen.dart:165`: a second USB scan goes into the weighed-item quantity pad as kilograms. Guard `_lookUp` with `_busy`; cap the pad quantity.
4. `scan_screen.dart:164`: after a not-found or variant code the field keeps the text and loses focus. Clear and refocus after every lookup.
5. `scan_screen.dart:118`: "added" shows before the add succeeds.
6. `cart_screen.dart:119`: one failed cart action leaves the tab on an error page. Keep the cart and show a snackbar.
7. `cart_repository_impl.dart:175`: two quick taps can count once. Read and write in one transaction.
8. `checkout_screen.dart:252`: the customer header toggle does nothing while the section is forced open. Disable it.

**Verify:** `flutter test`, `flutter analyze`.

**Done 2027-01-01:** All eight reproduced and fixed with tests (mobile 286 passed, analyze clean). Sale checks no longer run the product's catalog rules; a lookup already running drops the next code; a failed cart change shows a message and the cart stays. Camera behaviour was tested through the widget only, not on a phone (X7).

# V44. Till: logout, sync and screens

**Needs:** V43. **Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `shopper-mobile/lib/`, `shopper-mobile/android/`.

1. `product_repository_impl.dart:94`: a catalog download finishing after logout writes the old shop's products, customers and cursor for the next shop. Capture the tenant before the request and discard on change; clear the cursor at logout.
2. `order.dart:165`: `Order.props` lacks `isSynced` and `serverInvoiceId`, so sent sales stay "waiting".
3. `orders_bloc.dart:323`: the unreachable banner stays after the connection returns. Also the open item: server down with nothing to send shows no banner.
4. `app_router.dart:313`: tapping the sync banner gives no feedback outside Sales.
5. `app_database.dart:566`: a delta sync never removes deleted customers (needs `/pos/sync` to send their ids).
6. `orders_bloc.dart:229`: `hasReachedMax` counts unsent orders.
7. `inventory_summary_screen.dart:24`, `business_analytics_screen.dart:28`: totals cover only the last product search or category. `inventory_summary_screen.dart:67`: "value at cost" shows sale value (no cost synced): hide or relabel.
8. `data_display.dart:49`: the search clear button leaves the list filtered.
9. `inventory_screen.dart:203,280`: success shown before the adjustment saves and a failure drops the list; low stock uses a fixed 5, not the reorder level.
10. `daily_sales_register_screen.dart:158`: rows show time without date. `settings_screen.dart:242`: shows 2.0.0; use `kAppVersion`. `home_screen.dart:75`: "today" goes stale.
11. `error_reporter.dart:19`: unsent crash reports go out under the next shop.
12. `android/gradlew*`: committed though ignored, not executable, no distribution checksum.

**Verify:** `flutter test`, `flutter analyze`.

**Done 2027-01-01:** Items 1-4 and 7-12 fixed (mobile 301 passed, analyze clean; against the old code the 7-9 screen tests fail and the bloc test does not compile; 12 is checked with `git check-ignore`, and `./gradlew --version` in an empty Gradle home accepted the checksum). Dropped, do not reproduce: 5 (the API cannot delete a customer, only a whole shop) and 6 (the sales register never filters, so unsent sales are listed). Cost is not synced to the till, so the value-at-cost, cost-of-sales and turnover tiles stay hidden. A crash report kept for another shop is dropped. `gradlew` is now executable in the index. Not tried on a phone (X7); no APK was built with the new checksum.

## V51. Till: faults left after V43 and V44

**Needs:** V44. **Source:** the 2027-01-01 code review of commit `f5cf9a7`, from reading the code only, not verified. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `shopper-mobile/lib/`.

1. `data/repositories/product_repository_impl.dart:96`, `data/sources/remote/api_client.dart:329`: the shop session is checked once, before several awaited writes, so a logout during saving can leave the old shop's data and cursor. Check again before each write, or make logout wait.
2. `core/bloc/products/products_bloc.dart:298`: a stock adjustment refused with a code other than 403 fails silently after "recorded, syncing". Keep the list and tell the user.
3. `navigation/app_router.dart:213`: a banner tap during a sync that ends in "sign-in needed" shows nothing, and a later automatic sync shows "complete". Handle that state and reset the flag.
4. `screens/scan_screen.dart:132`: the Add button runs outside `_busy`, so a scan arriving meanwhile can be cleared or reported with the other add's result.
5. `core/error/error_reporter.dart:59`: reports saved before sign-in, or before V44, have no shop and are dropped. Send them; drop only another shop's.
6. `widgets/all_products.dart:44`: a loading or failed product search still shows on the summary and analytics screens.
7. `core/bloc/orders/orders_bloc.dart:356`: the unreachable banner and its timer survive logout.
8. `core/bloc/orders/orders_bloc.dart:197`: pings can overlap if the interval is shorter than the ping timeout.

**Verify:** `flutter test`, `flutter analyze`.

**Done 2027-01-01:** All 8 items reproduced with a failing test and are fixed (mobile 311 passed, analyze clean; not on the phone). Item 2: the server's 4xx refusal is shown on the home screen and the change is still retried; the product list was already kept. Item 3: the sign-in message already showed; only the later "complete" did not belong. Item 8 was worse than written: pings piled up while one was slow.

## V45. Web: retries and lost responses

**Needs:** V41. **Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `apps/shopper-web/src/app/`; `apps/api` invoice create schema and route.

1. `invoices/invoice-money.component.ts:113`, entry-actions, staff-pay, the accounting transfer, opening-due, customer collections (`customers-page.component.ts:771`): the same `request_id` is kept after the values change, so the retry is refused or the old record is reported as saved. New id when values change, and reload.
2. `invoices/invoice-form.component.ts:388`: create sends no `request_id`; a retry makes a second draft. Add it to `InvoiceCreate` and send it (old clients still work).
3. `shop/shop-page.component.ts:217`: `crypto.randomUUID()` fails on plain http (use `newRequestId()`); a changed name, phone or address is deduplicated to the first order (reset the id).

**Verify:** API suites, `ng test`, `ng build`, `npm run e2e`.

**Done 2027-01-01:** All items reproduced with failing tests and are fixed. New invoices carry `request_id` (migration 084 `invoice_create_request_id`, release it with the API). API unit 1018, integration 574, web 454 unit and 126 e2e passed.

## V46. Web: stale forms, panels and responses

**Needs:** none. **Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `apps/shopper-web/src/app/features/` and `app.component.*`, `shared/components/`.

1. `products/products-page.component.html:130`: switching the edit form from A to B saves A's values to B. Recreate the editor per id.
2. `procurement/procurement-page.component.ts:417`: editing a draft order loses the pack and can change the total. `:431`: a late lookup sets another order's products; `balance_due` has no currency format.
3. `products/product-edit.component.ts:115`: deleting another category can clear the product's own.
4. `expenses/expense-templates.component.ts:156`: typed amounts revert after another row is recorded. `:58` and expenses page: a switched-off category shows blank.
5. `admin/admin-billing.component.ts:126`: shop A's plan can show and save under shop B.
6. `staff/staff-pay.component.ts:120`: old month's rows stay payable while the new month loads. `staff-page`: `:158` pay list not reloaded; `:293` clearing the full name reports success and keeps it.
7. `invoices/invoices-page.component.ts:465`: replace, create, payment, advance and return panels stack. One active-panel state.
8. `shared/components/entry-actions.component.ts:151`: clearing a number does nothing, silently.
9. `invoices/invoice-form.component.ts:375`: an unadded new-customer name makes a walk-in bill. Block or add first.
10. `app.component.html:57`: change-password panel stays after logout.
11. `customers-page` `:481`, `suppliers-page` `:234`: Add during edit just closes.
12. `inventory/stock-count-page.component.ts:234`: counts typed during a save vanish. `inventory-page`: `:198` expiry panel stale; `:419` a pack cost becomes a piece cost.
13. `procurement/receive-form.component.ts:100`: cancel during a save leaves the list stale. `orders-page:136`: one busy flag for all orders.
14. No stale-response guard: `settings/change-log` `:154`, `shop-page` `:184` (also keeps the old error), orders page filters.

**Verify:** `ng test`, `ng build`, `npm run e2e`.

**Done 2027-01-01:** All 14 items reproduced (their tests fail without the fix) and are fixed. Web 454 unit and 126 e2e passed, build and lint clean.

# V47. Web: public shop, labels and small faults

**Needs:** V46. **Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `apps/shopper-web/src/`.

1. `app.component.ts:31`: `/shop` shows the staff header and footer.
2. Change history: labels missing for delivery, VAT-inclusive, order and terms fields; raw values with underscores; hardcoded `/api/v1` (`change-log.component.ts:142`).
3. `reports/activity-reports.component.ts`: a failed export replaces the report; "products" view does nothing with a filter set.
4. `reports/books.component.ts`: a failed bank load is never retried; transfers show account codes.
5. Bangla dates and money in transfers, template due date and orders page.
6. `list-controls` eats a space while typing; `price-suggestion` keeps a typed price after product or cost changes.
7. `products/catalog-page.component.ts:143`: empty VAT imports at 0%, not the shop default.
8. `onboarding/register-page`: form stays usable after "pending approval".
9. `core/http/shopper-admin.interceptor.ts:18`: guard `sessionStorage`. `core/i18n/locale.service.ts:45`: comment moved from its method.
10. Smaller: bank-account load error swallowed and its POST has no `request_id`; branch edit of A closes B's form; admin-errors failed finish says "load failed"; expense-category add has no busy guard and clearing `name_bn` keeps it.

**Verify:** `ng test`, `ng build`, `npm run e2e`.

**Done 2027-01-01:** Fixed with tests that failed first (the change-history address was already right). Dropped: the bank account POST `request_id` (the API already refuses a duplicate name with 409). `ng test` 472 passed, build clean, e2e 125 of 126 in the full run; the one (`csp.spec.ts` `/invoices`) passed alone.


# V48. Date of reversals when a record is edited

**Needs:** none (D54). **Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `services/voids.py` (`reverse_journal`), callers in `routers/{invoice_payments,accounts,inventory,invoices,procurement}.py`.

**Fact:** the replacement entry keeps the original date; the reversal of the old one is dated today. A 1,000 payment of last month corrected to 900 shows 1,900 last month and -1,000 today; a replaced invoice counts output VAT twice in the old month.

**Decided (D54):** date the reversal as the old entry (`reverse_journal` takes the original `entry_date`, not `shop_today()`). Check first which callers are edits and which are voids or cancellations: D54 is about edits. Make sure every such edit writes the audit log with old and new values and the reason (`note_reason`), and test it; the reversal's ledger rows keep their real `created_at`.

**Done 2027-01-01:** Reproduced with failing tests, then fixed in `services/voids.py` (`edit`) and `replace_invoice`. The audit log already held old and new values and the reason; tests now check it. Cancels stay dated today.

# V49: Editing stock-ins and write-offs

**Needs:** -

**Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `apps/api/routers/inventory.py`, `apps/api/tests/integration/`.

1. Editing a write-off, even only its note, can change the loss and lose batch and expiry (~468): `_undo_change` puts the goods back as a new layer, then FEFO takes another. Restore into the original layers, or leave stock alone when only note or reason changes.
2. Editing a paid stock-in can move the payment to the default bank (~524): `voids.old_money(..., 'credit')` may pick the STOCK_LOSS line, and a deactivated bank reads as none. Look only at money-account lines and keep the original account.
3. Editing a delivery entered in packs changes the amount paid and drops pack details (~523): it is recomputed from the rounded piece price. Keep pack quantity and pack cost through the edit (`services/packs.py`).

**Verify:** API unit and integration tests; `scripts/check_books.py` passes after each edit.

**Done 2027-01-01:** Reproduced with failing tests, then fixed in `routers/inventory.py` and migration 085 (`keep_cost_layers`). A note-only edit of a write-off leaves stock, layers and loss alone; a paid stock-in keeps its account and, at an unchanged cost, its money. Stock transactions store no pack columns, so there are no pack details to keep. Tests: `test_stock_edits.py`, `test_migration_085.py`; unit 1021 passed, integration 580 passed, ruff clean. Left open: changing a write-off's quantity still restores the goods as a new layer without batch or expiry (`tasks.md`).

# V50: Marketplace search, activity reports and CI paths

**Needs:** -

**Source:** the 2026-12-31 review, from reading the code only. Confirm each item with a failing test before changing it; drop an item that does not reproduce and say so. Line numbers are approximate.

**Files:** `apps/api/routers/marketplace.py`, `apps/api/routers/activity_reports.py`, `.github/workflows/audit.yml`, `.env.example`.

1. Public product search fails with 503 when own-database pools are all busy (marketplace.py ~104): `ask()` does not catch the HTTPException from `get_tenant_pool`. Skip that shop.
2. Only the first 20 own-database shops by subdomain are searched (~109). Search all with bounded concurrency, or say results are partial and log it.
3. Purchases report "not received" counts draft orders and ignores the branch filter (activity_reports.py ~98). Drop drafts; label it shop-wide or hide it for a branch.
4. Expenses by method shows salaries under a blank method (~137). Keep the payment method.
5. `audit.yml` path filters miss `apps/api/requirements.lock` (lines 8 and 16).
6. `.env.example` ~63 still says Render creates `REDIS_URL`; `render.yaml` has no Redis.

**Verify:** API unit and integration tests.

**Done 2027-01-01:** all six reproduced and fixed; see the Tracker row. Tests: `test_marketplace_search.py`, `test_activity_reports.py`.

## V52. Finish the stock-date, write-off and privacy fixes

**Needs:** none. Written 2027-01-02, while another session was still working on these: check `git status` first and skip what is already done. Do not start while that session is busy.

**Read first:** `git diff` of the files below; `apps/api/tests/integration/test_movement_dates.py`.

**Facts:** in the tree, uncommitted: movements of a sale are dated like the sale (`services/stock.py` `at`); migration 086 (`layers_taken`) puts a changed write-off back in its batches; the privacy text has the online-order lines (version 2027-01-02, approved by the owner); the sales report hint explains a cross-period cancel.

**Do**
1. Docs for 086: `AGENTS.md` (086 used, next free 087), `docs/DEPLOY.md` (apply before the new API, which reads `layers_taken`). Any other doc the three fixes make out of date.
2. `tasks.md`: remove the fixed items (movement dates, sales report after a cancel, write-off batch, privacy text) once their tests pass.
3. Leave movements saved before the fix, and write-offs made before 086 (no record of their layers): no data fix. Ask the owner if one is wanted before writing any.

**Verify:** full API unit and integration, ruff, web `ng test`, lint, `ng build`, `npm run e2e`. Update the Baselines line in `rules.md`, and the counts in `AGENTS.md` and `tasks.md`.

**Done 2027-01-02:** docs and `tasks.md` updated; API unit 1022, integration 583, web 472 unit and 126 e2e, build, ruff and lint pass.

## V53. Shop downloads its own data

**Area:** API, web. **Decision:** D55.

**Why:** requirements (data portability): the tenant can export its data. Today only `GET /v1/admin/tenants/{id}/export` exists, for the platform admin.
**Rules:** `GET /v1/tenant/settings/data-export`, `AdminDep`. A ZIP with one CSV per table of `TENANT_EXPORT_TABLES` plus the shop settings, read through the shop's own context (RLS, own-database shops included). No password hashes, tokens or gateway secrets. Cells that a spreadsheet would run as a formula are made text. Written to a spooled file, not held in memory. Each download is in the audit log, written in its own short transaction after the reading.
**Tests:** another shop's rows are absent; no secret column; a manager gets 403; the audit row exists; web button.

**Verify:** as in `rules.md` for each area touched.

**Done 2027-01-02:** the admin downloads a ZIP of every table and the receipt photos; each download is in the change log.

## V54. Due reminder by WhatsApp or SMS

**Area:** Web. **Decision:** D55.

**Why:** a shop collects dues by phone; nothing helps it today.
**Rules:** on the dues report and the customer page, a WhatsApp and an SMS link for a customer with a due and a usable mobile number (`01XXXXXXXXX`, `+880`, `880`). The text (shop name, customer, amount, language of the screen) is only pre-filled: staff send it. No message is sent or stored by Shopper.
**Tests:** number forms, Bangla text, no link without a number or a due.

**Verify:** as in `rules.md` for each area touched.

**Done 2027-01-02:** a ready message opens from the customer page and the dues report; staff send it.

## V55. Warranty on invoice and receipt

**Area:** Database, API, till. **Decision:** D55.

**Why:** `products.warranty_months` is stored and never printed.
**Rules:** the months are copied to the sale line when it is saved, so a later product change does not alter an old bill. Printed under the line on the invoice PDF, the receipt and the till's receipt: months and last day, counted from the sale date. Nothing for 0 or empty. The till gets the months by `/pos/sync` (new `catalog_since` name).
**Tests:** static migration test; old bill unchanged after a product edit; PDF and till receipt text in both languages; offline till sale.

**Verify:** as in `rules.md` for each area touched.

**Done 2027-01-02:** the months are kept on the sale line (migration 087) and shown with the end date.

## V56. Hold a sale on the till

**Area:** Till. **Decision:** D55.

**Rules:** "Hold" on the cart sets the cart aside with its customer, discount and an optional note; a list brings one back or deletes it (asks first). Kept on the phone only, per shop, branch and user; survives a restart. Takes no stock. Bringing one back re-reads prices and stock from the phone's product list and says so if a price changed; a non-empty cart is held first, never lost. Logout keeps the rule for carts that exists now.
**Tests:** hold, restore, delete, restart, changed price, product gone.

**Verify:** as in `rules.md` for each area touched.

**Done 2027-01-02:** several sales can be held on the phone, with a note; logging out deletes them.

## V57. Bangla QR with the bill amount

**Area:** Database, API, web, till. **Decision:** D55.

**Rules:** D56. Setting: the text inside the shop's Bangla QR (EMVCo merchant-presented). The API checks its CRC, currency 050 and country BD. Shown with the amount (tag 54), point of initiation 12 and a new CRC on the till's checkout and the web invoice's payment box. Payment stays confirmed by staff. Not checked with a real bank app: goes to X4.
**Tests:** one value table for API, web and till: CRC, amount, existing tag 54 replaced, a bad text refused.

**Verify:** as in `rules.md` for each area touched.

**Done 2027-01-02:** the shop QR with the amount on the till and the payment box (migration 088); real bank app check is in X4.

## V58. Quotations

**Area:** Database, API, web. **Decision:** D55.

**Rules:** own tables, number `QT-`, valid for a number of days set by the shop (default 7). Takes no stock, posts nothing to the ledger, in no sales or VAT figure. PDF with the shop header, marked as a quotation and not a VAT invoice. "Make invoice" creates a draft sale once, at the quoted prices, through the normal invoice code; an expired one warns. Same roles as invoices.
**Tests:** totals equal `line_money`; convert twice gives one invoice; books and VAT unchanged; RLS; role matrix; 360 px Bangla.

**Verify:** as in `rules.md` for each area touched.

**Done 2027-01-02:** own tables and `QT-` numbers, PDF, one draft invoice at the quoted prices (migration 089).

## V59. Mushak 6.6, VAT deducted at source

**Area:** Database, API, web. **Decision:** D55.

**Rules:** the shop as the party that deducts: from a supplier payment or purchase, a 6.6 certificate with its own yearly number, and a register for a period. The form's particulars come from the current NBR form, checked before coding. Only for a VAT-registered shop. Marked as waiting for the consultant (V3) until confirmed.
**Tests:** numbering, totals, register, PDF in Bangla, cancelled payment.

**Verify:** as in `rules.md` for each area touched.

**Done 2027-01-02:** VAT deducted from a supplier as its own payment kind, 6.6 certificate and register (migration 090); the form waits for V3. API unit 1092, `test_vat_deductions`, `test_check_books`, `test_ledger_purchases` and the role matrix (119) pass; web unit 494, `layout.spec.ts` 97 and `csp.spec.ts` 34 pass.

## V60. IMEI and serial numbers

**Area:** Database, API, web, till. **Decision:** D55.

**Rules:** a product can be marked "has serial numbers". Numbers are entered at stock-in or receiving, chosen at the sale, freed by a return or cancel, and found by search with their history (supplier, bill, customer, warranty end). One number is in stock once per shop. A product that is not marked behaves as today. An old till's sale without numbers is accepted and listed as "number missing".
**Tests:** buy, sell, return, cancel, edit, transfer, write-off, two sales of one number at once.

**Verify:** as in `rules.md` for each area touched.

**Done 2027-01-02:** Numbers entered at stock-in, chosen at the sale, found with their history, on web and till (migration 091); a till sale without numbers is listed until filled in. API unit 1097, `test_serials` (7) and the role matrix (127) pass; web unit 510, `layout.spec.ts` and `csp.spec.ts` 135 pass; mobile 336 pass.
