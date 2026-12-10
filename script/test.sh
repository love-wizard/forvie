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
  xcodebuild "${xcodebuild_args[@]}" "-only-testing:$WILDBOUND_ONLY_TESTING"
  exit
fi

# A single UI test runner can become unresponsive after dozens of RealityKit
# launches. Keep the full test set, but start a fresh runner for each batch.
shard_size="${WILDBOUND_UI_SHARD_SIZE:-12}"
if ! [[ "$shard_size" =~ ^[1-9][0-9]*$ ]]; then
  echo "WILDBOUND_UI_SHARD_SIZE must be a positive integer" >&2
  exit 2
fi
ui_test_list="$(python3 "$script_dir/list_ios_ui_tests.py" WildboundUITests)"
ui_tests=()
while IFS= read -r test_id; do
  ui_tests+=("$test_id")
done <<< "$ui_test_list"
xcodebuild "${xcodebuild_args[@]}" -only-testing:WildboundTests
for ((start=0; start<${#ui_tests[@]}; start+=shard_size)); do
  shard_args=()
  for ((index=start; index<start+shard_size && index<${#ui_tests[@]}; index++)); do
    shard_args+=("-only-testing:${ui_tests[index]}")
  done
  echo "Running UI tests $((start+1))-$((index)) of ${#ui_tests[@]}"
  xcodebuild "${xcodebuild_args[@]}" "${shard_args[@]}"
done
