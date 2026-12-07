# pico2w-quadruped
Pico 2 W quadruped robot with Bluetooth control, Android app, servo calibration, CAD files, and wiring diagrams.

## Components used

| Component | Quantity | Purpose |
|---|---:|---|
| Raspberry Pi Pico 2 W | 1 | Runs the MicroPython firmware and receives commands from the Android app over Bluetooth |
| SG90 servo motor | 8 | Two per leg, one for the hip and one for the knee |
| 3.7 V 1300 mAh single-cell LiPo battery | 1 | Powers the robot through the boost converter |
| DC–DC boost converter (3.3 V to 5 V) | 1 | Supplies 5 V to the servos |
| 10 kΩ resistor | 2 | Forms the voltage divider for battery monitoring on GP26 |

## Wiring diagram

![Pico 2 W quadruped wiring diagram](hardware/wiring/robot-wiring.png)
