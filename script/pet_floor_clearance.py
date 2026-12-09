"""Pure calculation for full-mesh floor clearance across an animation."""


def verify_floor_z(requested_z, profile_floor_z, tolerance_m=1e-6):
    """Reject an audit whose floor disagrees with the motion's authoring profile."""
    if abs(requested_z - profile_floor_z) > tolerance_m:
        raise ValueError(
            f"Audit floor {requested_z} differs from authoring floor {profile_floor_z}"
        )
    return requested_z


def frame_clearance(baseline_z, posed_z, floor_z, tolerance_m=0.001,
                    diagnostic_threshold_m=0.003, top_limit=10):
    """Return worst new penetration and the affected region beyond the baseline pose."""
    if len(baseline_z) != len(posed_z):
        raise ValueError("Mesh topology changed between baseline and posed frame")
    if not baseline_z:
        raise ValueError("Mesh has no vertices")
    worst_index = -1
    worst_excess = 0.0
    affected = []
    for index, (rest, posed) in enumerate(zip(baseline_z, posed_z)):
        allowed_z = min(floor_z, rest) - tolerance_m
        excess = max(0.0, allowed_z - posed)
        if excess > worst_excess:
            worst_excess = excess
            worst_index = index
        if excess > diagnostic_threshold_m:
            affected.append((excess, index))
    affected.sort(reverse=True)
    return {
        "min_z_m": min(posed_z),
        "worst_new_penetration_m": worst_excess,
        "worst_vertex": worst_index,
        "affected_vertex_count": len(affected),
        "top_affected_vertices": [
            {"vertex": index, "new_penetration_m": excess}
            for excess, index in affected[:top_limit]
        ],
    }
