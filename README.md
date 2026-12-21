# Shopper Repository

This repository is a multi-tenant ERP/POS platform in active implementation. It is not a single completed production release. The authoritative business specification is maintained in [docs/ShopperRequirements.txt](docs/ShopperRequirements.txt).

## What the repository currently contains

- FastAPI backend under [apps/api](apps/api)
- Angular frontend under [apps/shopper-web](apps/shopper-web)
- Flutter mobile prototype under [shopper-mobile](shopper-mobile)
- PostgreSQL and migration assets under [database](database)
- Supporting architecture, refactor, and status documents under [docs](docs)

## Current repo status

The repository implements multi-tenant API routing, PostgreSQL RLS migrations (`002`–`035`), an Angular 17 web client (including `/branches`, `/settings`, `/payments`, and `/checkout/:id`), and a Flutter POS mobile client targeting `/v1/tenant/auth/login` and `/v1/tenant/pos/sync`. Code for the later sessions (`E1`–`G2`) is present in the tree and still requires external suite verification (PostgreSQL integration, full OpenAPI export, Karma/Playwright, and Flutter tests), alongside external provider contracts and live deployment checks (`X1`, `X2`, `X4`). See the [master plan](docs/superpowers/plans/2026-11-13-master-plan.md) for session tracking.

## Run locally

You need Docker Compose. Copy `.env.example` to `.env`, then set a strong `JWT_SECRET_KEY` and any other required values. In PowerShell:

```powershell
Copy-Item .env.example .env
```

On macOS or Linux, use `cp .env.example .env`. Then start the services and apply the database migrations:

```sh
docker compose up -d --build
docker compose exec api python database/run_migrations.py
```

Open the web app at <http://localhost> or the API docs at <http://localhost:8000/docs>. See the [deployment guide](docs/DEPLOY.md) for environment settings and production requirements. The example configuration allows tenant override for local development; do not enable it in production.

## Run tests

For the API:

```sh
cd apps/api
python -m pip install -r requirements.txt
python -m pytest -q
```

For the web client:

```sh
cd apps/shopper-web
npm ci
npm test -- --watch=false
npm run build
```

Database-backed API tests need the environment described in the [deployment guide](docs/DEPLOY.md). Run them against a scratch or staging database, never production.

## Primary sources of truth

- Business and functional requirements: [docs/ShopperRequirements.txt](docs/ShopperRequirements.txt)
- Remaining session plan and tracker: [master plan](docs/superpowers/plans/2026-11-13-master-plan.md)
- Current specification and remediation tasks: [.specify/specs/shopper-platform](.specify/specs/shopper-platform)
- Historical status/review documents may contain superseded claims; use the current requirements and verification evidence.

## Immediate evidence from the codebase

- Tenant-aware routing is implemented in [apps/api/main.py](apps/api/main.py) and [apps/api/core/tenant_context.py](apps/api/core/tenant_context.py).
- POS sync and offline punch flows are implemented in [apps/api/routers/pos.py](apps/api/routers/pos.py).
- The OpenAPI export script and mobile path check live in [apps/api/scripts/export_openapi.py](apps/api/scripts/export_openapi.py), [docs/openapi.json](docs/openapi.json), and [shopper-mobile/test/api_paths_test.dart](shopper-mobile/test/api_paths_test.dart).
- Task history and remaining external blockers are tracked in [.specify/specs/shopper-platform/tasks.md](.specify/specs/shopper-platform/tasks.md).

## Verification status

- **Build & static checks (container):** Angular `ng build`, `ngc --noEmit`, and spec TypeScript typecheck pass; Python AST parse and `en.json`/`bn.json` 288-key parity pass. These do not cover runtime API/DB behavior.
- **Recorded full-suite baselines (2026-11-27, prior to E1–F2 additions):** API unit tests `369 passed, 35 skipped`; API integration tests on `shopper_verify` `28 passed, 0 skipped`; web unit tests `97 passed`, Playwright e2e `37 passed` (2026-11-22).
- **Pending external verification (must run before marking E1–G3 done):** Run `python apps/api/scripts/export_openapi.py` to regenerate full component schemas in `docs/openapi.json`, run API unit & PostgreSQL integration suites (`pytest -q`, apply migration `034` and run `INTEGRATION_TEST=1 pytest tests/integration -q` on `shopper_verify`, including the `F2` branch-invoice test), run web Karma/Playwright suites (`npx ng test --watch=false --browsers=ChromeHeadless`, `npm run e2e`), and run mobile checks (`cd shopper-mobile && flutter test && flutter analyze`).

## Recommended interpretation

Treat sessions `A1`–`D3` as verified against the 2026-11-27 baselines, sessions `E1`–`G2` as code-implemented awaiting full CI/DB/Flutter/Chrome test execution, and `X1` / `X4` as blocked on external provider contracts and live deployment verification. Start from [AGENTS.md](AGENTS.md) and the [master plan](docs/superpowers/plans/2026-11-13-master-plan.md).
