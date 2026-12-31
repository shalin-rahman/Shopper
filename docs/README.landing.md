# Shopper

**Multi-tenant ERP and POS for Bangladeshi shops.** One platform where each shop gets its own data, its own web back office in English and Bangla, and a Flutter point-of-sale app.

![Shopper: multi-tenant ERP and POS for Bangladeshi shops](../assets/social-preview.png)

[![license: MIT](https://img.shields.io/badge/license-MIT-green)](../LICENSE)
![status: pre-release](https://img.shields.io/badge/status-pre--release-orange)
![API: FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![Web: Angular 21](https://img.shields.io/badge/web-Angular%2021-dd0031)
![Mobile: Flutter](https://img.shields.io/badge/mobile-Flutter-02569b)

Shopper is in active development and has no tagged release. The business requirements are in [docs/ShopperRequirements.md](ShopperRequirements.md).

## Why

- **Shops cannot see each other's data.** PostgreSQL Row Level Security enforces isolation in the database, and the tenant is read from the request host (`<shop>.<root-domain>`).
- **Built for the local market.** The web app has English and Bangla strings (`en.json`, `bn.json`) and is checked at phone width.
- **Fits how shops sell.** Rice by the kilo in decimals, and boxes bought whole and sold by the piece, in the API and on the web.
- **Sales keep working without a connection.** The POS app syncs products from `/pos/sync` and queues sales and stock adjustments for upload.
- **One stack to run.** `docker compose` starts the API, the web app and the gateway.

## Quick start (from a checkout)

You need Docker Compose.

```sh
cp .env.example .env          # Windows PowerShell: Copy-Item .env.example .env
# in .env, set JWT_SECRET_KEY (32 or more characters), SUPERUSER_USERNAME and SUPERUSER_PASSWORD_HASH
docker compose up -d --build
docker compose exec api python database/run_migrations.py
```

Open <http://localhost> for the web app or <http://localhost:8000/docs> for the API docs. Environment settings and production requirements are in the [deployment guide](DEPLOY.md).

## Real output

The API unit tests, run on 2026-12-31 from `apps/api`:

```text
$ python -m pytest -q tests/unit
...
1010 passed
```

The integration tests need a scratch PostgreSQL database and run only when `INTEGRATION_TEST=1` is set. The last recorded integration run was 550 passed, 0 skipped.

## What works today

| Area | Where | Status |
| --- | --- | --- |
| Tenant routing from the host, RLS | `apps/api/core/tenant_context.py`, `database/migrations` | Done |
| Catalog, inventory, procurement, suppliers, customers | `apps/api/routers` | Done |
| Invoices, returns, receipts, expenses, VAT reports | `apps/api/routers` | Done |
| Cash payment on an invoice, clearing dues, refunds, advances on a draft sale with VAT | `apps/api/routers/invoice_payments.py`, `advances.py`, `invoice_returns.py`, `customers.py`; web `features/invoices`, `features/customers` | Done |
| Customer and supplier statements (PDF in English and Bangla), credit limits, opening dues | `apps/api/services/party.py`, `statement_pdf.py`; web `features/customers`, `features/suppliers` | Done |
| Accounts | `apps/api/routers`; web `features/accounting`, `features/reports` | Partly: sales, purchases, stock, expenses, transfers and opening balances are posted; profit and loss, balance sheet, trial balance and cash book with Excel and PDF; `scripts/check_books.py` checks that the books match the records |
| Reports | `apps/api/routers/reports.py`; web `features/reports` | Partly: sales by day, product, category, brand, cashier, branch and payment method, and dues by age, purchases, expenses, stock movements and losses, collections, VAT registers, stock value, aging and monthly totals, with Excel and PDF; platform admin reports over all shops |
| Branches, staff, settings | `apps/api/routers` | Done |
| Shifts and day-end report | `apps/api/routers/shifts.py`; web `features/shifts`; till `shift_screen.dart` | Done |
| Online orders from a shop's `/shop` page | `apps/api/routers/orders.py`; web `features/shop`, `features/orders` | Done, off by default; no online payment before the shop accepts |
| Owner shop deletion | migration `036_tenant_deletions.sql` | Done |
| Web back office (English and Bangla) | `apps/shopper-web` | Done, 408 unit tests and 125 Playwright checks passed |
| Flutter POS with offline sync | `shopper-mobile` | Done, 252 tests passed; release builds need the owner's signing key; not yet tried on a real phone |
| GitHub Actions CI | `.github/workflows/ci.yml` | Runs on every push, with database and browser jobs; green on c6ef4e0 (2026-12-30) |
| Published Docker images | GitHub Packages, from `.github/workflows/ci.yml` | Published by the CI run of 2026-12-30 |
| Deployment to Render with a Neon database | `render.yaml`, `infra/render` | A test deployment runs; live checks of an own domain, gateway and QR are open |
| Nightly backups with a restore check | `infra/backup` | Done for Docker Compose; the optional S3 copy is not yet tried with a real provider |
| Tagged release | none | Planned |

The API publishes 158 paths, listed in [openapi.json](openapi.json). Remaining work and its order: the [master plan](superpowers/plans/2026-11-13-master-plan.md).

## Limits

- No tagged release yet.
- Payment gateway and storefront flows need real gateway credentials and a host-style public URL. See the deployment guide.
- This is a project for one shop-software market. It does not try to replace a general ERP.

## Docs

| If you want to | Read |
| --- | --- |
| Use it in a shop | [User manual](USER_MANUAL.md) ([বাংলা](USER_MANUAL.bn.md)) |
| Release a new version | [RELEASE.md](RELEASE.md) |
| Run it in production | [DEPLOY.md](DEPLOY.md) |
| See how the pieces fit | [ARCHITECTURE_MAP.md](ARCHITECTURE_MAP.md) |
| Know what is still open | [master plan](superpowers/plans/2026-11-13-master-plan.md) |
| Change the code | [CONTRIBUTING.md](../CONTRIBUTING.md) and [AGENTS.md](../AGENTS.md) |
| Report a security issue | [SECURITY.md](../SECURITY.md) |

## Contributing

Read [CONTRIBUTING.md](../CONTRIBUTING.md). If Shopper is useful to you, a star helps other people find it.

## License

[MIT](../LICENSE).
