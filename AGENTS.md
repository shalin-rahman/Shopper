# Shopper: notes for every coding agent

Read this first. It is short on purpose. Claude, Cursor, Codex, Copilot and Gemini all use it.

## What this is
Multi-tenant ERP and POS for Bangladeshi shops. FastAPI + asyncpg + PostgreSQL RLS (`apps/api`), Angular 21 web (`apps/shopper-web`), Flutter POS (`shopper-mobile`), SQL migrations (`database/migrations`), OpenResty (`infra/openresty`), Render and Neon (`render.yaml`, `infra/render`). Requirements: `docs/ShopperRequirements.md` (authoritative), traced in `.specify/specs/shopper-platform/spec.md`.

## Where the work is
- **Agent notes:** `docs/agent-notes.md`: how the owner works, testing in Docker, traps in the code. Read it before running tests or containers.
- **Plan for all remaining work:** `docs/superpowers/plans/2026-11-13-master-plan.md` (tracker). Take the first `todo` row whose Needs are done; read `rules.md` beside it and that session's file in `sessions/`, nothing else of the plan. Follow the session exactly, and set the row to `blocked` if the tree does not match it. Phone checks (the plan's X7): only camera scan, printer and TalkBack are left.
- `tasks.md` holds the status of each requirement and the open items: remove an item when it is done. Its history is in `docs/archive/`. Finished sessions of the plan are in `docs/superpowers/plans/2026-11-13-master-plan-done.md`: search it by session ID, do not read it whole. `docs/archive/` holds older plans, reviews and task lists: history only.
- **Read little.** Search first (`grep -n`), then read only the function you need. Never print a whole file over about 300 lines, nor long test or build output: take the end of it. Read one example test, not several. A plan session's **Read first** line names both.

## Commands
- API: `cd apps/api && python -m pytest -q` (recorded 2027-01-02: 1099 passed in `tests/unit`).
- API integration (scratch DB `shopper_verify` only): `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL`, `DATABASE_URL` (member of shopper_app, NOBYPASSRLS), `JWT_SECRET_KEY` (32+ chars), then `python -m pytest tests/integration -q` (recorded 2027-01-02: 622 passed, 0 skipped).
- Web: `cd apps/shopper-web && npx ng test --watch=false --browsers=ChromeHeadlessCI && npx ng build`, then `npm run e2e` (recorded 2027-01-02: 512 unit tests, 140 e2e passed).
- Lint (CI runs both): `cd apps/api && pip install -r requirements-dev.txt && ruff check .`; `cd apps/shopper-web && npm run lint`.
- Mobile: `cd shopper-mobile && flutter test && flutter analyze` (Flutter 3.41.5, as pinned in CI; recorded 2027-01-02: 346 passed, analyze clean). Signed APK: `shopper-mobile/README.md`, "Release build"; agents never make, read or store the real signing key (the plan's V7).
- Backups: `docker build -t shopper-backup infra/backup && bash infra/backup/test.sh shopper-backup` (own throwaway servers, about 1 minute; CI job `backup-restore`).

## Rules that broke things before
- Never use the `shopper`, `ShoppersDB` or any Neon database. Only the scratch DB `shopper_verify`. The Render deployment keeps its data on Neon; agents and tests never connect to it.
- Migrations: `002` to `091` are used (`091` is serial numbers); the next free number is `092`. New ones: one `BEGIN; ... COMMIT;`, safe to rerun (12 old ones up to `023` are not), plus a static test `tests/unit/test_migration_0NN.py`.
- Lock all product rows a request will touch (`services.stock.lock_products`) once, before `lock_levels` and before the first audited insert. An invoice or purchase order is locked before its customer or supplier, and those before products. A tenant-row lock before an audit insert must be `FOR NO KEY UPDATE` (the audit trigger takes an advisory lock).
- Write `ledger_entries` only through `services/ledger.py` (a unit test checks this), last in the transaction: after products and stock levels. A test shop needs `provision_system_accounts`, or every sale is refused. Migrations 049 to 051 and their API are released together, with the old API stopped (`docs/DEPLOY.md`); a push to `dev` can deploy to Render.
- An opening due is an invoice or purchase order with `is_opening`: leave it out of every sales, purchase, VAT and Mushak query, but not out of what is owed. Read what is owed through `services/party.py`.
- `scripts/check_books.py` compares the books with their sources. A change that posts from a new kind of record adds that record there, and its event to `KINDS` in `tests/integration/test_check_books.py`. Never widen its allowance to make a run pass.
- A route that takes a quantity calls `require_qty` (`services/units.py`): 3 decimals for weighed units (English and Bangla names), whole numbers for others. A sale line costs `line_money(qty, price, decimals)`, with the decimals from the shop's settings (a till order: from the order); the bill's rounding goes to `invoices.rounding` and, in the books, stays inside sales income (`4000`). The value table for API, web and till is `apps/api/tests/unit/line_money.json`.
- Stock, cost layers and returns are in the product's own unit only. A purchase or sale line given in packs goes through `services/packs.py`; the money comes from the pack price, not from the rounded piece price. The till does the same in `lib/core/money.dart`: never work out money there with plain doubles.
- A route that moves stock of a product with `has_serials` moves its numbers too, through `services/serials.py`. A till sale may come without numbers (`invoice_lines.serials_missing`); never refuse it for that.
- asyncpg has no JSONB codec: parse JSONB text with `json.loads`, write with `json.dumps(...)` and `::jsonb`.
- The API refuses to start without a real `JWT_SECRET_KEY` (32+ chars) unless `TESTING`, nor without `SUPERUSER_USERNAME` and `SUPERUSER_PASSWORD_HASH` (tests get theirs from `tests/conftest.py`). bcrypt stays `<5` (passlib 1.7.4).
- Tenant comes from the Host (`<tenant>.<PLATFORM_ROOT_DOMAIN>`); `X-Shopper-Tenant` and localhost work only with `ALLOW_TENANT_OVERRIDE=true` (dev).
- Storefront and gateway links go through `apps/api/core/storefront_url.py`.
- Web: strings in both `en.json` and `bn.json`; use `--shopper-*` tokens and shared classes in `src/styles.scss`; component styles under 4 kB (build fails) and ideally 2 kB; check pages at 360 px in Bangla.
- Text files are stored LF (`.gitattributes`). Do not rewrite whole files for line endings.
- Update the docs a change makes out of date, in the same session: `README.md`, `docs/README.landing.md`, `docs/DEPLOY.md`, `docs/ARCHITECTURE_MAP.md`, `docs/ShopperRequirements.md` section 11, `spec.md`, `tasks.md`, `docs/USER_MANUAL.md` with `docs/USER_MANUAL.bn.md` (screens or steps), `docs/RELEASE.md` (release steps). Edit only the lines that changed.
- Commit only when the user asks.
- The project is MIT licensed (`LICENSE`). `docs/README.landing.md` is the draft landing page for `README.md`; it is merged only in a `README.md` session.

## After a change
Add or update a test. If you add an env var, update `.env.example` and `docs/DEPLOY.md`. If routes change, rerun `python apps/api/scripts/export_openapi.py`.
