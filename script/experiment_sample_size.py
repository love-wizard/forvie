#!/usr/bin/env python3
"""Plan equal-sized, two-sided experiments on a binary Wildbound outcome."""

from __future__ import annotations

import argparse
import json
import math
from statistics import NormalDist


def plan_sample_size(
    baseline_rate: float,
    minimum_lift: float,
    *,
    alpha: float = 0.05,
    power: float = 0.80,
    unusable_fraction: float = 0.0,
) -> dict[str, float | int | str]:
    """Return a normal-approximation estimate for two independent proportions.

    `unusable_fraction` covers withdrawn consent, invalid identities, and lost
    measurement. Ordinary churn is an observed failure, not unusable data.
    """
    values = (baseline_rate, minimum_lift, alpha, power, unusable_fraction)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("all inputs must be finite")
    if not 0 < baseline_rate < 1:
        raise ValueError("baseline rate must be strictly between 0 and 1")
    if not 0 < minimum_lift < 1 - baseline_rate:
        raise ValueError("minimum lift must be positive and keep treatment rate below 1")
    if not 0 < alpha < 1 or not 0.5 < power < 1:
        raise ValueError("alpha must be in (0, 1) and power in (0.5, 1)")
    if not 0 <= unusable_fraction < 1:
        raise ValueError("unusable fraction must be in [0, 1)")

    treatment_rate = baseline_rate + minimum_lift
    pooled_rate = (baseline_rate + treatment_rate) / 2
    normal = NormalDist()
    critical = normal.inv_cdf(1 - alpha / 2)
    sensitivity = normal.inv_cdf(power)
    numerator = (
        critical * math.sqrt(2 * pooled_rate * (1 - pooled_rate))
        + sensitivity * math.sqrt(
            baseline_rate * (1 - baseline_rate)
            + treatment_rate * (1 - treatment_rate)
        )
    ) ** 2
    analyzable_per_arm = math.ceil(numerator / minimum_lift**2)
    recruit_per_arm = math.ceil(analyzable_per_arm / (1 - unusable_fraction))
    return {
        "method": "two_sided_normal_approximation_equal_arms",
        "baseline_rate": baseline_rate,
        "minimum_absolute_lift": minimum_lift,
        "treatment_rate": treatment_rate,
        "alpha": alpha,
        "power": power,
        "unusable_fraction": unusable_fraction,
        "analyzable_per_arm": analyzable_per_arm,
        "recruit_per_arm": recruit_per_arm,
        "recruit_total": 2 * recruit_per_arm,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=float, required=True)
    parser.add_argument("--lift", type=float, required=True,
                        help="Minimum meaningful absolute rate increase, e.g. 0.05")
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--power", type=float, default=0.80)
    parser.add_argument("--unusable-fraction", type=float, default=0.0,
                        help="Expected consent withdrawal, invalid identity, or lost measurement")
    args = parser.parse_args()
    try:
        result = plan_sample_size(
            args.baseline, args.lift, alpha=args.alpha, power=args.power,
            unusable_fraction=args.unusable_fraction,
        )
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
