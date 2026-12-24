# shopper_mobile

Flutter POS app for Shopper. It keeps products and sales in a local database (drift) and sends finished sales to the API with offline-punch.

## Commands
- `flutter pub get`
- `flutter test` and `flutter analyze` (pending re-verification after E1–E4 updates)
- `flutter run --dart-define=SHOPPER_API_URL=http://10.0.2.2:8000` (dev against local API with `ALLOW_TENANT_OVERRIDE=true`)
- `flutter run` (defaults to `https://{tenant}.shopper.com/api`)
- `flutter run --release` needs the signing key below, or `SHOPPER_DEBUG_SIGNING=1` to try it on your own phone. Never give an APK signed with the debug key to a shop.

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
4. Install the APK (`build/app/outputs/flutter-apk/app-release.apk`) on one phone over the old version before giving it to shops.
5. Tag the commit with the command the script prints (`app-v<version>`). The next build checks its version against the highest tag.

### Phones that have a test build
A test build has another key, so the signed app cannot replace it.
1. Open the app online and sync.
2. Check on the home screen that unsynced sales is 0. If it is not, stop: uninstalling deletes them.
3. Uninstall, then install the signed APK and sign in.

## API configuration (E1–E3)
- `ApiConfig.baseFor(tenant)` resolves `SHOPPER_API_URL` (default `https://{tenant}.shopper.com/api`) and appends `/v1`.
- Requests include `X-Shopper-Tenant` and, after POS catalog sync returns `branch_id`, `X-Shopper-Branch`.
- Login posts `{username, password}` to `/v1/tenant/auth/login` after saving the shop code (tenant), decodes JWT claims (`uid`, `role`, `exp`), and clears expired/401 sessions without refresh.
- Product sync calls `GET /v1/tenant/pos/sync` and stores catalog items and `branch_id` locally.
