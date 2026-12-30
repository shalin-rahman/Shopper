# shopper_mobile

Flutter POS app for Shopper. It keeps products and sales in a local database (drift) and sends finished sales to the API with offline-punch.

## Commands
- `flutter pub get`
- `flutter test` and `flutter analyze` (2026-12-26: 162 passed, analyze clean)
- `flutter run --dart-define=SHOPPER_API_URL=http://10.0.2.2:8000` (dev against local API with `ALLOW_TENANT_OVERRIDE=true`)
- `flutter run` without `SHOPPER_API_URL` stops at the start: the app has no default address.
- `flutter run --release` needs an `https://` address, and the signing key below or `SHOPPER_DEBUG_SIGNING=1` to try it on your own phone. Never give an APK signed with the debug key to a shop.

## Data on the phone
Sales, stock and customers (names, phones, dues) are in the app's local database; the sign-in token is in secure storage. The database is not encrypted by the app: it relies on Android's storage encryption, so give each till a screen lock. Android backup and copying to a new phone are turned off. Signing out empties the database; it is refused while sales are not synced.

## Release build
Shops get one APK, signed with the owner's own key. Android accepts an update only when it has the same key and the same application id (`com.shopper.shopper_mobile`). Uninstalling the app deletes sales that are not synced.

### Make the key (once, by the owner)
Do this yourself. No coding agent may make, read or store the real key or its password. In `shopper-mobile/android`:

```
keytool -genkeypair -v -keystore shopper-release.jks -alias shopper -keyalg RSA -keysize 4096 -validity 10950
```

It lasts 30 years and asks for one password. Without Java on the computer, run it through Docker from the same folder (PowerShell):

```
docker run --rm -it -v "${PWD}:/key" -w /key ghcr.io/cirruslabs/flutter:3.41.5 keytool -genkeypair -v -keystore shopper-release.jks -alias shopper -keyalg RSA -keysize 4096 -validity 10950
```

1. Keep two copies of `shopper-release.jks` and its password **outside this computer**. If the key is lost, every phone must uninstall and reinstall the app.
2. Copy `key.properties.example` to `key.properties` and fill in the password, twice. Git ignores both files.

### Build
1. Raise the version in `pubspec.yaml` (`1.0.1+2`: the number after `+` must go up each time) and commit. The script refuses uncommitted changes.
2. Run it in `shopper-mobile` with the address of your server:

```
bash tool/build_release.sh 'https://{tenant}.your-domain/api'
```

   Without Flutter on the computer, from the repository root (PowerShell). Give Docker about 8 GB of memory. The build tools are downloaded each time, so allow 10 minutes or more:

```
docker run --rm -v "${PWD}:/src" -w /src/shopper-mobile -e GRADLE_OPTS="-Dorg.gradle.jvmargs=-Xmx3g" ghcr.io/cirruslabs/flutter:3.41.5 bash tool/build_release.sh 'https://{tenant}.your-domain/api'
```

3. The script prints the version, the SHA-256 of the file and the signing certificate. The certificate SHA-256 must be the same for every release: write it down the first time.
4. Copy `build/symbols/<version>/` and keep it with the APK of that release: the app is obfuscated, and `flutter symbolize -i <crash.txt> -d <the .symbols file>` needs it. `flutter clean` deletes it.
5. Install the APK (`build/app/outputs/flutter-apk/app-release.apk`) on one phone over the old version before giving it to shops.
6. Tag the commit with the command the script prints (`app-v<version>`). The next build checks its version against the highest tag.

### Phones that have a test build
A test build has another key, so the signed app cannot replace it.
1. Open the app online and sync.
2. Check on the home screen that unsynced sales is 0. If it is not, stop: uninstalling deletes them.
3. Uninstall, then install the signed APK and sign in.

### Test build for your own phone
For trying the app against the API on your computer. Never give this APK to a shop.
1. Find the computer's address on the Wi-Fi (`ipconfig`, for example `192.168.1.20`). The API must run on port 8000 with `ALLOW_TENANT_OVERRIDE=true`.
2. Make a debug build, as a release build takes only `https://`: `flutter build apk --debug --dart-define=SHOPPER_API_URL=http://192.168.1.20:8000` (the APK is `app-debug.apk`). Without `{tenant}` in the address, the shop goes in the `X-Shopper-Tenant` header. If the computer's address changes, build again.
3. Windows blocks the phone until port 8000 is open. In PowerShell as administrator: `New-NetFirewallRule -DisplayName "Shopper phone test 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -RemoteAddress LocalSubnet -Action Allow`. Remove it afterwards with `Remove-NetFirewallRule -DisplayName "Shopper phone test 8000"`.
4. Open `http://192.168.1.20:8000/health` in the phone's browser before installing.

Every new container or computer makes its own debug key. To test an update over an older version, build both APKs in the same container.

A build in Docker can use several GB of memory, and Windows then enlarges its pagefile on C:. With 16 GB of memory, keep about 10 GB free on C:, run no other heavy job, and limit Gradle in `~/.gradle/gradle.properties` inside the container: `org.gradle.jvmargs=-Xmx2g`, `org.gradle.workers.max=3`, `kotlin.compiler.execution.strategy=in-process`.

## Package updates
- Flutter is pinned to 3.41.5, which fixes `intl` at 0.20.2 and `meta` at 1.17.0. So `intl` 0.20.3, `build_runner` 2.16.2, `drift_dev` 2.34.6 and `drift` 2.35.0, or newer, cannot be installed. `.github/dependabot.yml` ignores them; review that list when the Flutter version changes.
- `drift_flutter` 0.3 and `sqlite3_flutter_libs` 0.6 move the app to `sqlite3` 3. Tests pass and the APK builds with them (2026-12-24), but they are not merged. First check on a phone: an update over the old app keeps the saved data, and an offline sale syncs. For the web build, also check `web/sqlite3.wasm` and `web/drift_worker.js`; Dependabot does not update them.

## API configuration (E1–E3)
- `ApiConfig.baseFor(tenant)` resolves `SHOPPER_API_URL` (required when building; tests set theirs in `test/flutter_test_config.dart`) and appends `/v1`.
- Requests include `X-Shopper-Tenant` and, after POS catalog sync returns `branch_id`, `X-Shopper-Branch`.
- Login posts `{username, password}` to `/v1/tenant/auth/login` after saving the shop code (tenant), decodes JWT claims (`uid`, `role`, `exp`), and clears expired/401 sessions without refresh.
- Product sync calls `GET /v1/tenant/pos/sync` and stores catalog items and `branch_id` locally.
