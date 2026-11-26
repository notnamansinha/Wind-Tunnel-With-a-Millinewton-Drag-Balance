# 06 Firmware

- `NEW_ENR206_WindTunnel/`: the firmware as it runs in our tunnel (`NEW_ENR206_WindTunnel.ino` and `bmp180.h`). Open it in the Arduino IDE 2 (board: ESP32 Dev Module; libraries LiquidCrystal I2C by Frank de Brabander and Adafruit MPU6050).
- `platformio.ini`: the PlatformIO settings from Step 24 of the guide. Open a terminal in this `06_firmware` folder (where `platformio.ini` is, not inside the sketch folder) and run `pio run -t upload --upload-port COM3` with your own port. We checked on 27 November 2026 that it builds.
- `compiled_binaries/`: the same firmware already compiled (27 November 2026, with the fixes of 17 November). No compiler needed: flash `NEW_ENR206_WindTunnel.merged.bin` at address 0x0, for example with `python -m esptool --chip esp32 --port COM3 write_flash 0x0 NEW_ENR206_WindTunnel.merged.bin` (`pip install esptool`) or the Espressif web flasher. `build_info.txt` gives the separate addresses and checksums.
- `bring_up_test_firmware/`: the small test program we used to check each sensor on the bench before the main firmware.
- `bench_captures/`: the serial output of the first flash and a preview of the serial output.
- `history/`: the firmware before the fixes of 17 November, and the binaries compiled from it on 15 November. Don't flash those.
- `full_design_version_not_built/`: the firmware for the full design with a speed knob, INA219 current sensor, PWM driver and servo. We did not build that version; it is here for Step 31 of the guide.

Serial: 115 200 baud, line ending Newline. Commands: `tare`, `cal <counts per newton>`, `i2cscan`, `pzero`, `view dash|plot|csv`, `help`.
