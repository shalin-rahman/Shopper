# Shopper VPS Deployment Guide (Hardened Edition)

For the order of steps in a release (server and phone app), see [RELEASE.md](RELEASE.md).

## DNS Configuration
- Set `A`/`AAAA` records for `platform.yourdomain.com` and a wildcard `*.platform.yourdomain.com` to your VPS public IP.
- OpenResty gets Let's Encrypt certificates only for the root domain and for shops that exist and are not refused (it asks the API, and remembers the answer for a few minutes; one client address may ask for at most 30 unknown names a minute, a limit kept by each gateway). Any other host, also `www.<root>`, needs to be listed in `ALLOW_ACME_EXTRA_DOMAINS`.

## Environment Setup
1. Copy `.env.example` to `.env`.
2. Configure critical variables:
   - `DATABASE_URL`: Main connection pool.
   - `MIGRATE_DATABASE_URL`: Migrator role connection.
   - `REDIS_URL`: Optional. Only the health check uses Redis today. An empty value turns Redis off.
   - `STAFF_SESSION_HOURS`, `DB_POOL_SIZE`, `DB_QUERY_TIMEOUT_SECONDS`, `PAYMENT_HOLD_MINUTES`: Optional limits; empty uses the default. Hours a staff sign-in lasts (default 12, 1 to 24); database connections of one API process (default 10, 2 to 50); seconds one query may take (default 30, 5 to 90); minutes an online payment holds its invoice against counter payments and returns (default 30, 15 to 120). The API refuses to start with a value outside these.
   - `WEB_CONCURRENCY`, `DB_OWN_POOL_LIMIT`: Optional. API processes (default 1, 1 to 16) and, in each, the shops with their own database that may have connections open at once (default 10, 1 to 100). See "Workers and connections".
   - `API_RATE_PER_SECOND`, `LOGIN_RATE_PER_MINUTE`: Optional gateway limits for one visitor's address: API requests a second (default 30) and sign-ins a minute (default 10). A value that is not a whole number above 0 stops the gateway's start and is named.
   - `SHOPPER_ADMIN_API_KEY`: Secure key for the Admin Dashboard, at least 32 characters: the API refuses to start with a shorter one. Empty turns the key off. Wrong keys are limited like wrong passwords (429 with `Retry-After`). The web keeps the key in memory only, so a reload asks for it again. The sign-in token stays in `sessionStorage`; the gateway's content security policy is what protects it.
   - `TRIAL_DAYS`: Optional, empty by default. A number (1 to 3650) gives each newly registered shop a free trial of that many days; empty gives no end date.
   - `REGISTRATION_DAILY_LIMIT`, `REGISTRATION_MIN_SECONDS`: Optional. New shops one address may register in a day (default 3) and the seconds it waits between two tries (default 10). Above them `/register` answers 429.
   - `REGISTRATION_APPROVAL`: Optional, default `false`. `true`: a new shop is `pending` and cannot sign in until the platform owner sets it to Trialing (approve) or Refused on the platform admin page.
   - `SUPERUSER_USERNAME`, `SUPERUSER_PASSWORD_HASH`: Required. The platform owner's name and bcrypt hash; there is no built-in login. It works in every shop and at `POST /v1/admin/login`, so use a long random password. In `.env` keep single quotes around the hash, or Docker Compose damages it (not in the Render dashboard: no quotes there). `.env.example` shows how to make one. The API refuses to start when either is missing, when the hash is not whole, or when it is for the password that this public repository once contained. To change the password, change the hash and restart: the old one stops working in every shop. After a change of the name, the owner's next sign-in in a shop switches the old name's account off there.
   - `OPERATOR_BRAND`, `OPERATOR_NAME`, `OPERATOR_ADDRESS`, `OPERATOR_EMAIL`, `OPERATOR_PHONE`, `OPERATOR_SUPPORT_HOURS_EN`, `OPERATOR_SUPPORT_HOURS_BN`: Who runs this server. Everyone can read them on `/privacy` and `/terms` and at `GET /v1/platform-info`, so give only what may be public. An empty one is left out; without a name and an email the pages say that the operator has not given its details. Set them before shops register: those pages are what a shop agrees to.
   - `JWT_SECRET_KEY`: Required. The API refuses to start with an empty or weak value.
   - `SSLCOMMERZ_STORE_ID`, `SSLCOMMERZ_STORE_PASSWORD`: Platform SSLCommerz keys, used when a shop has not saved its own keys in its settings. Leave empty to have no platform fallback.
   - `SECRETS_KEY`: Encrypts the payment gateway passwords and keys that shops save. See "Payment & Webhook Configuration".
   - `PRINTED_CHECKOUT_LINK_DAYS`: How many days the pay link in a printed invoice QR code works. Default 30, allowed 1 to 365.
   - `ALLOW_TENANT_OVERRIDE`: Keep `false` in production. When `true`, any caller can pick a tenant with the `X-Shopper-Tenant` header, and localhost or a bare IP falls back to `demo`. docker-compose defaults to `false`; `.env.example` sets `true` for local dev. The API refuses to start with `true` and a real `PLATFORM_ROOT_DOMAIN` (not empty, not `localhost`). The same holds for `TESTING`, which is for the test suite only.
   - `CORS_ALLOW_ORIGINS`: Other sites that may call the API from a browser, separated by commas, for example `https://partner.example`. Leave it empty: the shops' pages and the mobile app do not need it. The API refuses to start with `*` and a real `PLATFORM_ROOT_DOMAIN`, so remove `CORS_ALLOW_ORIGINS=*` from an older `.env` before the update.
   - `PLATFORM_ROOT_DOMAIN`: the bare root domain, for example `shop.example`. The API reads the tenant from the Host: `acme.shop.example` is tenant `acme`. Do not put a scheme or path in it.
   - `STOREFRONT_PUBLIC_BASE_URL`: root URL of the tenant sites, for example `https://shop.example`. Links get the tenant in front of the host (`https://acme.shop.example`), or fill a `{subdomain}` placeholder. Use host style with no path: gateway callbacks go to `/api/...` on that host, and OpenResty serves `/api/` only at the root. Use the same root as `PLATFORM_ROOT_DOMAIN`, and make sure wildcard DNS and TLS cover it. Empty means `https://<PLATFORM_ROOT_DOMAIN>`, or `http://<tenant>.localhost` when that is empty too.
   - `SHOPPER_API_URL` (Flutter build-time `--dart-define`): the server's address for the mobile POS, for example `https://{tenant}.shop.example/api`. There is no default: an app built without it stops at the start. A release build also refuses an address that is not `https`. For local emulator dev against `ALLOW_TENANT_OVERRIDE=true`, run `flutter run --dart-define=SHOPPER_API_URL=http://10.0.2.2:8000` (requests send `X-Shopper-Tenant` and `X-Shopper-Branch`). The signed APK for shops: `shopper-mobile/README.md`, "Release build".
   - `LETSENCRYPT_EMAIL`: for automated TLS.
   - `BACKUP_S3_BUCKET`, `BACKUP_S3_ENDPOINT`, `BACKUP_S3_REGION`, `BACKUP_S3_ACCESS_KEY_ID`, `BACKUP_S3_SECRET_ACCESS_KEY`, `BACKUP_PASSPHRASE`: Optional. `BACKUP_PASSPHRASE` encrypts the dumps, here and on S3; the others send a copy to S3-compatible storage. See "Backup and restore".

## Making keys

`python apps/api/scripts/make_keys.py` prints new values for `JWT_SECRET_KEY`, `SHOPPER_ADMIN_API_KEY` and `SECRETS_KEY`. It needs only Python and writes no file. `python apps/api/scripts/make_keys.py --password` asks for the superuser password and prints `SUPERUSER_PASSWORD_HASH` (needs `pip install "bcrypt<5"`).

- Use different values for each server. On Render, only `SECRETS_KEY` and the password hash are yours to make; Render generates the other two.
- Change `SECRETS_KEY` only if you must: every shop then has to enter its gateway secrets again. A new `JWT_SECRET_KEY` signs everyone out.

## Deployment Steps
1. **Build and Start**:
   ```bash
   docker compose up -d --build
   ```
   - **With a real `PLATFORM_ROOT_DOMAIN`** (its last part is a public name such as `.com` or `.shop`, not `localhost`, `.local`, `.test` or an IP address) the start stops until `SHOPPER_POSTGRES_PASSWORD`, `SHOPPER_APP_PASSWORD`, `SHOPPER_MIGRATE_PASSWORD` and `SHOPPER_DATABASE_URL` are set and none contains `change_me`. On a database that exists already, change the passwords in PostgreSQL first (`ALTER ROLE ... PASSWORD`): `.env` alone does not change them.
   - **Port 80** then only answers certificate checks and redirects to HTTPS. A local setup without a real domain keeps serving on port 80.
   - **Ports** 5432 and 8000 listen on `127.0.0.1` only; from another machine use an SSH tunnel. Compose runs no Redis: set `REDIS_URL` to one of your own to have `/api/health` check it.
2. **Apply Migrations** (01 to 058). Apply them before the new API version takes requests: without 041 every new sale fails (`invoices.created_by`), without 042 every signed-in staff request fails (`staff.sessions_valid_from`), and without 043 every payment, collection and refund on an invoice fails, online payments included (`invoice_refunds`).
   - **Deploy the web app together with the API that needs 043.** Collections now name an invoice. A web build from before session S4 does not send one, so its collection form is refused (422).
   - 076 and its API return long lists in pages. Release them together with the web and till builds that page (plan sessions V23 to V25); older ones show only the first 100 rows of a list.
   - 077 and its API work out VAT after the bill discount. Release the web and till builds with them; an older till keeps the old rule and its sales are still accepted.
   - 078 adds the VAT form, 6.3 address and till-receipt settings; apply it before the new API. An older till keeps printing a plain receipt.
   - 079 switches off the staff rows of earlier platform owner names.
   - 080 adds the "prices include VAT" setting (off by default); apply it before the new API, and release the web and till builds with it. Turn it on only when every till in the shop has the new build: an older till still adds VAT on top.
   - 081 adds storefront orders (table and settings; ordering is off by default); apply it before the new API. Both nginx configs rate limit `POST /api/v1/storefront/orders` (10 a minute per address), so release them with it.
   - 082 adds advances on draft sales (table, and the `advance` settlement source); apply it before the new API.
   - 083 adds `previous_status` to billing payments; apply it before the new API, which cannot record a payment without it.
   - 084 adds the request id of a new invoice; apply it before the new API, which cannot create an invoice without it.
   - 085 lets a changed write-off note keep the stock's cost layers; apply it before the new API, or editing only the note of a write-off takes the stock a second time.
   - 086 records which cost layers a movement took, so a changed write-off quantity goes back to its batch and expiry; apply it before the new API.
   - 087 keeps a product's warranty months on each sale line; apply it before the new API, which cannot make an invoice without it.
   - 088 adds the shop's Bangla QR text to the settings; apply it before the new API, which reads the column.
   - 089 adds quotations and their validity setting; apply it before the new API, which reads the column.
   - 090 adds VAT deducted from suppliers (Mushak 6.6) and its payment method; apply it before the new API, which reads the table.
   - 091 adds serial numbers; apply it before the new API, which reads its columns on every sale.
   - The same release makes the API refuse changes to a module a shop has turned off (no migration). Before it, check `module_access` of each shop: a shop that hid a menu but still writes to it will get 403.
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
   - 044 grants every tenant table to `shopper_migrate`. Without it, registering a shop fails when `MIGRATE_DATABASE_URL` uses that role.
   - 045 adds `products.manufacturer`. Apply it before the new API: without it, listing, adding and importing products fails, and so does the till's product sync. Phones with the older app keep working; the manufacturer shows after the app is updated and has synced.
   - 046 adds `request_id` to stock changes and credit notes, so one sent again counts once. Apply it before the new API: without it, every stock movement fails, sales included.
   - 047 adds tax numbers to suppliers and the buyer's details to invoices, and copies the customer's present details to invoices already issued. Apply it before the new API: without it, saving a supplier, issuing an invoice to a customer, and returns fail.
   - 048 adds `request_id` to expenses, supplier payments, returns to suppliers and account transfers, so one sent again counts once. Apply it before the new API: without it, saving any of these four fails.
   - 049 prepares the ledger for whole journals (`journal_id`, `entry_date`, `branch_id`, `created_by`), adds eight accounts to every shop and drops the trigger that posted collections. Release 049, 050 and 051 together with the new API: back up, stop the old API, apply the three, start the new API, then enter cash and bank (see 051). The old API with 049 would post only one side of a collection; the new API without 049 cannot sell. A push to `dev` deploys to Render by itself once the checks pass (`autoDeployTrigger: checksPass`), and the old version keeps answering while the new one starts: push when no shop is selling, or turn automatic deploys off in the Render dashboard first.
   - 050 records how an expense and received stock were paid, and marks supplier advances. Apply it before the new API: without it, saving an expense or a supplier payment and every stock movement fail, sales included.
   - 051 posts one opening entry for each existing shop, so the accounts for stock, customer dues, supplier dues and customer advances match the shop's records. **Back up first, and keep the API stopped while it runs.** It runs once per shop. Cash, bank and mobile wallet are not known to the system: after the start, the owner of each shop opens Accounting and enters them, best before the first sale of the day.
   - 052 adds credit terms to customers, payment terms to suppliers, a shop's default credit limit, and the marks for opening dues and for sales above the limit. Apply it before the new API: without it, the customer and supplier lists, the shop settings, every sale and most reports fail. Nothing changes for a shop until it sets a limit. The API image must be built again, because the Bangla statement PDF needs the new package `uharfbuzz`. Release the web app together with it.
   - 053 adds packs (box, carton, sack) and the columns for them on purchase and invoice lines. Apply it before the new API: without it, every purchase, sale and till sync fails. It changes no saved row. Release the web app together with it.
   - 054 adds the shop's rounding (three settings, a rounding amount on invoices, and the account `5003` "Rounding"). Apply it before the new API: without it, the shop settings, every purchase, sale and till sync fail. No saved amount changes, and a shop rounds as before (2 decimals) until it changes a setting. Release the web app together with it. An older till app keeps rounding to 2 decimals and its sales are still accepted: update the app before a shop changes the setting.
   - 055 puts the rounding of bills inside sales income and removes account `5003`. Release it together with its API, with the old API stopped: the API built for 054 cannot sell on a rounded bill without that account. A release from before 054 applies both.
   - 056 adds the type, delivery address and custom fields of customers and the trade licence, bank, wallet and custom fields of suppliers. Apply it before the new API: without it, saving a customer or a supplier fails.
   - 057 adds the cashier discount limit (default 5%) and the review flags of till sales. Apply it before the new API, and release the API before the new app.
   - 058 adds shifts. Apply it before the new API: without it, sales and money entries fail. Release the API before the new app. An older app keeps selling; its sales have a shift only if the cashier opened one on the web.
   - 059 adds stock counts. Apply it before the new API.
   - 060 adds the change log's index and triggers. Apply it before the new API.
   - 061 adds branch address, phone and manager. Apply it before the new API.
   - 062 adds staff contact details, salary and salary payments. Apply it before the new API: without it, the staff and expense pages fail.
   - 063 adds expense payee, reference, receipt photos and monthly expenses. Apply it before the new API: without it, the expense page fails.
   - 064 adds bank accounts. Apply it before the new API: without it, payments by bank, check or card and the accounts page fail. Release the API before the new app.
   - 065 adds delivery details to invoices and the shop's invoice terms. Apply it before the new API: without it, invoices and shop settings fail. Release the API before the new web.
   - 066 adds cancelling and editing of saved entries. Apply it before the new API: without it, money lists and reports fail. Release the API before the new web, and the new OpenResty config, which limits password changes like sign-in.
   - 067 adds the shop setting for sales before or after returns. Apply it before the new API: without it, reports and shop settings fail. Release the API before the new web.
   - 068 adds error reports. Apply it before the new API, and release the new OpenResty config with it, which limits how often a visitor may send a report.
   - 070 adds supplier invoices, input VAT and part deliveries to purchases, and the shop settings for VAT registration and default profit (VAT registration is switched on for shops with a BIN). Apply it before the new API: without it, purchases and shop settings fail. Release the API before the new web.
   - 071 adds the sign-in limit per account. Apply it before the new API: without it, sign-in fails. Release the new gateway config (OpenResty) with the API: it sends the visitor's address, which the limit needs.
   - 072 adds the consent to the terms. Apply it before the new API: without it, registration, shop settings and the platform's activity report fail. Release the web right after the API: the old registration page does not send the consent, so it cannot register a shop.
   - Online payments are taken in BDT only since this version. Before the release, look for unfinished ones in another currency: `SELECT id, amount, currency FROM tenant_data.payments WHERE status = 'pending' AND upper(currency) <> 'BDT';`. One that completes later is recorded but not posted to the ledger; the API log names it.
   The `run_migrations.py` script applies each file in `database/migrations/` once, in name order, and records it in `platform.schema_migrations`. A file added later with a lower number (034) is still applied.
   ```bash
   docker compose exec -e MIGRATE_DATABASE_URL=postgresql://<SHOPPER_POSTGRES_USER>:<SHOPPER_POSTGRES_PASSWORD>@postgres:5432/<SHOPPER_POSTGRES_DB> \
     api python database/run_migrations.py
   ```
   Use the database owner, as shown. The container's own setting is `shopper_migrate`, which owns no tables: 042 and 043 then stop with "must be owner", and 044 is recorded without doing anything. A new, empty volume gets every migration by itself.
   Compose mounts `./database` read-only into the API container at `/app/database`. The API image includes `postgresql-client`; without `psql` the script applies the files with asyncpg instead.

   **A shop with its own database** (admin, `POST /v1/admin/tenants/provision-db`) needs a role that may create databases. `shopper_migrate` may not, and the API then answers 503. In Compose, set `SHOPPER_MIGRATE_DATABASE_URL` to the database owner's URL while doing this. Suspend the shop first; the API refuses a shop that can still sell (409). One call creates the database, applies the migrations, copies every row, compares the counts and only then switches the shop. If it fails, the shop stays on the shared database. Set the shop active again afterwards. The old rows stay in the shared database, unused. `run_migrations.py`, run as above with the database owner, updates the shared database first and then every shop's own database.

## Render and Neon
An alternative to the VPS stack. `render.yaml` describes one web service (the web app and the API in one container, `infra/render/Dockerfile`). The database is on Neon. Render provides TLS, so OpenResty is not used.

1. In Neon, create a **new, empty** project in Singapore (`aws-ap-southeast-1`), next to the Render region. Use its default database, or add one owned by `neondb_owner` (for example `shopper_preprod`); the start does not create it. Copy the connection string of the owner (`neondb_owner`) for that database. Do not add `shopper_app` or `shopper_migrate` in the Neon console: roles made there get extra rights, and the start refuses them.
2. In Render, choose New > Blueprint and pick this repository. Render asks for:
   - `OWNER_DATABASE_URL`: the Neon connection string. It is used only to create the schema and apply migrations at start; the API itself gets the limited roles. A pooled URL is changed to the direct one.
   - `SUPERUSER_USERNAME`, `SUPERUSER_PASSWORD_HASH`: the platform owner's name and password hash, without quotes. See the list above. The start stops without them.
   - the seven `OPERATOR_*` values: who runs the platform, shown on the legal pages. See the list above. Render asks only when the Blueprint is created: on a service that already runs, add them under Environment.

   `TRIAL_DAYS` is optional: add it in the dashboard under the service's Environment to give new shops a trial. The `REGISTRATION_*` settings and the limits above are added the same way.
   Render generates `JWT_SECRET_KEY`, `SHOPPER_ADMIN_API_KEY` and the two role passwords.
3. Every start applies new migrations before the API takes requests. If one fails, the deploy fails and the old version keeps running. Take a Neon branch or backup before a release that rewrites data.
4. **Own domain** (needed for more than one shop): in the Render service add the root domain and `*.<root>` as custom domains, then set `PLATFORM_ROOT_DOMAIN=<root>`. `STOREFRONT_PUBLIC_BASE_URL` follows from it. Render requires the root domain to point to it as well.
   **Without a domain** exactly one shop works: register it with the first part of the Render address as its subdomain (`my-shop` for `my-shop.onrender.com`), at `/register`. A shop with another code, such as the built-in `demo`, is listed on the platform admin page but cannot be opened there. The pilot runs this way, with one shop under the code `shopper-ksuo` (D37); check the live deploy (master plan X4) before adding a second shop.
5. Optional settings from the list above (`SSLCOMMERZ_*`, `SECRETS_KEY`, `PRINTED_CHECKOUT_LINK_DAYS`) are added in the Render dashboard. Keep a filled-in copy of the settings in `.env.preprod` in the project root if you want one; git ignores every `.env.*` file except `.env.example`.

- If a deploy fails with `failed to read dockerfile: open Dockerfile`, the service is probably not using `render.yaml` (made with New > Web Service instead of Blueprint): there is no Dockerfile in the project root. Create it as a Blueprint, or set Root Directory empty, Dockerfile Path `./infra/render/Dockerfile` and Docker Build Context `.` in the service settings, and add the settings from `render.yaml` yourself.
- If a deploy stops with `Set <NAME> in the Render dashboard`, that setting is missing in the service: add it under Environment and deploy again. Render does not read `.env.preprod`.
- **Redis** is not used on Render; leave `REDIS_URL` unset (`/api/health` shows `redis: not_configured`). A service made from an earlier `render.yaml` still has one, and a new Blueprint sync does not remove it: delete the `REDIS_URL` variable of the web service first, deploy, then delete the `shopper-redis` Key Value instance. A `REDIS_URL` that points to a deleted instance makes `/api/health` fail.
- **After a deploy, check that a visitor cannot choose their own address** (the sign-in limit counts by `CF-Connecting-IP`). From your own computer, send 10 quick sign-ins with a different made-up header each:

  ```bash
  for i in $(seq 1 10); do curl -s -o /dev/null -w "%{http_code}\n" -X POST https://<service>.onrender.com/api/v1/tenant/auth/login -H "CF-Connecting-IP: 203.0.113.$i" -H "Content-Type: application/json" -d "{}"; done
  ```

  Some `429` answers (or Cloudflare refusing the requests) means the header cannot be forged. If none is `429`, the header is trusted: do not rely on the sign-in limit until that is fixed.
- Render deploys the `dev` branch after its GitHub checks pass (`autoDeployTrigger: checksPass`).
- The free plan sleeps after 15 minutes without visitors and takes about a minute to wake, which includes payment callbacks. Use a paid plan for a real shop. It also has little memory (512 MB; not yet tried with this image).
- Render checks `/healthz`, which runs no query so that Neon can sleep. For the database status open `/api/health` on a shop's address.
- Giving a shop its own database (admin) does not work here: `shopper_migrate` may not create databases.
- `infra/render/smoke.sh <image>` tests the image against a throwaway PostgreSQL whose owner is not a superuser, like Neon's. CI runs it on every push. It has not yet been run on Render and Neon themselves.

## Users inside the containers
- The API and Render images run as user `shopper` (uid 10001), the web image as `nginx` (uid 101, port 8080). Neither can change its own code. Compose also drops all capabilities of `api` and `web` and sets `no-new-privileges`.
- The gateway (OpenResty) keeps a root master process, to open ports 80 and 443; its workers run as `nobody`. The certificate folder `/var/openresty-auto-ssl` (volume `openresty_acme`) must stay writable by `nobody`.

## Time limits and caching
- Nothing waits without an end. A query of the API stops after 30 seconds (`DB_QUERY_TIMEOUT_SECONDS`), as does waiting for a lock in registration and platform admin; the answer is then 503. The gateway waits 100 seconds for the API on Render (nginx's default of 60 on the VPS stack), the web app 60 seconds for a page's data and 120 for a save, the phone 75 for sign-in, products and sending sales and 20 for the rest.
- The phone sends waiting sales 50 at a time and marks each batch as sent, so a lost connection continues where it stopped.
- Browsers keep built files (hash in the name) for a year and check the page and the texts in `/assets/` on every visit, so a new version shows at once.

## Workers and connections

Each API process (`WEB_CONCURRENCY` of them) opens its own connections:

- up to `DB_POOL_SIZE` (default 10) to the main database,
- up to 5 more with `MIGRATE_DATABASE_URL`,
- for shops with their own database, up to `DB_OWN_POOL_LIMIT` pools of `DB_POOL_SIZE` each. A pool unused for 10 minutes is closed at the next request for such a shop. When all are busy, one more shop gets 503 and may try again.

`WEB_CONCURRENCY` times this total must fit the connections the database allows (PostgreSQL's default is 100), with some left for migrations and backups. With the defaults and no own databases that is 15 a process.

### Load check

`apps/api/scripts/load_check.py` times sign-in, product search, a sale, till sync and day end with 1, 10 and 50 users. It runs only against a local API on the scratch database `shopper_verify`, and adds staff and sales to the shop. Make the shop with `scripts/seed_large.py`, then in `apps/api`:

```bash
DATABASE_URL=postgresql://.../shopper_verify python scripts/load_check.py --shop <subdomain>
```

The target is a p95 under 1 s at 10 users. On 2026-12-30, on a development PC (API and database in Docker, 8 CPUs, 1 worker, pool 10; shop with 20,000 products, 5,000 customers and 100,000 bills), seconds, median / p95:

| Operation | 1 user | 10 users | 50 users |
|---|---|---|---|
| Sign-in | 0.32 / 0.33 | 0.47 / 0.75 | 1.44 / 3.44 |
| Product search | 0.09 / 0.09 | 0.20 / 0.26 | 0.86 / 4.44 |
| Sale: draft | 0.03 / 0.04 | 0.07 / 0.22 | 0.56 / 3.57 |
| Sale: issue | 0.03 / 0.06 | 0.09 / 0.22 | 0.86 / 4.66 |
| Till sync (changes only) | 0.15 / 0.18 | 0.37 / 0.48 | 1.17 / 6.24 |
| Day end | 0.07 / 0.19 | 0.21 / 0.33 | 0.55 / 3.87 |

A phone's first sync, the whole shop, took 1.2 s with nobody else working. No request failed.

## Published images
After all tests pass on `dev`, `main` or `master`, CI publishes `shopper-api`, `shopper-web`, `shopper-openresty` and `shopper-render` to `ghcr.io/shalin-rahman/`, tagged `latest` and with the commit. No secrets are needed. New packages are private until made public in the GitHub package settings.

## Post-Deployment Verification
- **Health Check**: `GET /health` returns `status` and a `services` map (`api`, `database`, `redis`). It answers 503 with `status: degraded` when the database is down; Redis being down or not configured does not fail it. The web header shows the same status as a badge.
- **Isolation Suite**: From apps/api, set `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL` (migrate role, seeds and cleans up test tenants), `DATABASE_URL` (shopper_app, no BYPASSRLS) and `JWT_SECRET_KEY`, then run `python -m pytest tests/integration -q`. Run it on a staging or scratch database, not production: it creates and deletes two test tenants. Without these settings the RLS tests skip. Last run 2026-12-24 on a scratch DB with migrations 01 to 052: 316 passed, 0 skipped. CI runs the same suite on every push (job `api-integration`) and fails if a test is skipped.
- **E2E and flow tests**: the same command also runs the POS end-to-end test, product, invoice, return and refund flows, counter payments and collections, two tills syncing at once, cross-tenant foreign key checks, marketplace search, and tenant status checks. Each test seeds its own random tenant and deletes it afterwards.

- **Check the books**: `check_books.py` compares every shop's ledger with its sales, dues, stock, supplier dues, advances and VAT. It only reads, so it can run while shops sell. It prints shop codes, accounts, ids and amounts, and no names or phone numbers.
  - Compose: `docker compose exec api python scripts/check_books.py`
  - Render, in the service's Shell:
    ```bash
    cd /srv/apps/api
    MIGRATE_DATABASE_URL=$(python -c "import os, sys; sys.path.insert(0, '/srv/render'); import start; print(start.api_env(dict(os.environ))['MIGRATE_DATABASE_URL'])") python scripts/check_books.py
    ```
  - Add `--shop <subdomain>` for one shop. A shop with its own database is checked there.
  - The books keep 4 decimals, so each line on `1200` may be 0.00005 away from the stock (1.255 kg at 99.99). Change that with `--line-rounding <taka>`: `0` shows every rounding, and a larger amount can hide a fault.
  - Run it after 049 to 052 are applied and each owner has entered the opening money, after restoring a backup, after moving a shop to its own database, and then once a week.
  - Exit 0: all equal. Exit 1: a difference was found. Exit 2: something could not be checked (a missing setting, a database that does not open, a role that row-level security filters, an unknown shop); the other shops are still checked.
  - On exit 1, change nothing by hand. Keep the output, look for the first journal of the day the difference began (Accounting, or `ledger_entries` by `created_at`), and report both. A shop that took an online payment in another currency before 049 shows a difference on `1100` or `2300`, because such money is not in the books.

- **Bangla receipts**: the Mushak 6.3 and receipt PDFs (`?lang=bn`) use Noto Sans Bengali from the `fonts-noto-core` package in the API image. On a host without that font the PDF falls back to English labels. Customer and supplier statements use the same font, and `uharfbuzz` to join the letters. The error log does not show requests the limit refused (the access log has their 429), nor upstream errors of checkout and payment notification addresses: it cannot be reformatted, so it would keep the signature.
- **Security headers**: `curl -I https://<shop>.<domain>/` must show `Strict-Transport-Security` and `Content-Security-Policy`, and `/api/docs` must answer 404. Browsers remember HSTS for a year: a domain that has sent it must keep working HTTPS.
- **Sign-in limit**: 5 wrong passwords for one account from one address within 15 minutes make that address wait 15 minutes; 50 from all addresses within an hour make the account wait everywhere. To help a user at once, reset their password on the staff page. The API trusts the address in `X-Real-IP`, which both gateways overwrite. Compose also publishes the API on port 8000: close that port in the firewall, because a direct caller can forge the address there.
- **Gateway**: `curl -I http://<shop>.<domain>/` must answer 308 to HTTPS, with no version in `Server`. TLS 1.2 and 1.3 only. The access logs leave out the query of checkout and payment notification addresses, and of referring pages; the API writes no access log of its own. A gateway line about a refused or failed request (`limiting requests`, `upstream`) can still show the whole address.
- **Request size**: the gateway and the API refuse a request body over 2 MB with 413; the product import keeps its own limit of 1 MB.
- **After the first deploy of V18** (tokens must name their user): everyone signs in again once. Pay links printed before it keep working; the code that accepts them can be removed after 2028-01-31 (`OLD_SIGNATURE_UNTIL` in `services/checkout_link.py`).
- **Shop logos** must be uploaded in the settings. A logo saved as an `http(s)://` address is blocked by the content security policy and does not show.

## Outside check and error reports

Nothing inside the server can tell you that the server is down. Set up a free monitoring service that sends e-mail alerts (for example UptimeRobot; read its terms first, as a free plan may not allow business use):

1. Create the account yourself and confirm the alert e-mail address.
2. Add an HTTP(S) check that expects status 200, every 5 minutes:
   - VPS: `https://<shop>.<domain>/api/health` (plain `/health` there reaches the web app, not the API).
   - Render: `https://<service>.onrender.com/healthz`.
3. Test it once: stop the service and wait for the e-mail.

| Check | Notices | Does not notice |
|---|---|---|
| VPS `/api/health` | server, gateway or API down; database down (503) | Redis down, failed backups, book differences, a disk filling up, one failing page |
| Render `/healthz` | container, gateway or API down | database down (the check runs no query), and everything in the row above |

On Render, do not point the check at `/api/health`: each call queries Neon and keeps it awake. A check every few minutes also keeps the Render service from sleeping, which uses free instance hours.

Errors from the API, the web app and the phone are listed on the platform admin page. They send no e-mail, so look there now and then. A row not seen for 90 days is deleted when the next new error is stored.

## Shop payments and closed shops

On the admin page, "Billing" records each shop's plan, fee, trial end and payments. The dunning button first shows which shops would become past due or suspended, and changes nothing until you confirm.

**Look at the admin page every week.** A closed (canceled or deleted) shop's data is kept for 90 days. The page lists the shops due within 14 days and the overdue ones. Nothing is deleted automatically. Export the shop, then delete it there. Deleted data stays in backups until those backups run out.

A shop with its own database cannot be deleted from the page. As the database owner:

1. Check that the shop is closed, and keep a copy if the shop should get one: `pg_dump -Fc -d <its database> -f <file>`.
2. `DROP DATABASE "<its database>";`
3. In the main database: `UPDATE platform.tenants SET dedicated_database_name = NULL WHERE subdomain = '<shop code>';`
4. Reload the admin page and delete the shop there. This removes the rows left in the main database and records the deletion.

## Payment & Webhook Configuration
- The IPN route is `POST /v1/tenant/payments/ipn/{gateway}?tenant=<subdomain>`. Behind OpenResty it is reached at `https://<tenant>.<root>/api/v1/tenant/payments/ipn/sslcommerz?tenant=<tenant>` (OpenResty strips `/api`).
- The API builds the gateway URLs from `STOREFRONT_PUBLIC_BASE_URL` (fixed 2026-11-22, master plan A2). For tenant `acme` with base `https://shop.example`:
  - IPN: `https://acme.shop.example/api/v1/tenant/payments/ipn/sslcommerz?tenant=acme`
  - Success, fail, cancel: `https://acme.shop.example/api/v1/storefront/checkout/return/success|fail|cancel`. This route accepts the gateway's POST and sends the browser on to `/checkout/result?status=...` on the web app.
  A base with a path (`https://shop.example/stores`) breaks these URLs, because OpenResty serves `/api/` only at the root. Before taking live payments, run one sandbox payment end to end (master plan X4).
- bKash and Nagad fail closed and Rocket returns 501 until provider contracts arrive.
- Ensure `HMAC` secrets and `Store ID` credentials match your gateway dashboards.

**A shop's own gateway accounts** are saved by its admin on the web Settings page (`PATCH /v1/tenant/settings`). The SSLCommerz store password, bKash app secret and password, and Nagad private key are encrypted with `SECRETS_KEY` and never sent back; the account IDs are returned to the admin only.

- Make the key once: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Set it in `.env`, or on Render under Environment.
- **Keep a copy of the key apart from the database backups.** Whoever has both can read the secrets. A lost key means every shop enters its secrets again.
- Without the key, or with another one, saving a secret is refused and online payment is switched off for shops with a saved one. The rest works.
- Secrets saved before the key existed still work. Encrypt them once; running it again changes nothing. For a shop with its own database it also encrypts the old copy left in the shared one:
  - Compose: `docker compose exec -e MIGRATE_DATABASE_URL=<owner URL, as in "Apply Migrations"> api python scripts/encrypt_secrets.py`
  - Render, in the service's Shell: `MIGRATE_DATABASE_URL=$(python -c "import os, sys; sys.path.insert(0, '/srv/render'); import start; print(start.api_env(dict(os.environ))['MIGRATE_DATABASE_URL'])") python scripts/encrypt_secrets.py`

## Backup and restore
The `backup` service in Compose backs up the main database and every shop's own database each night after 02:00 (Bangladesh time) with `pg_dump -Fc`. If the server was off or a backup failed, it tries again within the hour. It keeps the copies of the last 7 days and the first copy of each of the last 4 weeks, in the volume `backup_data`: `/backups/<database>/daily` and `/backups/<database>/weekly`. It does not run on Render; there, use Neon's own backups.

- **Back up now**, for example before a migration: `docker compose exec backup backup.sh`
- **Is the newest backup fresh?** `docker compose exec backup backup.sh check` exits 1 and logs an error when a database has no backup from the last 26 hours. The service runs it every hour, so errors are in `docker compose logs backup`, and `docker compose ps` shows the service as unhealthy. `GET /health` does not report backups.
- **Does it restore?** `docker compose exec backup restore-check.sh` restores the newest copy of each database to a throwaway database, compares the rows of every table with the counts taken during the backup, and drops it again. It reads plain and encrypted dumps. Run it once a month. It needs free space for one more copy of the largest database.
- **Copy off this server.** The volume is on the same disk as the database, and `docker compose down -v` deletes both. Either set the `BACKUP_S3_*` variables and `BACKUP_PASSPHRASE` in `.env` (off by default; nothing is sent unencrypted, and 7 daily and 4 weekly copies are kept there too), or copy the folder yourself: `docker compose cp backup:/backups ./shopper-backups`.
- **Encryption.** With `BACKUP_PASSPHRASE` set, each new dump is encrypted with GnuPG, AES-256, and named `.dump.gpg`; the `.counts` files (rows per table) are plain on this server. Without it, dumps are stored unencrypted and each backup logs a warning. Dumps made before it was set stay as they are until they run out. Keep the passphrase somewhere other than this server: without it, an encrypted dump cannot be opened. If you change it, keep the old one until the old dumps have run out.
- Backups do not contain `.env`, the certificates or the database roles. Keep a copy of `.env`; the roles are made by `database/init` on a new server.
- The folder of a database that no longer exists is not deleted by itself.

**Restore.** This replaces the whole database with the copy; everything entered after it is lost. Take a backup first if the database still opens.
1. On a new server, set up `.env`, run `docker compose up -d --build postgres backup`, and put the saved files back: `docker compose cp ./shopper-backups/. backup:/backups`, then `docker compose exec -u root backup chown -R backup:backup /backups`. The service has by then backed up the new, empty database too, so the newest file is not the one you want.
2. Stop the API: `docker compose stop api`
3. Choose a file: `docker compose exec backup ls /backups/shopper/daily`
4. Restore it (`backup.sh open` reads both `.dump` and `.dump.gpg`; an encrypted one needs `BACKUP_PASSPHRASE` set):
   ```bash
   docker compose exec backup bash -c "set -o pipefail; backup.sh open /backups/shopper/daily/<file> | pg_restore --exit-on-error --clean --if-exists --create -d postgres"
   ```
   Do the same for each shop with its own database, with a file from the same night.
5. Apply newer migrations if the copy is older than the code (see "Apply Migrations"), then `docker compose start api`.

A copy from S3 ends in `.dump.gpg`: put it in the same folder and restore it the same way, or open it elsewhere with `gpg -d -o <file>.dump <file>.dump.gpg`, which asks for the passphrase.

`infra/backup/test.sh <image>` tests all of this on a throwaway PostgreSQL and S3 server: it backs up, drops and restores scratch databases and compares every table. CI runs it on every push (job `backup-restore`). It has not yet been run against a real S3 provider.

---
## Before production (updated 2026-12-24)
Done: A2 (gateway URLs), A3 (money endpoint roles), C1 and C2 (tenant-qualified foreign keys), D1 to D3 (DB-backed tests, marketplace status), E1 to E4 (mobile POS talks to this API), I1 (shop deletion, 036). M2 (037 applied and tested on a scratch database) H2 (first CI run) and V5 (backups) are done too. V7 (signed Android app) is done too. Still needed from the [master plan](superpowers/plans/2026-11-13-master-plan.md): stages S to V, and the live checks in X4 (wildcard DNS and TLS, one SSLCommerz sandbox payment end to end, printed QR opens the right tenant).

---
**Status:** not yet production ready. Open work: [master plan](superpowers/plans/2026-11-13-master-plan.md). Requirement status: [tasks.md](../.specify/specs/shopper-platform/tasks.md); evidence: [task history](archive/2026-12-24-tasks-history.md).
