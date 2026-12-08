"""Small, renderer-independent transforms for quadruped jump key poses."""


def in_place_jump_keys(keys):
    """Remove travel while preserving each airborne paw's offset from the body."""
    return tuple(
        (
            frame, 0.0, root_z,
            front_x - root_x, front_z,
            hind_x - root_x, hind_z,
            body_pitch, head_pitch, tail_pitch,
        )
        for (frame, root_x, root_z, front_x, front_z,
             hind_x, hind_z, body_pitch, head_pitch, tail_pitch) in keys
    )


def low_arc_jump_keys(keys):
    """Keep the jump's contact timing while testing a level airborne body."""
    # Preserve the hind-foot push at frame 8. Leveling the torso before that
    # contact ends made the planted wrist target unreachable by 0.35 m.
    body_pitch = {11: -6, 16: -8, 20: 2}
    head_pitch = {11: -2, 16: 0, 20: 1}
    return tuple(
        (
            frame, root_x, root_z, front_x, front_z, hind_x, hind_z,
            body_pitch.get(frame, pitch), head_pitch.get(frame, head), tail,
        )
        for (frame, root_x, root_z, front_x, front_z, hind_x, hind_z,
             pitch, head, tail) in keys
    )
