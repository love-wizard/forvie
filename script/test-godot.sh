#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
godot_bin="${WILDBOUND_GODOT_BIN:-/Applications/Godot.app/Contents/MacOS/Godot}"
project="$repo_root/apps/godot/WildboundLifeLab"

run_checked() {
  local log
  log="$(mktemp)"
  if ! "$godot_bin" "$@" >"$log" 2>&1; then
    cat "$log"
    rm "$log"
    return 1
  fi
  cat "$log"
  if grep -q 'ERROR:' "$log"; then
    echo "Godot reported an error" >&2
    rm "$log"
    return 1
  fi
  rm "$log"
}

run_checked --headless --path "$project" --editor --quit
run_checked --headless --path "$project" --script res://tests/test_pet_state.gd
run_checked --headless --path "$project" --script res://tests/test_life_lab.gd
run_checked --headless --path "$project" --script res://tests/test_forest01_2d_lab.gd
run_checked --headless --path "$project" --script res://tests/test_forest01_rig_experiment.gd
run_checked --headless --path "$project" --script res://tests/test_fox_companion_review.gd
run_checked --headless --path "$project" --quit-after 5
