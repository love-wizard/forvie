#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
app_root="$repo_root/apps/ios"
build_root="${WILDBOUND_PLAYTEST_BUILD_ROOT:-/tmp/wildbound-playtest}"
derived_data="${WILDBOUND_PLAYTEST_DERIVED_DATA:-/tmp/wildbound-playtest-build}"
team_id="${WILDBOUND_TEAM_ID:-3WZ3M92KDJ}"

mkdir -p "$build_root"
xcodegen generate --spec "$app_root/playtest.yml" --project "$build_root" \
  --project-root "$app_root"
cp "$app_root/PlaytestInfo.plist" "$build_root/PlaytestInfo.plist"
xcodebuild build -project "$build_root/WildboundPlaytest.xcodeproj" \
  -scheme WildboundApp -configuration Release -destination 'generic/platform=iOS' \
  -derivedDataPath "$derived_data" -quiet DEVELOPMENT_TEAM="$team_id"

app="$derived_data/Build/Products/Release-iphoneos/WildboundApp.app"
codesign --verify --deep --strict "$app"
if [[ "$(/usr/libexec/PlistBuddy -c 'Print :WildboundHealthImportEnabled' \
    "$app/Info.plist")" != "false" ]]; then
  printf 'Playtest health-import capability flag is not false.\n' >&2
  exit 1
fi
entitlements="$(codesign -d --entitlements :- "$app" 2>/dev/null)"
if [[ "$entitlements" == *"com.apple.developer.healthkit"* ||
      "$entitlements" == *"com.apple.security.application-groups"* ||
      "$entitlements" == *"com.apple.developer.applesignin"* ]]; then
  printf 'Playtest unexpectedly includes full app entitlements.\n' >&2
  exit 1
fi
printf '%s\n' "$app"
