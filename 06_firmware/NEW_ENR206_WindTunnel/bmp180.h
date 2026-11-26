// BMP180 (GY-68) non-blocking driver for the ENR206 wind tunnel firmware.
// Kept in a header so the Arduino IDE / PlatformIO prototype generator sees the types first.
#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <math.h>

// ------------------------------------------------------------------------------------------
// BMP180 pressure sensors (GY-68 boards), non-blocking driver.
// A BMP180 ALWAYS answers at 0x77 (no address pin), so the two sensors sit on two I2C buses:
//   baro1 = U5  on Wire  (GPIO21 / GPIO22, the main bus)  - settling-chamber tap
//   baro2 = U10 on Wire1 (GPIO16 / GPIO17, its own bus)   - pod on the balance box (test section)
// Each one runs a temperature conversion once per second and pressure conversions (OSS 3,
// 25.5 ms each, ~3 Pa rms noise) the rest of the time; the loop never waits for a conversion.
// readSlowSensors() takes the mean of the conversions of the last 100 ms and smooths it with the
// same EMA for both sensors, so their noise and lag match (important for dp = p1 - p2).
// ------------------------------------------------------------------------------------------
// ---- BMP180 MATH BEGIN (host-testable, Bosch datasheet section 3.5, integer maths) ----
struct Bmp180Cal { int16_t ac1, ac2, ac3; uint16_t ac4, ac5, ac6; int16_t b1, b2, mb, mc, md; };

static int32_t bmp180B5(const Bmp180Cal &c, int32_t ut) {
  int32_t x1 = ((ut - (int32_t)c.ac6) * (int32_t)c.ac5) >> 15;
  int32_t den = x1 + (int32_t)c.md;
  if (den == 0) den = 1;                            // cannot happen with valid calibration data
  int32_t x2 = ((int32_t)c.mc * 2048) / den;
  return x1 + x2;
}

static int32_t bmp180Temp10(int32_t b5) { return (b5 + 8) >> 4; }   // 0.1 degC

static int32_t bmp180Pressure(const Bmp180Cal &c, int32_t b5, int32_t up, uint8_t oss) {   // Pa
  int32_t b6 = b5 - 4000;
  int32_t x1 = ((int32_t)c.b2 * ((b6 * b6) >> 12)) >> 11;
  int32_t x2 = ((int32_t)c.ac2 * b6) >> 11;
  int32_t x3 = x1 + x2;
  int32_t b3 = ((((int32_t)c.ac1 * 4 + x3) << oss) + 2) / 4;
  x1 = ((int32_t)c.ac3 * b6) >> 13;
  x2 = ((int32_t)c.b1 * ((b6 * b6) >> 12)) >> 16;
  x3 = ((x1 + x2) + 2) >> 2;
  uint32_t b4 = ((uint32_t)c.ac4 * (uint32_t)(x3 + 32768)) >> 15;
  if (b4 == 0) b4 = 1;                              // cannot happen with valid calibration data
  uint32_t b7 = ((uint32_t)up - (uint32_t)b3) * (uint32_t)(50000UL >> oss);
  int32_t pa = (b7 < 0x80000000UL) ? (int32_t)((b7 * 2) / b4) : (int32_t)((b7 / b4) * 2);
  int64_t y1 = (int64_t)(pa >> 8) * (pa >> 8);      // 64-bit: no overflow even for a garbage reading
  y1 = (y1 * 3038) >> 16;
  int64_t y2 = ((int64_t)-7357 * pa) >> 16;
  return (int32_t)(pa + ((y1 + y2 + 3791) >> 4));
}
// ---- BMP180 MATH END ----

const uint8_t  BMP180_ADDR = 0x77;          // fixed by the chip
const uint8_t  BMP180_OSS  = 3;             // ultra-high resolution
const uint32_t BMP180_T_US = 5000;          // temperature conversion, 4.5 ms max
const uint32_t BMP180_P_US = 26000;         // pressure conversion at OSS 3, 25.5 ms max
const uint32_t BMP180_TEMP_EVERY_MS = 1000; // temperature refresh
const uint32_t BMP180_RETRY_MS = 100;       // wait after an I2C error
const float    BARO_EMA_ALPHA  = 0.2f;      // per 100 ms (time constant ~0.45 s), same for both
const uint32_t BARO_STALE_MS   = 500;       // no good pressure sample this long -> NA (never a frozen value)

struct Bmp180 {
  TwoWire *bus;
  Bmp180Cal cal;
  uint8_t  phase;          // 0 idle, 1 temperature running, 2 pressure running
  uint32_t startUs;
  uint32_t lastTempMs;
  uint32_t holdUntilMs;    // back-off after an I2C error
  uint32_t lastGoodMs;     // last accepted pressure sample (stale-data check in readSlowSensors)
  bool     haveTemp;
  int32_t  b5;
  float    tC;
  double   pSum;
  uint16_t pN;
  uint32_t errors;
};

static bool i2cWriteReg(TwoWire &bus, uint8_t addr, uint8_t reg, uint8_t val) {
  bus.beginTransmission(addr);
  bus.write(reg);
  bus.write(val);
  return bus.endTransmission() == 0;
}

static bool i2cReadBytes(TwoWire &bus, uint8_t addr, uint8_t reg, uint8_t *buf, uint8_t n) {
  bus.beginTransmission(addr);
  bus.write(reg);
  if (bus.endTransmission(false) != 0) return false;
  if (bus.requestFrom((int)addr, (int)n) != n) return false;
  for (uint8_t i = 0; i < n; i++) buf[i] = bus.read();
  return true;
}

// Checks the chip id (0x55) and loads the 11 calibration words. Returns false if not a BMP180.
static bool bmp180Begin(Bmp180 &b) {
  uint8_t id = 0;
  if (!i2cReadBytes(*b.bus, BMP180_ADDR, 0xD0, &id, 1) || id != 0x55) return false;
  uint8_t r[22];
  if (!i2cReadBytes(*b.bus, BMP180_ADDR, 0xAA, r, 22)) return false;
  uint16_t w[11];
  for (int i = 0; i < 11; i++) {
    w[i] = ((uint16_t)r[2 * i] << 8) | r[2 * i + 1];
    if (w[i] == 0x0000 || w[i] == 0xFFFF) return false;   // datasheet: never 0 or 0xFFFF
  }
  b.cal.ac1 = (int16_t)w[0]; b.cal.ac2 = (int16_t)w[1]; b.cal.ac3 = (int16_t)w[2];
  b.cal.ac4 = w[3];          b.cal.ac5 = w[4];          b.cal.ac6 = w[5];
  b.cal.b1  = (int16_t)w[6]; b.cal.b2  = (int16_t)w[7]; b.cal.mb  = (int16_t)w[8];
  b.cal.mc  = (int16_t)w[9]; b.cal.md  = (int16_t)w[10];
  b.phase = 0; b.haveTemp = false; b.tC = NAN; b.pSum = 0; b.pN = 0; b.errors = 0;
  b.holdUntilMs = millis();
  b.lastGoodMs = millis();
  return true;
}

static void bmp180Error(Bmp180 &b) {
  b.errors++;
  b.phase = 0;
  b.holdUntilMs = millis() + BMP180_RETRY_MS;
}

// Call every loop. Starts / collects conversions; never waits.
static void bmp180Service(Bmp180 &b, bool present) {
  if (!present) { b.phase = 0; return; }
  uint32_t nowUs = micros();
  if (b.phase == 0) {
    if ((int32_t)(millis() - b.holdUntilMs) < 0) return;
    bool wantTemp = !b.haveTemp || millis() - b.lastTempMs >= BMP180_TEMP_EVERY_MS;
    uint8_t cmd = wantTemp ? 0x2E : (uint8_t)(0x34 | (BMP180_OSS << 6));
    if (!i2cWriteReg(*b.bus, BMP180_ADDR, 0xF4, cmd)) { bmp180Error(b); return; }
    b.phase = wantTemp ? 1 : 2;
    b.startUs = micros();                            // conversion starts after the write
  } else if (b.phase == 1) {
    if (nowUs - b.startUs < BMP180_T_US) return;
    uint8_t r[2];
    if (!i2cReadBytes(*b.bus, BMP180_ADDR, 0xF6, r, 2)) { bmp180Error(b); return; }
    int32_t b5 = bmp180B5(b.cal, ((int32_t)r[0] << 8) | r[1]);
    float t = bmp180Temp10(b5) / 10.0f;
    if (t < -40.0f || t > 85.0f) { bmp180Error(b); return; }   // garbage: keep the old b5
    b.b5 = b5;
    b.tC = t;
    b.haveTemp = true;
    b.lastTempMs = millis();
    b.phase = 0;
  } else {
    if (nowUs - b.startUs < BMP180_P_US) return;
    uint8_t r[3];
    if (!i2cReadBytes(*b.bus, BMP180_ADDR, 0xF6, r, 3)) { bmp180Error(b); return; }
    int32_t up = (((int32_t)r[0] << 16) | ((int32_t)r[1] << 8) | r[2]) >> (8 - BMP180_OSS);
    int32_t pa = bmp180Pressure(b.cal, b.b5, up, BMP180_OSS);
    if (pa > 30000 && pa < 120000) { b.pSum += pa; b.pN++; b.lastGoodMs = millis(); }
    else b.errors++;                                   // garbage: drop it
    b.phase = 0;
  }
}

// Mean of the pressure conversions since the last call (Pa), or NAN if there were none.
static float bmp180TakePressure(Bmp180 &b) {
  if (b.pN == 0) return NAN;
  float pa = (float)(b.pSum / b.pN);
  b.pSum = 0;
  b.pN = 0;
  return pa;
}

