# Shopper Repository

This repository is a multi-tenant ERP/POS platform in active implementation. It is not a single completed production release. The authoritative business specification is maintained in [docs/ShopperRequirements.md](docs/ShopperRequirements.md).

## What the repository currently contains

- FastAPI backend under [apps/api](apps/api)
- Angular frontend under [apps/shopper-web](apps/shopper-web)
- Flutter mobile prototype under [shopper-mobile](shopper-mobile)
- PostgreSQL and migration assets under [database](database)
- Supporting architecture, refactor, and status documents under [docs](docs)

## Features added in December 2026

- Ready-made product catalog a shop can import in full, by category, by brand or item by item, with common Bangladeshi brands and their manufacturers.
- Excel import of products with opening stock, customers and suppliers with their opening dues: download the template, check the file, then save it all or nothing.
- Shop logo, address, tax numbers and bank or wallet details on invoices and receipts, also on the till's Bluetooth printer (58 or 80 mm, English or Bangla).
- Retail and wholesale customers with a delivery address, supplier bank and wallet details shown when paying, and your own fields on both.
- Delivery challan PDF without prices, salesperson and shop terms on invoices, and sales by salesperson.
- Price tag printing, and product scanning in the mobile app, which shows the brand and manufacturer.
- Size and colour variants, custom product fields, batch and expiry tracking.
- Low-stock list with suggested quantities, and stock counts that a manager approves.
- Change log for the owner: who changed what, with old and new values.
- Goods sold by weight, volume or length in decimals (1.5 kg), and goods bought by the box and sold by the piece, in the API and on the web.
- Till bill discount with a cashier limit and manager sign-in, a customer by phone number, and a list of till sales for the office to check.
- Sales reports by day, product, category, brand, cashier, branch and payment method, with cost and profit, and dues by age; purchases, expenses, stock movements and losses, and collections; Excel and PDF.
- Shifts: opening cash, counted cash and the difference, on the web and the till (also offline), with a day-end report by branch and cashier.
- Counter payments on an invoice, collecting a due on a chosen invoice, and refunds after a return, in the API and on the web.
- Nightly database backups with a restore check (Docker Compose).
- A signed Android build for shops. The owner still has to make the signing key: [shopper-mobile/README.md](shopper-mobile/README.md), "Release build".
- Online orders from the shop's own `/shop` page, pickup or delivery, which staff accept or reject (off by default).
- A shop setting for sale prices that include VAT (off by default).
- For VAT-registered shops, advances on a draft sale, with VAT and a Mushak 6.3 when the money is received.

## Current repo status

The codebase includes substantial ERP domain logic, tenant-aware routing, and initial POS flows, but the project still contains incomplete or unverified areas. Several plan and status documents describe a future state that is not yet fully reflected in code or tests.

This repo is best understood as an in-progress implementation with a documented target architecture, rather than a production-ready deployment.

## Guides

- [User manual](docs/USER_MANUAL.md) ([বাংলা](docs/USER_MANUAL.bn.md)): for shop owners and staff.
- [How we release](docs/RELEASE.md): server and phone app.

## Run locally

You need Docker Compose. Copy `.env.example` to `.env`, then set a strong `JWT_SECRET_KEY`, `SUPERUSER_USERNAME` and `SUPERUSER_PASSWORD_HASH` (the comments in the file show how). In PowerShell:

```powershell
Copy-Item .env.example .env
```

On macOS or Linux, use `cp .env.example .env`. Then start the services and apply the database migrations:

```sh
docker compose up -d --build
docker compose exec api python database/run_migrations.py
```

Open the web app at <http://localhost> or the API docs at <http://localhost:8000/docs>. See the [deployment guide](docs/DEPLOY.md) for environment settings, production requirements, and deploying to Render with a Neon database. The example configuration allows tenant override for local development; do not enable it in production.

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

- Business and functional requirements: [docs/ShopperRequirements.md](docs/ShopperRequirements.md)
- Current specification, plan, and remediation tasks: [.specify/specs/shopper-platform](.specify/specs/shopper-platform)
- Historical status/review documents may contain superseded claims; use the current requirements and verification evidence.

## Immediate evidence from the codebase

- Tenant-aware routing is implemented in [apps/api/main.py](apps/api/main.py) and [apps/api/core/tenant_context.py](apps/api/core/tenant_context.py).
- POS sync and offline punch flows are implemented in [apps/api/routers/pos.py](apps/api/routers/pos.py).
- Open work and its order are in the [master plan](docs/superpowers/plans/2026-11-13-master-plan.md). [tasks.md](.specify/specs/shopper-platform/tasks.md) lists the requirement status and open items; older evidence is in the [task history](docs/archive/2026-12-24-tasks-history.md).

## Verification status

Latest recorded checks (2027-01-01): API unit tests (without `tests/integration`) had 1018 passes; API integration tests had 574 passes and no skips on a scratch database. One of them runs a whole shop day and then checks what customers owe, the stock per branch, the VAT register and the books; another checks the books after 200 random events. The same check runs on a live database with `apps/api/scripts/check_books.py` (read only, see [DEPLOY.md](docs/DEPLOY.md)). Web: 454 unit tests passed, the build passed, and 126 Playwright checks passed. Mobile: 311 Flutter tests passed and `flutter analyze` found no issues. CI (with the database, browser and backup jobs) and CodeQL last passed on record at commit da4d5bb, and CI published the Docker images.

Remaining work, in order, with tests and acceptance criteria: [master plan](docs/superpowers/plans/2026-11-13-master-plan.md). Agents start with [AGENTS.md](AGENTS.md).

## Recommended interpretation

Treat the program as a refactor-and-hardening project in progress, with the specification in [docs/ShopperRequirements.md](docs/ShopperRequirements.md) describing the intended business behavior while implementation status remains partially complete.
