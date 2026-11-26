// MOCK BMP280 for Wokwi (custom chip, Wokwi chips API). R3.2: one source, two instances (U5 0x76 and U10 0x77).
// ENR206 wind tunnel simulation - this is NOT a sensor model. It only answers the I2C register
// reads that the Adafruit BMP280 library makes, with numbers taken from the Bosch BMP280
// datasheet worked example (compensation formula section):
//   dig_T1..T3 = 27504, 26435, -1000
//   dig_P1..P9 = 36477, -10685, 3024, 2855, 140, -7, 15500, -14600, 6000
//   adc_T = 519888, adc_P = 415148   ->  T = 25.08 C, p = 100653 Pa  (the "ambient" pressure)
// Chip id 0x58. The temperature never changes.
//
// Attributes (diagram.json "attrs", all optional; decimal numbers):
//   address    118 = 0x76 (U5, SDO -> GND; default) or 119 = 0x77 (U10, SDO -> 3V3)
//   followPwm  0 = fixed ambient pressure (U5; this is exactly the R3.1 mock, default)
//              1 = U10 in the sealed balance box (test-section static pressure):
//                  p = p_ambient + offsetPa - DP_K * 0.5 * RHO * v^2,  DP_K = 1.05, RHO = 1.18 kg/m3,
//                  v = test-section speed from the fan PWM duty on the PWM pin (GPIO25), same duty -> speed table,
//                  6 % stop band and 1 s first-order lag as hx711-drag-mock.chip.c (nominal loss case).
//   offsetPa   constant sensor-to-sensor offset added to this part's pressure, Pa (default 0). The BMP280
//              relative accuracy is +-12 Pa, so a few Pa shows that the firmware's dp zero (auto / 'pzero') works.
// The raw pressure word is found by inverting the Adafruit integer compensation (binary search), so the
// firmware reads the target pressure to within one ADC step (about 0.16 Pa). The new word is latched
// into registers 0xF7-0xF9 at the start of an I2C transaction, never in the middle of a burst read.
// The duty is measured like hx711-drag-mock: one PWM period every 100 ms (rising-falling-rising edges in
// sim time); no edge within 100 ms = steady level (0 % or 100 %). GPIO25 HIGH = Q1 on = fan PWM low (inverted).

#include "wokwi-api.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ADDR_DEFAULT  0x76
#define DP_K          1.05f      // dp = DP_K * q_test (firmware DP_K)
#define RHO           1.18f      // kg/m3 used for the stimulus
#define FAN_STOP_PCT  6.0f
#define TAU_S         1.0f
#define PWM_INVERTED  1
#define ADC_P_AMBIENT 415148     // datasheet example raw pressure
#define ADC_T_FIXED   519888     // datasheet example raw temperature

// Datasheet example calibration (also written to the registers below)
static const uint16_t DIG_T1 = 27504;
static const int16_t  DIG_T2 = 26435, DIG_T3 = -1000;
static const uint16_t DIG_P1 = 36477;
static const int16_t  DIG_P2 = -10685, DIG_P3 = 3024, DIG_P4 = 2855, DIG_P5 = 140, DIG_P6 = -7,
                      DIG_P7 = 15500, DIG_P8 = -14600, DIG_P9 = 6000;

typedef struct { float duty, v; } pt_t;
static const pt_t VTAB[] = {      // duty % -> test-section speed m/s, nominal loss case (= hx711-drag-mock)
  {6, 1.215f}, {10, 1.426f}, {15, 1.690f}, {20, 1.955f}, {25, 2.222f}, {30, 2.488f}, {35, 2.756f}, {40, 3.024f},
  {45, 3.292f}, {50, 3.561f}, {55, 3.831f}, {60, 4.101f}, {65, 4.371f}, {70, 4.641f}, {75, 4.912f}, {80, 5.183f},
  {85, 5.454f}, {90, 5.725f}, {95, 5.997f}, {100, 6.269f}};

typedef struct {
  uint8_t  regs[256];
  uint8_t  ptr;          // register pointer
  bool     expect_ptr;   // first byte of a write transaction is the register address
  uint32_t addr;
  bool     follow;       // U10 mode: pressure follows the fan duty
  float    offset_pa;
  int32_t  adc_p;        // raw pressure word to show from the next transaction on
  int32_t  t_fine;
  double   p_amb;        // compensated pressure of ADC_P_AMBIENT, Pa
  // fan duty capture (follow mode only)
  pin_t    pwm;
  timer_t  tick;
  int      stage;        // 0 wait rise, 1 wait fall, 2 wait rise, 3 done
  uint64_t t_r1, t_f;
  float    duty, v, v_reported;
} chip_state_t;

static void put_u16_le(uint8_t *r, uint8_t reg, uint16_t v) {
  r[reg] = v & 0xFF;
  r[reg + 1] = v >> 8;
}

static void put_adc_p(chip_state_t *c) {        // 20-bit word -> msb / lsb / xlsb[7:4]
  uint32_t a = (uint32_t)c->adc_p & 0xFFFFF;
  c->regs[0xF7] = a >> 12; c->regs[0xF8] = (a >> 4) & 0xFF; c->regs[0xF9] = (a & 0x0F) << 4;
}

static void load_defaults(chip_state_t *c) {
  memset(c->regs, 0, sizeof(c->regs));
  // Calibration words, little-endian, 0x88..0x9F (datasheet example values)
  put_u16_le(c->regs, 0x88, DIG_T1);
  put_u16_le(c->regs, 0x8A, (uint16_t)DIG_T2);
  put_u16_le(c->regs, 0x8C, (uint16_t)DIG_T3);
  put_u16_le(c->regs, 0x8E, DIG_P1);
  put_u16_le(c->regs, 0x90, (uint16_t)DIG_P2);
  put_u16_le(c->regs, 0x92, (uint16_t)DIG_P3);
  put_u16_le(c->regs, 0x94, (uint16_t)DIG_P4);
  put_u16_le(c->regs, 0x96, (uint16_t)DIG_P5);
  put_u16_le(c->regs, 0x98, (uint16_t)DIG_P6);
  put_u16_le(c->regs, 0x9A, (uint16_t)DIG_P7);
  put_u16_le(c->regs, 0x9C, (uint16_t)DIG_P8);
  put_u16_le(c->regs, 0x9E, (uint16_t)DIG_P9);
  c->regs[0xD0] = 0x58;                         // chip id
  c->regs[0xF3] = 0x00;                         // status: not measuring
  put_adc_p(c);                                 // ambient: adc_P = 415148 = 0x655AC -> 65 5A C0
  // adc_T = 519888 = 0x7EED0
  c->regs[0xFA] = 0x7E; c->regs[0xFB] = 0xED; c->regs[0xFC] = 0x00;
}

// ---- Adafruit BMP280 3.0.0 integer compensation (readTemperature / readPressure), used to invert adc_P
static int32_t t_fine_of(int32_t adc_T) {
  int32_t var1 = ((((adc_T >> 3) - ((int32_t)DIG_T1 << 1))) * ((int32_t)DIG_T2)) >> 11;
  int32_t var2 = (((((adc_T >> 4) - ((int32_t)DIG_T1)) * ((adc_T >> 4) - ((int32_t)DIG_T1))) >> 12) *
                  ((int32_t)DIG_T3)) >> 14;
  return var1 + var2;
}

static double pressure_of(int32_t t_fine, int32_t adc_P) {   // Pa
  int64_t var1, var2, p;
  var1 = ((int64_t)t_fine) - 128000;
  var2 = var1 * var1 * (int64_t)DIG_P6;
  var2 = var2 + ((var1 * (int64_t)DIG_P5) << 17);
  var2 = var2 + (((int64_t)DIG_P4) << 35);
  var1 = ((var1 * var1 * (int64_t)DIG_P3) >> 8) + ((var1 * (int64_t)DIG_P2) << 12);
  var1 = (((((int64_t)1) << 47) + var1)) * ((int64_t)DIG_P1) >> 33;
  if (var1 == 0) return 0;
  p = 1048576 - adc_P;
  p = (((p << 31) - var2) * 3125) / var1;
  var1 = (((int64_t)DIG_P9) * (p >> 13) * (p >> 13)) >> 25;
  var2 = (((int64_t)DIG_P8) * p) >> 19;
  p = ((p + var1 + var2) >> 8) + (((int64_t)DIG_P7) << 4);
  return (double)p / 256.0;
}

static int32_t adc_for_pressure(const chip_state_t *c, double target) {   // p falls as adc_P rises
  int32_t lo = 0, hi = 0xFFFFF;
  while (lo < hi) {                                   // smallest adc with p(adc) <= target
    int32_t mid = lo + (hi - lo) / 2;
    if (pressure_of(c->t_fine, mid) <= target) hi = mid; else lo = mid + 1;
  }
  if (lo > 0 && pressure_of(c->t_fine, lo - 1) - target < target - pressure_of(c->t_fine, lo)) lo--;
  return lo;
}

static float dp_of(float v) { return DP_K * 0.5f * RHO * v * v; }

// ---- fan duty -> speed (follow mode)
static float speed_for(float duty) {
  if (duty < FAN_STOP_PCT) return 0.0f;
  int n = sizeof(VTAB) / sizeof(VTAB[0]);
  if (duty >= VTAB[n - 1].duty) return VTAB[n - 1].v;
  for (int i = 1; i < n; i++)
    if (duty <= VTAB[i].duty)
      return VTAB[i - 1].v + (VTAB[i].v - VTAB[i - 1].v) * (duty - VTAB[i - 1].duty) / (VTAB[i].duty - VTAB[i - 1].duty);
  return 0.0f;
}

static void set_duty_from_gpio_high(chip_state_t *c, float gpio_high) {
  c->duty = 100.0f * (PWM_INVERTED ? 1.0f - gpio_high : gpio_high);
}

static void on_pwm_edge(void *user_data, pin_t pin, uint32_t value) {
  chip_state_t *c = user_data;
  uint64_t t = get_sim_nanos();
  if (value == HIGH && c->stage == 0) { c->t_r1 = t; c->stage = 1; }
  else if (value == LOW && c->stage == 1) { c->t_f = t; c->stage = 2; }
  else if (value == HIGH && c->stage == 2) {
    set_duty_from_gpio_high(c, (float)(c->t_f - c->t_r1) / (float)(t - c->t_r1));
    c->stage = 3;
    pin_watch_stop(c->pwm);
  }
}

static void start_pwm_capture(chip_state_t *c) {
  if (c->stage != 3) {                                 // no full period seen: steady level
    pin_watch_stop(c->pwm);
    set_duty_from_gpio_high(c, pin_read(c->pwm) == HIGH ? 1.0f : 0.0f);
  }
  c->stage = 0;
  const pin_watch_config_t w = { .user_data = c, .edge = BOTH, .pin_change = on_pwm_edge };
  pin_watch(c->pwm, &w);
}

static void on_tick(void *user_data) {                 // every 100 ms (follow mode)
  chip_state_t *c = user_data;
  start_pwm_capture(c);
  float vt = speed_for(c->duty);
  c->v += (vt - c->v) * (0.1f / TAU_S);
  c->adc_p = adc_for_pressure(c, c->p_amb + c->offset_pa - dp_of(c->v));
  float dv = c->v - c->v_reported;
  if ((dv > 0.25f || dv < -0.25f) && (vt - c->v < 0.02f && c->v - vt < 0.02f)) {   // each settled speed once
    printf("MOCK BMP280 0x%02X t=%.1f s: duty %.1f %% -> V %.2f m/s -> dp %.2f Pa (p_test %.2f Pa)\n",
           (unsigned)c->addr, get_sim_nanos() / 1e9, c->duty, c->v, dp_of(c->v),
           pressure_of(c->t_fine, c->adc_p));
    c->v_reported = c->v;
  }
}

// ---- I2C
static bool on_i2c_connect(void *user_data, uint32_t address, bool read) {
  chip_state_t *c = user_data;
  if (!read) c->expect_ptr = true;
  put_adc_p(c);                                        // latch the newest word between transactions only
  return true;  // ACK
}

static uint8_t on_i2c_read(void *user_data) {
  chip_state_t *c = user_data;
  return c->regs[c->ptr++];   // auto-increment like the real part
}

static bool on_i2c_write(void *user_data, uint8_t data) {
  chip_state_t *c = user_data;
  if (c->expect_ptr) {
    c->ptr = data;
    c->expect_ptr = false;
    return true;
  }
  if (c->ptr == 0xE0 && data == 0xB6) {        // soft reset
    load_defaults(c);
  } else if (c->ptr == 0xF4 || c->ptr == 0xF5) { // ctrl_meas / config: just store them
    c->regs[c->ptr] = data;
  }                                              // all other registers are read-only here
  c->ptr++;
  return true;
}

static void on_i2c_disconnect(void *user_data) {
  // nothing to do
}

void chip_init(void) {
  chip_state_t *c = calloc(1, sizeof(chip_state_t));
  c->addr = attr_read(attr_init("address", ADDR_DEFAULT));
  c->follow = attr_read(attr_init("followPwm", 0)) != 0;
  c->offset_pa = attr_read_float(attr_init_float("offsetPa", 0.0f));
  c->t_fine = t_fine_of(ADC_T_FIXED);
  c->p_amb = pressure_of(c->t_fine, ADC_P_AMBIENT);
  c->adc_p = (c->offset_pa == 0.0f) ? ADC_P_AMBIENT : adc_for_pressure(c, c->p_amb + c->offset_pa);
  load_defaults(c);
  c->ptr = 0;
  c->expect_ptr = false;

  const i2c_config_t cfg = {
    .user_data = c,
    .address = c->addr,
    .scl = pin_init("SCL", INPUT_PULLUP),
    .sda = pin_init("SDA", INPUT_PULLUP),
    .connect = on_i2c_connect,
    .read = on_i2c_read,
    .write = on_i2c_write,
    .disconnect = on_i2c_disconnect,
  };
  i2c_init(&cfg);

  if (c->follow) {
    c->pwm = pin_init("PWM", INPUT);
    const timer_config_t tc = { .callback = on_tick, .user_data = c };
    c->tick = timer_init(&tc);
    timer_start(c->tick, 100000, true);              // 10 updates/s
    c->stage = 3;
    printf("MOCK BMP280 at 0x%02X (U10, balance box): p = %.2f Pa %+.2f Pa offset - 1.05 * 0.5 * 1.18 * v^2,"
           " v from the GPIO25 duty (inverted)\n", (unsigned)c->addr, c->p_amb, c->offset_pa);
  } else {
    printf("MOCK BMP280 at 0x%02X: fixed datasheet example values (25.08 C, %.2f Pa)\n",
           (unsigned)c->addr, pressure_of(c->t_fine, c->adc_p));
  }
}
