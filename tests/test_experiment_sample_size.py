import subprocess
import sys
from pathlib import Path

import pytest

from script.experiment_sample_size import plan_sample_size


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script/experiment_sample_size.py"


def test_known_binary_outcome_example_and_recruitment_adjustment():
    plan = plan_sample_size(0.20, 0.05, unusable_fraction=0.10)
    assert plan["analyzable_per_arm"] == 1094
    assert plan["recruit_per_arm"] == 1216
    assert plan["recruit_total"] == 2432
    assert plan["treatment_rate"] == 0.25


def test_smaller_effect_needs_more_participants_without_counting_churn_as_missing():
    larger_lift = plan_sample_size(0.20, 0.08)
    smaller_lift = plan_sample_size(0.20, 0.04)
    assert smaller_lift["analyzable_per_arm"] > larger_lift["analyzable_per_arm"]
    assert smaller_lift["recruit_per_arm"] == smaller_lift["analyzable_per_arm"]


@pytest.mark.parametrize("baseline,lift,unusable", [
    (0.0, 0.05, 0.0), (0.20, 0.0, 0.0), (0.98, 0.05, 0.0),
    (0.20, 0.05, 1.0), (float("nan"), 0.05, 0.0),
])
def test_rejects_impossible_or_nonfinite_assumptions(baseline, lift, unusable):
    with pytest.raises(ValueError):
        plan_sample_size(baseline, lift, unusable_fraction=unusable)


def test_cli_rejects_invalid_input_without_emitting_a_plan():
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--baseline", "0.9", "--lift", "0.2"],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0
    assert not result.stdout
    assert "minimum lift" in result.stderr
