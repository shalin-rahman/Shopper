# Shopper: notes for every coding agent

Read this first. It is short on purpose. Claude, Cursor, Codex, Copilot and Gemini all use it.

## What this is
Multi-tenant ERP and POS for Bangladeshi shops. FastAPI + asyncpg + PostgreSQL RLS (`apps/api`), Angular 17 web (`apps/shopper-web`), Flutter POS (`shopper-mobile`), SQL migrations (`database/migrations`), OpenResty (`infra/openresty`), Render and Neon (`render.yaml`, `infra/render`). Requirements: `docs/ShopperRequirements.md` (authoritative), traced in `.specify/specs/shopper-platform/spec.md`.

## Where the work is
- **Plan for all remaining work:** `docs/superpowers/plans/2026-11-13-master-plan.md`. Take the first `todo` row in its Tracker whose Needs are done, and read only that session's section and the rules it names. Sessions are written step by step: follow them exactly, and set the row to `blocked` if the tree does not match a step. Sessions S1 to V17 and R1 to R8 (complete business operations) use the plan's contract form: read its "Stages S to V" rules first. Emulator checks for I2–I4 have not run.
- `tasks.md` holds the status of each requirement and the open items: remove an item when it is done. Its history is in `docs/archive/`. Finished sessions of the plan are in `docs/superpowers/plans/2026-11-13-master-plan-done.md`: search it by session ID, do not read it whole. `docs/archive/` holds older plans, reviews and task lists: history only.
- **Read little.** Search first (`grep -n`), then read only the function you need. Never print a whole file over about 300 lines, nor long test or build output: take the end of it. Read one example test, not several. A plan session's **Read first** line names both.

## Commands
- API: `cd apps/api && python -m pytest -q` (recorded 2026-12-26: 752 passed without `tests/integration`).
- API integration (scratch DB `shopper_verify` only): `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL`, `DATABASE_URL` (member of shopper_app, NOBYPASSRLS), `JWT_SECRET_KEY` (32+ chars), then `python -m pytest tests/integration -q` (recorded 2026-12-26: 347 passed, 0 skipped).
- Web: `cd apps/shopper-web && npx ng test --watch=false --browsers=ChromeHeadlessCI && npx ng build`, then `npm run e2e` (recorded 2026-12-26: 294 unit tests, 68 e2e passed).
- Mobile: `cd shopper-mobile && flutter test && flutter analyze` (Flutter 3.41.5, as pinned in CI; recorded 2026-12-26: 162 passed, analyze clean). Signed APK: `shopper-mobile/README.md`, "Release build"; agents never make, read or store the real signing key (the plan's V7).
- Backups: `docker build -t shopper-backup infra/backup && bash infra/backup/test.sh shopper-backup` (own throwaway servers, about 1 minute; CI job `backup-restore`).

## Rules that broke things before
- Never use the `shopper`, `ShoppersDB` or any Neon database. Only the scratch DB `shopper_verify`. The Render deployment keeps its data on Neon; agents and tests never connect to it.
- Migrations: `002`–`035` are all present (including `034_invoice_branch.sql`); `036` is `tenant_deletions`, `037` is `ledger_and_account_fixes`, `038` is `shop_profile`, `039` is `product_variants`, `040` is `batch_expiry`; `041` is `invoice_rounding`, `042` is `staff_sessions`, `043` is `invoice_money`, `044` is `migrate_role_grants`, `045` is `product_manufacturer`; `046` is `stock_request_id`, `047` is `party_tax`, `048` is `money_request_id`, `049` is `ledger_posting`, `050` is `money_methods`, `051` is `opening_balances`, `052` is `party_credit`, `053` is `product_packs`, `054` is `rounding`, `055` is `rounding_in_sales`, `056` is `party_details`; the next free number is `057`. New ones: one `BEGIN; ... COMMIT;`, safe to rerun (12 old ones up to `023` are not), plus a static test `tests/unit/test_migration_0NN.py`.
- Lock all product rows a request will touch (`services.stock.lock_products`) once, before `lock_levels` and before the first audited insert. An invoice or purchase order is locked before its customer or supplier, and those before products. A tenant-row lock before an audit insert must be `FOR NO KEY UPDATE` (the audit trigger takes an advisory lock).
- Write `ledger_entries` only through `services/ledger.py` (a unit test checks this), last in the transaction: after products and stock levels. A test shop needs `provision_system_accounts`, or every sale is refused. Migrations 049 to 051 and their API are released together, with the old API stopped (`docs/DEPLOY.md`); a push to `dev` can deploy to Render.
- An opening due is an invoice or purchase order with `is_opening`: leave it out of every sales, purchase, VAT and Mushak query, but not out of what is owed. Read what is owed through `services/party.py`.
- `scripts/check_books.py` compares the books with their sources. A change that posts from a new kind of record adds that record there, and its event to `KINDS` in `tests/integration/test_check_books.py`. Never widen its allowance to make a run pass.
- A route that takes a quantity calls `require_qty` (`services/units.py`): 3 decimals for weighed units (English and Bangla names), whole numbers for others. A sale line costs `line_money(qty, price, decimals)`, with the decimals from the shop's settings (a till order: from the order); the bill's rounding goes to `invoices.rounding` and, in the books, stays inside sales income (`4000`). The value table for API, web and till is `apps/api/tests/unit/line_money.json`.
- Stock, cost layers and returns are in the product's own unit only. A purchase or sale line given in packs goes through `services/packs.py`; the money comes from the pack price, not from the rounded piece price. The till does the same in `lib/core/money.dart`: never work out money there with plain doubles.
- asyncpg has no JSONB codec: parse JSONB text with `json.loads`, write with `json.dumps(...)` and `::jsonb`.
- The API refuses to start without a real `JWT_SECRET_KEY` (32+ chars) unless `TESTING`, nor without `SUPERUSER_USERNAME` and `SUPERUSER_PASSWORD_HASH` (tests get theirs from `tests/conftest.py`). bcrypt stays `<5` (passlib 1.7.4).
- Tenant comes from the Host (`<tenant>.<PLATFORM_ROOT_DOMAIN>`); `X-Shopper-Tenant` and localhost work only with `ALLOW_TENANT_OVERRIDE=true` (dev).
- Storefront and gateway links go through `apps/api/core/storefront_url.py`.
- Web: strings in both `en.json` and `bn.json`; use `--shopper-*` tokens and shared classes in `src/styles.scss`; component styles under 4 kB (build fails) and ideally 2 kB; check pages at 360 px in Bangla.
- Text files are stored LF (`.gitattributes`). Do not rewrite whole files for line endings.
- Update the docs a change makes out of date, in the same session: `README.md`, `docs/README.landing.md`, `docs/DEPLOY.md`, `docs/ARCHITECTURE_MAP.md`, `docs/ShopperRequirements.md` section 11, `spec.md`, `tasks.md`. Edit only the lines that changed.
- Commit only when the user asks.
- The project is MIT licensed (`LICENSE`). `docs/README.landing.md` is the draft landing page for `README.md`; it is merged only in a `README.md` session.

## After a change
Add or update a test. If you add an env var, update `.env.example` and `docs/DEPLOY.md`. If routes change after session E4, rerun `python apps/api/scripts/export_openapi.py`.
