package com.orionkine.quadruped;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.res.ColorStateList;
import android.graphics.drawable.RippleDrawable;
import android.bluetooth.*;
import android.bluetooth.le.*;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class RemoteActivity extends Activity {
    private static final UUID SERVICE = UUID.fromString("6e400001-b5a3-f393-e0a9-e50e24dcca9e");
    private static final UUID COMMAND = UUID.fromString("6e400002-b5a3-f393-e0a9-e50e24dcca9e");
    private static final UUID BATTERY_SERVICE = bluetoothUuid(0x180f);
    private static final UUID BATTERY_LEVEL = bluetoothUuid(0x2a19);
    private static final UUID CCCD = bluetoothUuid(0x2902);
    private static final int MINT = 0xff67ebc5, PANEL = 0xff202e40, MUTED = 0xffa9bacd;
    private static final int HEARTBEAT_MS = 150;

    private final Handler ui = new Handler(Looper.getMainLooper());
    private final List<Button> controls = new ArrayList<>();
    private BluetoothLeScanner scanner;
    private ScanCallback scan;
    private AlertDialog picker;
    private ArrayAdapter<String> pickerRows;
    private final Map<String, ScanResult> devices = new LinkedHashMap<>();
    private String robotName;
    private final Runnable scanTimeout = () -> {
        stopScan();
        if (picker != null) {
            picker.setTitle(devices.isEmpty() ? "No robots found" : "Select a robot");
        }
    };
    private BluetoothGatt link;
    private BluetoothGattCharacteristic command, battery;
    private Button connect;
    private final Map<String, ToggleButton> poseToggles = new LinkedHashMap<>();
    private TextView status, batteryText;
    private BatteryIcon batteryMeter;
    private String motion;
    private Button heldButton;
    private int heldPointer = -1;
    private boolean scanning, foreground;
    private final Runnable timeout = () -> disconnect("Connection timed out");
    private final Runnable heartbeat = new Runnable() {
        @Override public void run() {
            if (motion == null || command == null) return;
            send(motion);
            if (motion != null) ui.postDelayed(this, HEARTBEAT_MS);
        }
    };

    private static UUID bluetoothUuid(int id) {
        return UUID.fromString(String.format(Locale.ROOT, "0000%04x-0000-1000-8000-00805f9b34fb", id));
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(0xff101925);
        getWindow().setNavigationBarColor(0xff101925);
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(22), dp(24), dp(22), dp(24));
        root.setBackgroundColor(0xff101925);
        scroll.addView(root);
        setContentView(scroll);

        root.addView(label("Quadruped Remote", 30, Color.WHITE, true));
        LinearLayout session = row(root);
        status = label("Disconnected", 14, MUTED, true);
        session.addView(status, new LinearLayout.LayoutParams(0, dp(52), 1));
        connect = button("Connect", MINT, 0xff08241f);
        session.addView(connect);
        connect.setOnClickListener(v -> {
            if (link != null || picker != null) disconnect("Disconnected");
            else requestConnection();
        });

        LinearLayout power = row(root);
        power.setPadding(dp(15), 0, dp(15), 0);
        power.setBackground(surface(PANEL));
        batteryText = label("Battery unavailable", 17, Color.WHITE, true);
        power.addView(batteryText, new LinearLayout.LayoutParams(0, dp(52), 1));
        batteryMeter = new BatteryIcon();
        batteryMeter.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        power.addView(batteryMeter, new LinearLayout.LayoutParams(dp(66), dp(28)));
        showBattery(-1);

        heading(root, "Movement", "Hold an arrow to move. Release to stop.");
        LinearLayout top = row(root);
        top.setGravity(Gravity.CENTER);
        direction(top, "↑", "Forward", "forward");
        LinearLayout middle = row(root);
        middle.setGravity(Gravity.CENTER);
        direction(middle, "←", "Pivot left", "left");
        Button stop = button("STOP", 0xff642e3c, 0xffffe4e9);
        addPadButton(middle, stop);
        stop.setOnClickListener(v -> stopMotion(true));
        LinearLayout.LayoutParams center = (LinearLayout.LayoutParams) stop.getLayoutParams();
        center.width = dp(77);
        direction(middle, "→", "Pivot right", "right");
        LinearLayout bottom = row(root);
        bottom.setGravity(Gravity.CENTER);
        direction(bottom, "↓", "Backward", "backward");

        heading(root, "Emotes", "Tap to play an animation.");
        LinearLayout first = row(root);
        emote(first, "Stretch", "stretch");
        emote(first, "Hi", "hi");
        LinearLayout second = row(root);
        emote(second, "Playful", "playful");
        emote(second, "Workout", "workout");
        emote(row(root), "Twist", "twist");

        heading(root, "Hold poses", "Tap again or press Stop to stand.");
        LinearLayout poses = row(root);
        holdPose(poses, "Relax", "relax");
        holdPose(poses, "Sleep", "sleep");
        setReady(false);
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private GradientDrawable surface(int color) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(color);
        shape.setCornerRadius(dp(15));
        return shape;
    }

    private TextView label(String value, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        view.setGravity(Gravity.CENTER_VERTICAL);
        if (bold) view.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        return view;
    }

    private LinearLayout row(LinearLayout parent) {
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        parent.addView(row, new LinearLayout.LayoutParams(-1, -2));
        return row;
    }

    private void heading(LinearLayout parent, String title, String hint) {
        TextView name = label(title, 21, Color.WHITE, true);
        name.setPadding(0, dp(20), 0, 0);
        parent.addView(name);
        TextView description = label(hint, 14, MUTED, false);
        description.setPadding(0, 0, 0, dp(8));
        parent.addView(description);
    }

    private Button button(String value, int background, int textColor) {
        Button button = new Button(this);
        button.setText(value);
        button.setAllCaps(false);
        button.setTextColor(textColor);
        button.setTextSize(15);
        button.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        button.setBackground(new RippleDrawable(ColorStateList.valueOf(0x44ffffff), surface(background), null));
        return button;
    }

    private void addPadButton(LinearLayout parent, Button button) {
        LinearLayout.LayoutParams bounds = new LinearLayout.LayoutParams(dp(72), dp(60));
        bounds.setMargins(dp(4), dp(4), dp(4), dp(4));
        parent.addView(button, bounds);
        controls.add(button);
    }

    private void direction(LinearLayout parent, String symbol, String name, String value) {
        Button button = button(symbol, PANEL, MINT);
        button.setTextSize(34);
        button.setContentDescription(name + ". Hold to move");
        addPadButton(parent, button);
        button.setOnTouchListener((view, event) -> {
            int action = event.getActionMasked();
            int index = event.getActionIndex();
            if (action == MotionEvent.ACTION_DOWN && command != null && heldButton == null) {
                heldButton = button;
                heldPointer = event.getPointerId(index);
                button.setPressed(true);
                button.setAlpha(0.70f);
                motion = value;
                heartbeat.run();
            } else if (heldButton == button) {
                if (action == MotionEvent.ACTION_CANCEL ||
                    ((action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_POINTER_UP)
                        && event.getPointerId(index) == heldPointer)) {
                    stopMotion(false);
                } else if (action == MotionEvent.ACTION_MOVE) {
                    int pointer = event.findPointerIndex(heldPointer);
                    if (pointer < 0 || event.getX(pointer) < 0 || event.getY(pointer) < 0 ||
                        event.getX(pointer) >= view.getWidth() || event.getY(pointer) >= view.getHeight()) {
                        stopMotion(false);
                    }
                }
            }
            return true;
        });
    }

    private void emote(LinearLayout parent, String name, String value) {
        Button button = button(name, PANEL, Color.WHITE);
        addEmoteButton(parent, button);
        button.setOnClickListener(v -> {
            clearHeldMotion();
            send(value);
        });
    }

    private void holdPose(LinearLayout parent, String name, String value) {
        ToggleButton button = new ToggleButton(this);
        button.setTextOff(name);
        button.setTextOn(name + " · On");
        button.setText(name);
        button.setAllCaps(false);
        button.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        button.setOnCheckedChangeListener((view, checked) -> {
            int background = checked ? MINT : PANEL;
            view.setTextColor(checked ? 0xff08241f : Color.WHITE);
            view.setBackground(new RippleDrawable(
                ColorStateList.valueOf(0x44ffffff), surface(background), null
            ));
        });
        button.setTextColor(Color.WHITE);
        button.setBackground(new RippleDrawable(
            ColorStateList.valueOf(0x44ffffff), surface(PANEL), null
        ));
        addEmoteButton(parent, button);
        poseToggles.put(value, button);
        button.setOnClickListener(v -> {
            clearHeldMotion();
            if (!send(value)) button.setChecked(false);
        });
    }

    private void addEmoteButton(LinearLayout parent, Button button) {
        LinearLayout.LayoutParams bounds = new LinearLayout.LayoutParams(0, dp(53), 1);
        bounds.setMargins(dp(4), dp(4), dp(4), dp(4));
        parent.addView(button, bounds);
        controls.add(button);
    }

    private void clearOtherPoses(String keep) {
        for (Map.Entry<String, ToggleButton> pose : poseToggles.entrySet()) {
            if (!pose.getKey().equals(keep)) pose.getValue().setChecked(false);
        }
    }

    private void setReady(boolean ready) {
        for (Button button : controls) {
            button.setEnabled(ready);
            button.setAlpha(ready ? 1f : 0.5f);
        }
    }

    private void showBattery(int charge) {
        boolean available = charge >= 0 && charge <= 100;
        int color = charge <= 15 ? 0xffff8093 : charge <= 35 ? 0xffffcf79 : MINT;
        batteryMeter.update(available ? charge : -1, available ? color : MUTED);
        String description = !available ? "Battery unavailable"
            : charge <= 15 ? "Battery very low" : charge <= 35 ? "Battery low" : "Battery";
        batteryText.setText(available ? description + "  " + charge + "%" : description);
        batteryText.setTextColor(available ? color : MUTED);
        batteryMeter.setContentDescription(available ? "Battery " + charge + " percent" : description);
    }

    private final class BatteryIcon extends View {
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private int charge;
        private int tint;

        BatteryIcon() { super(RemoteActivity.this); }

        void update(int value, int color) {
            charge = value;
            tint = color;
            invalidate();
        }

        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            canvas.save();
            canvas.scale(getWidth() / 66f, getHeight() / 28f);
            paint.setColor(tint);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(2.4f);
            canvas.drawRoundRect(2, 4, 58, 24, 4, 4, paint);

            paint.setStyle(Paint.Style.FILL);
            canvas.drawRoundRect(59, 10, 64, 18, 1.4f, 1.4f, paint);
            int filled = charge > 0 ? (charge + 19) / 20 : 0;
            paint.setColor(tint);
            for (int segment = 0; segment < filled; segment++) {
                float left = 6 + segment * 10;
                canvas.drawRoundRect(left, 8, left + 8, 20, 1.2f, 1.2f, paint);
            }
            canvas.restore();
        }
    }

    private void requestConnection() {
        if (checkSelfPermission(Manifest.permission.BLUETOOTH_SCAN) != PackageManager.PERMISSION_GRANTED ||
            checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[] {
                Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT
            }, 1);
            return;
        }
        startScan();
    }

    @Override public void onRequestPermissionsResult(int request, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(request, permissions, results);
        if (request != 1) return;
        if (results.length == 2 && results[0] == 0 && results[1] == 0) startScan();
        else status.setText("Nearby devices permission required");
    }

    private void startScan() {
        BluetoothManager manager = getSystemService(BluetoothManager.class);
        BluetoothAdapter adapter = manager == null ? null : manager.getAdapter();
        if (adapter == null || !adapter.isEnabled()) {
            status.setText("Turn on Bluetooth");
            return;
        }
        scanner = adapter.getBluetoothLeScanner();
        if (scanner == null) {
            status.setText("Bluetooth scan unavailable");
            return;
        }
        devices.clear();
        pickerRows = new ArrayAdapter<>(this, android.R.layout.simple_list_item_1);
        picker = new AlertDialog.Builder(this)
            .setTitle("Scanning for robots…")
            .setAdapter(pickerRows, (dialog, position) -> {
                ScanResult selected = new ArrayList<>(devices.values()).get(position);
                closePicker();
                connectTo(selected);
            })
            .setNegativeButton("Cancel", null)
            .setNeutralButton("Scan again", (dialog, which) -> {
                closePicker();
                startScan();
            })
            .create();
        picker.setOnDismissListener(dialog -> {
            if (picker != dialog) return;
            picker = null;
            stopScan();
            status.setText("Disconnected");
            connect.setText("Connect");
        });
        picker.show();
        status.setText("Scanning nearby");
        connect.setText("Cancel");

        ScanFilter filter = new ScanFilter.Builder().setServiceUuid(new ParcelUuid(SERVICE)).build();
        scan = new ScanCallback() {
            @Override public void onScanResult(int type, ScanResult result) {
                ui.post(() -> {
                    if (scan != this || !scanning || !foreground || picker == null) return;
                    String address = result.getDevice().getAddress();
                    if (devices.containsKey(address)) return;
                    devices.put(address, result);
                    pickerRows.add(deviceName(result) + "  ·  " + address);
                    picker.setTitle("Select a robot");
                });
            }

            @Override public void onScanFailed(int error) {
                ui.post(() -> {
                    if (scan != this) return;
                    stopScan();
                    if (picker != null) picker.setTitle("Bluetooth scan failed");
                });
            }
        };
        try {
            scanning = true;
            scanner.startScan(Collections.singletonList(filter),
                new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build(), scan);
            ui.postDelayed(scanTimeout, 8000);
        } catch (SecurityException error) {
            disconnect("Bluetooth permission required");
        }
    }

    private String deviceName(ScanResult result) {
        ScanRecord record = result.getScanRecord();
        String name = record == null ? null : record.getDeviceName();
        return name == null || name.isEmpty() ? "Quadruped robot" : name;
    }

    private void closePicker() {
        AlertDialog old = picker;
        picker = null;
        stopScan();
        if (old != null) old.dismiss();
    }

    private void connectTo(ScanResult result) {
        robotName = deviceName(result);
        status.setText("Connecting to " + robotName + "…");
        try {
            link = result.getDevice().connectGatt(this, false, callbacks, BluetoothDevice.TRANSPORT_LE);
            if (link == null) disconnect("Connection failed");
            else ui.postDelayed(timeout, 12000);
        } catch (SecurityException error) {
            disconnect("Bluetooth permission required");
        }
    }

    private final BluetoothGattCallback callbacks = new BluetoothGattCallback() {
        @Override public void onConnectionStateChange(BluetoothGatt gatt, int result, int state) {
            ui.post(() -> {
                if (gatt != link) return;
                if (result == BluetoothGatt.GATT_SUCCESS && state == BluetoothProfile.STATE_CONNECTED) {
                    if (!gatt.discoverServices()) disconnect("Service discovery failed");
                } else if (result != BluetoothGatt.GATT_SUCCESS || state == BluetoothProfile.STATE_DISCONNECTED) {
                    disconnect("Robot disconnected");
                }
            });
        }

        @Override public void onServicesDiscovered(BluetoothGatt gatt, int result) {
            ui.post(() -> {
                if (gatt != link) return;
                BluetoothGattService service = gatt.getService(SERVICE);
                BluetoothGattCharacteristic writer = service == null ? null : service.getCharacteristic(COMMAND);
                if (result != BluetoothGatt.GATT_SUCCESS || writer == null ||
                    (writer.getProperties() & BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE) == 0) {
                    disconnect("Robot command service unavailable");
                    return;
                }
                ui.removeCallbacks(timeout);
                status.setText("Connected · " + robotName);
                connect.setText("Disconnect");
                command = writer;
                setReady(true);
                BluetoothGattService power = gatt.getService(BATTERY_SERVICE);
                battery = power == null ? null : power.getCharacteristic(BATTERY_LEVEL);
                if (battery != null && !gatt.readCharacteristic(battery)) subscribeBattery(gatt);
            });
        }

        @Override public void onCharacteristicRead(BluetoothGatt gatt,
                BluetoothGattCharacteristic c, int result) {
            byte[] value = c.getValue();
            ui.post(() -> {
                if (gatt != link || c != battery) return;
                if (result == BluetoothGatt.GATT_SUCCESS) updateBattery(value);
                subscribeBattery(gatt);
            });
        }

        @Override public void onCharacteristicChanged(BluetoothGatt gatt,
                BluetoothGattCharacteristic c) {
            byte[] value = c.getValue();
            ui.post(() -> { if (gatt == link && c == battery) updateBattery(value); });
        }
    };

    private void subscribeBattery(BluetoothGatt gatt) {
        BluetoothGattDescriptor descriptor = battery.getDescriptor(CCCD);
        if (descriptor == null || !gatt.setCharacteristicNotification(battery, true)) return;
        descriptor.setValue(BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE);
        gatt.writeDescriptor(descriptor);
    }

    private void updateBattery(byte[] value) {
        showBattery(value != null && value.length == 1 ? value[0] & 0xff : -1);
    }

    private boolean send(String value) {
        if (link == null || command == null) return false;
        try {
            byte[] data = value.getBytes(StandardCharsets.US_ASCII);
            boolean accepted;
            if (Build.VERSION.SDK_INT >= 33) {
                accepted = link.writeCharacteristic(command, data, BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE) == 0;
            } else {
                command.setWriteType(BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE);
                command.setValue(data);
                accepted = link.writeCharacteristic(command);
            }
            if (accepted) clearOtherPoses(value);
            else if (!value.equals(motion)) disconnect("Command could not be sent");
            return accepted;
        } catch (SecurityException error) {
            disconnect("Bluetooth permission lost");
            return false;
        }
    }

    private void clearHeldMotion() {
        ui.removeCallbacks(heartbeat);
        motion = null;
        if (heldButton != null) {
            heldButton.setPressed(false);
            heldButton.setAlpha(1f);
        }
        heldButton = null;
        heldPointer = -1;
    }

    private void stopMotion(boolean force) {
        boolean wasMoving = motion != null;
        clearHeldMotion();
        if (force || wasMoving) send("stop");
    }

    private void stopScan() {
        ui.removeCallbacks(scanTimeout);
        if (!scanning) return;
        scanning = false;
        try { scanner.stopScan(scan); } catch (SecurityException ignored) {}
        scanner = null;
        scan = null;
    }

    private void disconnect(String message) {
        ui.removeCallbacks(timeout);
        closePicker();
        clearHeldMotion();
        BluetoothGatt old = link;
        link = null;
        command = null;
        battery = null;
        if (old != null) {
            try { old.close(); } catch (SecurityException ignored) {}
        }
        clearOtherPoses(null);
        setReady(false);
        showBattery(-1);
        status.setText(message);
        connect.setText("Connect");
    }

    @Override protected void onResume() {
        super.onResume();
        foreground = true;
    }

    @Override protected void onPause() {
        foreground = false;
        stopMotion(true);
        super.onPause();
    }

    @Override protected void onStop() {
        disconnect("Disconnected");
        super.onStop();
    }
}
