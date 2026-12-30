#!/usr/bin/env bash
# Builds the signed APK for shops. See "Release build" in shopper-mobile/README.md.
# It does not tag, commit or upload anything.
set -euo pipefail

fail() { echo "build_release: $*" >&2; exit 1; }

[ $# -eq 1 ] || fail "usage: bash tool/build_release.sh 'https://{tenant}.your-domain/api'"
api_url=$1
case "$api_url" in
  https://?*) ;;
  *) fail "the API address must start with https://" ;;
esac
# The app itself refuses any other place for {tenant} (lib/core/config/api_config.dart).
case "$api_url" in
  'https://{tenant}.'?*) ;;
  *'{tenant}'*) fail "{tenant} must start the host, as in https://{tenant}.example.com/api" ;;
esac

cd "$(dirname "$0")/.."

dirty=$(git status --porcelain) || fail "git status failed"
[ -z "$dirty" ] || fail "commit or stash these changes first:
$dirty"

version=$(sed -n 's/^version:[[:space:]]*\([^[:space:]]*\).*$/\1/p' pubspec.yaml)
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+\+([0-9]+)$ ]] || fail "pubspec.yaml needs a version like 1.0.0+1, found '$version'"
code=$((10#${BASH_REMATCH[1]}))

# Android refuses an update whose versionCode is not higher than the installed one.
tags=$(git tag --list 'app-v*') || fail "git tag failed"
last_code=0
last_tag=
while IFS= read -r tag; do
  [ -n "$tag" ] || continue
  [[ $tag =~ ^app-v[0-9]+\.[0-9]+\.[0-9]+\+([0-9]+)$ ]] || fail "cannot read a version code from tag '$tag'"
  tag_code=$((10#${BASH_REMATCH[1]}))
  if [ "$tag_code" -gt "$last_code" ]; then last_code=$tag_code; last_tag=$tag; fi
done <<< "$tags"
[ "$code" -gt "$last_code" ] || fail "version code $code is not above $last_code ($last_tag); raise the number after + in pubspec.yaml and commit"

[ -f android/key.properties ] || fail "android/key.properties is missing; see \"Release build\" in README.md"
unset SHOPPER_DEBUG_SIGNING

sdk=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
[ -n "$sdk" ] || fail "set ANDROID_HOME to the Android SDK folder"
apksigner=$(ls -d "$sdk"/build-tools/*/apksigner* 2>/dev/null | sort -V | tail -n 1 || true)
[ -n "$apksigner" ] || fail "no apksigner in $sdk/build-tools"

apk=build/app/outputs/flutter-apk/app-release.apk
rm -f "$apk"
flutter pub get --enforce-lockfile
symbols="build/symbols/$version"
flutter build apk --release --obfuscate --split-debug-info="$symbols" --dart-define="SHOPPER_API_URL=$api_url"
[ -f "$apk" ] || fail "the build made no $apk"

certs=$("$apksigner" verify --print-certs "$apk") || fail "the APK signature does not verify"
case "$certs" in
  *"CN=Android Debug"*) fail "the APK is signed with the debug key; do not give it to a shop" ;;
esac

echo
echo "APK:      $PWD/$apk"
echo "Version:  $version (last tag: ${last_tag:-none})"
echo "API:      $api_url"
echo "Symbols:  $PWD/$symbols (keep them with the APK; without them a crash report cannot be read)"
echo "SHA-256:  $(sha256sum "$apk" | cut -d ' ' -f 1)"
echo "$certs"
echo
echo "After you give it to shops, tag this commit: git tag 'app-v$version'"
