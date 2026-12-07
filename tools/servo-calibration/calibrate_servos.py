"""Calibrate the 0, 90, and 180 degree pulses of eight servos."""

from machine import Pin, PWM
from time import sleep_ms

NAMES = {
    2: "FR hip", 3: "FR knee",
    4: "FL hip", 5: "FL knee",
    6: "RR hip", 7: "RR knee",
    8: "RL hip", 9: "RL knee",
}
PINS = (2, 3, 4, 5, 6, 7, 8, 9)
ANGLES = (0, 90, 180)

# Starting guesses, in microseconds.
NOMINAL_US = {0: 1000, 90: 1500, 180: 2000}

# Jog limits for this test. The usable range depends on each servo.
MIN_US = 300
MAX_US = 2800
JOG_US = 5
RAMP_STEP_US = 20
RAMP_DELAY_MS = 20

servos = {}
pulses = {pin: NOMINAL_US[90] for pin in PINS}
saved = {pin: {} for pin in PINS}
selected = None
target_angle = None


def move_to(pin, target_us):
    pulse = pulses[pin]
    while pulse != target_us:
        difference = target_us - pulse
        pulse += max(-RAMP_STEP_US, min(RAMP_STEP_US, difference))
        servos[pin].duty_ns(pulse * 1000)
        pulses[pin] = pulse
        sleep_ms(RAMP_DELAY_MS)


def show():
    print("\nSaved calibration pulses (us)")
    print("Joint         GPIO     0     90    180")
    for pin in PINS:
        values = [saved[pin].get(angle, "--") for angle in ANGLES]
        print("{:<13} GP{}   {:>4}   {:>4}   {:>4}".format(
            NAMES[pin], pin, *values
        ))
    print()


try:
    for pin in PINS:
        servos[pin] = PWM(Pin(pin), freq=50, duty_ns=pulses[pin] * 1000)
        sleep_ms(400)

    print("All servos are at nominal 90 degrees (1500 us).")
    print("2-9: select GPIO | 0/90/180: move to angle")
    print("+/-: jog 5 us | save: record pulse | show: table | q: quit")

    while True:
        if selected is None:
            prompt = "Select GPIO > "
        else:
            angle_label = "--" if target_angle is None else str(target_angle)
            prompt = "GP{} {} [target {} deg, {} us] > ".format(
                selected, NAMES[selected], angle_label, pulses[selected]
            )

        command = input(prompt).strip().lower()

        if command == "q":
            break

        if command == "show":
            show()
            continue

        if command in ("2", "3", "4", "5", "6", "7", "8", "9"):
            selected = int(command)
            target_angle = None
            print("Selected {}. Enter 0, 90, or 180.".format(NAMES[selected]))
            continue

        if selected is None:
            print("Select a GPIO from 2 to 9 first.")
            continue

        if command in ("0", "90", "180"):
            target_angle = int(command)
            target_us = saved[selected].get(target_angle, NOMINAL_US[target_angle])
            move_to(selected, target_us)

        elif command in ("+", "-"):
            if target_angle is None:
                print("Enter 0, 90, or 180 first.")
                continue

            step = JOG_US if command == "+" else -JOG_US
            target_us = max(MIN_US, min(MAX_US, pulses[selected] + step))
            if target_us == pulses[selected]:
                print("Jog limit reached.")
            else:
                move_to(selected, target_us)

        elif command == "save":
            if target_angle is None:
                print("Enter 0, 90, or 180 first.")
                continue

            saved[selected][target_angle] = pulses[selected]
            print("Saved GP{} at {} degrees = {} us.".format(
                selected, target_angle, pulses[selected]
            ))

        else:
            print("Enter 2-9, 0, 90, 180, +, -, save, show, or q.")

except KeyboardInterrupt:
    pass

finally:
    for servo in servos.values():
        servo.deinit()
    show()
    print("PWM stopped. Copy the table before closing Thonny.")