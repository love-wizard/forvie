"""Pure calculation for full-mesh floor clearance across an animation."""


def frame_clearance(baseline_z, posed_z, floor_z, tolerance_m=0.001):
    """Return minimum Z and worst *new* penetration beyond the baseline pose."""
    if len(baseline_z) != len(posed_z):
        raise ValueError("Mesh topology changed between baseline and posed frame")
    if not baseline_z:
        raise ValueError("Mesh has no vertices")
    worst_index = -1
    worst_excess = 0.0
    for index, (rest, posed) in enumerate(zip(baseline_z, posed_z)):
        allowed_z = min(floor_z, rest) - tolerance_m
        excess = max(0.0, allowed_z - posed)
        if excess > worst_excess:
            worst_excess = excess
            worst_index = index
    return {
        "min_z_m": min(posed_z),
        "worst_new_penetration_m": worst_excess,
        "worst_vertex": worst_index,
    }
