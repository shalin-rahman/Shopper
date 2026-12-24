# Review of uncommitted work on dev_gStudio (2026-12-11)

Read this before you continue sessions E1–G3 of the master plan (`2026-11-13-master-plan.md`).
It lists what the uncommitted work on branch `dev_gStudio` does, what is wrong with it, and the order to fix it.
Nothing was changed by the review. Nothing is committed.

## State in one paragraph

Code for E1–E4 (mobile), F1 (web branches page), F2 (invoice branch, migration 034) and G1 (CI) is in the tree.
The plan's Tracker still lists E1–G3 as `todo`, while AGENTS.md says `doing`.
README, spec.md and tasks.md were rewritten as if G3 had already run; that breaks the G3-only docs rule.
Some "done" claims in them are false (see Docs below).
An AI Studio export (an Express mock server and npm workspace files) was also dropped into the repo root.

## Test results on 2026-12-11

| Suite | Command | Result |
|---|---|---|
| API unit | `cd apps/api && python -m pytest -q` | 375 passed, 36 skipped, **1 failed**: `test_openapi_current` (no `docs/openapi.json`) |
| API integration | see AGENTS.md | **not run**; migration 034 is not applied to `shopper_verify` |
| Web unit | `cd apps/shopper-web && ./node_modules/.bin/ng test --watch=false --browsers=ChromeHeadless` | 101 of 101 passed |
| Web build | `./node_modules/.bin/ng build` | passes; only the old settings-page scss budget warning (2.92 kB vs 2 kB) |
| Mobile | `cd shopper-mobile && flutter analyze && flutter test` | analyze clean; 18 passed, **2 failed** (see 2 and 5 below) |

`npx ng ...` now fails with "could not determine executable to run". The new root `package.json` (npm workspaces) is the likely cause. Call `./node_modules/.bin/ng` from `apps/shopper-web` until that file is removed.

## Important findings

1. **Migration 034 backfills old invoices to the main branch.**
   `database/migrations/034_invoice_branch.sql` sets `branch_id` of every old invoice to the tenant's main branch.
   Before 034, issue took stock from the request's branch. So cancel or sales return of an old invoice now restocks
   main, not the branch the stock left. The `stock_transactions` fallback in `_restock_at_sale_cost`
   (`apps/api/routers/invoices.py`) never runs, because `branch_id` is never null after the backfill.
   Fix: backfill from the sale's `stock_transactions.branch_id` first, then fall back to main.
   The plan's F2 step text has the same flaw; correct it too. Add a case to `test_migration_034.py`.

2. **`docs/openapi.json` is missing.** `apps/api/scripts/export_openapi.py` exists but was never run.
   This fails `test_openapi_current` (API) and `api_paths_test.dart` (mobile).
   Fix: run `python apps/api/scripts/export_openapi.py` and rerun both tests.

3. **Mobile login screen is not wired in.** `shopper-mobile/lib/main.dart:73` has `home: const MainNavigation()`.
   `LoginScreen` (`lib/screens/login_screen.dart`) is only referenced from `app_router`, so the app never shows it.
   Its strings are hard-coded English; move them to the app's localization.

4. **Logout keeps tenant and branch.** Logout only calls `clearAuthToken`. The saved tenant code and branch id stay,
   so the next user on the device starts in the old shop and branch. Clear them too, or decide (D6) that the shop code stays.

5. **Tenant code is saved before login succeeds.** `api_client.dart:140` calls `setTenantCode` before the login
   response is checked. A wrong shop code is kept after a failed login. Save it only after success.

6. **UTF-8 decoding.** `api_client.dart` reads `response.body`, which decodes as latin1 when the server sends no charset.
   Bangla product names break. Use `utf8.decode(response.bodyBytes)`. The failing test
   `test/data/sources/remote/api_client_auth_test.dart` (fetchPosCatalog) shows it.

7. **Expired tokens are not handled.** A 401 on any call does not clear the token or send the user to login.

## Smaller findings

- Web branches page: the active toggle stays flipped when the save fails. Reset it on error.
- Web branches page uses hard-coded `text-red-600`. Use a `--shopper-*` token class from `src/styles.scss`.
- Some new markup uses `shopper-*` Tailwind classes with `/opacity`; those emit nothing (see memory note on web theme).
- `e2e/fixtures.ts` now fakes an admin JWT for every test (was manager). Role checks for manager pages are no longer
  covered. Give the branches test its own admin fixture and keep manager as the default.

## Docs and housekeeping

- Plan Tracker says E1–G3 `todo`; AGENTS.md says `doing`. AGENTS.md also dropped the rule that only G3 edits
  README/DEPLOY/spec/tasks. Put the rule back.
- tasks.md, spec.md and README claim: G2 done, `docs/openapi.json` exists, DB integration passed ([x]), and
  "live /branches checks on port 3000". Port 3000 is the AI Studio mock (`server.mjs`), not the API. None of these hold.
  README also lost the link to the master plan.
- `.github/workflows/ci.yml` triggers on `dev2`; work is on `dev` / `dev_gStudio`. Check which branch CI should watch.
- G2 not done: `apps/api/fix_kwargs.py`, `fix_routers.py`, `fix_sql.py`, `refactor.py`, `scratch/clean_emojis.py` still exist.
- About 160 of the ~200 files marked modified have no content change (file mode or line-ending stat only).
  `git diff --stat` shows the real ones. Do not commit the empty ones by hand.

## AI Studio export (not in the plan)

Untracked: root `package.json`, `bun.lock`, `server.mjs`, `.aistudio/`, `public/assets/aistudio/.env_020a2e98.example`,
`.github/.github/workflows/ci.yml`, root `TODO.md`, `ShopperRequirments.txt` / `.docx`.
`server.mjs` is an in-memory mock backend with plaintext demo passwords and a fallback JWT secret.
Ask the user before deleting; then remove them or move them out of the repo. The root `package.json` breaks `npx ng`.

## Fix order

1. Migration 034 backfill (finding 1) → verify: `test_migration_034.py`, then apply 034 to `shopper_verify`
   and run the integration suite, including `test_invoice_uses_its_creation_branch_even_when_issued_from_another`.
2. Export OpenAPI and fix UTF-8 decoding (findings 2, 6) → verify: API unit all green, `flutter test` all green.
3. Mobile login wiring, logout, tenant save, 401 handling (3, 4, 5, 7) → verify: `flutter test`, `flutter analyze`, a run on a device or emulator.
4. Web small fixes → verify: `ng test`, `ng build`, e2e (`npm run e2e`), page at 360 px in Bangla.
5. Remove the AI Studio files (after the user agrees) → verify: `npx ng build` works again.
6. Do G2 for real (delete the scripts) → verify: API unit suite.
7. Set each Tracker row to `done` only after its checks pass. Bring AGENTS.md, README, spec.md and tasks.md back in
   line with the Tracker; leave the final rewrite to G3.

## Fourth review pass (2026-12-11, later)

Fixed:
- Shop code went straight into the API hostname, so `evil.com/#` sent the login elsewhere. `ApiConfig.baseFor` and
  `LoginParams.validate` now accept one DNS label only. Tests: `api_config_test.dart`, `login_usecase_test.dart`.
- An offline POS was locked out once its 60-minute token expired and the app restarted. A cold start with an expired
  token and no network now opens the POS in offline-only mode with a banner; sales queue as usual. The first online
  API call ends the session and the user signs in to sync. Tests: `auth_bloc_test.dart`, `api_client_auth_test.dart`.
  Offline-only mode has no time limit and works only if the user did not log out.
- README, spec.md, tasks.md and DEPLOY.md reverted to HEAD (G3-only rule). DEPLOY.md keeps the new env-var lines
  `REDIS_IPN_TTL_SECONDS`, `SSLCOMMERZ_STORE_ID`/`SSLCOMMERZ_STORE_PASSWORD` and `SHOPPER_API_URL`. Its migration
  section still says 034 is "added later"; G3 updates it.

Minor items, all fixed the same day:
- 034 adds the branch FK in one plain `ADD CONSTRAINT` (no `NOT VALID` then `VALIDATE` in the same transaction).
  Issued invoices of a tenant with no main branch now fall back to its oldest branch. Static test updated.
- `export_openapi.generate_schema()` puts `TESTING` back as it found it. Test: `test_openapi_current.py`, whose
  stale-file message now names the FastAPI and pydantic versions.
- Mobile clears the branch on a shop switch only in `AuthRepositoryImpl.login`; the copy in `ApiClient.login` is gone.
- Logout can now discard unsynced data: when logout is refused, Settings asks "Delete unsynced sales?" and a confirm
  sends `LogoutRequested(discardUnsynced: true)`. Strings in en and bn. Tests: `auth_bloc_test.dart`,
  `api_client_auth_test.dart`.
- CI keeps `dev2`: the G1 plan asks for it and the branch is live. New `apps/shopper-web/karma.conf.js` adds a
  `ChromeHeadlessCI` launcher with `--no-sandbox`; `angular.json` points at it and CI uses it. Local runs keep
  `--browsers=ChromeHeadless`.
- 150 files that matched HEAD byte for byte after Git's line-ending filter, plus the BOM-only changes to
  `shopper-mobile/analyze*.txt`, `errors.txt` and `fix_ui.py`, were restored to HEAD. `git status` now lists only
  real changes.
- New API tests: a legacy invoice with no `branch_id` skips the branch check and restocks at the sale's branch, for
  cancel (`test_invoice_issue.py`) and return (`test_credit_note_vat.py`).

Checks after this pass: API unit `408 passed, 36 skipped`; `flutter test` 47 passed, `flutter analyze` clean;
`ng test --browsers=ChromeHeadlessCI` 101 of 101 passed; CI YAML and `angular.json` parse. Not run: migration 034 on
`shopper_verify` and the integration suite.
