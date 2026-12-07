"""Quadruped Remote Bluetooth controller for the Pico 2 W."""

import bluetooth
from machine import ADC, Pin, PWM
from time import sleep_ms, ticks_ms, ticks_diff

import tort_walking as walk
from emote import EMOTES

SERVICE_UUID = bluetooth.UUID("6e400001-b5a3-f393-e0a9-e50e24dcca9e")
COMMAND_UUID = bluetooth.UUID("6e400002-b5a3-f393-e0a9-e50e24dcca9e")
COMMANDS = {name.encode(): name for name in walk.MOTION_DIRECTIONS}
COMMANDS.update({name.encode(): name for name in EMOTES})
COMMANDS[b"stop"] = None

# Two 10 kΩ resistors give a nominal 2:1 divider ratio.
BATTERY_GPIO = 26
ADC_REF_V = 3.3
DIVIDER_RATIO = 2.0
BATTERY_CALIBRATION = 1.0
BATTERY_EMPTY_V = 3.30  # Display scale endpoint
BATTERY_FULL_V = 4.20
BATTERY_SAMPLE_MS = 50
BATTERY_UPDATE_MS = 2000

TICK_MS = 20
HEARTBEAT_TIMEOUT_MS = 500
KNEES_STAND = tuple((joint, walk.STAND_US[joint]) for joint in walk.KNEE_JOINTS)
ALL_STAND = tuple(enumerate(walk.STAND_US))


class Remote:
    def __init__(self):
        self.connection = None
        self.request = (None, ticks_ms(), 0)
        self.advertise_pending = True
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.ble.irq(self.on_event)
        service = (SERVICE_UUID, ((COMMAND_UUID, bluetooth.FLAG_WRITE_NO_RESPONSE),))
        battery_characteristic = (
            bluetooth.UUID(0x2A19), bluetooth.FLAG_READ | bluetooth.FLAG_NOTIFY
        )
        battery_service = (bluetooth.UUID(0x180F), (battery_characteristic,))
        ((self.command_handle,), (self.battery_handle,)) = (
            self.ble.gatts_register_services((service, battery_service))
        )
        self.adc = ADC(Pin(BATTERY_GPIO))
        self.filtered_adc = sum(self.adc.read_u16() for _ in range(16)) / 16
        self.last_sample = ticks_ms()
        self.last_battery_update = self.last_sample
        self.battery_level = self.estimate_battery()
        self.ble.gatts_write(self.battery_handle, bytes((self.battery_level,)))
        self.payload = b"\x02\x01\x06\x11\x07" + bytes(SERVICE_UUID) + b"\x09\x09QuadPico"

    def on_event(self, event, data):
        if event == 1:  # Central connected
            self.connection = data[0]
            self.advertise_pending = False
        elif event == 2 and data[0] == self.connection:  # Central disconnected
            self.connection = None
            self.request = (None, ticks_ms(), self.request[2] + 1)
            self.advertise_pending = True
        elif event == 3 and data[0] == self.connection and data[1] == self.command_handle:
            value = self.ble.gatts_read(self.command_handle)
            if value in COMMANDS:
                name = COMMANDS[value]
                revision = self.request[2]
                if name in EMOTES or name != self.request[0] or name is None:
                    revision += 1
                self.request = (name, ticks_ms(), revision)

    def poll(self):
        if self.advertise_pending:
            self.advertise_pending = False
            self.ble.gap_advertise(100_000, adv_data=self.payload)

        now = ticks_ms()
        if ticks_diff(now, self.last_sample) >= BATTERY_SAMPLE_MS:
            self.last_sample = now
            self.filtered_adc += (self.adc.read_u16() - self.filtered_adc) / 16

        if ticks_diff(now, self.last_battery_update) >= BATTERY_UPDATE_MS:
            self.last_battery_update = now
            level = self.estimate_battery()
            if level != self.battery_level:
                # Update the readable value and notify subscribed phones.
                self.ble.gatts_write(self.battery_handle, bytes((level,)), True)
                self.battery_level = level

    def estimate_battery(self):
        voltage = (
            self.filtered_adc / 65535 * ADC_REF_V * DIVIDER_RATIO * BATTERY_CALIBRATION
        )
        percent = round(100 * (voltage - BATTERY_EMPTY_V) / (BATTERY_FULL_V - BATTERY_EMPTY_V))
        return min(100, max(0, percent))

    def desired(self):
        self.poll()
        name, received, revision = self.request
        if name in walk.MOTION_DIRECTIONS and ticks_diff(ticks_ms(), received) >= HEARTBEAT_TIMEOUT_MS:
            return None, revision
        return name, revision


class Servos:
    def __init__(self):
        self.pwm = []
        self.current = list(walk.STAND_US)

    def initialize(self):
        for joint, pulse in enumerate(walk.STAND_US):
            self.pwm.append(PWM(Pin(joint + 2), freq=50, duty_ns=pulse * 1000))
            sleep_ms(150)

    def move(self, targets, ramp_ms, phase_ms, active):
        moves = tuple(
            (joint, self.current[joint], target)
            for joint, target in targets if joint < len(self.pwm)
        )
        steps = max(1, ramp_ms // TICK_MS) if moves else 0
        for step in range(1, steps + 1):
            if not active():
                return False
            t = step / steps
            blend = t * t * (3 - 2 * t)
            for joint, start, target in moves:
                pulse = round(start + (target - start) * blend)
                self.pwm[joint].duty_ns(pulse * 1000)
                self.current[joint] = pulse
            sleep_ms(TICK_MS)

        remaining = phase_ms - steps * TICK_MS
        while remaining > 0:
            if not active():
                return False
            interval = min(TICK_MS, remaining)
            sleep_ms(interval)
            remaining -= interval
        return active()


def run():
    servos = Servos()
    remote = None
    last_emote_revision = -1
    walking = False
    try:
        servos.initialize()
        remote = Remote()
        print("QuadPico ready. Tap Connect in Quadruped Remote.")

        def recover():
            remote.poll()
            return True

        while True:
            name, revision = remote.desired()
            if name is None or revision == last_emote_revision:
                sleep_ms(TICK_MS)
                continue

            def active():
                return remote.desired() == (name, revision)

            walking = name in walk.MOTION_DIRECTIONS
            if walking:
                print("Walking:", name)
                phases = walk.gait(name)
            else:
                print("Emote:", name)
                last_emote_revision = revision
                phases = EMOTES[name]()
                # A walking stop holds the hips where they are. Emotes
                # start from the same calibrated stance as the Thonny tests.
                servos.move(ALL_STAND, 600, 600, active)

            for phase in phases:
                if len(phase) == 2:
                    targets, ramp_ms = phase
                    phase_ms = ramp_ms
                else:
                    targets, ramp_ms, phase_ms = phase
                if not servos.move(targets, ramp_ms, phase_ms, active):
                    break

            if walking:
                servos.move(KNEES_STAND, 100, 140, recover)
                print("Walking stopped")
            else:
                servos.move(ALL_STAND, 600, 600, recover)
                print("Standing")
    except KeyboardInterrupt:
        print("Controller stopped from Thonny.")
    finally:
        if remote is not None:
            remote.ble.active(False)
        pose = KNEES_STAND if walking else ALL_STAND
        servos.move(pose, 300, 300, lambda: True)


if __name__ == "__main__":
    run()
