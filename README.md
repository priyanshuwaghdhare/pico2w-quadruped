# pico2w-quadruped
Pico 2 W quadruped robot with Bluetooth control, Android app, servo calibration, CAD files, and wiring diagrams.

## Robot Overview

<p align="center">
  <img src="media/robot-front.jpeg" width="450" alt="Quadruped robot front view">
</p>

<p align="center">
  <img src="media/robot-side.jpeg" width="300" alt="Side view">
  <img src="media/robot-top.jpeg" width="300" alt="Top view">
</p>

## Mechanical Design

The quadruped features a custom 3D-printed mechanical structure with four legs and eight servo-actuated joints.

<p align="center">
  <img src="media/cad-assembly.png" width="700" alt="Quadruped CAD assembly">
</p>

[Download mechanical CAD files](hardware/cad/)

## Android Control Application

The Quadruped Remote application provides Bluetooth-based wireless control of the robot through an Android smartphone.

<p align="center">
  <img src="media/app-control.jpeg" width="280" alt="Android control application">
</p>

- [Download Android APK](https://github.com/priyanshuwaghdhare/pico2w-quadruped/releases)
- [Android application source code](android/)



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

## Languages and tools

| Project part | Language or format | Tool or platform |
|---|---|---|
| Pico 2 W firmware | MicroPython | Runs on the Raspberry Pi Pico 2 W. Thonny is used to edit, upload, and debug the firmware. |
| Servo calibration and stand test | MicroPython | Run from Thonny on the Pico 2 W. |
| Quadruped Remote Android app | Java and XML | Java handles the interface and Bluetooth controls. XML defines the app manifest and resources. Android Studio and Gradle build the APK. |

## Quick start

1. **Assemble the robot.** Open the [STEP assembly](hardware/cad/pico%202%20w%20robot.step) for the chassis and leg layout. Fit one hip servo and one knee servo per leg.
2. **Wire the electronics.** Follow the [wiring diagram](hardware/wiring/robot-wiring.png) and use the GPIO table below. For USB bench testing, power the Pico from USB and the servos from the 5 V boost converter, with a shared ground. Verify the Pico power connection before powering up. For builds that use an external Pico supply alongside USB, see the [Pico 2 W power guidance](https://datasheets.raspberrypi.com/picow/pico-2-w-datasheet.pdf).
3. **Calibrate the servos.** Install [MicroPython for Pico 2 W](https://micropython.org/download/RPI_PICO2_W/) and connect in Thonny. With the leg links detached, run [calibrate_servos.py](tools/servo-calibration/calibrate_servos.py). Select a GPIO, enter `0`, `90`, or `180`, and adjust with `+` or `-`. Type `save` at each measured angle, then type `show` and copy the readings into `SERVO_CAL_US` in `tort_walking.py`. Use [stand_test.py](tools/servo-calibration/stand_test.py) to check the assembled standing pose and set `STAND_US`.
4. **Install the Pico firmware.** Copy [main.py](firmware/main.py), [emote.py](firmware/emote.py), and [tort_walking.py](firmware/tort_walking.py) to the root of the Pico filesystem. Restart and look for `QuadPico ready` in the Thonny Shell.
5. **Connect the Android app.** Download `QuadrupedRemote_v2.2.apk` from [GitHub Releases](https://github.com/priyanshuwaghdhare/pico2w-quadruped/releases) and install it on Android 12 or later. Open Quadruped Remote, allow Nearby devices access when prompted, tap **Connect**, and select **QuadPico**. The [Android Studio source](android/) is available for building the app.
6. **Test movement.** Support the chassis for the first test and try each direction briefly. Tap **Stop** to end an action. **Relax** and **Sleep** hold their poses until you tap the same button again or press Stop.

### Servo signal pins

| Servo | Pico GPIO | Physical pin |
|---|---|---:|
| Front-right hip | GP2 | 4 |
| Front-right knee | GP3 | 5 |
| Front-left hip | GP4 | 6 |
| Front-left knee | GP5 | 7 |
| Rear-right hip | GP6 | 9 |
| Rear-right knee | GP7 | 10 |
| Rear-left hip | GP8 | 11 |
| Rear-left knee | GP9 | 12 |

## Licensing

- The firmware, Android app source, and servo calibration scripts are licensed under the [MIT License](LICENSE).
- Original hardware designs are licensed under the [CERN Open Hardware Licence Version 2 – Permissive](hardware/LICENSE).
- Third-party models and component graphics retain their respective licenses and notices.
