#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../apps/ios"
xcodegen generate
if [[ -n "${WILDBOUND_SIMULATOR_UDID:-}" ]]; then
  SIMULATOR_UDID="$WILDBOUND_SIMULATOR_UDID"
else
  SIMULATOR_UDID="$(xcrun simctl list devices available -j | python3 -c '
import json
import sys

data = json.load(sys.stdin)
devices = [device for runtime, group in data["devices"].items()
           if "iOS" in runtime for device in group if device["isAvailable"]]
preferred = next((device for device in devices
                  if device["name"] == "Wildbound Test iPhone"), None)
print((preferred or devices[0])["udid"])
')"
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
xcodebuild "${xcodebuild_args[@]}"
