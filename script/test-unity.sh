#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
unity_project="$repo_root/apps/unity/WildboundLifeLab"
unity_editor="${WILDBOUND_UNITY_EDITOR:-/Applications/Unity/Hub/Editor/6000.3.29f1/Unity.app/Contents/MacOS/Unity}"
if [[ ! -x "$unity_editor" ]]; then
  echo "Unity Editor not found: $unity_editor" >&2
  exit 1
fi

"$unity_editor" -batchmode -projectPath "$unity_project" \
  -executeMethod Wildbound.Editor.WildboundSceneSetup.Create \
  -quit -logFile "$repo_root/artifacts/unity-scene-setup.log"

"$unity_editor" -batchmode -projectPath "$unity_project" \
  -runTests -testPlatform EditMode \
  -testResults "$repo_root/artifacts/unity-editmode-results.xml" \
  -quit -logFile "$repo_root/artifacts/unity-editmode.log"

test -s "$repo_root/artifacts/unity-editmode-results.xml"
