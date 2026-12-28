# Contributing to Shopper

This file covers how changes get into the repository.

## Before you start

- Read [AGENTS.md](AGENTS.md). It lists the commands and the rules that broke things before.
- Open work and its order are in the [master plan](docs/superpowers/plans/2026-11-13-master-plan.md). Check [open issues](https://github.com/shalin-rahman/Shopper/issues) so you do not duplicate work.
- For anything larger than a small fix, open an issue first.

## Run the tests

- API: `cd apps/api && python -m pytest -q`
- Web: `cd apps/shopper-web && npx ng test --watch=false --browsers=ChromeHeadlessCI && npx ng build`
- Mobile: `cd shopper-mobile && flutter test && flutter analyze`
- Lint: `cd apps/api && pip install -r requirements-dev.txt && ruff check .`; `cd apps/shopper-web && npm run lint`

API integration tests run only against a scratch database named `shopper_verify`. Never point them at a real or hosted database.

## How changes are made

1. Add or update a test for the change.
2. Strings in the web app go in both `en.json` and `bn.json`.
3. A new migration takes the next free number, uses one `BEGIN; ... COMMIT;`, is safe to rerun, and has a static test.
4. A new environment variable goes in `.env.example` and `docs/DEPLOY.md`.

## Pull requests

- One concern per PR. Link the issue.
- Say what you tested and how.
- If an AI agent wrote part of the change, say so.

## Security issues

Do not open a public issue. See [SECURITY.md](SECURITY.md).

## Code of conduct

See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
