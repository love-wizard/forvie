#!/usr/bin/env bash
set -euo pipefail
script_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$script_dir/../apps/ios"
xcodegen generate
if [[ -n "${WILDBOUND_SIMULATOR_UDID:-}" ]]; then
  SIMULATOR_UDID="$WILDBOUND_SIMULATOR_UDID"
else
  SIMULATOR_UDID="$(xcrun simctl list devices available -j |
    python3 "$script_dir/select_ios_test_simulator.py")"
fi
xcodebuild_args=(
  test
  -project Wildbound.xcodeproj
  -scheme Wildbound
  -destination "platform=iOS Simulator,id=$SIMULATOR_UDID"
  -parallel-testing-enabled NO
  -quiet
  CODE_SIGNING_ALLOWED=NO
)
if [[ -n "${WILDBOUND_DERIVED_DATA_PATH:-}" ]]; then
  xcodebuild_args+=(-derivedDataPath "$WILDBOUND_DERIVED_DATA_PATH")
fi
if [[ -n "${WILDBOUND_ONLY_TESTING:-}" ]]; then
  xcodebuild_args+=("-only-testing:$WILDBOUND_ONLY_TESTING")
fi
xcodebuild "${xcodebuild_args[@]}"
