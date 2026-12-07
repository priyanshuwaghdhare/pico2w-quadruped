"""Trot gait for the Pico 2 W Bluetooth controller."""

TURN_SCALE = 1.0

# Joint order: GP2–GP9, FR hip/knee, FL hip/knee, RR hip/knee, RL hip/knee.
STAND_US = (1925, 1600, 1073, 1660, 1068, 1525, 2008, 1515)

# Measured pulses at 0°, 90°, and 180°. Used by emote.py for its limits.
SERVO_CAL_US = (
    (460, 1445, 2405),  # GP2 FR hip
    (590, 1600, 2565),  # GP3 FR knee
    (565, 1580, 2540),  # GP4 FL hip
    (625, 1660, 2565),  # GP5 FL knee
    (560, 1575, 2520),  # GP6 RR hip
    (560, 1525, 2475),  # GP7 RR knee
    (545, 1520, 2495),  # GP8 RL hip
    (540, 1515, 2435),  # GP9 RL knee
)

US_PER_DEG = 1000 / 180  # Used by emote.py.

FORWARD_DIRECTIONS = (1, -1, -1, 1, 1, -1, -1, 1)
BACKWARD_DIRECTIONS = (1, -1, -1, -1, 1, 1, -1, 1)

# Per leg: hip forward, hip rearward, and knee lift offsets in µs.
LEG_OFFSETS_US = (
    (139, -111, 175),  # FR
    (139, -111, 175),  # FL
    (139, -111, 175),  # RR
    (139, -111, 175),  # RL
)
KNEE_DOWN_US = 111

PAIR_A = (0, 3)  # Front right + rear left
PAIR_B = (1, 2)  # Front left + rear right
KNEE_JOINTS = (1, 3, 5, 7)

# Leg order: FR, FL, RR, RL.
MOTION_DIRECTIONS = {
    "forward":  (1, 1, 1, 1),
    "backward": (-1, -1, -1, -1),
    "left":     (1, -1, 1, -1),
    "right":    (-1, 1, -1, 1),
}

LIFT_PHASE_MS = 200
HIP_PHASE_MS = 200
LAND_PHASE_MS = 140

LIFT_RAMP_MS = 100
HIP_RAMP_MS = 120
LAND_RAMP_MS = 100


def target(joint, offset_us, signs):
    return joint, STAND_US[joint] + signs[joint] * offset_us


def pair_targets(swing_pair, motion, signs):
    directions = MOTION_DIRECTIONS[motion]
    scale = TURN_SCALE if motion in ("left", "right") else 1.0

    lifted_knees = tuple(
        target(2 * leg + 1, LEG_OFFSETS_US[leg][2], signs)
        for leg in swing_pair
    )

    hips = []
    for leg, (forward_us, rearward_us, _) in enumerate(LEG_OFFSETS_US):
        phase_sign = 1 if leg in swing_pair else -1
        offset_us = (
            forward_us if phase_sign * directions[leg] > 0 else rearward_us
        )
        hips.append(target(2 * leg, round(offset_us * scale), signs))

    return lifted_knees, tuple(hips)

def gait(motion):
    """Yield gait phases until the Bluetooth controller stops the motion."""
    signs = BACKWARD_DIRECTIONS if motion == "backward" else FORWARD_DIRECTIONS

    # Faster straight walking. Pivots use the existing phase timings.
    if motion in ("forward", "backward"):
        lift_phase_ms = 170
        hip_phase_ms = 170
    else:
        lift_phase_ms = LIFT_PHASE_MS
        hip_phase_ms = HIP_PHASE_MS

    knees_down = tuple(
        target(joint, -KNEE_DOWN_US, signs) for joint in KNEE_JOINTS
    )
    phases = tuple(
        pair_targets(pair, motion, signs) for pair in (PAIR_A, PAIR_B)
    )

    yield knees_down, LAND_RAMP_MS, LAND_PHASE_MS

    while True:
        for lifted_knees, hip_targets in phases:
            yield lifted_knees, LIFT_RAMP_MS, lift_phase_ms
            yield hip_targets, HIP_RAMP_MS, hip_phase_ms
            yield knees_down, LAND_RAMP_MS, LAND_PHASE_MS


"""def gait(motion):
#     Yield gait phases until the Bluetooth controller stops the motion.
    signs = BACKWARD_DIRECTIONS if motion == "backward" else FORWARD_DIRECTIONS

    knees_down = tuple(
        target(joint, -KNEE_DOWN_US, signs) for joint in KNEE_JOINTS
    )
    phases = tuple(
        pair_targets(pair, motion, signs) for pair in (PAIR_A, PAIR_B)
    )

    yield knees_down, LAND_RAMP_MS, LAND_PHASE_MS

    while True:
        for lifted_knees, hip_targets in phases:
            yield lifted_knees, LIFT_RAMP_MS, LIFT_PHASE_MS
            yield hip_targets, HIP_RAMP_MS, HIP_PHASE_MS
            yield knees_down, LAND_RAMP_MS, LAND_PHASE_MS"""