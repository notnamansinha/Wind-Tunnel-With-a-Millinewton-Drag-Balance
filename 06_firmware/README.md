# 06 Firmware

- `NEW_ENR206_WindTunnel/`: the firmware as it runs in our tunnel (`NEW_ENR206_WindTunnel.ino` and `bmp180.h`). Open it in the Arduino IDE 2 (board: ESP32 Dev Module; libraries LiquidCrystal I2C and Adafruit MPU6050), or build it with PlatformIO from this folder: `pio run -t upload --upload-port COM3`.
- `platformio.ini`: the PlatformIO settings from Step 24 of the guide.
- `compiled_binaries/`: the compiled firmware. `NEW_ENR206_WindTunnel.ino.merged.bin` can be flashed at address 0x0 with esptool or the Espressif web flasher.
- `bring_up_test_firmware/`: the small test program we used to check each sensor on the bench before the main firmware.
- `bench_captures/`: the serial output of the first flash and a preview of the serial output.
- `history/`: the firmware before the fixes of 17 November.
- `full_design_version_not_built/`: the firmware for the full design with a speed knob, INA219 current sensor, PWM driver and servo. We did not build that version; it is here for Step 31 of the guide.

Serial: 115 200 baud, line ending Newline. Commands: `tare`, `cal <counts per newton>`, `i2cscan`, `pzero`, `view dash|plot|csv`, `help`.
