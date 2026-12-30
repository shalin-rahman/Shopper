# How we release

There are two releases: the **server** (website and API) and the **phone app** (APK). Release the server first when a change needs both.

## Before any release
- [ ] All checks pass (commands in [AGENTS.md](../AGENTS.md), "Commands").
- [ ] The documents match the change.

## Server
1. If the release has migrations that rewrite data, take a backup first (a Neon branch or backup on Render; "Backup and restore" in [DEPLOY.md](DEPLOY.md) on a VPS).
2. Read the migration notes in [DEPLOY.md](DEPLOY.md), "Deployment Steps". Some need the old API stopped (049 to 051 together).
3. Deploy:
   - **Render:** push to `dev`. Render deploys after the GitHub checks pass. New migrations run at start; if one fails, the old version keeps running.
   - **VPS:** follow [DEPLOY.md](DEPLOY.md), "Deployment Steps".
4. Check `https://<shop address>/api/health`, then sign in and open one sale.
5. If `render.yaml` or settings changed, check them in the Render dashboard.

## Phone app
The full steps and the signing key are in [shopper-mobile/README.md](../shopper-mobile/README.md), "Release build". In short:

1. Raise the version in `shopper-mobile/pubspec.yaml` and commit.
2. Build with `tool/build_release.sh` and your server address.
3. Check that the signing certificate SHA-256 is the same as last time.
4. Keep the APK together with its `build/symbols/<version>/` folder.
5. Install it over the old version on one phone. Make a sale and sync it.
6. Tag the commit `app-v<version>`.
7. Share the APK.

The server address is built into the app. A different server needs a new APK.

## Sharing the APK
Never add an APK to the repository.

| Way | Good for | Note |
|---|---|---|
| File over USB, Bluetooth or chat | One or two phones | No link to manage. |
| Google Drive link, shared only with named people | A few testers | You can remove access later. |
| GitHub Release | A signed release for shops | The repository is public, so **anyone** can download it. It also creates a tag. The owner does this. |

On the phone: open the file, allow "Install unknown apps" for the app that opened it, then install.

A test APK (debug key) cannot be updated by a signed APK. Before changing from one to the other, sync and check that **Not synced** is 0, then uninstall and install.
