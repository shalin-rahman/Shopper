# Agent notes

What a coding agent needs beyond [AGENTS.md](../AGENTS.md), the master plan and the other docs. The repository is public: no secrets, personal data or lists of real businesses here.

## How the owner works
- Commit and push only when asked; do not offer. Leave changes in the working tree and say so.
- Update every doc a change makes out of date in the same session, editing only the changed lines. A problem found on the way gets a plan session or a "Blocked and deferred" entry, not only a mention.
- A period, limit or rounding rule is a per-shop setting with a sensible default ("configurable" means this). Law and VAT rules stay fixed; where the law leaves a choice (which VAT forms, the address on 6.3), it is a setting (D45 to D47). If another meaning is possible, ask.
- Ask open decisions with the options explained, the recommended one first.
- Read little: search, then read only the functions the session's **Read first** line names, about 150 lines at a time. In a merged session, finish one half before reading for the other.
- For browser checks use the `agent-browser` CLI (skill in `.claude/skills/agent-browser`), not Playwright. `npm run e2e` stays Playwright.
- Review reports and where each item went are in `docs/archive/reviews.md`; add a new review there.
- The first target market is independent shops in Munshiganj municipality, not brand or chain shops: aim pilot and demo data at them.

## Running and testing without local tools
For a machine with Docker and Node but no Flutter, PostgreSQL, Android SDK or the API's Python packages (the owner's Windows PC). In Git Bash set `MSYS_NO_PATHCONV=1` for container paths (it breaks `git -C /d/...`; use `cd`, and host Python given a `/tmp/...` path; do not `export` it).

**Two sessions in one folder:** look at `git status` before editing and before believing a failure. To test your own change alone, copy `git archive HEAD` to a temporary folder, add your changed files and mount that.

**API**
- Image `shopper-u1-api`: `python:3.12-slim` with `fonts-noto-core` (without it the Bangla PDF tests fail or skip), `requirements.txt`, `requirements-dev.txt` and `uharfbuzz` (the `apps/api` image has no pytest). Run `ruff check .` in it too. `requirements.txt` says how to regenerate `requirements.lock`. Also use it for `export_openapi.py`: mount the repository and use `--entrypoint python`.
- Database: `postgres:16-alpine` with `POSTGRES_DB=shopper_verify`, `database/init` mounted at `/docker-entrypoint-initdb.d` and `database/migrations` at `/migrations` (init applies all migrations); create `shopper_verify_app` (NOBYPASSRLS, in role shopper_app).
- Integration: `MIGRATE_DATABASE_URL` as the `postgres` superuser, else "permission denied for table staff"; `REDIS_URL=` empty. Tests can run twice on one database.
- A token made in a test needs `sub`, `exp` and `tid`, or it is refused (`_make_token` in `tests/conftest.py` has them).
- Unit: without `JWT_SECRET_KEY`, `DATABASE_URL` and `MIGRATE_DATABASE_URL`, else 33 fail with 401.
- All integration tests in about 4.5 minutes: `bash apps/api/scripts/integ.sh` (or name files). The counts of the parts must add up to the total in AGENTS.md plus the new tests. It uses fixed container names, so check `docker ps` for `integ-db*` first. Remove a database container with `docker rm -fv`, or its volume stays.

**Web** (runs directly on the host)
- Run it when the API containers are idle, or Chrome disconnects. Run `npx ngc -p tsconfig.app.json --noEmit` first: a template error makes e2e wait 3 minutes, and `tsc` does not see it.
- `E2E_SHOTS=1` saves pages to `test-results/shots`: look at them, layout faults pass the tests. The folder is emptied at each run. Unknown tenant routes answer `[]`: stub a route that returns an object.
- Forms use the shared `.form-card`, `.form-grid`, `.form-row` and `.form-actions` of `styles.scss`, and mobile fields take their padding from `inputDecorationTheme`: no per-form spacing or `contentPadding` (V39).
- In Git Bash, `npx playwright test -g "/settings"` needs `MSYS_NO_PATHCONV=1`, else no test is found. In a screenshot of a long form, hide `.savebar`, which covers the fields.

**Dependency audit** (`.github/workflows/audit.yml`): a fault that cannot be fixed goes in `EXCEPTIONS` with its ID, a last day at most 90 days ahead, and a reason. After that day the check fails.

**Mobile**
- Image `ghcr.io/cirruslabs/flutter:3.41.5` (3.50.4 does not resolve): `flutter pub get && flutter analyze && flutter test` on a copy of the tracked files, with `docs/openapi.json`, `apps/api/tests/unit/line_money.json` and `discount_vat.json`. `app_database.g.dart` is tracked: after a table change run `dart run build_runner build --delete-conflicting-outputs` in that container and copy it back.
- To test an uncommitted tree without filling C:, keep one container running with tmpfs at `/work` and `/tmp` and `shopper-mobile`, `docs` and `apps/api/tests/unit` mounted read-only; copy them into `/work` before each run (the copy keeps files deleted at the source).
- `release_build_test.dart` reads build files: a test container also needs `android/.gitignore`, the Gradle file, the manifest and the extraction rules.
- Traps: a new field on synced products needs a new name for the `catalog_since` preference (`app_preferences.dart`, now `catalog_since_3`), or products already on a phone never get it, and `/pos/sync` must select the column too; a widget test builds a lazy list only as far as the view, so enlarge `tester.view.physicalSize`; `test/api_paths_test.dart` checks every API path of the till against `docs/openapi.json`.
- A release APK there takes 7 to 15 minutes and 14 GB of Docker disk: `GRADLE_OPTS="-Dorg.gradle.jvmargs=-Xmx3g"`, 3 Gradle workers. With little space on C:, use `-Xmx2g` and 2 workers (a larger heap grew Windows' page file until C: was full) and stop the container if C: drops under 900 MB. To install over an earlier APK, first copy its debug key to `/root/.android/`: each container makes its own.

**Whole Compose stack:** use a throwaway project (`-p`), an `--env-file` and an override that moves the ports (`!override`); set `SHOPPER_POSTGRES_DB=shopper_verify`, both database URLs (registration needs `SHOPPER_MIGRATE_DATABASE_URL`) and `down -v` after.

**Other:** backups, `bash infra/backup/test.sh <image>`. Render image, `infra/render/smoke.sh` in Git Bash **without** `MSYS_NO_PATHCONV`, else "the app did not start". CI results: the public GitHub REST API (job logs need sign-in).
- A till widget test that reports a `RenderFlex` overflow does not name the widget through `takeException()`: set `FlutterError.onError` around the `pump` to print the details.
- **Till in a browser** (desk check, no phone): `flutter build web --profile --no-web-resources-cdn --dart-define=SHOPPER_API_URL=<local API>` (release needs https; API on the scratch DB with `ALLOW_TENANT_OVERRIDE=true` and CORS for the page). In agent-browser, `document.querySelector('flt-semantics-placeholder')?.click()` gives refs. Sync runs on a connectivity change (`set offline on`/`off`) or "Sync now"; restarting the API does not trigger it. Camera, printer and app close need a phone.

## Traps in the code
These add to "Rules that broke things before" in AGENTS.md.
- A repeated `once_per_request` call reruns the whole transaction after a clash on any unique index, because an equal payment also clashes on `payment_no`.
- A new write route goes in ROWS or EXCEPTIONS of `test_role_matrix.py`. `app.routes` is not flat (FastAPI 0.168 nests routers): `_flat` there walks it.
- Unit fakes of a route that posts to the ledger use `tests/unit/ledger_fake.py`. To test an IPN, patch `routers.payments.get_gateway` (`test_ledger_sales.py`).
- Quantities: `require_qty` comes after the `request_id` repeat check, so a repeat of an old request is still answered; returns pass `left`. Unit names are compared in NFC.
- Ledger: reference type `opening` belongs to migration 051 and `/accounts/opening` (051 skips a shop that has one); opening dues post `opening_due`. A product with opening stock posts a `stock_opening` journal, so count journals by type in tests. Stock on supplier credit makes a received `DR-` order.
- Books (`routers/books.py`): profit and loss reads `4000`, `5000`, `5001` and `5002` by code, the balance sheet every account by type. A new income or expense account must be added to profit and loss.
- `check_books.py`: the random run takes about 10 seconds; change `SEED` in a copy to look for faults. The Render shell has no `MIGRATE_DATABASE_URL`: DEPLOY.md has the command.
- Statement PDF: keep a word in one shaped Bangla font (`_marked` in `statement_pdf.py`), else it comes out garbled.
- A shop's own database: provisioning needs the database owner as migrate role and a suspended shop (409). It copies, compares counts, then switches; `/tenants/migrate` only copies. `run_migrations.py` also updates every shop's own database.
- `services/brand_data.py`: only append, because SKUs come from the position.
- Mobile: a stock change refused with 403 stays on the phone, is skipped until the next sign-in or restart, does not block logout but blocks switching shop. Unsynced sales block logout.
- Release `066` with its API, after the migrations. Release order: migrations, then the API (image rebuilt), then web and app. A push can deploy to Render by itself: push when no shop is selling.
- The gateways send a content security policy (V9): no inline scripts, no outside images or fonts. `e2e/csp.spec.ts` opens each page under it; add a new page there.
- The API trusts `X-Real-IP` for the sign-in limit; only the gateways may set it.
- Web lockfile: Docker and CI use Node 20 (npm 10), which refuses a lock written by npm 11 (`npm ci`: missing from lock file). After a dependency change, run `npm install --package-lock-only --ignore-scripts` in `node:20-alpine` mounted on `apps/shopper-web`.
- Web (Angular 21): `provideZoneChangeDetection()` in `main.ts` is needed, the app is not zoneless. `ng update` rewrites templates and `standalone` flags; revert what the upgrade does not need.
- Web build: two identical inline `styles` strings in one file leak an esbuild context, and `ng build` writes its output but never exits. Use `host: { style: ... }` or make them differ.
- Playwright stops with ENOSPC on a full disk. `npx ng cache clean` in `apps/shopper-web` frees the build cache.
- `npm run e2e` fails every test with "Executable doesn't exist" when the Playwright browser cache was cleared: `npx playwright install chromium-headless-shell` in `apps/shopper-web`.

- Every staff sign-in costs one bcrypt check; the platform owner's hash is checked only for that username. A till sync computes dues only for changed customers. Keep both (D50, `scripts/load_check.py`).
- The nginx error log cannot be reformatted and prints the request line and referrer: signed links have their own `location` with `error_log ... crit`, refused requests log at `info`, and `Referrer-Policy` stays `strict-origin`. A new signed path goes into those locations and the access-log map.
- Do not rewrite `en.json`/`bn.json` with `JSON.stringify`: it expands the one-line objects. Edit the lines.
- Storefront orders (`/shop`, `routers/orders.py`): the public POST has its own nginx rate zone in both gateway configs; an order takes no stock until staff accept.

## Not tried
Besides the phone checks (X7 in `tasks.md`): receipts on a real printer (Bangla image slices of at most 360 px, 80 mm), backups with a real S3 provider, the link check on GitHub. Before merging `drift_flutter` 0.3 (it moves to `sqlite3` 3), update over the old version on a phone and check saved data, an offline sale and sync.
- `docs/USER_MANUAL.md` and `docs/USER_MANUAL.bn.md`: change both, in step with screen names. Not checked screen by screen in a browser or on a phone.
