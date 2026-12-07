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
