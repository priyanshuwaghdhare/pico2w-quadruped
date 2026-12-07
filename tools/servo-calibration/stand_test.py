"""Hold the servo angles for assembling the standing pose."""

from machine import Pin, PWM
from time import sleep_ms

STAND_US = {
    2: 1925,  # Front-right hip, 135°
    3: 1600,  # Front-right knee, 90°
    4: 1073,  # Front-left hip, 45°
    5: 1660,  # Front-left knee, 90°
    6: 1068,  # Rear-right hip, 45°
    7: 1525,  # Rear-right knee, 90°
    8: 2008,  # Rear-left hip, 135°
    9: 1515,  # Rear-left knee, 90°
}

servos = []

try:
    for gpio in range(2, 10):
        pulse_us = STAND_US[gpio]
        servo = PWM(Pin(gpio), freq=50, duty_ns=pulse_us * 1000)
        servos.append(servo)
        sleep_ms(400)

    print("Assembly pose active. Hips at 45°, knees at 90°.")
    print("Press Ctrl+C to stop.")

    while True:
        sleep_ms(1000)

except KeyboardInterrupt:
    pass

finally:
    for servo in servos:
        servo.deinit()
    print("PWM stopped.")