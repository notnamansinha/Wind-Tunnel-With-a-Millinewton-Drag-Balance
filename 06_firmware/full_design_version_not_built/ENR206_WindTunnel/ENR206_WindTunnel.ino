/*
  ENR206 Wind Tunnel - ESP32 firmware (student lab project)
  =========================================================

  Board : classic ESP32 DevKit V1 (ESP32-WROOM-32, 30 pin, micro-USB) - owned, identified (31-Oct parts list)
  Core  : Arduino-ESP32 3.x  (ledcAttach / ledcWrite(pin, duty)).
          A 2.x fallback is kept only so the same file also builds in older simulators.
  Wiring: design/ELECTRICAL_NOTES.md and design/electrical_connections.csv are the source of truth.

  Libraries (Arduino Library Manager names):
    "LiquidCrystal I2C" (Frank de Brabander), "Adafruit BMP280 Library", "Adafruit INA219",
    "Adafruit MPU6050" (pulls in "Adafruit Unified Sensor" + "Adafruit BusIO").
    The HX711 is read with a small bit-bang routine below, so no HX711 library is needed.

  What it does
    - Fan duty from the knob (GPIO34): averaged, smoothed and slew-limited.
    - 25 kHz LEDC PWM on GPIO25. Q1 (2N2222) sinks the fan PWM input, so the signal is
      INVERTED: GPIO high = fan input low. The GPIO duty is therefore (100 % - fan duty).
      Arctic P12 Pro PWM input (datasheet): 25 kHz target (21-28 kHz accepted), logic low
      must be < 0.8 V, the pin sources at most 5 mA and floats up to 5.25 V when open.
      Q1 saturated at ~5 mA gives ~0.1-0.2 V, well under 0.8 V. Never drive the pin from 3.3 V.
    - Fan tach on GPIO27 (falling-edge interrupt with debounce). RPM = 60 * f / PPR.
      PPR = 2 is an ASSUMPTION: Arctic does not publish it. UNVERIFIED - measure with a
      reference (optical) tachometer and edit TACH_PPR.
    - HX711 load-cell amplifier on GPIO26 (PD_SCK) / GPIO33 (DOUT), channel A, gain 128.
      Load cell: the owned 1 kg bar cell (80 x 12.7 x 12.7), wires red E+, black E-, green S+ (A+), white S- (A-).
      ~219000 counts per newton at 1.0 mV/V (ratiometric, gain 128). Force is printed as NA until a
      calibration factor (counts per newton) is set with "cal"; then in N with 6 decimals (CSV and LCD).
    - BMP280 0x76 'U5' in a sealed pod over a static tap in the settling-chamber wall (p, T ~ ambient),
      BMP280 0x77 'U10' inside the sealed balance box (= test-section static pressure through the Ø8 sting hole),
      INA219 0x40 (fan V, mA, mW; 0.1 ohm shunt),
      MPU6050 0x68 (optional, vibration RMS), 16x2 I2C LCD at 0x27 or 0x3F (auto-detect).
      A missing I2C device never stops the program - it is shown in status_flags and printed.
    - Ambient NTC on GPIO35 (HaiWang MF58 10k, B 3950, beta equation), heated-probe divider on GPIO32
      (raw mV only, HOLD).
    - Air density rho = p / (287.05 * T) from the BMP280 p and T.
    - Airspeed from the two BMP280s (contraction pressure-drop method, no anemometer needed):
        dp = (p_settle - p_test) - dp_zero ,   v = sqrt(2 dp / (rho * DP_K))
      dp_zero is learnt automatically while the fan is off and has stopped (DP_ZERO_SETTLE_MS after
      duty 0 and rpm 0), and on the 'pzero' command. DP_K = 1.05 = 1 - (A_test/A_settle)^2 (0.9375)
      + J1 screen, contraction and wall losses between the taps (1-D model). UNCALIBRATED: a model value.
    - One CSV line every 100 ms (10 Hz) on Serial at 115200 baud, with a header line.
      Info / reply lines start with "# " so a CSV reader can skip them.

  Safety behaviour
    - Off-at-start interlock: the fan stays off until the knob has been turned below ~3 % once.
    - Knob (or serial duty) below 6 % = fan stop (FAN_STOP_PCT; the P12 Pro stops below ~5 %).
    - Duty changes are slew-limited (SLEW_PCT_PER_S).
    - HARDWARE NOTE: while the ESP32 is resetting / booting, or if USB is unplugged, GPIO25 is not
      driven, R2 keeps Q1 off and the fan's internal pull-up makes it run at FULL SPEED.
      SW1 (rocker) is the real stop. Switch SW1 off before plugging in or resetting the ESP32.
    - Normal start-up order: SW1 OFF -> plug in USB (ESP32 boots; LCD, HX711 and fan have no power)
      -> knob to zero -> SW1 ON. The firmware is written for this order:
        * missing I2C devices (LCD, BMP280, INA219, MPU6050) are searched for again every 2 s,
          and a device that disappears is reported and searched for again;
        * the HX711 auto-tare waits until the HX711 gives valid data (TARE_PENDING) and has a
          3 s timeout; a tare is never stored from an unpowered / timed-out HX711;
        * INA219 bus voltage < 10 V = 12 V off (NO_12V): duty 0 and the knob interlock re-armed.

  INA219 range: Adafruit default calibration "32 V / 2 A" (kept on purpose): bus range 32 V,
    PGA /8 = +-320 mV across the 0.1 ohm shunt = +-3.2 A, current LSB 0.1 mA, power LSB 2 mW.
    The 0.33 A fan and its start surge do not clip.

  Optional SG90 servo on GPIO18 (3.3 V signal straight from the pin - bench-check it; the servo is powered from
    the second LM2596 'U9' at 5.0 V, not from the ESP32): set SERVO_ENABLED to 1
    (needs the "ESP32Servo" library). With SERVO_ENABLED 0, GPIO18 is driven LOW so the servo
    signal line never floats.

  Serial commands (type in the serial monitor, end with Enter):
    help              list commands
    tare              zero the load cell (fan stopped and HX711 giving valid data)
    cal <counts_per_N> set the calibration factor (stored in flash/NVS). "cal 0" clears it,
                      "cal" alone prints it. counts_per_N = (raw with mass - raw tared) / (m * 9.81)
    duty <pct>        serial override of the fan duty (knob ignored)
    auto              back to knob control (knob must be turned to zero again first)
    i2cscan           list the I2C addresses that answer
    header            print the CSV header again
    pzero             zero the airspeed pressure pair now (fan must be stopped)
    servo <deg>       move the servo (only if SERVO_ENABLED is 1)

  CSV columns (the last three were added in R3.2; older logs simply end at status_flags):
    millis, duty_cmd_pct, rpm, tach_hz, hx_raw, force_N_or_NA, p_Pa, T_bmp_C, T_ntc_C,
    v_heat_mV, fan_V, fan_mA, fan_mW, rho, acc_rms_g, status_flags, p_test_Pa, dp_Pa, v_dp_mps
    p_Pa = U5 (settling chamber, ~ambient), p_test_Pa = U10 (balance box = test-section static),
    dp_Pa = zero-corrected p_Pa - p_test_Pa, v_dp_mps = airspeed from dp (NA until dp_zero is learnt)

  status_flags (hex, OR of these bits):
    0x0001 INTERLOCK    fan held off until the knob has been at zero
    0x0002 OVERRIDE     duty set over serial
    0x0004 TARING       HX711 tare in progress (fan held off, max 3 s)
    0x0008 HX_MISSING   no valid HX711 data for more than 1 s (5V_AUX off / not wired)
    0x0010 NO_CAL       no calibration factor -> force = NA
    0x0020 BMP_MISSING
    0x0040 INA_MISSING
    0x0080 MPU_MISSING  (optional sensor)
    0x0100 LCD_MISSING  (searched for again every 2 s)
    0x0200 NTC_FAULT    ambient NTC open / missing (> 3000 mV) or shorted (< 20 mV)
    0x0400 TACH_FAULT   duty > 20 % for 3 s but no tach pulses
    0x0800 NO_12V       INA219 bus voltage < 10 V (SW1 off / adapter missing)
    0x1000 TARE_PENDING auto-tare still waiting for valid HX711 data with the fan stopped
    0x2000 BMP2_MISSING second BMP280 (0x77, balance box) missing -> p_test, dp, v_dp = NA
    0x4000 DP_NOZERO    airspeed zero not learnt yet (stop the fan for ~10 s, or 'pzero')
*/

#include <Arduino.h>
#include <esp_arduino_version.h>
#include <Wire.h>
#include <Preferences.h>
#include <LiquidCrystal_I2C.h>
#include <Adafruit_BMP280.h>
#include <Adafruit_INA219.h>
#include <Adafruit_MPU6050.h>
#include <math.h>

#ifndef SERVO_ENABLED
#define SERVO_ENABLED 0        // 1 = SG90 fitted on GPIO18 (OPTIONAL part J4, supply U9)
#endif
#if SERVO_ENABLED
#include <ESP32Servo.h>
#endif

// ------------------------------------------------------------------------------------------
// Pin map (classic ESP32 DevKit V1 only - not valid for C3/S3 boards)
// ------------------------------------------------------------------------------------------
const int PIN_FAN_PWM  = 25;  // -> R1 1k -> Q1 base (Q1 collector sinks fan pin 4)
const int PIN_TACH     = 27;  // fan pin 3, R3 10k pull-up to 3.3 V
const int PIN_KNOB     = 34;  // 10k pot wiper, ADC1_CH6 (input only)
const int PIN_HX_SCK   = 26;  // HX711 PD_SCK (through level converter channel 4)
const int PIN_HX_DT    = 33;  // HX711 DOUT   (through level converter channel 3)
const int PIN_NTC_AMB  = 35;  // ambient NTC divider, ADC1_CH7 (input only)
const int PIN_NTC_HEAT = 32;  // heated-probe divider, ADC1_CH4  (HOLD)
const int PIN_SDA      = 21;
const int PIN_SCL      = 22;
const int PIN_SERVO    = 18;  // optional SG90 signal (direct, 3.3 V). Driven LOW when not used.

// ------------------------------------------------------------------------------------------
// Settings you may need to edit
// ------------------------------------------------------------------------------------------
// Fan PWM
const uint32_t PWM_FREQ_HZ  = 25000;  // Intel 4-pin fan spec: 21-28 kHz
const uint8_t  PWM_BITS     = 10;     // 0..1023 (11 bits is the maximum at 25 kHz)
const uint32_t PWM_MAX      = (1UL << PWM_BITS) - 1;
const bool     PWM_INVERTED = true;   // Q1 inverts the signal

// Fan control
const float KNOB_ZERO_PCT  = 3.0f;    // interlock clears when the knob goes below this
const float FAN_STOP_PCT   = 6.0f;    // demand below this means "fan stopped" (P12 Pro stops below ~5 %: 1 % margin)
const float SLEW_PCT_PER_S = 20.0f;   // maximum duty change rate (0 -> 100 % in 5 s)

// Tach
const float    TACH_PPR         = 2.0f;  // pulses per revolution - ASSUMED (not published by Arctic), UNVERIFIED: measure
const uint32_t TACH_DEBOUNCE_US = 2000;  // ignore edges closer than 2 ms (3000 rpm @ 2 PPR = 10 ms period)

// HX711
// SCK high / low time per bit. PD_SCK goes through the BSS138 level converter; its 10k pull-up
// only reaches ~3.6-3.8 V within a 1 us pulse (ngspice), so use >= 5 us high and >= 5 us low.
// Must stay well below the 50 us high time that would put the HX711 into power-down.
// 6, not 5: delayMicroseconds() counts whole timer microseconds, so a "5 us" delay can end after
// just over 4 us (seen in Wokwi: 4.53 us minimum). 6 gives >= 5 us every time.
const int      HX_CLOCK_US   = 6;
const int      TARE_SAMPLES  = 10;    // 10 samples at 10 Hz = 1 s
const uint32_t TARE_TIMEOUT_MS   = 3000;  // give up a tare that does not get its samples in time
const uint32_t TARE_SETTLE_MS    = 2000;  // auto-tare only after the duty has been 0 this long
const uint32_t HX_RETRY_MS       = 100;   // wait after an invalid read (stuck DOUT) before retrying

// Ambient NTC (R6 on top to 3V3, NTC to GND). Measure R6 and the 3V3 rail and edit these.
const float NTC_SUPPLY_MV = 3300.0f;  // 3V3 rail in mV
const float NTC_R_TOP     = 10000.0f; // R6
const float NTC_R25       = 10000.0f; // NTC resistance at 25 C
const float NTC_BETA      = 3950.0f;  // HaiWang MF58 10k B value (B25/50 = 3950 K)
// The ESP32 ADC (11 dB) saturates near 3.1 V, so an open / missing NTC (3.3 V) never reads
// 3300 mV. Anything above NTC_OPEN_MV (about -19 C for this divider, B 3950) is treated as open.
const float NTC_OPEN_MV   = 3000.0f;
const float NTC_SHORT_MV  = 20.0f;

// 12 V supply detection (INA219 bus voltage at the fan)
const float FAN_SUPPLY_MIN_V = 10.0f; // below this: SW1 off / adapter missing

// Air
const float R_AIR = 287.05f;          // J/(kg K)

// Airspeed from the BMP280 pair (settling-chamber tap U5 minus balance box U10)
const float    DP_K              = 1.05f;  // dp = DP_K * q_test: 1 - (70/140)^4 = 0.9375 + J1 screen + contraction + half the
                                           // test-section walls (1-D loss model, nominal case: 1.04-1.05; range 1.02-1.13).
                                           // UNCALIBRATED: see Calibration_and_Data/airspeed_pair.md
const uint32_t DP_ZERO_SETTLE_MS = 8000;   // fan off this long (and rpm 0) before the zero is learnt
const float    DP_ZERO_ALPHA     = 0.05f;  // zero tracking per 100 ms while stopped (~2 s time constant)
const float    DP_MIN_PA         = 0.3f;   // below this dp the airspeed is shown as 0

// I2C addresses
const uint8_t ADDR_BMP280 = 0x76;     // U5, SDO -> GND
const uint8_t ADDR_BMP280_TEST = 0x77; // U10, SDO -> 3V3
const uint8_t ADDR_INA219 = 0x40;
const uint8_t ADDR_MPU    = 0x68;
const uint8_t ADDR_LCD_A  = 0x27;     // PCF8574
const uint8_t ADDR_LCD_B  = 0x3F;     // PCF8574A

// Timing (ms)
const uint32_t CONTROL_PERIOD_MS = 20;    // knob + slew
const uint32_t CSV_PERIOD_MS     = 100;   // 10 Hz output
const uint32_t RPM_PERIOD_MS     = 1000;  // tach + vibration window
const uint32_t MPU_PERIOD_MS     = 10;    // 100 Hz accelerometer sampling
const uint32_t LCD_PERIOD_MS     = 500;
const uint32_t DEVICE_CHECK_MS   = 2000;  // look for missing / lost I2C devices

// Status flag bits
enum : uint16_t {
  ST_INTERLOCK   = 0x0001,
  ST_OVERRIDE    = 0x0002,
  ST_TARING      = 0x0004,
  ST_HX_MISSING  = 0x0008,
  ST_NO_CAL      = 0x0010,
  ST_BMP_MISSING = 0x0020,
  ST_INA_MISSING = 0x0040,
  ST_MPU_MISSING = 0x0080,
  ST_LCD_MISSING = 0x0100,
  ST_NTC_FAULT   = 0x0200,
  ST_TACH_FAULT  = 0x0400,
  ST_NO_12V      = 0x0800,
  ST_TARE_PENDING = 0x1000,
  ST_BMP2_MISSING = 0x2000,
  ST_DP_NOZERO    = 0x4000,
};

const char CSV_HEADER[] =
  "millis,duty_cmd_pct,rpm,tach_hz,hx_raw,force_N_or_NA,p_Pa,T_bmp_C,T_ntc_C,"
  "v_heat_mV,fan_V,fan_mA,fan_mW,rho,acc_rms_g,status_flags,p_test_Pa,dp_Pa,v_dp_mps";

// ------------------------------------------------------------------------------------------
// Devices
// ------------------------------------------------------------------------------------------
LiquidCrystal_I2C *lcd = nullptr;    // created after we know the address
Adafruit_BMP280 bmp;                 // U5, settling-chamber tap (I2C on Wire)
Adafruit_BMP280 bmp2;                // U10, balance box = test-section static
Adafruit_INA219 ina219(ADDR_INA219);
Adafruit_MPU6050 mpu;
Preferences prefs;
#if SERVO_ENABLED
Servo servo;
const int SERVO_START_DEG = 90;
#endif

bool lcdOk = false, bmpOk = false, bmp2Ok = false, inaOk = false, mpuOk = false;
uint8_t lcdAddress = 0;

// ------------------------------------------------------------------------------------------
// State
// ------------------------------------------------------------------------------------------
// Fan
float knobPct      = 0;      // smoothed knob position 0..100 %
bool  knobZeroSeen = false;  // interlock: becomes true once the knob has been at zero
bool  overrideOn   = false;  // serial "duty" override active
float overridePct  = 0;
float dutyPct      = 0;      // applied (slew-limited) fan duty 0..100 %
uint32_t tachFaultSinceMs = 0;
uint32_t lastNonZeroDutyMs = 0;  // last time the duty was above 0 (for the auto-tare)
bool  no12V        = false;  // INA219 says the 12 V fan supply is off

// Tach (written in the interrupt)
volatile uint32_t tachCount      = 0;
volatile uint32_t tachLastEdgeUs = 0;
portMUX_TYPE tachMux = portMUX_INITIALIZER_UNLOCKED;
uint32_t prevTachCount = 0, prevTachEdgeUs = 0;
bool     prevEdgeValid = false;
float    tachHz = 0, rpm = 0;

// HX711
portMUX_TYPE hxMux = portMUX_INITIALIZER_UNLOCKED;
int32_t  hxRaw = 0;
bool     hxSeen = false;     // at least one VALID sample since boot
uint32_t hxLastMs = 0;       // time of the last valid sample
uint32_t hxNextTryMs = 0;    // after an invalid read, wait before trying again
uint32_t hxBadReads = 0;     // invalid reads (DOUT did not return high after the 25th pulse)
bool     hxWasOk = false;    // for "HX711 data OK / lost" messages
int32_t  hxOffset = 0;
bool     tareDone = false, tareActive = false;
bool     tarePending = true; // auto-tare wanted (at boot and whenever HX711 data comes back)
uint32_t tareStartMs = 0;
int      tareCount = 0;
int64_t  tareSum = 0;
float    countsPerN = 0;     // 0 = not calibrated -> force NA

// Slow sensors (updated at 10 Hz)
float pPa = NAN, tBmpC = NAN, tNtcC = NAN, vHeatmV = NAN;
float fanV = NAN, fanmA = NAN, fanmW = NAN, rho = NAN;

// Airspeed pressure pair
float pTestPa = NAN;          // U10 (balance box)
float dpZero  = 0;            // learnt offset of (pPa - pTestPa) with the fan stopped
bool  dpZeroOk = false;       // false until the zero has been learnt once
float dpPa = NAN, vDp = NAN;  // zero-corrected pressure difference and airspeed

// Vibration (per-axis variance over a 1 s window)
double accSum[3] = {0, 0, 0}, accSumSq[3] = {0, 0, 0};
uint32_t accN = 0;
float accRmsG = NAN;

// Timers
uint32_t tControl = 0, tCsv = 0, tRpm = 0, tMpu = 0, tLcd = 0, tDevices = 0;

// Serial command buffer
char cmdBuf[64];
size_t cmdLen = 0;

// ------------------------------------------------------------------------------------------
// Small helpers
// ------------------------------------------------------------------------------------------
bool i2cPresent(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

// Averaged ADC reading in millivolts (uses the ESP32's factory ADC calibration).
float readMilliVoltsAvg(int pin, int n = 8) {
  uint32_t sum = 0;
  for (int i = 0; i < n; i++) sum += analogReadMilliVolts(pin);
  return (float)sum / n;
}

// ------------------------------------------------------------------------------------------
// Fan PWM output
// ------------------------------------------------------------------------------------------
void pwmBegin() {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PIN_FAN_PWM, PWM_FREQ_HZ, PWM_BITS);
#else
  ledcSetup(0, PWM_FREQ_HZ, PWM_BITS);
  ledcAttachPin(PIN_FAN_PWM, 0);
#endif
}

// pct = fan duty seen by the fan (0 = stopped). The GPIO gets the inverted value.
void writeFanDuty(float pct) {
  pct = constrain(pct, 0.0f, 100.0f);
  uint32_t fanCounts  = (uint32_t)lroundf(pct * PWM_MAX / 100.0f);
  uint32_t gpioCounts = PWM_INVERTED ? (PWM_MAX - fanCounts) : fanCounts;
  // Note: writing PWM_MAX gives a steady HIGH (the core treats "all bits set" as fully on).
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PIN_FAN_PWM, gpioCounts);
#else
  ledcWrite(0, gpioCounts);
#endif
}

// ------------------------------------------------------------------------------------------
// Tach interrupt: count falling edges, ignore edges that come too fast (noise / PWM crosstalk)
// ------------------------------------------------------------------------------------------
void IRAM_ATTR onTachFalling() {
  uint32_t now = micros();
  if (now - tachLastEdgeUs < TACH_DEBOUNCE_US) return;  // too soon after the last edge
  if (digitalRead(PIN_TACH) != LOW) return;              // short glitch, already gone
  portENTER_CRITICAL_ISR(&tachMux);
  tachLastEdgeUs = now;
  tachCount = tachCount + 1;   // (++ on a volatile is deprecated in C++20)
  portEXIT_CRITICAL_ISR(&tachMux);
}

// Called every RPM_PERIOD_MS. Uses edge-to-edge timing for a finer result than counting.
void updateRpm(uint32_t windowMs) {
  portENTER_CRITICAL(&tachMux);
  uint32_t count    = tachCount;
  uint32_t lastEdge = tachLastEdgeUs;
  portEXIT_CRITICAL(&tachMux);

  uint32_t pulses = count - prevTachCount;
  uint32_t spanUs = lastEdge - prevTachEdgeUs;
  if (pulses > 0 && prevEdgeValid && spanUs > 0) {
    // 'pulses' whole periods between the two edges - correct even if the loop was held up
    tachHz = pulses * 1.0e6f / spanUs;
  } else if (pulses > 0) {
    tachHz = pulses * 1000.0f / windowMs;       // first window after a stop: plain count
  } else {
    tachHz = 0;
  }
  rpm = tachHz * 60.0f / TACH_PPR;

  prevTachCount  = count;
  prevTachEdgeUs = lastEdge;
  prevEdgeValid  = (pulses > 0);
}

// ------------------------------------------------------------------------------------------
// HX711 (bit-bang). DOUT goes LOW when a new 24-bit sample is ready (10 samples/s).
// ------------------------------------------------------------------------------------------
bool hxReady() {
  return digitalRead(PIN_HX_DT) == LOW;
}

// Read one sample, channel A gain 128 (25 clock pulses). Only call when hxReady() is true;
// the loop never waits for DOUT - if no valid sample arrives for 1 s, HX_MISSING is flagged.
// Interrupts are disabled only around the 25-pulse train (~310 us) so that an interrupt can
// never stretch a PD_SCK high pulse to >= 60 us (HX711 power-down; keep < 50 us).
// Each high and low phase is at least 5 us (HX_CLOCK_US = 6, minus up to 1 us timer
// granularity) plus a little GPIO overhead, i.e. about 5-7 us.
// Returns false if the sample cannot be trusted: a working HX711 always drives DOUT HIGH after
// the 25th pulse (until the next conversion). If DOUT is still LOW, the HX711 is unpowered
// (SW1 off -> no 5V_AUX), not wired, or DT is stuck low - the bits are then meaningless.
bool hxReadRaw(int32_t &out) {
  uint32_t value = 0;
  portENTER_CRITICAL(&hxMux);
  for (int i = 0; i < 24; i++) {
    digitalWrite(PIN_HX_SCK, HIGH);
    delayMicroseconds(HX_CLOCK_US);
    value = (value << 1) | (digitalRead(PIN_HX_DT) == HIGH ? 1 : 0);
    digitalWrite(PIN_HX_SCK, LOW);
    delayMicroseconds(HX_CLOCK_US);
  }
  // 25th pulse selects channel A, gain 128 for the next conversion
  digitalWrite(PIN_HX_SCK, HIGH);
  delayMicroseconds(HX_CLOCK_US);
  digitalWrite(PIN_HX_SCK, LOW);
  delayMicroseconds(HX_CLOCK_US);
  bool doutReleased = (digitalRead(PIN_HX_DT) == HIGH);
  portEXIT_CRITICAL(&hxMux);

  if (value & 0x800000UL) value |= 0xFF000000UL;  // sign-extend 24-bit two's complement
  out = (int32_t)value;
  return doutReleased;
}

bool hxOk(uint32_t nowMs) {
  return hxSeen && (nowMs - hxLastMs <= 1000);
}

void startTare(uint32_t nowMs) {
  tareActive = true;
  tareCount = 0;
  tareSum = 0;
  tareStartMs = nowMs;
  Serial.println("# tare: averaging 10 HX711 samples, keep the model still and the fan off");
}

void pollHx711(uint32_t nowMs) {
  if ((int32_t)(nowMs - hxNextTryMs) < 0) return;   // backing off after an invalid read
  if (!hxReady()) return;
  int32_t v;
  if (!hxReadRaw(v)) {                              // unpowered / stuck: ignore the bits
    hxBadReads++;
    hxNextTryMs = nowMs + HX_RETRY_MS;
    return;
  }
  hxRaw = v;
  hxSeen = true;
  hxLastMs = nowMs;

  if (tareActive) {
    tareSum += hxRaw;
    tareCount++;
    if (tareCount >= TARE_SAMPLES) {
      hxOffset = (int32_t)(tareSum / tareCount);
      tareActive = false;
      tareDone = true;
      tarePending = false;
      Serial.printf("# tare done: offset = %ld counts\n", (long)hxOffset);
    }
  }
}

// Called from the loop: HX711 present / lost messages, tare timeout and the pending auto-tare.
void serviceHx711(uint32_t nowMs) {
  bool ok = hxOk(nowMs);
  if (ok && !hxWasOk) {
    Serial.println("# HX711: valid data - auto-tare will run when the fan has been stopped 2 s");
    tarePending = true;          // (re)tare after power-up or reconnection
  } else if (!ok && hxWasOk) {
    Serial.printf("# HX711: no valid data (5V_AUX off / not wired?) - force = NA, %lu bad reads\n",
                  (unsigned long)hxBadReads);
  }
  hxWasOk = ok;

  if (tareActive && nowMs - tareStartMs > TARE_TIMEOUT_MS) {
    tareActive = false;          // never store an offset from missing data
    Serial.println("# tare FAILED: no valid HX711 data within 3 s - offset NOT changed");
  }

  if (tarePending && !tareActive && ok && dutyPct == 0 &&
      nowMs - lastNonZeroDutyMs >= TARE_SETTLE_MS) {
    startTare(nowMs);
  }
}

bool forceValid() {
  return hxOk(millis()) && tareDone && !tareActive && countsPerN != 0.0f;
}

float forceN() {
  return (hxRaw - hxOffset) / countsPerN;
}

// ------------------------------------------------------------------------------------------
// Knob, interlock and slew-limited duty
// ------------------------------------------------------------------------------------------
float readKnobRawPct() {
  uint32_t sum = 0;
  for (int i = 0; i < 8; i++) sum += analogRead(PIN_KNOB);  // average 8 readings
  return (sum / 8.0f) * 100.0f / 4095.0f;
}

void updateFanControl(float dtS) {
  knobPct += 0.3f * (readKnobRawPct() - knobPct);  // light smoothing (EMA)

  if (!knobZeroSeen && knobPct < KNOB_ZERO_PCT) {
    knobZeroSeen = true;
    Serial.println("# knob at zero: fan control enabled");
  }

  float target;
  if (overrideOn)         target = overridePct;
  else if (!knobZeroSeen) target = 0;          // interlock
  else                    target = knobPct;
  if (tareActive)         target = 0;          // never spin up while taring (max 3 s)
  if (no12V)              target = 0;          // no fan supply: stay at 0
  if (target < FAN_STOP_PCT) target = 0;       // stop band

  // Slew limit
  float maxStep = SLEW_PCT_PER_S * dtS;
  dutyPct += constrain(target - dutyPct, -maxStep, maxStep);

  // Do not sit inside the 0-5 % band where the fan stalls: jump through it.
  if (target == 0 && dutyPct < FAN_STOP_PCT) dutyPct = 0;
  if (target > 0 && dutyPct < FAN_STOP_PCT)  dutyPct = FAN_STOP_PCT;
  if (dutyPct > 0) lastNonZeroDutyMs = millis();

  writeFanDuty(dutyPct);
}

// ------------------------------------------------------------------------------------------
// Slow sensors (10 Hz)
// ------------------------------------------------------------------------------------------
float ntcTemperatureC(float mv) {
  if (mv < NTC_SHORT_MV || mv > NTC_OPEN_MV) return NAN;   // shorted, or open / missing
  float rNtc = NTC_R_TOP * mv / (NTC_SUPPLY_MV - mv);
  float invT = 1.0f / 298.15f + logf(rNtc / NTC_R25) / NTC_BETA;  // beta equation
  return 1.0f / invT - 273.15f;
}

// True when there is no flow: duty 0 for DP_ZERO_SETTLE_MS and the rotor has stopped.
bool fanStoppedForDpZero() {
  return dutyPct == 0 && millis() - lastNonZeroDutyMs >= DP_ZERO_SETTLE_MS && rpm < 1.0f;
}

void readSlowSensors() {
  if (bmpOk) {
    tBmpC = bmp.readTemperature();
    pPa   = bmp.readPressure();
    if (isnan(pPa) || pPa < 30000.0f || pPa > 120000.0f) pPa = NAN;  // sanity check
  }
  rho = (!isnan(pPa) && !isnan(tBmpC)) ? pPa / (R_AIR * (tBmpC + 273.15f)) : NAN;

  // Airspeed from the pressure pair
  if (bmp2Ok) {
    pTestPa = bmp2.readPressure();
    if (isnan(pTestPa) || pTestPa < 30000.0f || pTestPa > 120000.0f) pTestPa = NAN;
  }
  float dpRaw = (bmpOk && bmp2Ok && !isnan(pPa) && !isnan(pTestPa)) ? pPa - pTestPa : NAN;
  if (!isnan(dpRaw) && fanStoppedForDpZero()) {          // learn / track the zero with no flow
    dpZero = dpZeroOk ? dpZero + DP_ZERO_ALPHA * (dpRaw - dpZero) : dpRaw;
    dpZeroOk = true;
  }
  dpPa = (!isnan(dpRaw) && dpZeroOk) ? dpRaw - dpZero : NAN;
  if (isnan(dpPa) || isnan(rho))  vDp = NAN;
  else if (dpPa < DP_MIN_PA)      vDp = 0;
  else                            vDp = sqrtf(2.0f * dpPa / (rho * DP_K));

  if (inaOk) {
    fanV  = ina219.getBusVoltage_V();   // VIN- to GND = voltage at the fan
    fanmA = ina219.getCurrent_mA();
    fanmW = ina219.getPower_mW();

    // 12 V supply check (needs the INA219; without it the supply cannot be seen)
    bool low = !isnan(fanV) && fanV < FAN_SUPPLY_MIN_V;
    if (low && !no12V) {
      no12V = true;
      dutyPct = 0;                 // the fan has no supply anyway; restart from 0 later
      overrideOn = false;
      knobZeroSeen = false;        // re-arm the interlock: no jump to the knob setting
      Serial.printf("# 12 V fan supply OFF (INA219 bus %.2f V < %.0f V): duty 0, interlock re-armed\n",
                    fanV, FAN_SUPPLY_MIN_V);
    } else if (!low && no12V) {
      no12V = false;
      Serial.printf("# 12 V fan supply ON (%.2f V) - turn the knob to zero to enable the fan\n", fanV);
    }
  }

  tNtcC   = ntcTemperatureC(readMilliVoltsAvg(PIN_NTC_AMB));
  vHeatmV = readMilliVoltsAvg(PIN_NTC_HEAT);   // HOLD: raw divider voltage only
}

// Vibration: sample at 100 Hz, report RMS of the dynamic part (gravity removed) every 1 s.
void sampleMpu() {
  if (!mpuOk) return;
  sensors_event_t a, g, temp;
  if (!mpu.getEvent(&a, &g, &temp)) return;
  float v[3] = {a.acceleration.x, a.acceleration.y, a.acceleration.z};
  for (int i = 0; i < 3; i++) {
    double gUnits = v[i] / SENSORS_GRAVITY_STANDARD;
    accSum[i]   += gUnits;
    accSumSq[i] += gUnits * gUnits;
  }
  accN++;
}

void finishVibrationWindow() {
  if (!mpuOk || accN < 2) { accRmsG = NAN; return; }
  double var = 0;
  for (int i = 0; i < 3; i++) {
    double mean = accSum[i] / accN;
    var += accSumSq[i] / accN - mean * mean;   // variance = E[x^2] - E[x]^2 per axis
    accSum[i] = accSumSq[i] = 0;
  }
  accRmsG = (float)sqrt(var > 0 ? var : 0);
  accN = 0;
}

// ------------------------------------------------------------------------------------------
// Status flags
// ------------------------------------------------------------------------------------------
uint16_t statusFlags(uint32_t nowMs) {
  uint16_t s = 0;
  if (!knobZeroSeen && !overrideOn)        s |= ST_INTERLOCK;
  if (overrideOn)                          s |= ST_OVERRIDE;
  if (tareActive)                          s |= ST_TARING;
  if (!hxOk(nowMs))                        s |= ST_HX_MISSING;
  if (countsPerN == 0.0f)                  s |= ST_NO_CAL;
  if (!bmpOk)                              s |= ST_BMP_MISSING;
  if (!inaOk)                              s |= ST_INA_MISSING;
  if (!mpuOk)                              s |= ST_MPU_MISSING;
  if (!lcdOk)                              s |= ST_LCD_MISSING;
  if (isnan(tNtcC))                        s |= ST_NTC_FAULT;
  if (tachFaultSinceMs && nowMs - tachFaultSinceMs > 3000) s |= ST_TACH_FAULT;
  if (no12V)                               s |= ST_NO_12V;
  if (tarePending && !tareActive)          s |= ST_TARE_PENDING;
  if (!bmp2Ok)                             s |= ST_BMP2_MISSING;
  if (!dpZeroOk)                           s |= ST_DP_NOZERO;
  return s;
}

// ------------------------------------------------------------------------------------------
// CSV output
// ------------------------------------------------------------------------------------------
char   csvBuf[256];
size_t csvLen = 0;

void csvAdd(const char *text) {
  if (csvLen >= sizeof(csvBuf) - 1) return;
  int n = snprintf(csvBuf + csvLen, sizeof(csvBuf) - csvLen, "%s%s", csvLen ? "," : "", text);
  if (n > 0) csvLen = min(csvLen + (size_t)n, sizeof(csvBuf) - 1);
}

void csvAddFloat(float v, int decimals, bool valid = true) {
  if (!valid || isnan(v) || isinf(v)) { csvAdd("NA"); return; }
  char t[24];
  snprintf(t, sizeof(t), "%.*f", decimals, v);
  csvAdd(t);
}

void printCsvLine(uint32_t nowMs) {
  char t[24];
  csvLen = 0;
  csvBuf[0] = 0;

  snprintf(t, sizeof(t), "%lu", (unsigned long)nowMs);                 csvAdd(t);
  csvAddFloat(dutyPct, 1);
  csvAddFloat(rpm, 0);
  csvAddFloat(tachHz, 2);
  if (hxOk(nowMs)) { snprintf(t, sizeof(t), "%ld", (long)hxRaw); csvAdd(t); } else csvAdd("NA");
  csvAddFloat(forceValid() ? forceN() : NAN, 6);   // N, 6 decimals (1 uN; one count is ~4.6 uN)
  csvAddFloat(pPa, 1, bmpOk);
  csvAddFloat(tBmpC, 2, bmpOk);
  csvAddFloat(tNtcC, 2);
  csvAddFloat(vHeatmV, 0);
  csvAddFloat(fanV, 3, inaOk);
  csvAddFloat(fanmA, 1, inaOk);
  csvAddFloat(fanmW, 0, inaOk);
  csvAddFloat(rho, 4);
  csvAddFloat(accRmsG, 4, mpuOk);
  snprintf(t, sizeof(t), "0x%04X", statusFlags(nowMs));               csvAdd(t);
  csvAddFloat(pTestPa, 1, bmp2Ok);
  csvAddFloat(dpPa, 2);
  csvAddFloat(vDp, 2);

  Serial.println(csvBuf);
}

// ------------------------------------------------------------------------------------------
// LCD (16x2). Every line is padded to exactly 16 characters so old text is overwritten.
// ------------------------------------------------------------------------------------------
char lcdShown[2][17] = {"", ""};

void lcdLine(uint8_t row, const char *text) {
  if (!lcdOk) return;
  char padded[17];
  snprintf(padded, sizeof(padded), "%-16.16s", text);
  if (strcmp(padded, lcdShown[row]) == 0) return;   // unchanged: skip the slow I2C writes
  strcpy(lcdShown[row], padded);
  lcd->setCursor(0, row);
  lcd->print(padded);
}

void updateLcd(uint32_t nowMs) {
  char line[24];
  // Row 0: rpm, mode (A = knob, S = serial override) and duty
  snprintf(line, sizeof(line), "RPM%5ld  %c%3d%%", lroundf(rpm), overrideOn ? 'S' : 'A',
           (int)lroundf(dutyPct));
  lcdLine(0, line);

  // Row 1: the most important status, otherwise force (or raw counts if not calibrated)
  uint16_t s = statusFlags(nowMs);
  if (s & ST_NO_12V)             snprintf(line, sizeof(line), "12V OFF (SW1?)");
  else if (s & ST_INTERLOCK)     snprintf(line, sizeof(line), "KNOB TO ZERO");
  else if (s & ST_TARING)        snprintf(line, sizeof(line), "TARING...");
  else if (s & ST_HX_MISSING)    snprintf(line, sizeof(line), "HX711 NO DATA");
  else if (s & ST_TARE_PENDING)  snprintf(line, sizeof(line), "TARE PENDING");
  else if (s & ST_TACH_FAULT)    snprintf(line, sizeof(line), "CHECK FAN/TACH");
  else if (forceValid())         snprintf(line, sizeof(line), "F %+9.6f N", forceN());   // 13 characters
  else                           snprintf(line, sizeof(line), "RAW %+10ld", (long)(hxRaw - hxOffset));
  lcdLine(1, line);
}

// ------------------------------------------------------------------------------------------
// I2C devices: start them, and look again every DEVICE_CHECK_MS for missing or lost ones.
// With SW1 off the LCD (5V_AUX) is unpowered at boot, so it must be found later.
// ------------------------------------------------------------------------------------------
void lcdStart(uint8_t addr) {
  if (lcd && lcdAddress != addr) { delete lcd; lcd = nullptr; }
  if (!lcd) lcd = new LiquidCrystal_I2C(addr, 16, 2);
  lcdAddress = addr;
  // Full re-initialisation (the LCD may just have powered up). Note: LiquidCrystal_I2C::init()
  // waits about 1.1 s (fixed power-up delay inside the library). This only happens when the LCD
  // is found or comes back; PWM and tach counting carry on, the CSV has one ~1 s gap.
  lcd->init();
  lcd->backlight();
  lcdOk = true;
  lcdShown[0][0] = lcdShown[1][0] = 0;   // force a redraw of both lines
}

bool bmpStartOne(Adafruit_BMP280 &b, uint8_t addr) {
  if (!b.begin(addr, 0x58)) return false;   // 0x58 = BMP280 chip id
  b.setSampling(Adafruit_BMP280::MODE_NORMAL, Adafruit_BMP280::SAMPLING_X2,
                Adafruit_BMP280::SAMPLING_X16, Adafruit_BMP280::FILTER_X16,
                Adafruit_BMP280::STANDBY_MS_63);   // both sensors identical: their noise and lag match
  return true;
}

bool bmpStart()  { return bmpStartOne(bmp, ADDR_BMP280); }
bool bmp2Start() { return bmpStartOne(bmp2, ADDR_BMP280_TEST); }

bool inaStart() {
  return ina219.begin();            // default calibration 32 V / 2 A (see header for the range)
}

bool mpuStart() {
  if (!mpu.begin(ADDR_MPU, &Wire)) return false;
  mpu.setAccelerometerRange(MPU6050_RANGE_4_G);
  mpu.setFilterBandwidth(MPU6050_BAND_94_HZ);
  return true;
}

// Prints a line only when a device appears or disappears.
void checkI2cDevices(bool firstTime) {
  // LCD (0x27 PCF8574 or 0x3F PCF8574A)
  if (!lcdOk) {
    uint8_t a = i2cPresent(ADDR_LCD_A) ? ADDR_LCD_A : (i2cPresent(ADDR_LCD_B) ? ADDR_LCD_B : 0);
    if (a) { lcdStart(a); Serial.printf("# LCD    : found at 0x%02X\n", a); }
    else if (firstTime) Serial.println("# LCD    : MISSING (0x27/0x3F) - looking again every 2 s");
  } else if (!i2cPresent(lcdAddress)) {
    lcdOk = false;
    Serial.println("# LCD    : lost - looking again every 2 s");
  }
  // BMP280
  if (!bmpOk) {
    bmpOk = bmpStart();
    if (bmpOk) Serial.println("# BMP280 : ok (0x76)");
    else if (firstTime) Serial.println("# BMP280 : MISSING - p, T, rho = NA");
  } else if (!i2cPresent(ADDR_BMP280)) {
    bmpOk = false; pPa = tBmpC = rho = NAN;
    Serial.println("# BMP280 : lost - p, T, rho = NA");
  }
  // Second BMP280 (balance box, airspeed pair)
  if (!bmp2Ok) {
    bmp2Ok = bmp2Start();
    if (bmp2Ok) Serial.println("# BMP280b: ok (0x77, balance box) - airspeed from the pressure pair");
    else if (firstTime) Serial.println("# BMP280b: MISSING (0x77) - p_test, dp, v_dp = NA");
  } else if (!i2cPresent(ADDR_BMP280_TEST)) {
    bmp2Ok = false; pTestPa = dpPa = vDp = NAN;
    Serial.println("# BMP280b: lost - p_test, dp, v_dp = NA");
  }
  // INA219
  if (!inaOk) {
    inaOk = inaStart();
    if (inaOk) Serial.println("# INA219 : ok (0x40)");
    else if (firstTime) Serial.println("# INA219 : MISSING - fan V/mA/mW = NA, 12 V check off");
  } else if (!i2cPresent(ADDR_INA219)) {
    inaOk = false; fanV = fanmA = fanmW = NAN; no12V = false;
    Serial.println("# INA219 : lost - fan V/mA/mW = NA, 12 V check off");
  }
  // MPU6050 (optional)
  if (!mpuOk) {
    mpuOk = mpuStart();
    if (mpuOk) Serial.println("# MPU6050: ok (0x68)");
    else if (firstTime) Serial.println("# MPU6050: missing (optional) - acc_rms_g = NA");
  } else if (!i2cPresent(ADDR_MPU)) {
    mpuOk = false; accRmsG = NAN;
    Serial.println("# MPU6050: lost (optional) - acc_rms_g = NA");
  }
}

// ------------------------------------------------------------------------------------------
// Serial commands
// ------------------------------------------------------------------------------------------
void printHelp() {
  Serial.println("# commands: help | tare | cal <counts_per_N> | cal | duty <pct> | auto | i2cscan | header | pzero | servo <deg>");
  Serial.println("# force = (hx_raw - tare offset) / counts_per_N ; NA until cal is set");
  Serial.printf("# v_dp = sqrt(2 dp / (rho * %.3f)) ; dp zero %s\n", DP_K, dpZeroOk ? "learnt" : "not learnt yet");
}

void i2cScan() {
  Serial.print("# i2c scan:");
  int found = 0;
  for (uint8_t a = 1; a < 127; a++) {
    if (i2cPresent(a)) { Serial.printf(" 0x%02X", a); found++; }
  }
  Serial.printf("  (%d device%s)\n", found, found == 1 ? "" : "s");
  Serial.println("# expected: 0x27/0x3F LCD, 0x40 INA219, 0x68 MPU6050, 0x76 BMP280 (settling), 0x77 BMP280 (balance box)");
}

void handleCommand(char *cmd) {
  // lower-case the command word, split off the argument
  for (char *p = cmd; *p && *p != ' '; p++) *p = tolower(*p);
  char *arg = strchr(cmd, ' ');
  if (arg) { *arg++ = 0; while (*arg == ' ') arg++; }

  if (strcmp(cmd, "help") == 0 || strcmp(cmd, "?") == 0) {
    printHelp();
  } else if (strcmp(cmd, "header") == 0) {
    Serial.println(CSV_HEADER);
  } else if (strcmp(cmd, "tare") == 0) {
    if (dutyPct > 0) Serial.println("# tare refused: stop the fan first (duty must be 0)");
    else if (!hxOk(millis())) Serial.println("# tare refused: no valid HX711 data (SW1 / 5V_AUX off?)");
    else startTare(millis());
  } else if (strcmp(cmd, "servo") == 0) {
#if SERVO_ENABLED
    if (!arg || !*arg) { Serial.println("# usage: servo <deg>  (0-180)"); return; }
    int deg = constrain(atoi(arg), 0, 180);
    servo.write(deg);
    Serial.printf("# servo: %d deg\n", deg);
#else
    Serial.println("# servo disabled (SERVO_ENABLED 0): GPIO18 is held LOW");
#endif
  } else if (strcmp(cmd, "cal") == 0) {
    if (!arg || !*arg) {
      if (countsPerN == 0.0f) Serial.println("# cal: not set (force = NA)");
      else Serial.printf("# cal: %.3f counts per N\n", countsPerN);
      return;
    }
    float f = atof(arg);
    countsPerN = f;
    prefs.begin("enr206", false);
    prefs.putFloat("cpn", countsPerN);
    prefs.end();
    if (f == 0.0f) Serial.println("# cal cleared (force = NA), saved to NVS");
    else Serial.printf("# cal set: %.3f counts per N, saved to NVS\n", countsPerN);
  } else if (strcmp(cmd, "duty") == 0) {
    if (!arg || !*arg) { Serial.println("# usage: duty <pct>   (0-100), 'auto' for knob"); return; }
    overridePct = constrain((float)atof(arg), 0.0f, 100.0f);
    overrideOn = true;
    Serial.printf("# serial override: duty target %.1f %% (below %.0f %% = stop)\n",
                  overridePct, FAN_STOP_PCT);
  } else if (strcmp(cmd, "auto") == 0) {
    overrideOn = false;
    knobZeroSeen = false;   // re-arm the interlock so the fan cannot jump to the knob setting
    Serial.println("# knob control: turn the knob to zero to enable the fan");
  } else if (strcmp(cmd, "i2cscan") == 0) {
    i2cScan();
  } else if (strcmp(cmd, "pzero") == 0) {
    if (dutyPct > 0 || rpm >= 1.0f) Serial.println("# pzero refused: stop the fan and wait until rpm is 0");
    else if (!(bmpOk && bmp2Ok) || isnan(pPa) || isnan(pTestPa)) Serial.println("# pzero refused: both BMP280s needed (0x76, 0x77)");
    else {
      dpZero = pPa - pTestPa;
      dpZeroOk = true;
      Serial.printf("# pzero: dp zero = %.2f Pa (p_settle - p_test with no flow)\n", dpZero);
    }
  } else {
    Serial.printf("# unknown command '%s' - type help\n", cmd);
  }
}

void pollSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r' || c == '\n') {
      if (cmdLen > 0) {
        cmdBuf[cmdLen] = 0;
        handleCommand(cmdBuf);
        cmdLen = 0;
      }
    } else if (cmdLen < sizeof(cmdBuf) - 1) {
      cmdBuf[cmdLen++] = c;
    }
  }
}

// ------------------------------------------------------------------------------------------
// Setup
// ------------------------------------------------------------------------------------------
void setup() {
  // 1) Stop the fan as early as possible: GPIO25 HIGH -> Q1 on -> fan PWM input LOW.
  pinMode(PIN_FAN_PWM, OUTPUT);
  digitalWrite(PIN_FAN_PWM, PWM_INVERTED ? HIGH : LOW);
  pwmBegin();
  writeFanDuty(0);

  // Optional servo on GPIO18: never leave the pin floating
#if SERVO_ENABLED
  servo.setPeriodHertz(50);
  servo.attach(PIN_SERVO, 500, 2400);   // SG90 pulse range in us
  servo.write(SERVO_START_DEG);
#else
  pinMode(PIN_SERVO, OUTPUT);
  digitalWrite(PIN_SERVO, LOW);
#endif

  Serial.setTxBufferSize(1024);   // CSV lines must not block the loop
  Serial.begin(115200);
  delay(200);
  Serial.println();
  Serial.println("# ENR206 wind tunnel firmware - classic ESP32 DevKit V1");
  Serial.printf("# Arduino-ESP32 core %d.%d.%d\n", ESP_ARDUINO_VERSION_MAJOR,
                ESP_ARDUINO_VERSION_MINOR, ESP_ARDUINO_VERSION_PATCH);
  Serial.printf("# tach PPR = %.0f (UNVERIFIED), PWM %lu Hz inverted\n", TACH_PPR,
                (unsigned long)PWM_FREQ_HZ);

  // 2) Inputs
  pinMode(PIN_TACH, INPUT_PULLUP);   // external 10k pull-up R3; internal one is a backup
  attachInterrupt(digitalPinToInterrupt(PIN_TACH), onTachFalling, FALLING);
  pinMode(PIN_HX_SCK, OUTPUT);
  digitalWrite(PIN_HX_SCK, LOW);     // SCK low = HX711 powered up
  pinMode(PIN_HX_DT, INPUT);
  analogReadResolution(12);
  knobPct = readKnobRawPct();        // start the filter at the real knob position

  // 3) I2C devices - each one is optional, nothing here may block the program
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(100000);             // TI PCF8574 (LCD backpack) is rated 100 kHz max - keep the bus at 100 kHz
  // Pull-ups: the modules' own pull-ups are used. R4/R5 4.7k (3.3 V side) are DNP, and
  // R10/R11 4.7k on the LCD (5 V) side are DNP unless the LCD backpack has no pull-ups.
  Wire.setTimeOut(50);

  checkI2cDevices(true);             // missing ones are searched for again every 2 s in loop()
  if (lcdOk) {
    lcdLine(0, "ENR206 TUNNEL");
    lcdLine(1, "STARTING...");
  }
#if SERVO_ENABLED
  Serial.printf("# servo  : enabled on GPIO18, %d deg\n", SERVO_START_DEG);
#else
  Serial.println("# servo  : disabled - GPIO18 driven LOW");
#endif

  // 4) Calibration factor from flash (NVS)
  prefs.begin("enr206", true);
  countsPerN = prefs.getFloat("cpn", 0.0f);
  prefs.end();
  if (countsPerN == 0.0f) Serial.println("# load cell: not calibrated - force = NA (use: cal <counts_per_N>)");
  else Serial.printf("# load cell: %.3f counts per N (from NVS)\n", countsPerN);

  // 5) Interlock message. The first tare is NOT started here: it runs automatically once the
  //    HX711 gives valid data and the fan has been stopped for 2 s (TARE_PENDING until then).
  if (knobPct >= KNOB_ZERO_PCT)
    Serial.println("# INTERLOCK: fan stays off until the knob is turned to zero");
  Serial.println("# tare: pending - waits for valid HX711 data (SW1 on) with the fan stopped");
  printHelp();
  Serial.println(CSV_HEADER);

  // Start the first RPM window here: tach pulses counted during the (slow) sensor setup above
  // would otherwise be divided by a 1 s window and give a too-high first reading.
  portENTER_CRITICAL(&tachMux);
  prevTachCount  = tachCount;
  prevTachEdgeUs = tachLastEdgeUs;
  portEXIT_CRITICAL(&tachMux);
  prevEdgeValid  = (prevTachCount > 0);

  uint32_t now = millis();
  tControl = tCsv = tRpm = tMpu = tLcd = tDevices = now;
}

// ------------------------------------------------------------------------------------------
// Loop - nothing here blocks for long; every task runs on its own millis() timer.
// ------------------------------------------------------------------------------------------
void loop() {
  uint32_t now = millis();

  pollSerial();
  pollHx711(now);
  serviceHx711(now);

  if (now - tControl >= CONTROL_PERIOD_MS) {
    updateFanControl((now - tControl) / 1000.0f);
    tControl = now;
  }

  if (now - tMpu >= MPU_PERIOD_MS) {
    sampleMpu();
    tMpu = now;
  }

  if (now - tRpm >= RPM_PERIOD_MS) {
    updateRpm(now - tRpm);
    finishVibrationWindow();
    // tach fault: fan should be turning but no pulses arrive
    if (dutyPct > 20.0f && tachHz == 0) { if (!tachFaultSinceMs) tachFaultSinceMs = now; }
    else tachFaultSinceMs = 0;
    tRpm = now;
  }

  if (now - tCsv >= CSV_PERIOD_MS) {
    readSlowSensors();
    printCsvLine(now);
    tCsv += CSV_PERIOD_MS;
    if (now - tCsv > CSV_PERIOD_MS) tCsv = now;   // fell behind: resynchronise
  }

  if (now - tLcd >= LCD_PERIOD_MS) {
    updateLcd(now);
    tLcd = now;
  }

  // Last in the loop: finding the LCD can take ~1.1 s, so no other task uses a stale 'now'.
  if (now - tDevices >= DEVICE_CHECK_MS) {
    checkI2cDevices(false);         // LCD / sensors that were missing, or have disappeared
    tDevices = millis();
  }
}
