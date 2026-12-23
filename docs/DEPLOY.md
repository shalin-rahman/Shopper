# Shopper VPS Deployment Guide (Hardened Edition)

## DNS Configuration
- Set `A`/`AAAA` records for `platform.yourdomain.com` and a wildcard `*.platform.yourdomain.com` to your VPS public IP.
- OpenResty handles automatic SSL via Let's Encrypt for all resolved subdomains.

## Environment Setup
1. Copy `.env.example` to `.env`.
2. Configure critical variables:
   - `DATABASE_URL`: Main connection pool.
   - `MIGRATE_DATABASE_URL`: Migrator role connection.
   - `REDIS_URL`: For IPN idempotency and caching.
   - `REDIS_IPN_TTL_SECONDS`: How long Redis remembers a handled IPN, so a repeat is ignored. Default 86400 (one day).
   - `SHOPPER_ADMIN_API_KEY`: Secure key for the Admin Dashboard.
   - `SUPERUSER_USERNAME`, `SUPERUSER_PASSWORD_HASH`: Optional. The super user is built into the code. Set these only to change its name or bcrypt password hash. Its login works in every shop and at `POST /v1/admin/login`.
   - `JWT_SECRET_KEY`: Required. The API refuses to start with an empty or weak value.
   - `SSLCOMMERZ_STORE_ID`, `SSLCOMMERZ_STORE_PASSWORD`: Platform SSLCommerz keys, used when a shop has not saved its own keys in its settings. Leave empty to have no platform fallback.
   - `PRINTED_CHECKOUT_LINK_DAYS`: How many days the pay link in a printed invoice QR code works. Default 30, allowed 1 to 365.
   - `ALLOW_TENANT_OVERRIDE`: Keep `false` in production. When `true`, any caller can pick a tenant with the `X-Shopper-Tenant` header, and localhost or a bare IP falls back to `demo`. docker-compose defaults to `false`; `.env.example` sets `true` for local dev.
   - `PLATFORM_ROOT_DOMAIN`: the bare root domain, for example `shop.example`. The API reads the tenant from the Host: `acme.shop.example` is tenant `acme`. Do not put a scheme or path in it.
   - `STOREFRONT_PUBLIC_BASE_URL`: root URL of the tenant sites, for example `https://shop.example`. Links get the tenant in front of the host (`https://acme.shop.example`), or fill a `{subdomain}` placeholder. Use host style with no path: gateway callbacks go to `/api/...` on that host, and OpenResty serves `/api/` only at the root. Use the same root as `PLATFORM_ROOT_DOMAIN`, and make sure wildcard DNS and TLS cover it. Empty means `https://<tenant>.shopper.com`.
   - `SHOPPER_API_URL` (Flutter build-time `--dart-define`): template used by mobile POS (`defaultValue: https://{tenant}.shopper.com/api`). For local emulator dev against `ALLOW_TENANT_OVERRIDE=true`, run `flutter run --dart-define=SHOPPER_API_URL=http://10.0.2.2:8000` (requests send `X-Shopper-Tenant` and `X-Shopper-Branch`).
   - `LETSENCRYPT_EMAIL`: for automated TLS.

## Deployment Steps
1. **Build and Start**:
   ```bash
   docker compose up -d --build
   ```
2. **Apply Migrations** (01 to 043). Apply them before the new API version takes requests: without 041 every new sale fails (`invoices.created_by`), without 042 every signed-in staff request fails (`staff.sessions_valid_from`), and without 043 every payment, collection and refund on an invoice fails, online payments included (`invoice_refunds`).
   - **Deploy the web app together with the API that needs 043.** Collections now name an invoice. A web build from before session S4 does not send one, so its collection form is refused (422).
   - Before 032 runs on real data, run `database/checks/032_precheck.sql`. Every count must be 0. 032 is one transaction, so if a check fails inside it, nothing is applied.
   - 032 makes every tenant foreign key include `tenant_id`, so one shop cannot point at another shop's rows. It needs PostgreSQL 15 or newer.
   - 033 fixes stock-in. Since 013, every stock-in failed on a real database. 033 also gives each product that has stock but no cost layer one layer at its average or buy price, so its sales are no longer costed at 0.
   - 035 lets trialing and past_due shops appear in marketplace search, not only active ones.
   - 036 adds `platform.tenant_deletions`, the record kept when the platform owner deletes a shop.
   - 037 adds the Operating Expenses account (`5001`) to every shop and fixes old ledger rows: expense debits move from `EXPENSE` to `5001`, and customer collection credits move from `AR-CUSTOMER-<id>` to Accounts Receivable (`1100`). It rewrites existing `ledger_entries`, so take a backup first.
   - 038 adds the shop details, bank and wallet fields printed on invoices.
   - 039 adds product fields (brand, size, colour, barcode and others) and variant groups.
   - 040 adds batch number and expiry date to stock, and uses dated stock first-expiry-first.
   - 041 compares and stores what is due on an invoice with 2 decimals, closes invoices left open by less than 0.01, and adds `invoices.created_by` (who made the sale). Totals already issued do not change.
   - 042 adds `staff.sessions_valid_from`: a password reset or a disabled account ends the sessions opened before it.
   - 043 adds `invoice_refunds`, lets counter payments and customer collections settle an invoice, and stops a repeated request from being recorded twice. Older collections stay unapplied until someone ties them to an invoice.
   The `run_migrations.py` script applies each file in `database/migrations/` once, in name order, and records it in `platform.schema_migrations`. A file added later with a lower number (034) is still applied.
   ```bash
   docker compose exec api python database/run_migrations.py
   ```
   Compose mounts `./database` read-only into the API container at `/app/database`. The API image includes `postgresql-client`; without `psql` the script applies the files with asyncpg instead.

## Post-Deployment Verification
- **Health Check**: `GET /health` returns `status` and a `services` map (`api`, `database`, `redis`). It answers 503 with `status: degraded` when the database is down; Redis being down or not configured does not fail it. The web header shows the same status as a badge.
- **Isolation Suite**: From apps/api, set `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL` (migrate role, seeds and cleans up test tenants), `DATABASE_URL` (shopper_app, no BYPASSRLS) and `JWT_SECRET_KEY`, then run `python -m pytest tests/integration -q`. Run it on a staging or scratch database, not production: it creates and deletes two test tenants. Without these settings the RLS tests skip. Last run 2026-12-23 on a scratch DB with migrations 01 to 043: 115 passed, 0 skipped. CI runs the same suite on every push (job `api-integration`) and fails if a test is skipped.
- **E2E and flow tests**: the same command also runs the POS end-to-end test, product, invoice, return and refund flows, counter payments and collections, two tills syncing at once, cross-tenant foreign key checks, marketplace search, and tenant status checks. Each test seeds its own random tenant and deletes it afterwards.

- **Bangla receipts**: the Mushak 6.3 PDF (`?lang=bn`) uses Noto Sans Bengali from the `fonts-noto-core` package in the API image. On a host without that font the PDF falls back to English labels.

## Payment & Webhook Configuration
- The IPN route is `POST /v1/tenant/payments/ipn/{gateway}?tenant=<subdomain>`. Behind OpenResty it is reached at `https://<tenant>.<root>/api/v1/tenant/payments/ipn/sslcommerz?tenant=<tenant>` (OpenResty strips `/api`).
- The API builds the gateway URLs from `STOREFRONT_PUBLIC_BASE_URL` (fixed 2026-11-22, master plan A2). For tenant `acme` with base `https://shop.example`:
  - IPN: `https://acme.shop.example/api/v1/tenant/payments/ipn/sslcommerz?tenant=acme`
  - Success, fail, cancel: `https://acme.shop.example/api/v1/storefront/checkout/return/success|fail|cancel`. This route accepts the gateway's POST and sends the browser on to `/checkout/result?status=...` on the web app.
  A base with a path (`https://shop.example/stores`) breaks these URLs, because OpenResty serves `/api/` only at the root. Before taking live payments, run one sandbox payment end to end (master plan X4).
- bKash and Nagad fail closed and Rocket returns 501 until provider contracts arrive.
- Ensure `HMAC` secrets and `Store ID` credentials match your gateway dashboards.

## Backup Strategy
- Use `pg_dump` on the `shopper` database regularly.
- Ensure `database/migrations/` are version-controlled alongside your code.

---
## Before production (updated 2026-12-23)
Done: A2 (gateway URLs), A3 (money endpoint roles), C1 and C2 (tenant-qualified foreign keys), D1 to D3 (DB-backed tests, marketplace status), E1 to E4 (mobile POS talks to this API), I1 (shop deletion, 036). M2 (037 applied and tested on a scratch database) and H2 (first CI run) are done too. Still needed from the [master plan](superpowers/plans/2026-11-13-master-plan.md): stages S to V, and the live checks in X4 (wildcard DNS and TLS, one SSLCommerz sandbox payment end to end, printed QR opens the right tenant).

---
**Status:** not yet production ready. Open work: [master plan](superpowers/plans/2026-11-13-master-plan.md). History and evidence: [tasks.md](../.specify/specs/shopper-platform/tasks.md).
