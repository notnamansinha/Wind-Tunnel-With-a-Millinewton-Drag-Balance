# Firmware and logger (R3.2)

## USE THIS ONE: `NEW_ENR206_WindTunnel/` (as built, 15 Nov 2026)
**Pressure sensors are BMP180 (GY-68), not BMP280** (chip id 0x55 read on the real board). A BMP180 is always at
0x77, so the two need two I2C buses: **BMP180 #1 (settling chamber, U5)** on the main bus GPIO21 SDA / GPIO22 SCL;
**BMP180 #2 (balance-box pod, U10) alone** on GPIO16 SDA (bottom board A29, RX2) / GPIO17 SCL (bottom board A30, TX2).
Both VCC -> 3V3 rail, GND -> GND rail. The driver is `NEW_ENR206_WindTunnel/bmp180.h` (no library needed).
`i2cscan` lists both buses and the chip id of each 0x77.

The firmware for the build as it really is: two breadboards, ESP32 on laptop USB, lab power supply (no switch),
LM2596 5 V for the LCD / HX711 / level converter, **one NTC only** (ambient, GPIO35), two BMP180s.
**No speed knob, no INA219, no servo** - their code is removed. CSV columns are the same as the old sketch, so
the logger works unchanged (`v_heat_mV`, `fan_V`, `fan_mA`, `fan_mW` are always NA; the logger's fan-power panel
stays empty and its hint still lists `auto`, which no longer exists). Libraries: LiquidCrystal I2C, Adafruit MPU6050.
**Lab supply OUTPUT off while uploading or resetting** - the fan runs at full speed while the ESP32 boots.
- **Fan speed from the serial monitor:** `duty 40` (0-100 %, below 6 % = stop), `stop`. Off after every reset.
  `duty` is refused while neither the LCD nor the HX711 answers (no sign of the lab supply).
- LCD row 0: `RPM 1234  S 45%` (S = running on a serial duty, `-` = stopped; `NO TACH` if the tach gives no pulses).
  Row 1: `TARING...` when taring, otherwise every 3 s: force `F +0.012345 N` -> airspeed `v 12.3m/s dp  95`
  -> air `T 24.5C rho1.177`.
- Safe stop: HX711 data lost or back, LCD lost or back (both are powered by the lab supply) -> fan duty 0; it only
  runs again on a new `duty`. The load-cell tare is kept across a supply off / on.
- Checked 15 Nov 2026: builds with 0 sketch warnings on arduino-cli (esp32 3.3.12) and PlatformIO (core 2.0.17);
  BMP180 maths reproduces the Bosch datasheet example; logger tests 58 / 58 OK; each change reviewed by a subagent.
  First flash of an earlier build ran on the real board (`NEW_first_flash_capture_15Nov*.txt`); this build is
  not flashed yet. `NEW_compiled_binaries/` holds the build
  (`python -m esptool --chip esp32 --port COM3 write_flash 0x0 NEW_compiled_binaries/NEW_ENR206_WindTunnel.ino.merged.bin`).

**Flash with PlatformIO** (the same settings that flashed the MPU6050 test, COM3, 115200 upload) from
`NEW_ENR206_WindTunnel_PlatformIO/` - it builds the same .ino (no copy), libraries are fetched automatically:
`"<home>\.platformio\penv\Scripts\pio.exe" run -t upload --upload-port COM3`, then
`"<home>\.platformio\penv\Scripts\pio.exe" device monitor --port COM3 --baud 115200`.
If it fails with "Failed to communicate with the flash chip": unplug everything but the USB cable, flash, reconnect.

**What the serial monitor shows (115200 baud)** - type a `view` command and press Enter:
- `view csv` (default after every reset; the logger needs it): one CSV line every **100 ms (10 Hz)**.
- `view dash` (PREVIEW): a text dashboard every **1 s** - each sensor with its value and a bar graph, the
  status flags, and a 40 s history graph per sensor. See `NEW_serial_output_preview.txt` (rendered on the PC
  with made-up values).
- `view plot` (PREVIEW): 10 Hz `name:value` lines for the Arduino IDE 2 **Serial Plotter** (live line graphs).
- Rates inside the firmware: fan control 50 Hz, MPU6050 100 Hz (RMS per 1 s), RPM per 1 s window, other
  sensors 10 Hz (HX711 makes 10 samples/s), LCD 2 Hz with row 2 changing every 3 s, device search every 2 s.

The old one-breadboard sketch `ENR206_WindTunnel/` is kept unchanged below for reference.

1. Arduino IDE 2 -> Boards Manager -> install **esp32 by Espressif** (tested with core 3.3.12). Board: *ESP32 Dev Module*.
   Plug the ESP32 DevKit V1 in with a data micro-USB cable; if no COM port appears, install the USB driver printed on the board's USB chip (CP210x or CH340).
   If the upload stalls at "Connecting...", hold the board's BOOT button until it starts.
2. Library Manager: install **LiquidCrystal I2C** (Frank de Brabander, 1.1.2), **Adafruit BMP280 Library** (3.0.0), **Adafruit INA219** (1.2.3),
   **Adafruit MPU6050** (2.2.9) - they pull in Adafruit Unified Sensor and Adafruit BusIO. (The HX711 needs no library.)
   Open `ENR206_WindTunnel/ENR206_WindTunnel.ino` and upload over USB.
   R3.2 firmware: second BMP280 U10 at 0x77 in the sealed balance box; airspeed from the pressure pair dp = p_U5 - p_U10 = DP_K x q (DP_K 1.05),
   zero learnt 8 s after the fan stops (duty 0, rpm 0) or with `pzero`; CSV gains `p_test_Pa, dp_Pa, v_dp_mps`; flags 0x2000 BMP2_MISSING,
   0x4000 DP_NOZERO. (R3.1: NTC_BETA 3950, fan stop below 6 %, force in N with 6 decimals.)
   `compile_firmware.py` repeats the compile and writes `compile_log.txt` (3 Nov 2026, arduino-cli 1.5.1, esp32 3.3.12):
   - build 1 (default): exit 0, no sketch warnings, **354,743 B flash (27 %), 25,248 B RAM (7 %)**; `compiled_binaries/` is this build.
   - build 2 (`SERVO_ENABLED 1`, optional SG90): **not compiled yet** - the ESP32Servo library is not installed on that PC
     (`fatal error: ESP32Servo.h: No such file or directory`). Install it (`arduino-cli lib install "ESP32Servo@3.1.3"`, the R3.1 version)
     and re-run `compile_firmware.py`. R3.1 build 2 compiled clean at 359,343 B.
   Without the IDE: `python -m esptool --chip esp32 --port COM5 write_flash 0x0 compiled_binaries/ENR206_WindTunnel.ino.merged.bin` (`pip install esptool`; use your COM port).
3. Logger on the laptop (`pip install pyserial matplotlib numpy`):
   - `python Logger/wind_tunnel_logger.py --port COM5 --plot --speed-cal Logger/speed_cal.csv` - raw CSV + live plot: duty, fan power (INA219),
     airspeed (R3.2: v_dp from the pressure pair when present, else your rpm -> m/s file, else rpm), vibration, and force (HX711 counts until `cal` is set, then N) with a 2.5 s rolling mean.
   - `--replay FILE --plot-out plot.png` replays a captured serial log (used for the Wokwi drag-step proof).
   - `python Logger/reduce_bracketed.py raw_*.csv --speed-cal Logger/speed_cal.csv` - one row per off / on / off step (force step, SD, SE, V, rho).
   - `Logger/speed_cal_example.csv` is an EXAMPLE from the design model, not a measurement - make your own in run D.
   `Logger/test_output.txt` shows its self-tests passing. Re-run on 3 Nov 2026 (`python Logger/test_logger.py`): **58 tests, OK**.
4. The R3.1 firmware ran in the Wokwi simulator: `06_Simulations/3_Wokwi_firmware/TEST_MATRIX_RESULTS.md`. The R3.2 airspeed-pair mocks and
   expectations are there too, NOT run yet (to re-run with wokwi-cli).
