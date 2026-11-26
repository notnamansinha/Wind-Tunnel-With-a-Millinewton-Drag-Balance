// ENR206 wind tunnel - BRING-UP and CALIBRATION TEST firmware (15 Nov 2026).
// NOT the final firmware. Tests every module of the as-built electronics one by one and streams raw
// data for the calibration. Commands over Serial (115200, one per line); every command ends with "#END <cmd>".
//
// As built (15 Nov): ESP32 DevKit V1 on 2 breadboards, lab supply 12 V, LM2596 5 V, no knob (D34 -> GND),
// no INA219, no servo, no PWM driver (fan pin 4 open = full speed, or jumpered to GND = stopped).
//   Main I2C  D21 SDA / D22 SCL : BMP180 #1 (0x77), MPU6050 (0x68), LCD PCF8574 (0x27/0x3F, via level converter)
//   2nd  I2C  D16 SDA / D17 SCL : BMP180 #2 (0x77) only
//   HX711 DT D33 / SCK D26 (via level converter), NTC D35 (10k to 3V3, 100 nF), fan tach D27 (10k to 3V3)
//
// Commands: help | lines | scan | ntc | knob | bmp [s] | mpu | lcd | hx [n] | tach [s] | log [s] | all
#include <Arduino.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <math.h>
#include "bmp180.h"

const int PIN_SDA = 21, PIN_SCL = 22, PIN_SDA2 = 16, PIN_SCL2 = 17;
int PIN_HX_DT = 33;                                 // 'hxdt <gpio>' moves it (D33 contact trouble, 15 Nov)
const int PIN_HX_SCK = 26, PIN_TACH = 27, PIN_NTC = 35, PIN_KNOB = 34;
const int PIN_PWM = 25, PIN_SERVO = 18;            // not fitted: left as inputs (high impedance)
int HX_CLOCK_US = 6;                               // >= 5 us high / low through the BSS138 converter; 'hxclk <us>' changes it (max 40)
const int PIN_LED = 2;                             // DevKit blue LED: ON = HX711 data valid
const float NTC_SUPPLY_MV = 3300.0f, NTC_R_TOP = 10000.0f, NTC_R25 = 10000.0f, NTC_BETA = 3950.0f;
const float TACH_PPR = 2.0f;                       // assumed, to be checked
const uint32_t TACH_DEBOUNCE_US = 2000;
const uint8_t ADDR_MPU = 0x68;

Bmp180 baro1 = {&Wire};
Bmp180 baro2 = {&Wire1};
bool b1ok = false, b2ok = false, mpuOk = false;
uint8_t lcdAddr = 0;
LiquidCrystal_I2C *lcd = nullptr;

volatile uint32_t tachCount = 0;
volatile uint32_t tachLastUs = 0;
void IRAM_ATTR onTach() {
  uint32_t t = micros();
  if (t - tachLastUs >= TACH_DEBOUNCE_US) { tachLastUs = t; tachCount++; }
}
uint32_t tachRead() { noInterrupts(); uint32_t c = tachCount; interrupts(); return c; }

// ------------------------------------------------------------------ I2C helpers
void busesBegin() {
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  Wire1.begin(PIN_SDA2, PIN_SCL2, 100000);
  Wire.setTimeOut(20);
  Wire1.setTimeOut(20);
}

bool probe(TwoWire &bus, uint8_t a) { bus.beginTransmission(a); return bus.endTransmission() == 0; }

// ------------------------------------------------------------------ sensors
float ntcMv(int n = 64) {
  uint32_t s = 0;
  for (int i = 0; i < n; i++) s += analogReadMilliVolts(PIN_NTC);
  return (float)s / n;
}
float ntcOhm(float mv) { return (mv <= 0 || mv >= NTC_SUPPLY_MV) ? NAN : NTC_R_TOP * mv / (NTC_SUPPLY_MV - mv); }
float ntcT(float mv) {
  if (mv < 20.0f || mv > 3000.0f) return NAN;
  float r = ntcOhm(mv);
  return 1.0f / (1.0f / 298.15f + logf(r / NTC_R25) / NTC_BETA) - 273.15f;
}

bool mpuInit() {
  uint8_t id = 0;
  if (!i2cReadBytes(Wire, ADDR_MPU, 0x75, &id, 1)) return false;
  i2cWriteReg(Wire, ADDR_MPU, 0x6B, 0x00);   // wake up
  delay(50);
  i2cWriteReg(Wire, ADDR_MPU, 0x1C, 0x00);   // +-2 g
  i2cWriteReg(Wire, ADDR_MPU, 0x1A, 0x03);   // DLPF 44 Hz
  Serial.printf("MPU,whoami,0x%02X\n", id);
  return true;
}
bool mpuRead(float &ax, float &ay, float &az) {
  uint8_t r[6];
  if (!i2cReadBytes(Wire, ADDR_MPU, 0x3B, r, 6)) return false;
  ax = (int16_t)((r[0] << 8) | r[1]) / 16384.0f;
  ay = (int16_t)((r[2] << 8) | r[3]) / 16384.0f;
  az = (int16_t)((r[4] << 8) | r[5]) / 16384.0f;
  return true;
}

bool lcdStart() {
  const uint8_t addrs[2] = {0x27, 0x3F};
  for (uint8_t a : addrs) {
    if (probe(Wire, a)) {
      lcdAddr = a;
      if (!lcd) lcd = new LiquidCrystal_I2C(a, 16, 2);
      lcd->init();
      lcd->backlight();
      return true;
    }
  }
  return false;
}
void lcdShow(const char *r0, const char *r1) {
  if (!lcd || !probe(Wire, lcdAddr)) return;
  char b[17];
  lcd->setCursor(0, 0); snprintf(b, sizeof(b), "%-16s", r0); lcd->print(b);
  lcd->setCursor(0, 1); snprintf(b, sizeof(b), "%-16s", r1); lcd->print(b);
}

// HX711: 0 = ok, 1 = not ready (timeout), 2 = saturated / stuck
portMUX_TYPE hxMux = portMUX_INITIALIZER_UNLOCKED;
int hxReadNow(long &v) {                 // call only when DT is LOW (data ready)
  uint32_t x = 0;
  portENTER_CRITICAL(&hxMux);
  for (int i = 0; i < 24; i++) {
    digitalWrite(PIN_HX_SCK, HIGH); delayMicroseconds(HX_CLOCK_US);
    x = (x << 1) | (digitalRead(PIN_HX_DT) ? 1u : 0u);
    digitalWrite(PIN_HX_SCK, LOW);  delayMicroseconds(HX_CLOCK_US);
  }
  digitalWrite(PIN_HX_SCK, HIGH); delayMicroseconds(HX_CLOCK_US);   // 25th pulse: channel A, gain 128
  digitalWrite(PIN_HX_SCK, LOW);
  portEXIT_CRITICAL(&hxMux);
  if (x & 0x800000) x |= 0xFF000000;
  v = (long)(int32_t)x;
  if (v == 0x7FFFFF || v == -0x800000 || v == -1) return 2;
  return 0;
}
// Validated read: waits for DT low, reads, then checks it is a REAL conversion.
// reason: 0 ok, 1 no ready within 300 ms, 2 ready too soon (< 50 ms after the last read: DT not driven),
//         3 DT did not go high after the read, 4 stuck value (0 / -1 / full scale), 5 jump > hxJumpMax from the last good value
uint32_t hxLastReadMs = 0;
long hxLastGood = 0; bool hxHaveGood = false;
long hxJumpMax = 300000;
int hxReadValid(long &v) {
  uint32_t t0 = millis();
  while (digitalRead(PIN_HX_DT) == HIGH) { if (millis() - t0 > 300) return 1; delay(1); }
  uint32_t now = millis();
  bool tooSoon = hxLastReadMs && (now - hxLastReadMs < 50);
  hxReadNow(v);
  delayMicroseconds(20);
  bool dtHigh = digitalRead(PIN_HX_DT) == HIGH;
  hxLastReadMs = now;
  if (tooSoon) return 2;
  if (!dtHigh) return 3;
  if (v == 0 || v == -1 || v == 0x7FFFFF || v == -0x800000) return 4;
  if (hxHaveGood && labs(v - hxLastGood) > hxJumpMax) { hxLastGood = v; return 5; }   // accept as new reference next time
  hxLastGood = v; hxHaveGood = true;
  return 0;
}

// wiggle <s>: stream validated HX711 reads; blue LED ON while the data is good. Wiggle one wire at a time and watch the LED.
void cmdWiggle(float secs) {
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_HX_SCK, OUTPUT); digitalWrite(PIN_HX_SCK, LOW);
  uint32_t t0 = millis(), tSum = t0; int good = 0, bad = 0, run = 0; int reasons[6] = {0};
  hxLastReadMs = 0; hxHaveGood = false;
  while (millis() - t0 < (uint32_t)(secs * 1000)) {
    if (Serial.available() && Serial.read() == 'x') break;
    long v = 0; int r = hxReadValid(v);
    reasons[r]++;
    if (r == 0) { good++; run++; } else { bad++; run = 0; }
    digitalWrite(PIN_LED, run >= 3 ? HIGH : LOW);
    Serial.printf("W,%lu,%ld,%d\n", (unsigned long)(millis() - t0), v, r);
    if (millis() - tSum >= 5000) {
      tSum = millis();
      Serial.printf("WSUM,t_s,%.0f,good,%d,bad,%d,no_ready,%d,too_soon,%d,dt_stuck_low,%d,stuck_value,%d,jump,%d\n",
                    (millis() - t0) / 1000.0, good, bad, reasons[1], reasons[2], reasons[3], reasons[4], reasons[5]);
      good = bad = 0; memset(reasons, 0, sizeof(reasons));
    }
  }
  digitalWrite(PIN_LED, LOW);
}

int hxRead(long &v, uint32_t timeoutMs) {
  uint32_t t0 = millis();
  while (digitalRead(PIN_HX_DT) == HIGH) {
    if (millis() - t0 > timeoutMs) return 1;
    delay(1);
  }
  return hxReadNow(v);
}

// ------------------------------------------------------------------ commands
void cmdLines() {
  Wire.end(); Wire1.end();
  const int p[4] = {PIN_SDA, PIN_SCL, PIN_SDA2, PIN_SCL2};
  const char *n[4] = {"SDA_D21", "SCL_D22", "SDA2_D16", "SCL2_D17"};
  for (int i = 0; i < 4; i++) { pinMode(p[i], INPUT); }
  delay(5);
  for (int i = 0; i < 4; i++) Serial.printf("LINE,%s,%d\n", n[i], digitalRead(p[i]));
  Serial.printf("LINE,HX_DT_D33,%d\n", digitalRead(PIN_HX_DT));
  Serial.printf("LINE,TACH_D27,%d\n", digitalRead(PIN_TACH));
  Serial.printf("LINE,D34_mV,%.0f\n", (float)analogReadMilliVolts(PIN_KNOB));
  Serial.printf("LINE,D35_mV,%.0f\n", (float)analogReadMilliVolts(PIN_NTC));
  busesBegin();
}

void scanBus(TwoWire &bus, const char *name) {
  Serial.printf("SCAN,%s,", name);
  int n = 0;
  for (uint8_t a = 1; a < 127; a++) if (probe(bus, a)) { Serial.printf("0x%02X ", a); n++; }
  Serial.printf(",%d\n", n);
}
void cmdScan() {
  scanBus(Wire, "main_D21_D22");
  scanBus(Wire1, "second_D16_D17");
  uint8_t id;
  if (probe(Wire, 0x77) && i2cReadBytes(Wire, 0x77, 0xD0, &id, 1)) Serial.printf("ID,main_0x77,0x%02X%s\n", id, id == 0x55 ? " (BMP180)" : "");
  if (probe(Wire1, 0x77) && i2cReadBytes(Wire1, 0x77, 0xD0, &id, 1)) Serial.printf("ID,second_0x77,0x%02X%s\n", id, id == 0x55 ? " (BMP180)" : "");
  if (probe(Wire, ADDR_MPU) && i2cReadBytes(Wire, ADDR_MPU, 0x75, &id, 1)) Serial.printf("ID,main_0x68,0x%02X (MPU WHO_AM_I)\n", id);
}

void cmdNtc() {
  float mv = ntcMv(256);
  Serial.printf("NTC,mV,%.1f,R_ohm,%.0f,T_C,%.2f\n", mv, ntcOhm(mv), ntcT(mv));
}
void cmdKnob() {
  uint32_t s = 0;
  for (int i = 0; i < 64; i++) s += analogReadMilliVolts(PIN_KNOB);
  Serial.printf("KNOB,D34_mV,%.1f\n", s / 64.0f);
}

void cmdBmp(float secs) {
  if (!b1ok) b1ok = bmp180Begin(baro1);
  if (!b2ok) b2ok = bmp180Begin(baro2);
  Serial.printf("BMP,1,%s,BMP,2,%s\n", b1ok ? "ok" : "MISSING", b2ok ? "ok" : "MISSING");
  double s1 = 0, q1 = 0, s2 = 0, q2 = 0, sd = 0, qd = 0; int n1 = 0, n2 = 0, nd = 0;
  uint32_t t0 = millis(), last = millis();
  bmp180TakePressure(baro1); bmp180TakePressure(baro2);
  while (millis() - t0 < (uint32_t)(secs * 1000)) {
    bmp180Service(baro1, b1ok); bmp180Service(baro2, b2ok);
    if (millis() - last >= 100) {
      last += 100;
      float p1 = bmp180TakePressure(baro1), p2 = bmp180TakePressure(baro2);
      if (!isnan(p1)) { s1 += p1; q1 += (double)p1 * p1; n1++; }
      if (!isnan(p2)) { s2 += p2; q2 += (double)p2 * p2; n2++; }
      if (!isnan(p1) && !isnan(p2)) { double d = p1 - p2; sd += d; qd += d * d; nd++; }
    }
  }
  auto sdv = [](double s, double q, int n) { return n > 1 ? sqrt(fmax(0.0, (q - s * s / n) / (n - 1))) : NAN; };
  Serial.printf("BMP,1,T_C,%.1f,p_Pa,%.1f,sd_Pa,%.2f,n,%d,err,%lu\n", baro1.tC, n1 ? s1 / n1 : NAN, sdv(s1, q1, n1), n1, (unsigned long)baro1.errors);
  Serial.printf("BMP,2,T_C,%.1f,p_Pa,%.1f,sd_Pa,%.2f,n,%d,err,%lu\n", baro2.tC, n2 ? s2 / n2 : NAN, sdv(s2, q2, n2), n2, (unsigned long)baro2.errors);
  Serial.printf("DP,p1_minus_p2_Pa,%.2f,sd_Pa,%.2f,n,%d\n", nd ? sd / nd : NAN, sdv(sd, qd, nd), nd);
}

void cmdMpu() {
  if (!mpuOk) mpuOk = mpuInit();
  if (!mpuOk) { Serial.println("MPU,MISSING"); return; }
  double sx = 0, sy = 0, sz = 0, sm = 0, qm = 0; int n = 0, bad = 0;
  for (int i = 0; i < 200; i++) {
    float ax, ay, az;
    if (mpuRead(ax, ay, az)) { double m = sqrt(ax * ax + ay * ay + az * az); sx += ax; sy += ay; sz += az; sm += m; qm += m * m; n++; }
    else bad++;
    delay(10);
  }
  if (!n) { Serial.println("MPU,NO_DATA"); return; }
  double mm = sm / n, sdm = sqrt(fmax(0.0, qm / n - mm * mm));
  Serial.printf("MPU,ax_g,%.3f,ay_g,%.3f,az_g,%.3f,|a|_g,%.3f,rms_mg,%.1f,n,%d,bad,%d\n", sx / n, sy / n, sz / n, mm, sdm * 1000, n, bad);
}

void cmdLcd() {
  if (!lcdStart()) { Serial.println("LCD,MISSING (no 0x27 / 0x3F on D21/D22)"); return; }
  char r1[17];
  snprintf(r1, sizeof(r1), "LCD ok 0x%02X", lcdAddr);
  lcdShow("ENR206 BRING-UP", r1);
  Serial.printf("LCD,ok,0x%02X (text written: 'ENR206 BRING-UP' / '%s')\n", lcdAddr, r1);
}

void cmdHx(int n) {
  pinMode(PIN_HX_SCK, OUTPUT); digitalWrite(PIN_HX_SCK, LOW);
  long v; double s = 0, q = 0; long mn = LONG_MAX, mx = LONG_MIN; int ok = 0, to = 0, sat = 0;
  for (int i = 0; i < n; i++) {
    int r = hxRead(v, 500);
    if (r == 1) { to++; if (to >= 3 && ok == 0) break; continue; }
    if (r == 2) sat++;
    Serial.printf("HX,%lu,%ld\n", (unsigned long)millis(), v);
    s += v; q += (double)v * v; ok++;
    if (v < mn) mn = v; if (v > mx) mx = v;
  }
  if (!ok) { Serial.printf("HXSUM,NO_DATA,timeouts,%d,DT_level,%d\n", to, digitalRead(PIN_HX_DT)); return; }
  double m = s / ok, sd = ok > 1 ? sqrt(fmax(0.0, (q - s * s / ok) / (ok - 1))) : 0;
  Serial.printf("HXSUM,n,%d,mean,%.1f,sd,%.1f,min,%ld,max,%ld,timeouts,%d,saturated,%d\n", ok, m, sd, mn, mx, to, sat);
}

void cmdTach(float secs) {
  uint32_t c0 = tachRead();
  delay((uint32_t)(secs * 1000));
  uint32_t c = tachRead() - c0;
  float hz = c / secs;
  Serial.printf("TACH,pulses,%lu,s,%.1f,hz,%.2f,rpm_ppr2,%.0f,line,%d\n", (unsigned long)c, secs, hz, hz * 60.0f / TACH_PPR, digitalRead(PIN_TACH));
}

// 10 Hz CSV stream for the calibration / noise / airflow tests. Send 'x' to stop early.
void cmdLog(float secs) {
  if (!b1ok) b1ok = bmp180Begin(baro1);
  if (!b2ok) b2ok = bmp180Begin(baro2);
  if (!mpuOk) mpuOk = mpuInit();
  pinMode(PIN_HX_SCK, OUTPUT); digitalWrite(PIN_HX_SCK, LOW);
  Serial.println("LOGHDR,ms,hx_raw,p1_Pa,p2_Pa,dp_Pa,t1_C,t2_C,ntc_mV,t_ntc_C,rpm,acc_rms_mg");
  uint32_t t0 = millis(), tRow = t0, tSec = t0, tMpu = t0, c0 = tachRead();
  long hx = 0; bool hxHave = false; float p1 = NAN, p2 = NAN, rpm = NAN, acc = NAN;
  double sm = 0, qm = 0; int nm = 0;
  bmp180TakePressure(baro1); bmp180TakePressure(baro2);
  while (millis() - t0 < (uint32_t)(secs * 1000)) {
    if (Serial.available() && Serial.read() == 'x') break;
    bmp180Service(baro1, b1ok); bmp180Service(baro2, b2ok);
    if (digitalRead(PIN_HX_DT) == LOW) { long v; if (hxReadNow(v) == 0) { hx = v; hxHave = true; } }
    uint32_t now = millis();
    if (mpuOk && now - tMpu >= 10) {
      tMpu = now; float ax, ay, az;
      if (mpuRead(ax, ay, az)) { double m = sqrt(ax * ax + ay * ay + az * az); sm += m; qm += m * m; nm++; }
    }
    if (now - tSec >= 1000) {
      uint32_t c = tachRead();
      rpm = (c - c0) * 60.0f / TACH_PPR * 1000.0f / (now - tSec);
      c0 = c; tSec = now;
      acc = nm ? sqrt(fmax(0.0, qm / nm - (sm / nm) * (sm / nm))) * 1000.0 : NAN;
      sm = qm = 0; nm = 0;
      char r0[17], r1[17];
      snprintf(r0, sizeof(r0), "RPM %5.0f", rpm);
      if (!isnan(p1) && !isnan(p2)) snprintf(r1, sizeof(r1), "dp %7.1f Pa", p1 - p2); else snprintf(r1, sizeof(r1), "dp NA");
      lcdShow(r0, r1);
    }
    if (now - tRow >= 100) {
      tRow += 100;
      float a = bmp180TakePressure(baro1), b = bmp180TakePressure(baro2);
      if (!isnan(a)) p1 = a;
      if (!isnan(b)) p2 = b;
      float mv = ntcMv(16);
      Serial.printf("LOG,%lu,%s,%.1f,%.1f,%.1f,%.1f,%.1f,%.0f,%.2f,%.0f,%.1f\n", (unsigned long)(now - t0),
                    hxHave ? String(hx).c_str() : "nan", p1, p2, p1 - p2, baro1.tC, baro2.tC, mv, ntcT(mv), rpm, acc);
    }
  }
}

// Where are BMP180 #2's wires? A powered GY-68 pulls SDA / SCL up with 4.7k, which beats the ESP32's
// ~45k internal pull-down: a free pin that still reads 1 with its pull-down on has a pull-up wired to it.
// Then every pair of such pins is tried as SDA / SCL for a device at 0x77.
void cmdFind() {
  Wire1.end();
  const int cand[] = {2, 4, 5, 12, 13, 14, 15, 16, 17, 18, 19, 23, 25, 32};
  int high[14]; int nh = 0;
  for (int p : cand) {
    pinMode(p, INPUT_PULLDOWN); delay(3); int pd = digitalRead(p);
    pinMode(p, INPUT_PULLUP);   delay(3); int pu = digitalRead(p);
    pinMode(p, INPUT);
    const char *what = pd ? "PULLED UP externally (wire to a pull-up / powered module)"
                          : (pu ? "open (nothing, or an unpowered module)" : "held LOW (wire to GND / unpowered module clamps it)");
    Serial.printf("FIND,GPIO%d,with_pulldown,%d,with_pullup,%d,%s\n", p, pd, pu, what);
    if (pd && nh < 14) high[nh++] = p;
  }
  for (int i = 0; i < nh; i++)
    for (int j = 0; j < nh; j++) {
      if (i == j) continue;
      Wire1.begin(high[i], high[j], 100000); Wire1.setTimeOut(20);
      bool f = probe(Wire1, 0x77);
      Serial.printf("PAIR,SDA_GPIO%d,SCL_GPIO%d,0x77,%s\n", high[i], high[j], f ? "FOUND" : "-");
      Wire1.end();
    }
  Serial.printf("CHIP,%s,rev,%d,flash_MB,%u,cores,%d\n", ESP.getChipModel(), ESP.getChipRevision(),
                (unsigned)(ESP.getFlashChipSize() >> 20), ESP.getChipCores());
  Wire1.begin(PIN_SDA2, PIN_SCL2, 100000); Wire1.setTimeOut(20);
}

// try <sda> <scl>: scan any pin pair as an I2C bus (both normal buses are stopped meanwhile).
void cmdTry(const String &arg) {
  int sp = arg.indexOf(' ');
  if (sp < 0) { Serial.println("# usage: try <sda_gpio> <scl_gpio>"); return; }
  int sda = arg.substring(0, sp).toInt(), scl = arg.substring(sp + 1).toInt();
  Wire.end(); Wire1.end();
  pinMode(sda, INPUT_PULLDOWN); pinMode(scl, INPUT_PULLDOWN); delay(3);
  Serial.printf("TRY,SDA_GPIO%d,pulled_up,%d,SCL_GPIO%d,pulled_up,%d\n", sda, digitalRead(sda), scl, digitalRead(scl));
  Wire1.begin(sda, scl, 100000); Wire1.setTimeOut(20);
  scanBus(Wire1, "try");
  uint8_t id;
  if (probe(Wire1, 0x77) && i2cReadBytes(Wire1, 0x77, 0xD0, &id, 1)) Serial.printf("ID,try_0x77,0x%02X\n", id);
  Wire1.end();
  busesBegin();
}

// pulses: which pin does the fan tach wire really reach? Count level changes on every free pin for 0.5 s
// (fan at 3000 rpm, 2 PPR = ~100 Hz = ~200 changes per second). Internal pull-up on where the pin has one.
void cmdPulses() {
  const int cand[] = {2, 4, 5, 12, 13, 14, 15, 18, 19, 23, 25, 27, 32, 33, 34, 35, 36, 39};
  for (int p : cand) {
    if (p < 34) pinMode(p, INPUT_PULLUP); else pinMode(p, INPUT);
  }
  delay(5);
  for (int p : cand) {
    uint32_t n = 0, t0 = millis();
    int last = digitalRead(p), hi = 0, samples = 0;
    while (millis() - t0 < 500) {
      int v = digitalRead(p);
      if (v != last) { n++; last = v; }
      hi += v; samples++;
    }
    Serial.printf("PULSES,GPIO%d,changes_in_0.5s,%lu,high_fraction,%.2f%s\n", p, (unsigned long)n, (float)hi / samples,
                  n > 20 ? "   <-- SIGNAL HERE" : "");
  }
  pinMode(PIN_TACH, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_TACH), onTach, FALLING);
  pinMode(PIN_HX_DT, INPUT);
  for (int p : {2, 4, 5, 12, 13, 14, 15, 18, 19, 23, 25, 32}) pinMode(p, INPUT);
}

// hxp <dt> <sck>: read the HX711 on any pin pair (to find mis-placed DT / SCK wires).
void cmdHxPins(const String &arg) {
  int sp = arg.indexOf(' ');
  if (sp < 0) { Serial.println("# usage: hxp <dt_gpio> <sck_gpio>"); return; }
  int dt = arg.substring(0, sp).toInt(), sck = arg.substring(sp + 1).toInt();
  pinMode(sck, OUTPUT); digitalWrite(sck, LOW); pinMode(dt, INPUT); delay(200);
  int ok = 0, to = 0; long v; uint32_t tPrev = 0;
  for (int i = 0; i < 8; i++) {
    uint32_t t0 = millis(); bool ready = false;
    while (millis() - t0 < 400) { if (digitalRead(dt) == LOW) { ready = true; break; } delay(1); }
    if (!ready) { to++; continue; }
    uint32_t x = 0;
    portENTER_CRITICAL(&hxMux);
    for (int b = 0; b < 24; b++) {
      digitalWrite(sck, HIGH); delayMicroseconds(HX_CLOCK_US);
      x = (x << 1) | (digitalRead(dt) ? 1u : 0u);
      digitalWrite(sck, LOW); delayMicroseconds(HX_CLOCK_US);
    }
    digitalWrite(sck, HIGH); delayMicroseconds(HX_CLOCK_US); digitalWrite(sck, LOW);
    portEXIT_CRITICAL(&hxMux);
    if (x & 0x800000) x |= 0xFF000000;
    v = (long)(int32_t)x; uint32_t now = millis();
    Serial.printf("HXP,DT_GPIO%d,SCK_GPIO%d,ms,%lu,dt_ms,%lu,raw,%ld\n", dt, sck, (unsigned long)now, (unsigned long)(tPrev ? now - tPrev : 0), v);
    tPrev = now; ok++;
  }
  Serial.printf("HXPSUM,DT_GPIO%d,SCK_GPIO%d,reads,%d,timeouts,%d (real HX711 data: ~100 ms apart, values vary)\n", dt, sck, ok, to);
  pinMode(sck, INPUT);
  pinMode(PIN_HX_SCK, OUTPUT); digitalWrite(PIN_HX_SCK, LOW);
}

// probe <gpio> ...: is anything with a pull-up (e.g. a level-converter LV pin, 10k to 3V3) wired to these pins?
void cmdProbe(const String &arg) {
  String a = arg;
  while (a.length()) {
    int sp = a.indexOf(' ');
    int p = (sp < 0 ? a : a.substring(0, sp)).toInt();
    a = sp < 0 ? "" : a.substring(sp + 1);
    a.trim();
    if (p == 21 || p == 22 || p == 16 || p == 17) continue;
    if (p == PIN_TACH) detachInterrupt(digitalPinToInterrupt(PIN_TACH));
    pinMode(p, INPUT_PULLDOWN); delay(3); int pd = digitalRead(p);
    pinMode(p, INPUT_PULLUP);   delay(3); int pu = digitalRead(p);
    Serial.printf("PROBE,GPIO%d,with_pulldown,%d,with_pullup,%d,%s\n", p, pd, pu,
                  pd ? "PULLED UP externally (connected)" : (pu ? "FLOATING (nothing connected)" : "held LOW"));
    pinMode(p, INPUT);
  }
  pinMode(PIN_HX_SCK, OUTPUT); digitalWrite(PIN_HX_SCK, LOW);
  pinMode(PIN_TACH, INPUT_PULLUP); attachInterrupt(digitalPinToInterrupt(PIN_TACH), onTach, FALLING);
}

void cmdHelp() {
  Serial.println("# commands: lines | scan | ntc | knob | bmp [s] | mpu | lcd | hx [n] | tach [s] | log [s] | all");
}

void runCmd(String line) {
  line.trim();
  if (!line.length()) return;
  String cmd = line, arg = "";
  int sp = line.indexOf(' ');
  if (sp > 0) { cmd = line.substring(0, sp); arg = line.substring(sp + 1); arg.trim(); }
  float a = arg.length() ? arg.toFloat() : 0;
  if (cmd == "help") cmdHelp();
  else if (cmd == "lines") cmdLines();
  else if (cmd == "find") cmdFind();
  else if (cmd == "try") cmdTry(arg);
  else if (cmd == "pulses") cmdPulses();
  else if (cmd == "hxp") cmdHxPins(arg);
  else if (cmd == "probe") cmdProbe(arg);
  else if (cmd == "wiggle") cmdWiggle(a > 0 ? a : 30);
  else if (cmd == "hxdt") { if (a >= 2 && a <= 39) { PIN_HX_DT = (int)a; pinMode(PIN_HX_DT, INPUT); } Serial.printf("# HX711 DT on GPIO%d\n", PIN_HX_DT); }
  else if (cmd == "hxclk") { if (a >= 2 && a <= 40) HX_CLOCK_US = (int)a; Serial.printf("# HX clock half-period %d us\n", HX_CLOCK_US); }
  else if (cmd == "scan") cmdScan();
  else if (cmd == "ntc") cmdNtc();
  else if (cmd == "knob") cmdKnob();
  else if (cmd == "bmp") cmdBmp(a > 0 ? a : 3);
  else if (cmd == "mpu") cmdMpu();
  else if (cmd == "lcd") cmdLcd();
  else if (cmd == "hx") cmdHx(a > 0 ? (int)a : 20);
  else if (cmd == "tach") cmdTach(a > 0 ? a : 3);
  else if (cmd == "log") cmdLog(a > 0 ? a : 30);
  else if (cmd == "all") {
    cmdLines(); cmdScan(); cmdNtc(); cmdKnob(); cmdBmp(3); cmdMpu(); cmdLcd(); cmdHx(20); cmdTach(3);
  } else Serial.printf("# unknown command '%s'\n", cmd.c_str());
  Serial.printf("#END %s\n", cmd.c_str());
}

void setup() {
  Serial.begin(115200);
  delay(300);
  pinMode(PIN_HX_SCK, OUTPUT); digitalWrite(PIN_HX_SCK, LOW);   // HX711 awake (SCK high > 60 us = power down)
  pinMode(PIN_HX_DT, INPUT);
  pinMode(PIN_PWM, INPUT);
  pinMode(PIN_SERVO, INPUT);
  pinMode(PIN_TACH, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_TACH), onTach, FALLING);
  analogSetPinAttenuation(PIN_NTC, ADC_11db);
  analogSetPinAttenuation(PIN_KNOB, ADC_11db);
  Serial.println();
  Serial.println("# ENR206 BRING-UP TEST FIRMWARE (15 Nov 2026) - not the final firmware");
  cmdLines();
  b1ok = bmp180Begin(baro1);
  b2ok = bmp180Begin(baro2);
  mpuOk = mpuInit();
  // LCD NOT started at boot: on USB power alone its backlight switch-on reset the board in a loop (15 Nov).
  Serial.printf("# boot: BMP180#1 %s, BMP180#2 %s, MPU %s, LCD %s\n", b1ok ? "ok" : "MISSING", b2ok ? "ok" : "MISSING",
                mpuOk ? "ok" : "MISSING", probe(Wire, 0x27) || probe(Wire, 0x3F) ? "answers (not started)" : "MISSING");
  cmdHelp();
  Serial.println("READY");
}

void loop() {
  static String buf;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (buf.length()) { runCmd(buf); buf = ""; } }
    else if (buf.length() < 64) buf += c;
  }
}
