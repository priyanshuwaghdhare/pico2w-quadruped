"""Tuned emote phases for the BLE controller."""

from tort_walking import SERVO_CAL_US, STAND_US, US_PER_DEG

WORKOUT_REAR_KNEE_DEG = 135
WORKOUT_FRONT_KNEE_DEG = 100
WORKOUT_REPS = 5

WORKOUT_SETUP_MS = 500
WORKOUT_FRONT_OUT_MS = 240
WORKOUT_FRONT_RETURN_MS = 240
WORKOUT_RECOVER_MS = 500

WORKOUT_REAR_HIP_DEG = -100
WORKOUT_REAR_HIP_SIGNS = (1, -1)  # Rear right GP6, rear left GP8

KNEE_PINS = (3, 5, 7, 9)

# Knee order: front right, front left, rear right, rear left.
KNEE_OPEN_DIRECTIONS = (-1, 1, 1, -1)

# Stretch: spread, shake, hold, and return to standing.
STRETCH_OPEN_DEG = 135
STRETCH_SHAKE_DEG = 10
STRETCH_SHAKE_REPEATS = 4
STRETCH_HOLD_MS = 800

# Playful: quick outward spread and return, repeated three times.
PLAYFUL_OPEN_DEG = 135
PLAYFUL_OUT_MS = 200
PLAYFUL_RETURN_MS = 240
PLAYFUL_REPEATS = 3

# Hi: support pose and front-left wave.
HI_RR_STRETCH_DEG = 135
HI_FL_KNEE_UP_DEG = 180
HI_FL_KNEE_DOWN_DEG = 12
HI_FL_HIP_SWEEP_DEG = 10
HI_FL_HIP_SWEEP_SIGN = 1
HI_FL_HIP_FORWARD_DEG = 45
HI_FL_HIP_FORWARD_SIGN = -1
HI_FL_HIP_REACH_MS = 320
HI_WAVES = 3

HI_FR_HIP_FORWARD_DEG = 30
HI_FR_HIP_FORWARD_SIGN = 1
HI_FR_KNEE_OUT_DEG = 30
HI_RL_KNEE_OUT_DEG = 30
HI_RL_HIP_ROTATE_DEG = 30
HI_RL_HIP_ROTATE_SIGN = -1  # Change to +1 if it rotates the wrong way.

HI_SETUP_MS = 500
HI_WAVE_HALF_MS = 240

def knee_pose(open_deg, sway_deg=0):
    """Spread the knees, with an optional side-to-side offset."""
    targets = []
    for leg, gpio in enumerate(KNEE_PINS):
        joint = gpio - 2
        side = 1 if leg % 2 == 0 else -1
        degrees = open_deg + side * sway_deg
        offset_us = round(degrees * US_PER_DEG)
        pulse_us = STAND_US[joint] + KNEE_OPEN_DIRECTIONS[leg] * offset_us
        targets.append((joint, pulse_us))
    return tuple(targets)


def stretch():
    yield (knee_pose(STRETCH_OPEN_DEG), 600)

    for _ in range(STRETCH_SHAKE_REPEATS):
        yield (knee_pose(STRETCH_OPEN_DEG, STRETCH_SHAKE_DEG), 160)
        yield (knee_pose(STRETCH_OPEN_DEG, -STRETCH_SHAKE_DEG), 160)

    yield (knee_pose(STRETCH_OPEN_DEG), 200)
    yield (), 0, STRETCH_HOLD_MS


def playful():
    knees_out = knee_pose(PLAYFUL_OPEN_DEG)
    knees_standing = knee_pose(0)

    for _ in range(PLAYFUL_REPEATS):
        yield (knees_out, PLAYFUL_OUT_MS)
        yield (knees_standing, PLAYFUL_RETURN_MS)


def hi():
    fr_hip = 0   # GP2
    fr_knee = 1  # GP3
    fl_hip = 2   # GP4
    fl_knee = 3  # GP5
    rr_knee = 5  # GP7
    rl_knee = 7  # GP9

    fr_hip_forward_us = STAND_US[fr_hip] + round(
        HI_FR_HIP_FORWARD_SIGN * HI_FR_HIP_FORWARD_DEG * US_PER_DEG
    )
    fr_knee_out_us = STAND_US[fr_knee] + round(
        KNEE_OPEN_DIRECTIONS[0] * HI_FR_KNEE_OUT_DEG * US_PER_DEG
    )
    rr_stretched_us = STAND_US[rr_knee] + round(
        KNEE_OPEN_DIRECTIONS[2] * HI_RR_STRETCH_DEG * US_PER_DEG
    )
    rl_knee_out_us = STAND_US[rl_knee] + round(
        KNEE_OPEN_DIRECTIONS[3] * HI_RL_KNEE_OUT_DEG * US_PER_DEG
    )

    fl_up_us = STAND_US[fl_knee] + round(
        KNEE_OPEN_DIRECTIONS[1] * HI_FL_KNEE_UP_DEG * US_PER_DEG
    )
    fl_up_us = min(fl_up_us, SERVO_CAL_US[fl_knee][2])
    fl_down_us = STAND_US[fl_knee] + round(
        KNEE_OPEN_DIRECTIONS[1] * HI_FL_KNEE_DOWN_DEG * US_PER_DEG
    )
    fl_hip_forward_us = STAND_US[fl_hip] + round(
        HI_FL_HIP_FORWARD_SIGN * HI_FL_HIP_FORWARD_DEG * US_PER_DEG
    )
    fl_hip_sweep_us = round(
        HI_FL_HIP_SWEEP_SIGN * HI_FL_HIP_SWEEP_DEG * US_PER_DEG
    )
    
    rl_hip = 6  # GP8

    # GP8 stands at 135°. Both 30° targets are in its 90°–180° range.
    _, pulse_90, pulse_180 = SERVO_CAL_US[rl_hip]
    rl_hip_target_us = STAND_US[rl_hip] + round(
        HI_RL_HIP_ROTATE_SIGN * HI_RL_HIP_ROTATE_DEG
        * (pulse_180 - pulse_90) / 90
    )

    # Set the three supporting legs before the wave.
    yield ((
        (fr_hip, fr_hip_forward_us),
        (fr_knee, fr_knee_out_us),
        (rr_knee, rr_stretched_us),
        (rl_hip, rl_hip_target_us),
        (rl_knee, rl_knee_out_us),
    ), HI_SETUP_MS)

    # Lift the front-left foot, then bring it forward.
    yield (((fl_knee, fl_up_us),), 400)
    yield (((fl_hip, fl_hip_forward_us),), HI_FL_HIP_REACH_MS)

    # Wave around the forward hip position.
    for _ in range(HI_WAVES):
        yield ((
            (fl_hip, fl_hip_forward_us + fl_hip_sweep_us),
            (fl_knee, fl_down_us),
        ), HI_WAVE_HALF_MS)

        yield ((
            (fl_hip, fl_hip_forward_us - fl_hip_sweep_us),
            (fl_knee, fl_up_us),
        ), HI_WAVE_HALF_MS)

    # Bring the raised leg home before putting the foot down.
    yield (((fl_hip, STAND_US[fl_hip]),), HI_FL_HIP_REACH_MS)
    yield (((fl_knee, STAND_US[fl_knee]),), 400)
    

def workout():
    rear_hips = (4, 6)    # GP6 rear right, GP8 rear left
    rear_knees = (5, 7)   # GP7 rear right, GP9 rear left
    front_knees = (1, 3)  # GP3 front right, GP5 front left

    rear_hips_out = []
    for joint, sign in zip(rear_hips, WORKOUT_REAR_HIP_SIGNS):
        pulse_0, _, pulse_180 = SERVO_CAL_US[joint]
        target_us = STAND_US[joint] + round(
            sign * WORKOUT_REAR_HIP_DEG * US_PER_DEG
        )
        target_us = max(pulse_0, min(pulse_180, target_us))
        rear_hips_out.append((joint, target_us))
    rear_hips_out = tuple(rear_hips_out)

    rear_knees_out = tuple(
        (joint, pulse_us)
        for joint, pulse_us in knee_pose(WORKOUT_REAR_KNEE_DEG)
        if joint in rear_knees
    )

    front_knees_out = tuple(
        (joint, pulse_us)
        for joint, pulse_us in knee_pose(WORKOUT_FRONT_KNEE_DEG)
        if joint in front_knees
    )

    front_knees_default = tuple(
        (joint, STAND_US[joint]) for joint in front_knees
    )

    rear_joints_default = tuple(
        (joint, STAND_US[joint]) for joint in rear_hips + rear_knees
    )

    # Move the rear hips and knees into the workout pose together.
    yield (rear_hips_out + rear_knees_out, WORKOUT_SETUP_MS)

    # Hold the rear pose while the front knees perform the tuned reps.
    for _ in range(WORKOUT_REPS):
        yield (front_knees_out, WORKOUT_FRONT_OUT_MS)
        yield (front_knees_default, WORKOUT_FRONT_RETURN_MS)

    # Return both rear hips and knees to standing.
    yield (rear_joints_default, WORKOUT_RECOVER_MS)

EMOTES = {"stretch": stretch, "hi": hi, "playful": playful, "workout": workout}

