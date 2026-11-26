/*
  ENR206 Wind Tunnel - ESP32 firmware, AS-BUILT version (15 Nov 2026)
  ===================================================================

  Board : classic ESP32 DevKit V1 (ESP32-WROOM-32, 30 pin, micro-USB).
  Core  : builds on Arduino-ESP32 2.0.17 (PlatformIO espressif32 7.0.1 - used to flash this
          board) and 3.x (Arduino IDE / arduino-cli 3.3.12); the LEDC calls are chosen per core.
  Wiring: 04_Electronics/NEW_wire_list.csv (two breadboards) is the source of truth.
          The old one-breadboard firmware is kept unchanged in ../ENR206_WindTunnel/.

  What is connected (as built)
    - ESP32 powered ONLY by the laptop USB cable (also the serial link to the logger).
    - Lab power supply 12.0 V (1 A current limit) on the DC jack J1 -> fuse -> fan.
    - NOT in this build (15 Nov 2026) and NOT in this firmware: speed knob, INA219 current sensor,
      servo (and its second LM2596), heated-probe NTC. Their CSV columns stay, always NA.
      There is NO power switch: the lab supply's OUTPUT button is the on / off and the emergency stop.
    - LM2596 buck U2 (12 V -> 5.0 V, set with a meter BEFORE connecting anything) = 5V_AUX rail:
      powers the 16x2 I2C LCD, the HX711 and the 5 V side of the BSS138 level converter.
    - ESP32 3V3 pin powers both BMP180s, the MPU6050 and the NTC divider.
    - Laptop GND and lab-supply GND are joined on the breadboard (W23 / W28). Without that joint
      the PWM, tach, HX711 and LCD signals have no reference and act randomly.

  What it does
    - Fan speed from the serial monitor: 'duty <pct>' (0-100), 'stop' (= duty 0). Slew-limited.
      There is no knob: GPIO34 is not used.
    - 25 kHz LEDC PWM on GPIO25. Q1 (2N2222) sinks the fan PWM input, so the signal is
      INVERTED: GPIO high = fan input low. The GPIO duty is therefore (100 % - fan duty).
      Arctic P12 Pro PWM input (datasheet): 25 kHz target (21-28 kHz accepted), logic low
      must be < 0.8 V, the pin sources at most 5 mA and floats up to 5.25 V when open.
      Q1 saturated at ~5 mA gives ~0.1-0.2 V, well under 0.8 V. Never drive the pin from 3.3 V.
    - Fan RPM from the fan's own tach wire on GPIO27 (falling-edge interrupt with debounce).
      RPM = 60 * f / PPR. PPR = 2 (Arctic does not publish it) - verified on the bench 16-17 Nov
      2026: 3037 rpm at 11.8 V against the 3000 rpm rating.
    - 17 Nov 2026 as built: NO PWM wire (fan pin 4 open), so the fan runs at full speed whenever its
      +12 V lead is plugged in and is stopped by unplugging that lead. "Fan stopped" for the tare and
      the dp zero is therefore taken from the tach (no pulse for FAN_QUIET_TARE_MS / DP_ZERO_SETTLE_MS),
      never from duty = 0 alone.
    - HX711 load-cell amplifier on GPIO26 (PD_SCK) / GPIO33 (DOUT), through the level converter,
      channel A, gain 128. The HX711 is foam-taped OUTSIDE the glued balance box.
      Load cell: the owned 1 kg bar cell, wires red E+, black E-, green S+ (A+), white S- (A-).
      ~219000 counts per newton at 1.0 mV/V (ratiometric, gain 128). Force is printed as NA until a
      calibration factor (counts per newton) is set with "cal"; then in N with 6 decimals (CSV and LCD).
    - Two pressure sensors, both BMP180 (GY-68 boards, chip id 0x55, found on the real board
      15 Nov 2026). A BMP180 is ALWAYS at address 0x77, so each one has its own I2C bus:
        Main I2C bus GPIO21 (SDA) / GPIO22 (SCL), 100 kHz:
          BMP180 0x77 'U5'  - sealed pod P10 over the settling-chamber static tap (p, T ~ ambient)
        Second I2C bus GPIO16 (SDA2) / GPIO17 (SCL2), 100 kHz - ONLY this sensor on it:
          BMP180 0x77 'U10' - second P10 pod glued OUTSIDE the balance box over a 2 mm hole
                              (= test-section static pressure)
      Rest of the main bus:
        MPU6050 0x68      - vibration RMS (optional)
        16x2 LCD 0x27 or 0x3F (PCF8574 backpack, 5 V side of the level converter, auto-detect)
      A missing I2C device never stops the program - it is shown in status_flags and printed.
    - ONE NTC thermistor (ambient air) on GPIO35: R6 10k from 3V3 on top, NTC (10k, B 3950) to GND.
      The heated-probe NTC of the original design is NOT fitted: GPIO32 is not used and the
      CSV column v_heat_mV is always NA (kept so the laptop logger reads the same columns).
    - Air density rho = p / (287.05 * T) from the BMP180 #1 p and T.
    - Airspeed from the two BMP180s (contraction pressure-drop method, no anemometer needed):
        dp = (p_settle - p_test) - dp_zero ,   v = sqrt(2 dp / (rho * DP_K))
      dp_zero is learnt automatically while the fan is off and has stopped (DP_ZERO_SETTLE_MS after
      duty 0 and no tach pulse), and on the 'pzero' command. DP_K = 0.37: as-built calibration of
      17 Nov 2026 (design 1-D value 1.05; the balance-box pod sees only part of the suction).
      When the pair has no zero yet, the LCD shows v~ from the fan speed (V_PER_RPM) instead.
    - LCD: row 0 always shows RPM, mode (S = running on a serial duty, - = stopped) and fan duty.
      Row 1 shows a warning if there is one, otherwise it cycles every 3 s through:
        force (N, or raw counts before 'cal')  ->  airspeed + dp  ->  air temperature + density.
    - One CSV line every 100 ms (10 Hz) on Serial at 115200 baud, with a header line.
      Info / reply lines start with "# " so a CSV reader can skip them.
    - PREVIEW serial views (command 'view'): 'view dash' = text dashboard once per second with a
      bar graph and a 40 s history graph for every sensor; 'view plot' = Arduino IDE 2 Serial
      Plotter format at 10 Hz; 'view csv' = back to the CSV (the default at every boot - the
      laptop logger needs it).
    - Timing: fan control 50 Hz, MPU6050 sampled at 100 Hz (RMS over 1 s), RPM over 1 s windows,
      all other sensors read at 10 Hz, CSV / plot 10 Hz, dashboard 1 Hz, LCD refresh 2 Hz
      (row 1 page changes every 3 s), missing-device search every 2 s. The HX711 itself gives
      10 samples/s.

  Safety behaviour
    - Off at start: the fan stays at 0 after every boot / reset until a 'duty' command is typed.
    - Duty below 6 % = fan stop (FAN_STOP_PCT; the P12 Pro stops below ~5 %).
    - Duty changes are slew-limited (SLEW_PCT_PER_S).
    - HARDWARE NOTE: while the ESP32 is resetting / booting / being flashed, or if the USB cable
      is unplugged, GPIO25 is not driven, R2 keeps Q1 off and the fan's internal pull-up makes it
      run at FULL SPEED. The lab supply OUTPUT button is the real stop: switch the OUTPUT off
      before plugging in, uploading to or resetting the ESP32.
    - Normal start-up order: lab supply OUTPUT OFF -> plug in USB (ESP32 boots; LCD, HX711 and
      fan have no power) -> lab supply OUTPUT ON -> type 'duty 30' (etc.). Written for this order:
        * missing I2C devices (LCD, BMP180s, MPU6050) are searched for again every 2 s,
          and a device that disappears is reported and searched for again;
        * the HX711 auto-tare waits until the HX711 gives valid data (TARE_PENDING) and has a
          3 s timeout; a tare is never stored from an unpowered / timed-out HX711;
        * SAFE STOP: if the HX711 data stops or the LCD drops off the bus (both run on 5V_AUX from
          the LM2596, so this is how a lab-supply OFF is seen), the serial duty is cancelled and
          the fan goes to 0. It restarts only on a new 'duty' command, never by itself when the
          OUTPUT comes back. A loose LCD / HX711 wire therefore also stops the fan.
        * The same safe stop runs when the LCD or the HX711 data COMES BACK (supply switched on
          again), so a 'duty' typed while the supply was off can never start the fan by itself.
        * 'duty' is refused while neither the LCD nor the HX711 answers (= no sign of the lab
          supply); 'duty nan' / 'cal nan' are refused; a duty below 6 % is the same as 'stop'.
        * The load-cell tare is taken once (automatically, fan stopped and rpm 0 for 2 s). After a
          lab-supply off / on it is KEPT, so hanging calibration masses are never tared away; type
          'tare' to re-zero by hand.

  Serial commands (type in the serial monitor, end with Enter):
    help              list commands
    tare              zero the load cell (fan stopped and HX711 giving valid data)
    cal <counts_per_N> set the calibration factor (stored in flash/NVS). "cal 0" clears it,
                      "cal" alone prints it. counts_per_N = (raw with mass - raw tared) / (m * 9.81)
    duty <pct>        run the fan at this duty (0-100 %, below 6 % = stop)
    stop              fan off now (same as duty 0)
    i2cscan           list the I2C addresses that answer
    header            print the CSV header again
    pzero             zero the airspeed pressure pair now (fan must be stopped)

  CSV columns (the last three were added in R3.2; older logs simply end at status_flags):
    millis, duty_cmd_pct, rpm, tach_hz, hx_raw, force_N_or_NA, p_Pa, T_bmp_C, T_ntc_C,
    v_heat_mV, fan_V, fan_mA, fan_mW, rho, acc_rms_g, status_flags, p_test_Pa, dp_Pa, v_dp_mps
    p_Pa = U5 (settling chamber, ~ambient), p_test_Pa = U10 (pod on the balance box = test-section static),
    dp_Pa = zero-corrected p_Pa - p_test_Pa, v_dp_mps = airspeed from dp (NA until dp_zero is learnt)
    T_ntc_C = the one (ambient) NTC; v_heat_mV is always NA (heated probe not fitted, column kept
    so Logger/wind_tunnel_logger.py reads the same 19 columns as before)

  status_flags (hex, OR of these bits):
    0x0001 (not used - was the knob interlock)
    0x0002 OVERRIDE     duty set over serial
    0x0004 TARING       HX711 tare in progress (fan held off, max 3 s)
    0x0008 HX_MISSING   no valid HX711 data for more than 1 s (5V_AUX off / not wired)
    0x0010 NO_CAL       no calibration factor -> force = NA
    0x0020 BMP_MISSING  first BMP180 (0x77 on GPIO21/22, settling chamber) missing
    0x0040 (not used - was INA_MISSING)
    0x0080 MPU_MISSING  (optional sensor)
    0x0100 LCD_MISSING  (searched for again every 2 s)
    0x0200 NTC_FAULT    the one (ambient) NTC open / missing (> 3000 mV) or shorted (< 20 mV)
    0x0400 TACH_FAULT   duty > 20 % for 3 s but no tach pulses
    0x0800 (not used - was NO_12V from the INA219)
    0x1000 TARE_PENDING auto-tare still waiting for valid HX711 data with the fan stopped
    0x2000 BMP2_MISSING second BMP180 (0x77 on GPIO16/17, balance-box pod) missing -> p_test, dp, v_dp = NA
    0x4000 DP_NOZERO    airspeed zero not learnt yet (stop the fan for ~10 s, or 'pzero')
*/

#include <Arduino.h>
#include <esp_arduino_version.h>
#include <Wire.h>
#include "bmp180.h"          // BMP180 pressure sensors (in this sketch folder)
#include <Preferences.h>
#include <LiquidCrystal_I2C.h>
#include <Adafruit_MPU6050.h>
#include <math.h>

// ------------------------------------------------------------------------------------------
// Pin map (classic ESP32 DevKit V1 only - not valid for C3/S3 boards)
// ------------------------------------------------------------------------------------------
const int PIN_FAN_PWM  = 25;  // -> R1 1k -> Q1 base (Q1 collector sinks fan pin 4)
const int PIN_TACH     = 27;  // fan pin 3, R3 10k pull-up to 3.3 V
const int PIN_HX_SCK   = 26;  // HX711 PD_SCK (through level converter LV3 -> HV3, W58 / W61)
const int PIN_HX_DT    = 33;  // HX711 DOUT   (through level converter HV2 -> LV2, W60 / W57)
const int PIN_NTC_AMB  = 35;  // the ONE NTC (ambient air) divider, ADC1_CH7 (input only).
                              // If your NTC is wired to GPIO32 instead, change this to 32.
// GPIO32 (old heated-probe input) is NOT used: only one NTC is fitted.
const int PIN_SDA      = 21;  // main I2C bus
const int PIN_SCL      = 22;
const int PIN_SDA2     = 16;  // second I2C bus, ONLY BMP180 #2 (U10): bottom board A29 (RX2)
const int PIN_SCL2     = 17;  //                                        bottom board A30 (TX2)
                              // (GPIO16/17 are free on a WROOM-32 DevKit; on a WROVER board they are PSRAM)

// ------------------------------------------------------------------------------------------
// Settings you may need to edit
// ------------------------------------------------------------------------------------------
// Fan PWM
const uint32_t PWM_FREQ_HZ  = 25000;  // Intel 4-pin fan spec: 21-28 kHz
const uint8_t  PWM_BITS     = 10;     // 0..1023 (11 bits is the maximum at 25 kHz)
const uint32_t PWM_MAX      = (1UL << PWM_BITS) - 1;
const bool     PWM_INVERTED = true;   // Q1 inverts the signal

// Fan control
const float FAN_STOP_PCT   = 6.0f;    // demand below this means "fan stopped" (P12 Pro stops below ~5 %: 1 % margin)
const float SLEW_PCT_PER_S = 20.0f;   // maximum duty change rate (0 -> 100 % in 5 s)

// Tach
const float    TACH_PPR         = 2.0f;  // pulses per revolution. Verified 16-17 Nov 2026: 3037 rpm at 11.8 V against the
                                         // P12 Pro's 3000 rpm rating, and drag scales with rpm^2 within 5 % (speed sweep)
const uint32_t TACH_DEBOUNCE_US = 2000;  // ignore edges closer than 2 ms (3000 rpm @ 2 PPR = 10 ms period)
// "Fan stopped" = NO tach pulse for this long. In this build the fan has no PWM wire: it runs at full speed
// whenever its +12 V lead is plugged in, so duty = 0 says nothing, and it may already be spinning when the
// ESP32 boots (rpm reads 0 until the first 1 s window). 17 Nov fix: the boot auto-tare had run with the fan on.
const uint32_t FAN_QUIET_TARE_MS = 3000;   // no tach pulse for 3 s before an (auto or manual) tare
// Airspeed estimate from the fan speed (as-built calibration 17 Nov 2026: cube Cd 1.05 + sphere Cd 0.40 solved
// together -> 6.5 m/s at 3037 rpm; drag follows rpm^2 within 5 % from 1970 to 3037 rpm). Shown on the LCD /
// dashboard when the BMP pair has no zero yet; +-6 % (and the +-25 % force-scale uncertainty of 'cal').
const float    V_PER_RPM        = 6.5f / 3037.0f;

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

// Air
const float R_AIR = 287.05f;          // J/(kg K)

// Airspeed from the BMP180 pair (settling-chamber tap U5 minus balance-box pod U10)
const float    DP_K              = 0.37f;  // dp = DP_K * q_test. AS-BUILT CALIBRATION 17 Nov 2026 (sealed lid + box):
                                           // dp 9.3 Pa at q 25 Pa (6.5 m/s from the cube + sphere drags). The 1-D design
                                           // value was 1.05 (1 - (70/140)^4 + losses): the balance-box pod (U10) sees only
                                           // part of the test-section suction. Scatter ~+-40 % per run: average >= 30 s.
                                           // The logger (Logger/wind_tunnel_logger.py DP_K) uses the same value.
const uint32_t DP_ZERO_SETTLE_MS = 8000;   // fan off this long (and rpm 0) before the zero is learnt
const float    DP_ZERO_ALPHA     = 0.05f;  // zero tracking per 100 ms while stopped (~2 s time constant)
const float    DP_MIN_PA         = 0.3f;   // below this dp the airspeed is shown as 0

// I2C addresses
// BMP180 address: BMP180_ADDR (0x77, fixed) - one per bus, see the BMP180 driver
const uint8_t ADDR_MPU    = 0x68;
const uint8_t ADDR_LCD_A  = 0x27;     // PCF8574
const uint8_t ADDR_LCD_B  = 0x3F;     // PCF8574A

// Timing (ms)
const uint32_t CONTROL_PERIOD_MS = 20;    // fan duty slew
const uint32_t CSV_PERIOD_MS     = 100;   // 10 Hz output
const uint32_t RPM_PERIOD_MS     = 1000;  // tach + vibration window
const uint32_t MPU_PERIOD_MS     = 10;    // 100 Hz accelerometer sampling
const uint32_t LCD_PERIOD_MS     = 500;
const uint32_t LCD_PAGE_MS       = 3000;  // LCD row 1 changes page this often
const uint32_t LCD_PAGES         = 3;     // force, airspeed, temperature
const uint32_t DEVICE_CHECK_MS   = 2000;  // look for missing / lost I2C devices
const uint32_t LCD_RESYNC_MS     = 30000; // re-synchronise the LCD controller (random symbols after glitches, 17 Nov)

// Status flag bits
enum : uint16_t {
  ST_OVERRIDE    = 0x0002,
  ST_TARING      = 0x0004,
  ST_HX_MISSING  = 0x0008,
  ST_NO_CAL      = 0x0010,
  ST_BMP_MISSING = 0x0020,
  ST_MPU_MISSING = 0x0080,
  ST_LCD_MISSING = 0x0100,
  ST_NTC_FAULT   = 0x0200,
  ST_TACH_FAULT  = 0x0400,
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
Adafruit_MPU6050 mpu;
Preferences prefs;

bool lcdOk = false, bmpOk = false, bmp2Ok = false, mpuOk = false;
uint8_t lcdAddress = 0;

// ------------------------------------------------------------------------------------------
// State
// ------------------------------------------------------------------------------------------
// Fan
bool  overrideOn   = false;  // true = fan running on a serial 'duty' command
float overridePct  = 0;
float dutyPct      = 0;      // applied (slew-limited) fan duty 0..100 %
uint32_t tachFaultSinceMs = 0;
uint32_t lastNonZeroDutyMs = 0;  // last time the duty was above 0 (for the auto-tare)

// Tach (written in the interrupt)
volatile uint32_t tachCount      = 0;
volatile uint32_t tachLastEdgeUs = 0;
portMUX_TYPE tachMux = portMUX_INITIALIZER_UNLOCKED;
uint32_t prevTachCount = 0, prevTachEdgeUs = 0;
bool     prevEdgeValid = false;
float    tachHz = 0, rpm = 0;
uint32_t lastTachActivityMs = 0;   // last RPM window that saw a tach pulse
uint32_t rpmWindows = 0;           // RPM windows completed since boot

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
float rho = NAN;

// Airspeed pressure pair
float pTestPa = NAN;          // U10 (balance-box pod)
float dpZero  = 0;            // learnt offset of (pPa - pTestPa) with the fan stopped
bool  dpZeroOk = false;       // false until the zero has been learnt once
float dpPa = NAN, vDp = NAN;  // zero-corrected pressure difference and airspeed

// Vibration (per-axis variance over a 1 s window)
double accSum[3] = {0, 0, 0}, accSumSq[3] = {0, 0, 0};
uint32_t accN = 0;
float accRmsG = NAN;

// Timers
uint32_t tControl = 0, tCsv = 0, tRpm = 0, tMpu = 0, tLcd = 0, tDevices = 0, tLcdResync = 0;

// Serial command buffer
char cmdBuf[64];
size_t cmdLen = 0;

// ------------------------------------------------------------------------------------------
// Small helpers
// ------------------------------------------------------------------------------------------
bool i2cPresent(uint8_t addr, TwoWire &bus = Wire) {
  bus.beginTransmission(addr);
  return bus.endTransmission() == 0;
}

// Stop the fan and cancel the serial duty (it only runs again on a new 'duty' command). Used
// whenever the lab supply may have gone off. The control loop writes duty 0 within 20 ms.
void safeStop(const char *why) {
  bool wasRunning = dutyPct > 0 || overrideOn;
  dutyPct = 0;
  overrideOn = false;
  if (wasRunning) Serial.printf("# SAFE STOP (%s): duty 0 - type duty <pct> to run again\n", why);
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
  if (pulses > 0) lastTachActivityMs = millis();
  rpmWindows++;

  prevTachCount  = count;
  prevTachEdgeUs = lastEdge;
  prevEdgeValid  = (pulses > 0);
}

// True when the fan has given NO tach pulse for at least quietMs (and at least 2 full RPM windows have
// been seen since boot, so a fan that was already spinning at boot is never mistaken for a stopped one).
bool fanQuietFor(uint32_t quietMs) {
  return rpmWindows >= 2 && rpm < 1.0f && millis() - lastTachActivityMs >= quietMs;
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
// (lab supply OUTPUT off -> no 5V_AUX), not wired, or DT is stuck low - the bits are then meaningless.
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
    safeStop("HX711 data back - lab supply switched on?");   // never resume a duty by itself
    if (!tareDone) {
      Serial.println("# HX711: valid data - auto-tare will run once the fan has given no tach pulse for 3 s");
      tarePending = true;
    } else {
      Serial.println("# HX711: valid data again - previous tare KEPT (type 'tare' to re-zero)");
    }
  } else if (!ok && hxWasOk) {
    Serial.printf("# HX711: no valid data (lab supply OUTPUT off / 5V_AUX / not wired?) - force = NA, %lu bad reads\n",
                  (unsigned long)hxBadReads);
    safeStop("HX711 data lost - lab supply off?");
  }
  hxWasOk = ok;

  if (tareActive && nowMs - tareStartMs > TARE_TIMEOUT_MS) {
    tareActive = false;          // never store an offset from missing data
    Serial.println("# tare FAILED: no valid HX711 data within 3 s - offset NOT changed");
  }

  if (tarePending && !tareActive && ok && dutyPct == 0 && fanQuietFor(FAN_QUIET_TARE_MS) &&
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
// Slew-limited fan duty (set by the serial 'duty' command)
// ------------------------------------------------------------------------------------------

void updateFanControl(float dtS) {
  if (!isfinite(dutyPct)) dutyPct = 0;             // backstop: never carry a NaN duty
  float target = overrideOn ? overridePct : 0;   // off until a 'duty' command
  if (tareActive)         target = 0;          // never spin up while taring (max 3 s)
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

// BMP180 driver (types, maths, non-blocking conversions): see bmp180.h
Bmp180 baro1 = {&Wire};    // U5,  settling chamber
Bmp180 baro2 = {&Wire1};   // U10, balance-box pod (test-section static)

// True when there is no flow: duty 0 for DP_ZERO_SETTLE_MS and the rotor has stopped.
bool fanStoppedForDpZero() {
  return dutyPct == 0 && millis() - lastNonZeroDutyMs >= DP_ZERO_SETTLE_MS && fanQuietFor(DP_ZERO_SETTLE_MS);
}

void readSlowSensors() {
  // BMP180 #1: mean of the last 100 ms of conversions, then the shared EMA (both sensors alike)
  if (bmpOk) {
    float pa = bmp180TakePressure(baro1);
    if (!isnan(pa)) pPa = isnan(pPa) ? pa : pPa + BARO_EMA_ALPHA * (pa - pPa);
    if (millis() - baro1.lastGoodMs > BARO_STALE_MS) pPa = NAN;        // answering but no good data: never freeze
    tBmpC = (baro1.haveTemp && millis() - baro1.lastTempMs <= 3000) ? baro1.tC : NAN;
  }
  rho = (!isnan(pPa) && !isnan(tBmpC)) ? pPa / (R_AIR * (tBmpC + 273.15f)) : NAN;

  // Airspeed from the pressure pair
  if (bmp2Ok) {
    float pa = bmp180TakePressure(baro2);
    if (!isnan(pa)) pTestPa = isnan(pTestPa) ? pa : pTestPa + BARO_EMA_ALPHA * (pa - pTestPa);
    if (millis() - baro2.lastGoodMs > BARO_STALE_MS) pTestPa = NAN;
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

  tNtcC   = ntcTemperatureC(readMilliVoltsAvg(PIN_NTC_AMB));
  // vHeatmV stays NAN: the heated-probe NTC is not fitted (CSV column kept, always NA)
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
  if (overrideOn)                          s |= ST_OVERRIDE;
  if (tareActive)                          s |= ST_TARING;
  if (!hxOk(nowMs))                        s |= ST_HX_MISSING;
  if (countsPerN == 0.0f)                  s |= ST_NO_CAL;
  if (!bmpOk)                              s |= ST_BMP_MISSING;
  if (!mpuOk)                              s |= ST_MPU_MISSING;
  if (!lcdOk)                              s |= ST_LCD_MISSING;
  if (isnan(tNtcC))                        s |= ST_NTC_FAULT;
  if (tachFaultSinceMs && nowMs - tachFaultSinceMs > 3000) s |= ST_TACH_FAULT;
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
  csvAdd("NA"); csvAdd("NA"); csvAdd("NA");   // fan_V, fan_mA, fan_mW: no INA219 (columns kept for the logger)
  csvAddFloat(rho, 4);
  csvAddFloat(accRmsG, 4, mpuOk);
  snprintf(t, sizeof(t), "0x%04X", statusFlags(nowMs));               csvAdd(t);
  csvAddFloat(pTestPa, 1, bmp2Ok);
  csvAddFloat(dpPa, 2);
  csvAddFloat(vDp, 2);

  Serial.println(csvBuf);
}

// ------------------------------------------------------------------------------------------
// Serial views - PREVIEW (not final). Command: view csv | view dash | view plot
//   csv  (default at every boot) : the 10 Hz CSV above - the laptop logger needs this one.
//   dash : a text dashboard once per second, readable in any serial monitor (Arduino IDE,
//          PlatformIO 'device monitor', PuTTY): every sensor with its value, a bar graph and a
//          40 s history graph. Every line starts with "# ", so the logger would skip it.
//   plot : "name:value" pairs at 10 Hz for the Arduino IDE 2 Serial Plotter (live line graphs).
//          The "# ..." info lines (e.g. after a tare) may show up as short extra traces there.
// The logger's 'header' command always switches back to csv.
// The 10 Hz sensor reading, fan control and LCD are the same in every view.
// ---- DASH BEGIN (host-testable: uses only Serial.printf / snprintf and the globals) ----
enum ViewMode : uint8_t { VIEW_CSV = 0, VIEW_DASH = 1, VIEW_PLOT = 2 };
ViewMode viewMode = VIEW_CSV;
const uint32_t DASH_PERIOD_MS = 1000;
uint32_t tDash = 0;

// Bar-graph full scales - edit freely, they only change the drawing
const float BAR_RPM_MAX = 3000.0f;  // fan rpm (P12 Pro is roughly a 3000 rpm fan)
const float BAR_V_MAX   = 20.0f;    // airspeed m/s
const float BAR_F_SPAN  = 0.5f;     // force bar runs -0.5 .. +0.5 N
const float BAR_VIB_MAX = 0.5f;     // vibration g rms
const int   BAR_W = 20;             // bar width in characters

// History: one sample per second, the last HIST_N seconds
const int HIST_N = 40;
enum { H_RPM, H_V, H_F, H_VIB, H_T, H_COUNT };
const char *const HIST_LABEL[H_COUNT] = {"rpm   ", "v m/s ", "F N   ", "vib g ", "T C   "};
const int HIST_DEC[H_COUNT] = {0, 2, 6, 4, 1};
float hist[H_COUNT][HIST_N];
int histHead = 0, histCount = 0;

const char *const STATUS_NAME[15] = {
  "(unused)", "OVERRIDE", "TARING", "HX_MISSING", "NO_CAL", "BMP_MISSING", "(unused)",
  "MPU_MISSING", "LCD_MISSING", "NTC_FAULT", "TACH_FAULT", "(unused)", "TARE_PENDING",
  "BMP2_MISSING", "DP_NOZERO"};

float airTempC() { return !isnan(tNtcC) ? tNtcC : tBmpC; }   // NTC first, BMP180 #1 if the NTC is open

// Called once per second (from the RPM window) in every view, so the history is ready.
void pushHistory() {
  float v[H_COUNT] = {rpm, vDp, forceValid() ? forceN() : (float)NAN, accRmsG, airTempC()};
  for (int i = 0; i < H_COUNT; i++) hist[i][histHead] = v[i];
  histHead = (histHead + 1) % HIST_N;
  if (histCount < HIST_N) histCount++;
}

// Number as text, or "NA". Uses 8 rotating buffers so several can sit in one printf.
const char *num(float v, int decimals) {
  static char buf[8][20];
  static uint8_t k = 0;
  char *b = buf[k = (k + 1) & 7];
  if (isnan(v) || isinf(v)) snprintf(b, 20, "NA");
  else snprintf(b, 20, "%.*f", decimals, v);
  return b;
}

// [#########...........]  0 .. vmax
void bar(char *out, size_t n, float v, float vmax) {
  if (n < (size_t)BAR_W + 3) { if (n) out[0] = 0; return; }
  if (isnan(v)) { snprintf(out, n, "[%-*s]", BAR_W, "   no data"); return; }
  int k = (int)lroundf(constrain(v / vmax, 0.0f, 1.0f) * BAR_W);
  out[0] = '[';
  for (int j = 0; j < BAR_W; j++) out[1 + j] = (j < k) ? '#' : '.';
  out[BAR_W + 1] = ']';
  out[BAR_W + 2] = 0;
}

// [.........|###.......]  -span .. 0 .. +span (centre mark '|')
void barCentered(char *out, size_t n, float v, float span) {
  const int w = BAR_W + 1, mid = BAR_W / 2;   // odd width so 0 sits in the middle
  if (n < (size_t)w + 3) { if (n) out[0] = 0; return; }
  if (isnan(v)) { snprintf(out, n, "[%-*s]", w, "   no data"); return; }
  int pos = mid + (int)lroundf(constrain(v / span, -1.0f, 1.0f) * mid);
  out[0] = '[';
  for (int j = 0; j < w; j++) {
    char c = (j == mid) ? '|' : '.';
    if ((pos > mid && j > mid && j <= pos) || (pos < mid && j < mid && j >= pos)) c = '#';
    out[1 + j] = c;
  }
  out[w + 1] = ']';
  out[w + 2] = 0;
}

// One history row: newest sample on the right, auto-scaled between the min and max shown.
void printHistoryRow(int ch) {
  static const char RAMP[] = "_.:-=+*#%@";   // 10 levels, low -> high (plain ASCII; "_" = lowest)
  float lo = INFINITY, hi = -INFINITY;
  for (int k = 0; k < histCount; k++) {
    float x = hist[ch][(histHead - histCount + k + HIST_N) % HIST_N];
    if (isfinite(x)) { lo = fminf(lo, x); hi = fmaxf(hi, x); }
  }
  char line[HIST_N + 1];
  for (int k = 0; k < HIST_N; k++) {
    int age = HIST_N - 1 - k;                  // 0 = newest (right-hand end)
    if (age >= histCount) { line[k] = ' '; continue; }
    float x = hist[ch][(histHead - 1 - age + 2 * HIST_N) % HIST_N];
    if (!isfinite(x))           line[k] = '?';
    else if (!(hi - lo > 1e-9f)) line[k] = '-';   // flat trace
    else line[k] = RAMP[(int)lroundf((x - lo) / (hi - lo) * 9.0f)];
  }
  line[HIST_N] = 0;
  if (isinf(lo)) Serial.printf("#   %s |%s| no data\n", HIST_LABEL[ch], line);
  else Serial.printf("#   %s |%s| %s .. %s\n", HIST_LABEL[ch], line,
                     num(lo, HIST_DEC[ch]), num(hi, HIST_DEC[ch]));
}

void printDashboard(uint32_t nowMs) {
  char b[40];
  uint16_t s = statusFlags(nowMs);
  Serial.printf("# ================== ENR206 WIND TUNNEL   t = %.1f s ==================\n", nowMs / 1000.0f);
  bar(b, sizeof(b), dutyPct, 100.0f);
  Serial.printf("# FAN    duty  %5s %%      %s  (%s)\n", num(dutyPct, 1), b,
                overrideOn ? "serial duty" : "stopped - type duty <pct>");
  bar(b, sizeof(b), rpm, BAR_RPM_MAX);
  Serial.printf("# RPM    %5s rpm          %s  tach %s Hz, PPR %.0f (unverified)\n", num(rpm, 0), b,
                num(tachHz, 1), TACH_PPR);
  bar(b, sizeof(b), vDp, BAR_V_MAX);
  Serial.printf("# AIR    v %7s m/s      %s  dp %s Pa  rho %s kg/m3%s\n", num(vDp, 2), b, num(dpPa, 2),
                num(rho, 4), dpZeroOk ? "" : "  (zero not learnt: fan off ~10 s)");
  float f = forceValid() ? forceN() : NAN;
  barCentered(b, sizeof(b), f, BAR_F_SPAN);
  Serial.printf("# FORCE  F %10s N     %s raw %s%s\n", num(f, 6), b,
                hxOk(nowMs) ? num((float)(hxRaw - hxOffset), 0) : "NA",
                !hxOk(nowMs) ? "  (HX711 no data)" : (countsPerN == 0.0f ? "  (not calibrated: cal)" : ""));
  bar(b, sizeof(b), accRmsG, BAR_VIB_MAX);
  Serial.printf("# VIB    %6s g rms       %s\n", num(accRmsG, 4), b);
  Serial.printf("# PRESS  settle %s Pa   test %s Pa\n", num(pPa, 1), num(pTestPa, 1));
  Serial.printf("# TEMP   NTC %s C   BMP180 %s C\n", num(tNtcC, 2), num(tBmpC, 2));
  Serial.printf("# STATUS 0x%04X", s);
  if (!s) Serial.printf(" all ok");
  for (int i = 0; i < 15; i++) if (s & (1u << i)) Serial.printf(" %s", STATUS_NAME[i]);
  Serial.printf("\n# HISTORY last %d s, newest on the right (_.:-=+*#%%@ = low..high, ? = no data)\n", HIST_N);
  for (int i = 0; i < H_COUNT; i++) printHistoryRow(i);
  Serial.printf("#\n");
}

// Arduino IDE 2 Serial Plotter: "name:value" pairs, missing values left out.
// Scaled so the traces share one y axis: rpm / 100, force in mN, vibration in mg.
void printPlotLine() {
  char line[200];
  size_t n = 0;
  auto add = [&](const char *name, float v, int dec) {
    if (isnan(v) || isinf(v) || n >= sizeof(line) - 1) return;
    int w = snprintf(line + n, sizeof(line) - n, "%s%s:%.*f", n ? "," : "", name, dec, v);
    if (w > 0) n = min(n + (size_t)w, sizeof(line) - 1);
  };
  line[0] = 0;
  add("duty_pct", dutyPct, 1);
  add("rpm_div100", rpm / 100.0f, 2);
  add("v_mps", vDp, 2);
  add("dp_Pa", dpPa, 1);
  add("F_mN", forceValid() ? forceN() * 1000.0f : NAN, 3);
  add("T_C", airTempC(), 2);
  add("vib_mg", accRmsG * 1000.0f, 1);
  Serial.printf("%s\n", n ? line : "no_data:0");
}
// ---- DASH END ----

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

// S = running on a serial 'duty', - = stopped
char lcdModeChar() { return overrideOn ? 'S' : '-'; }

void updateLcd(uint32_t nowMs) {
  char line[24];
  // Row 0: rpm, mode (S = serial duty, - = stopped) and duty
  // (a tach fault replaces the RPM number here, so it never hides the row 1 pages)
  if (statusFlags(nowMs) & ST_TACH_FAULT)
    snprintf(line, sizeof(line), "NO TACH  %c%3d%%", lcdModeChar(), (int)lroundf(dutyPct));
  else
    snprintf(line, sizeof(line), "RPM%5ld  %c%3d%%", lroundf(rpm), lcdModeChar(),
             (int)lroundf(dutyPct));
  lcdLine(0, line);

  // Row 1: a warning that needs action now, otherwise one of LCD_PAGES pages (changes every
  // LCD_PAGE_MS). HX711 / airspeed problems are shown on their own page, so a sensor that is
  // not fitted yet never hides the others.
  uint16_t s = statusFlags(nowMs);
  if (s & ST_TARING)        snprintf(line, sizeof(line), "TARING...");
  else {
    switch ((nowMs / LCD_PAGE_MS) % LCD_PAGES) {
      case 0:   // force
        if (!hxOk(nowMs))                     snprintf(line, sizeof(line), "F: HX711 NO DATA");
        else if (tarePending && !tareActive)  snprintf(line, sizeof(line), "F: TARE PENDING");
        else if (forceValid())                snprintf(line, sizeof(line), "F %+9.6f N", forceN());   // 13 characters
        else                                  snprintf(line, sizeof(line), "RAW %+10ld", (long)(hxRaw - hxOffset));
        break;
      case 1:   // airspeed from the BMP180 pair
        if (!bmpOk || !bmp2Ok || !dpZeroOk) {
          // no usable pressure pair (or no zero yet): show the fan-speed estimate, marked "~" and "rpm"
          if (rpm >= 1.0f) snprintf(line, sizeof(line), "v~%4.1fm/s (rpm)", constrain(rpm * V_PER_RPM, 0.0f, 99.9f));
          else if (!bmpOk || !bmp2Ok) snprintf(line, sizeof(line), "v: NEED 2 BMP180");
          else                        snprintf(line, sizeof(line), "v: STOP FAN 10s");
        }
        else if (rpm >= 1.0f) {
          // fan running: the steady fan-speed value first (17 Nov bench: the BMP pair scatters +-2 m/s),
          // the pressure-pair value second, e.g. "v~ 6.5 dp 4.7m/s" (exactly 16 characters)
          if (isnan(vDp)) snprintf(line, sizeof(line), "v~%4.1fm/s (rpm)", constrain(rpm * V_PER_RPM, 0.0f, 99.9f));
          else            snprintf(line, sizeof(line), "v~%4.1f dp%4.1fm/s", constrain(rpm * V_PER_RPM, 0.0f, 99.9f),
                                   constrain(vDp, 0.0f, 99.9f));
        }
        else if (isnan(vDp) || isnan(dpPa))   snprintf(line, sizeof(line), "v: NA");
        else {
          float d = roundf(constrain(dpPa, -999.0f, 9999.0f));
          if (d == 0.0f) d = 0.0f;                     // print "0", never "-0"
          snprintf(line, sizeof(line), "v%5.1fm/s dp%4.0f", constrain(vDp, 0.0f, 999.9f), d);
        }
        break;
      default: {  // air temperature (the NTC if it reads, else BMP180 #1) and density
        float t = !isnan(tNtcC) ? tNtcC : tBmpC;
        if (isnan(t))        snprintf(line, sizeof(line), "T: NA");
        else if (isnan(rho)) snprintf(line, sizeof(line), "T%5.1fC rho NA", constrain(t, -99.9f, 999.9f));
        else                 snprintf(line, sizeof(line), "T%5.1fC rho%5.3f", constrain(t, -99.9f, 999.9f), rho);
        break;
      }
    }
  }
  lcdLine(1, line);
}

// ------------------------------------------------------------------------------------------
// I2C devices: start them, and look again every DEVICE_CHECK_MS for missing or lost ones.
// With the lab supply OUTPUT off the LCD (5V_AUX) is unpowered at boot, so it must be found later.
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

// 17 Nov 2026: a glitch on the I2C / 5 V lines (fan plug-in surge) can knock the LCD's HD44780 out of
// 4-bit step -> random symbols, while its PCF8574 backpack still answers (so the lost / found check
// never fires). Every LCD_RESYNC_MS this puts the controller back into 4-bit mode and redraws.
// ~15 ms, unlike lcd->init() which waits ~1.1 s. Backpack bits: P0 RS, P1 RW, P2 EN, P3 backlight,
// P4-P7 = D4-D7 (same mapping as LiquidCrystal_I2C).
void lcdNibble(uint8_t hiNibble) {
  uint8_t d = (hiNibble & 0xF0) | LCD_BACKLIGHT;     // RS = 0 (command), backlight on
  Wire.beginTransmission(lcdAddress); Wire.write(d | 0x04); Wire.endTransmission();   // EN high
  delayMicroseconds(1);
  Wire.beginTransmission(lcdAddress); Wire.write(d); Wire.endTransmission();          // EN low: latch
  delayMicroseconds(50);
}

void lcdResync() {
  if (!lcdOk || !lcd || !i2cPresent(lcdAddress)) return;
  lcdNibble(0x30); delayMicroseconds(4500);   // the standard HD44780 "reset by instruction":
  lcdNibble(0x30); delayMicroseconds(4500);   // three times 8-bit mode, whatever state it was in,
  lcdNibble(0x30); delayMicroseconds(150);
  lcdNibble(0x20);                            // then 4-bit mode
  lcd->command(0x28);                         // 4-bit, 2 lines, 5x8 dots
  lcd->command(0x0C);                         // display on, cursor off, blink off
  lcd->command(0x06);                         // entry mode: increment, no shift
  lcd->clear();                               // ~2 ms
  lcd->backlight();
  lcdShown[0][0] = lcdShown[1][0] = 0;        // redraw both lines on the next update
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
    if (a) {
      lcdStart(a);
      Serial.printf("# LCD    : found at 0x%02X\n", a);
      if (!firstTime) safeStop("LCD back - lab supply switched on?");   // never resume a duty by itself
    }
    else if (firstTime) Serial.println("# LCD    : MISSING (0x27/0x3F) - looking again every 2 s");
  } else if (!i2cPresent(lcdAddress)) {
    lcdOk = false;
    Serial.println("# LCD    : lost - looking again every 2 s");
    safeStop("LCD lost - lab supply off?");
  }
  // BMP180 #1 (settling chamber) on the main bus
  if (!bmpOk) {
    bmpOk = bmp180Begin(baro1);
    if (bmpOk) Serial.println("# BMP180 : ok (0x77 on GPIO21/22, settling chamber)");
    else if (firstTime) Serial.println("# BMP180 : MISSING (0x77 on GPIO21/22) - p, T, rho = NA");
  } else if (!i2cPresent(BMP180_ADDR, Wire)) {
    bmpOk = false; pPa = tBmpC = rho = NAN;
    Serial.println("# BMP180 : lost - p, T, rho = NA");
  }
  // BMP180 #2 (pod on the balance box) on its own bus - airspeed pair
  if (!bmp2Ok) {
    bmp2Ok = bmp180Begin(baro2);
    if (bmp2Ok) Serial.println("# BMP180b: ok (0x77 on GPIO16/17, balance-box pod) - airspeed from the pressure pair");
    else if (firstTime) Serial.println("# BMP180b: MISSING (0x77 on GPIO16/17) - p_test, dp, v_dp = NA");
  } else if (!i2cPresent(BMP180_ADDR, Wire1)) {
    bmp2Ok = false; pTestPa = dpPa = vDp = NAN;
    Serial.println("# BMP180b: lost - p_test, dp, v_dp = NA");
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
  Serial.println("# commands: help | duty <pct> | stop | tare | cal <counts_per_N> | cal | i2cscan | header | pzero");
  Serial.println("# views   : view csv (default, for the logger) | view dash (dashboard, 1 s) | view plot (Arduino Serial Plotter)");
  Serial.println("# force = (hx_raw - tare offset) / counts_per_N ; NA until cal is set");
  Serial.printf("# v_dp = sqrt(2 dp / (rho * %.3f)) ; dp zero %s\n", DP_K, dpZeroOk ? "learnt" : "not learnt yet");
}

// One register byte, or -1 if the device does not answer.
int i2cReadReg8(uint8_t addr, uint8_t reg, TwoWire &bus = Wire) {
  uint8_t v;
  return i2cReadBytes(bus, addr, reg, &v, 1) ? v : -1;
}

void i2cScanBus(TwoWire &bus, const char *label) {
  Serial.printf("# i2c scan %s:", label);
  int found = 0;
  for (uint8_t a = 1; a < 127; a++) {
    if (i2cPresent(a, bus)) { Serial.printf(" 0x%02X", a); found++; }
  }
  Serial.printf("  (%d device%s)\n", found, found == 1 ? "" : "s");
}

const char *pressureChipName(int id) {
  return id == 0x55 ? "BMP180 (ok)" : id == 0x58 ? "BMP280 (NOT supported by this firmware)" :
         id == 0x60 ? "BME280 (NOT supported by this firmware)" : id < 0 ? "read failed" : "unknown";
}

void i2cScan() {
  i2cScanBus(Wire,  "main GPIO21/22");
  i2cScanBus(Wire1, "2nd  GPIO16/17");
  Serial.println("# expected: main = 0x27/0x3F LCD, 0x68 MPU6050, 0x77 BMP180 #1 (settling)");
  Serial.println("#           2nd  = 0x77 BMP180 #2 (balance-box pod) and NOTHING else");
  // Chip identity (BMP180 id register 0xD0, MPU WHO_AM_I 0x75): tells a wrong module from a wiring fault
  TwoWire *buses[2] = {&Wire, &Wire1};
  const char *names[2] = {"main", "2nd "};
  for (int i = 0; i < 2; i++) {
    if (!i2cPresent(BMP180_ADDR, *buses[i])) { Serial.printf("# chip %s 0x77: no answer\n", names[i]); continue; }
    int id = i2cReadReg8(BMP180_ADDR, 0xD0, *buses[i]);
    Serial.printf("# chip %s 0x77: id 0x%02X -> %s\n", names[i], id < 0 ? 0 : id, pressureChipName(id));
  }
  if (i2cPresent(0x76)) {
    int id = i2cReadReg8(0x76, 0xD0);
    Serial.printf("# chip main 0x76: id 0x%02X -> %s\n", id < 0 ? 0 : id, pressureChipName(id));
  }
  if (i2cPresent(ADDR_MPU)) {
    int w = i2cReadReg8(ADDR_MPU, 0x75);
    Serial.printf("# chip main 0x68: WHO_AM_I = 0x%02X (0x68 = MPU6050)\n", w < 0 ? 0 : w);
  }
}

void handleCommand(char *cmd) {
  // lower-case the command word, split off the argument
  for (char *p = cmd; *p && *p != ' '; p++) *p = (char)tolower((unsigned char)*p);
  char *arg = strchr(cmd, ' ');
  if (arg) { *arg++ = 0; while (*arg == ' ') arg++; }

  if (strcmp(cmd, "help") == 0 || strcmp(cmd, "?") == 0) {
    printHelp();
  } else if (strcmp(cmd, "header") == 0) {
    viewMode = VIEW_CSV;            // the laptop logger sends 'header' at start: always give it CSV
    Serial.println(CSV_HEADER);
  } else if (strcmp(cmd, "tare") == 0) {
    bool force = arg && strcmp(arg, "force") == 0;
    if (dutyPct > 0) Serial.println("# tare refused: stop the fan first (duty must be 0)");
    else if (!force && !fanQuietFor(FAN_QUIET_TARE_MS))
      Serial.printf("# tare refused: the fan is turning (%.0f rpm) or stopped < %lu s ago - unplug its +12 V lead and "
                    "wait (or 'tare force')\n", rpm, (unsigned long)(FAN_QUIET_TARE_MS / 1000));
    else if (!hxOk(millis())) Serial.println("# tare refused: no valid HX711 data (lab supply OUTPUT off / 5V_AUX / ground link?)");
    else startTare(millis());
  } else if (strcmp(cmd, "cal") == 0) {
    if (!arg || !*arg) {
      if (countsPerN == 0.0f) Serial.println("# cal: not set (force = NA)");
      else Serial.printf("# cal: %.3f counts per N\n", countsPerN);
      return;
    }
    char *end = nullptr;
    float f = strtof(arg, &end);
    if (end == arg) f = NAN;            // not a number (e.g. "cal abc") -> refused below
    if (!isfinite(f) || (f != 0.0f && fabsf(f) < 1000.0f)) {
      Serial.println("# cal refused: give counts per newton (expected about 1e5-3e5), or 'cal 0' to clear");
      return;
    }
    countsPerN = f;
    prefs.begin("enr206", false);
    prefs.putFloat("cpn", countsPerN);
    prefs.end();
    if (f == 0.0f) Serial.println("# cal cleared (force = NA), saved to NVS");
    else Serial.printf("# cal set: %.3f counts per N, saved to NVS\n", countsPerN);
  } else if (strcmp(cmd, "duty") == 0) {
    if (!arg || !*arg) { Serial.println("# usage: duty <pct>   (0-100), 'stop' = off"); return; }
    char *end = nullptr;
    float f = strtof(arg, &end);
    if (end == arg) f = NAN;            // not a number (e.g. "duty abc") -> refused below
    if (!isfinite(f)) { Serial.println("# duty refused: not a number"); return; }
    if (!lcdOk && !hxOk(millis())) {
      Serial.println("# duty refused: LCD and HX711 both silent - is the lab supply OUTPUT on?");
      return;
    }
    overridePct = constrain(f, 0.0f, 100.0f);
    if (overridePct < FAN_STOP_PCT) {   // below the stop band = stop (LCD shows '-')
      overrideOn = false;
      dutyPct = 0;
      Serial.println("# fan stopped (duty below 6 %) - type duty <pct> to run again");
      return;
    }
    overrideOn = true;
    Serial.printf("# fan duty target %.1f %% (below %.0f %% = stop)\n",
                  overridePct, FAN_STOP_PCT);
  } else if (strcmp(cmd, "stop") == 0) {
    overrideOn = false;
    dutyPct = 0;            // off now, no ramp down
    Serial.println("# fan stopped (duty 0) - type duty <pct> to run again");
  } else if (strcmp(cmd, "view") == 0) {
    if (arg && strcasecmp(arg, "csv") == 0)       { viewMode = VIEW_CSV;  Serial.println(CSV_HEADER); }
    else if (arg && strcasecmp(arg, "dash") == 0) { viewMode = VIEW_DASH; tDash = millis() - DASH_PERIOD_MS; }
    else if (arg && strcasecmp(arg, "plot") == 0) { viewMode = VIEW_PLOT; }
    else Serial.printf("# view is %s - usage: view csv | view dash | view plot\n",
                       viewMode == VIEW_CSV ? "csv" : (viewMode == VIEW_DASH ? "dash" : "plot"));
  } else if (strcmp(cmd, "i2cscan") == 0) {
    i2cScan();
  } else if (strcmp(cmd, "pzero") == 0) {
    if (dutyPct > 0 || rpm >= 1.0f) Serial.println("# pzero refused: stop the fan and wait until rpm is 0");
    else if (!(bmpOk && bmp2Ok) || isnan(pPa) || isnan(pTestPa)) Serial.println("# pzero refused: both BMP180s needed (0x77 on GPIO21/22 and on GPIO16/17)");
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

  Serial.setTxBufferSize(2048);   // CSV lines and the ~1.6 kB dashboard must not block the loop
  Serial.begin(115200);
  delay(200);
  Serial.println();
  Serial.println("# ENR206 wind tunnel firmware (as built 15 Nov 2026, 1 NTC, lab supply) - classic ESP32 DevKit V1");
  Serial.printf("# Arduino-ESP32 core %d.%d.%d\n", ESP_ARDUINO_VERSION_MAJOR,
                ESP_ARDUINO_VERSION_MINOR, ESP_ARDUINO_VERSION_PATCH);
  Serial.printf("# tach PPR = %.0f (verified 16-17 Nov), PWM %lu Hz inverted (no PWM wire fitted)\n", TACH_PPR,
                (unsigned long)PWM_FREQ_HZ);

  // 2) Inputs
  pinMode(PIN_TACH, INPUT_PULLUP);   // external 10k pull-up R3; internal one is a backup
  attachInterrupt(digitalPinToInterrupt(PIN_TACH), onTachFalling, FALLING);
  pinMode(PIN_HX_SCK, OUTPUT);
  digitalWrite(PIN_HX_SCK, LOW);     // SCK low = HX711 powered up
  pinMode(PIN_HX_DT, INPUT_PULLDOWN);  // if DT is not wired it reads LOW-then-invalid, never random data;
                                      // the level converter 10k pull-up overrides this when fitted
  analogReadResolution(12);

  // 3) I2C devices - each one is optional, nothing here may block the program
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(100000);             // TI PCF8574 (LCD backpack) is rated 100 kHz max - keep the bus at 100 kHz
  // Pull-ups: the modules' own pull-ups are used. R4/R5 4.7k (3.3 V side) are DNP, and
  // R10/R11 4.7k on the LCD (5 V) side are DNP unless the LCD backpack has no pull-ups.
  Wire.setTimeOut(50);
  Wire1.begin(PIN_SDA2, PIN_SCL2);   // second bus: BMP180 #2 only (a BMP180 is always 0x77)
  Wire1.setClock(100000);
  Wire1.setTimeOut(50);

  checkI2cDevices(true);             // missing ones are searched for again every 2 s in loop()
  if (lcdOk) {
    lcdLine(0, "ENR206 TUNNEL");
    lcdLine(1, "STARTING...");
  }

  // 4) Calibration factor from flash (NVS)
  prefs.begin("enr206", false);   // read-write: creates the namespace on a fresh board (no "nvs_open NOT_FOUND" error)
  countsPerN = prefs.isKey("cpn") ? prefs.getFloat("cpn", 0.0f) : 0.0f;   // isKey: no error log when unset
  prefs.end();
  if (countsPerN == 0.0f) Serial.println("# load cell: not calibrated - force = NA (use: cal <counts_per_N>)");
  else Serial.printf("# load cell: %.3f counts per N (from NVS)\n", countsPerN);

  // 5) The fan is off until a 'duty' command. The first tare is NOT started here: it runs
  //    automatically once the HX711 gives valid data and the fan has been stopped for 2 s.
  Serial.println("# fan: no PWM wire in this build - it runs at full speed while its +12 V lead is plugged in");
  Serial.println("#      (unplug that lead to stop it); speed = lab supply voltage; v~ = rpm x 0.00214 m/s");
  Serial.println("# tare: pending - runs by itself once the fan has given no tach pulse for 3 s (fan lead unplugged)");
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
  tControl = tCsv = tRpm = tMpu = tLcd = tDevices = tLcdResync = now;
}

// ------------------------------------------------------------------------------------------
// Loop - nothing here blocks for long; every task runs on its own millis() timer.
// ------------------------------------------------------------------------------------------
void loop() {
  uint32_t now = millis();

  pollSerial();
  pollHx711(now);
  serviceHx711(now);
  bmp180Service(baro1, bmpOk);       // non-blocking pressure / temperature conversions
  bmp180Service(baro2, bmp2Ok);

  if (now - tControl >= CONTROL_PERIOD_MS) {
    // dt is capped at 50 ms so a stalled loop (e.g. the ~1 s LCD re-init) can never skip the slew limit
    updateFanControl(fminf((now - tControl) / 1000.0f, 0.05f));
    tControl = now;
  }

  if (now - tMpu >= MPU_PERIOD_MS) {
    sampleMpu();
    tMpu = now;
  }

  if (now - tRpm >= RPM_PERIOD_MS) {
    updateRpm(now - tRpm);
    finishVibrationWindow();
    pushHistory();                  // 1 s history for 'view dash' (kept in every view)
    // tach fault: fan should be turning but no pulses arrive
    if (dutyPct > 20.0f && tachHz == 0) { if (!tachFaultSinceMs) tachFaultSinceMs = now; }
    else tachFaultSinceMs = 0;
    tRpm = now;
  }

  if (now - tCsv >= CSV_PERIOD_MS) {
    readSlowSensors();
    if (viewMode == VIEW_CSV)       printCsvLine(now);
    else if (viewMode == VIEW_PLOT) printPlotLine();
    tCsv += CSV_PERIOD_MS;
    if (now - tCsv > CSV_PERIOD_MS) tCsv = now;   // fell behind: resynchronise
  }

  if (viewMode == VIEW_DASH && now - tDash >= DASH_PERIOD_MS) {
    printDashboard(now);
    tDash = now;
  }

  if (now - tLcd >= LCD_PERIOD_MS) {
    if (now - tLcdResync >= LCD_RESYNC_MS) {   // clears any garbage left by an electrical glitch
      lcdResync();
      tLcdResync = now;
    }
    updateLcd(now);
    tLcd = now;
  }

  // Last in the loop: finding the LCD can take ~1.1 s, so no other task uses a stale 'now'.
  if (now - tDevices >= DEVICE_CHECK_MS) {
    checkI2cDevices(false);         // LCD / sensors that were missing, or have disappeared
    tDevices = millis();
  }
}
