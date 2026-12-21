# Shopper: notes for every coding agent

Read this first. It is short on purpose. Claude, Cursor, Codex, Copilot and Gemini all use it.

## What this is
Multi-tenant ERP and POS for Bangladeshi shops. FastAPI + asyncpg + PostgreSQL RLS (`apps/api`), Angular 17 web (`apps/shopper-web`), Flutter POS (`shopper-mobile`), SQL migrations (`database/migrations`), OpenResty (`infra/openresty`). Requirements: `docs/ShopperRequirements.txt` (authoritative), traced in `.specify/specs/shopper-platform/spec.md`.

## Where the work is
- **Plan for all remaining work:** `docs/superpowers/plans/2026-11-13-master-plan.md`. Take the first `todo` row in its Tracker whose Needs are done. Sessions are written step by step: follow them exactly, and set the row to `blocked` if the tree does not match a step. `G1` stays `doing` until its first GitHub run (`H2`). Emulator checks for I2–I4 have not run.
- `tasks.md` holds history and evidence. Older plans in `docs/superpowers/plans/2026-10-23-*` are finished. `docs/TODO.md`, `docs/AI_*`, `docs/Shopper-Refactor-Plan.md` are historical.

## Commands
- API: `cd apps/api && python -m pytest -q` (recorded 2026-12-22: 436 passed, 39 skipped).
- API integration (scratch DB `shopper_verify` only): `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL`, `DATABASE_URL` (member of shopper_app, NOBYPASSRLS), `JWT_SECRET_KEY` (32+ chars), then `python -m pytest tests/integration -q` (recorded 2026-12-18: 29 passed, 0 skipped; `037` and `test_reports_and_admin.py` not yet run, plan row M2).
- Web: `cd apps/shopper-web && npx ng test --watch=false --browsers=ChromeHeadlessCI && npx ng build`, then `npm run e2e` (recorded 2026-12-22: 122 unit tests, 43 e2e passed).
- Mobile: `cd shopper-mobile && flutter test && flutter analyze` (recorded 2026-12-19: 57 passed, analyze clean).

## Rules that broke things before
- Never use the `shopper`, `ShoppersDB` or any Neon database. Only the scratch DB `shopper_verify`.
- Migrations: `002`–`035` are all present (including `034_invoice_branch.sql`); `036` is `tenant_deletions`, `037` is `ledger_and_account_fixes`; the next free number is `038`. One `BEGIN; ... COMMIT;`, safe to rerun, plus a static test `tests/unit/test_migration_0NN.py`.
- Lock product rows (`services.stock.lock_products`) before `lock_levels`. A tenant-row lock before an audit insert must be `FOR NO KEY UPDATE` (the audit trigger takes an advisory lock).
- asyncpg has no JSONB codec: parse JSONB text with `json.loads`, write with `json.dumps(...)` and `::jsonb`.
- The API refuses to start without a real `JWT_SECRET_KEY` (32+ chars) unless `TESTING`. bcrypt stays `<5` (passlib 1.7.4).
- Tenant comes from the Host (`<tenant>.<PLATFORM_ROOT_DOMAIN>`); `X-Shopper-Tenant` and localhost work only with `ALLOW_TENANT_OVERRIDE=true` (dev).
- Storefront and gateway links go through `apps/api/core/storefront_url.py`.
- Web: strings in both `en.json` and `bn.json`; use `--shopper-*` tokens and shared classes in `src/styles.scss`; component styles under 4 kB (build fails) and ideally 2 kB; check pages at 360 px in Bangla.
- Text files are stored LF (`.gitattributes`). Do not rewrite whole files for line endings.
- Do not edit `README.md`, `docs/DEPLOY.md`, `spec.md`, or `tasks.md` outside session `G3` (except adding env vars to `DEPLOY.md` and `.env.example` when a session adds one).
- Commit only when the user asks.
- The project is MIT licensed (`LICENSE`). `docs/README.landing.md` is the draft landing page for `README.md`; it is merged only in a `README.md` session.

## After a change
Add or update a test. If you add an env var, update `.env.example` and `docs/DEPLOY.md`. If routes change after session E4, rerun `python apps/api/scripts/export_openapi.py`.
