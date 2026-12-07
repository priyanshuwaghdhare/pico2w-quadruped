# Quadruped Remote

Native Android Bluetooth LE controller for the Pico 2 W quadruped. Requires Android 12 or later. The app uses the phone's Nearby devices permission.

## Build and install

1. Extract the ZIP and open the QuadrupedRemote folder in Android Studio.
2. Use JDK 17 and install Android SDK Platform 35 if prompted. Let Gradle sync and fetch the Android Gradle Plugin 8.7.3.
3. Run on a USB-connected Android phone with USB debugging enabled, or build an APK from the Build menu and install the debug APK on the phone.

The arrow pad sends commands while an arrow is held. Release, slide off an arrow, or tap Stop to stop. Each emote button sends its own command once. Controls enable after the Pico command characteristic is discovered. The battery meter shows unavailable until the Pico supplies a reading.

## Pico firmware contract

The app discovers the robot by the advertised 128-bit service UUID below. The walking and emote scripts will need a BLE listener to support this controller.

| Purpose | UUID | Interface |
|---|---|---|
| Robot service | 6e400001-b5a3-f393-e0a9-e50e24dcca9e | Include in BLE advertisement |
| Command | 6e400002-b5a3-f393-e0a9-e50e24dcca9e | Write Without Response |
| Optional Battery Service | 180F | Standard BLE service |
| Battery Level | 2A19 | Read and Notify, one unsigned byte, 0–100 |

Commands are complete ASCII characteristic writes, one command per write, with no newline. Movement commands are `forward`, `backward`, `left`, and `right`. The app repeats the held direction every 150 ms. Other commands are `stop`, `stretch`, `hi`, `playful`, and `workout`.

The firmware should treat repeated direction writes as renewals, plant the lifted feet before changing direction or starting an emote, and stop movement if no renewal arrives within about 500 ms. It should also stop on BLE disconnect. Stop should cancel current motion, including an emote. A new direction may interrupt an emote after the robot restores a stable stance. Use a single servo controller so walking and emotes cannot write competing targets.

When the divider and ADC monitoring are added, expose estimated charge through Battery Level. Keep telemetry optional so motion and emotes work during initial integration.
