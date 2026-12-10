#!/usr/bin/env bash
# Compile, structurally validate, compare (optional), and batch-render a pet's motions.
set -euo pipefail

if (( $# < 5 || $# > 6 )); then
  echo "Usage: $0 source.blend pet-profile.json motion-recipe.json output.blend review-dir [reference.blend]" >&2
  exit 2
fi

source_blend=$1
pet_profile=$2
motion_recipe=$3
output_blend=$4
review_dir=$5
reference_blend=${6:-}
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
blender_bin=${BLENDER_BIN:-$(command -v blender)}
report_path="${output_blend%.blend}.json"

python3 - "$source_blend" "$pet_profile" "$motion_recipe" "$output_blend" "$report_path" <<'PY'
from pathlib import Path
import sys

source, profile, recipe, output, report = (Path(value).resolve() for value in sys.argv[1:])
for produced, label in ((output, "Blend output"), (report, "compiler report")):
    for required, required_label in ((source, "source Blend"), (profile, "pet profile"), (recipe, "motion recipe")):
        if produced == required:
            raise SystemExit(f"{label} would overwrite the {required_label}: {produced}")
PY

"$blender_bin" -b --python "$script_dir/compile-pet-motions.py" -- \
  "$source_blend" "$pet_profile" "$motion_recipe" "$output_blend"
if [[ ! -s "$output_blend" || ! -s "$report_path" ]]; then
  echo "Motion compiler did not produce a Blend and structural report" >&2
  exit 1
fi

if [[ -n "$reference_blend" ]]; then
  parity_report="${output_blend%.blend}-parity.json"
  "$blender_bin" -b --python "$script_dir/compare-pet-motions.py" -- \
    "$output_blend" "$reference_blend" "$pet_profile" "$parity_report"
fi

"$blender_bin" -b --python "$script_dir/render-pet-motion-review.py" -- \
  "$output_blend" "$pet_profile" "$motion_recipe" "$review_dir" \
  --views=side,front,threequarter
if [[ ! -s "$review_dir/manifest.json" ]]; then
  echo "Motion renderer did not produce a review manifest" >&2
  exit 1
fi

echo "Motion source: $output_blend"
echo "Structural report: $report_path"
echo "Visual review: $review_dir/manifest.json"
