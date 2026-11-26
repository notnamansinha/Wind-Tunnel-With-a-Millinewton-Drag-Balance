// Host check of the R3.2 MOCK chips bmp280-mock.chip.c (two instances: U5 0x76 ambient, U10 0x77 following the
// fan duty, offsetPa 4) and fan-tach-mock.chip.c. Not a Wokwi run: a fake ESP32 drives the PWM pin (25 kHz,
// inverted duty), reads both BMP280s over the I2C callbacks exactly like the Adafruit BMP280 3.0.0 library
// (chip id, 24 calibration bytes, 0xFA temperature, 0xF7 pressure) and applies the library's integer compensation
// to the returned bytes. It counts the tach's falling edges in 1 s windows (firmware RPM_PERIOD_MS) and copies the
// firmware's dp-zero rule: learn / track (EMA 0.05 per 100 ms read) only with duty 0 for 8 s AND rpm < 1.
// Build (MinGW gcc, from this folder):
//   gcc -std=gnu99 -O1 -I. -Dchip_init=bmp_chip_init -c ../bmp280-mock.chip.c -o bmp.o
//   gcc -std=gnu99 -O1 -I. -Dchip_init=tach_chip_init -c ../fan-tach-mock.chip.c -o tach.o
//   gcc -std=gnu99 -O1 -I. bmp280_dp_host_check.c bmp.o tach.o -o bmp280_dp_host_check.exe -lm
#include <stdio.h>
#include <string.h>
#include <math.h>
#include "wokwi-api.h"

void bmp_chip_init(void);
void tach_chip_init(void);

// ------------------------------------------------------------------ stub of the chips API
static uint64_t now_ns;
#define NP 32
static const char *pname[NP]; static uint32_t plevel[NP]; static int npins;
static pin_watch_config_t pwatch[NP]; static bool pwatched[NP];
static int tach_pin = -1; static uint64_t tach_falls; static uint32_t tach_level = 1;
#define NT 8
static timer_config_t tcfg[NT]; static uint64_t tper[NT], tnext[NT]; static bool trep[NT], tact[NT]; static int ntim;
static double fan_duty = 0;                     // what the "firmware" commands, %
static i2c_config_t dev[4]; static int ndev;
static const char *attr_names[4]; static double attr_vals[4]; static int nattr_cfg;   // current instance's attrs
#define NA 16
static double attr_store[NA]; static int nattr;

pin_t pin_init(const char *n, uint32_t m) {
  pname[npins] = n; plevel[npins] = (m == OUTPUT_HIGH || m == INPUT_PULLUP);
  if (!strcmp(n, "TACH")) tach_pin = npins;
  return npins++;
}
void pin_write(pin_t p, uint32_t v) {
  if (p == tach_pin && tach_level == 1 && v == 0) tach_falls++;
  if (p == tach_pin) tach_level = v;
  plevel[p] = v;
}
static bool is_pwm(pin_t p) { return !strcmp(pname[p], "PWM"); }
uint32_t pin_read(pin_t p) {
  if (is_pwm(p)) {                      // GPIO25: 25 kHz, GPIO duty = 100 - fan duty (Q1 inverts)
    double ph = fmod(now_ns / 1000.0, 40.0) / 40.0;
    return ph < (100.0 - fan_duty) / 100.0;
  }
  return plevel[p];
}
bool pin_watch(pin_t p, const pin_watch_config_t *c) { pwatch[p] = *c; pwatched[p] = true; return true; }
void pin_watch_stop(pin_t p) { pwatched[p] = false; }
timer_t timer_init(const timer_config_t *c) { tcfg[ntim] = *c; return ntim++; }
void timer_start(timer_t t, uint32_t us, bool r) { tper[t] = us * 1000ULL; tnext[t] = now_ns + tper[t]; trep[t] = r; tact[t] = true; }
uint64_t get_sim_nanos(void) { return now_ns; }
i2c_dev_t i2c_init(const i2c_config_t *c) { dev[ndev] = *c; return ndev++; }
static uint32_t attr_new(const char *name, double def) {
  double v = def;
  for (int i = 0; i < nattr_cfg; i++) if (!strcmp(attr_names[i], name)) v = attr_vals[i];
  attr_store[nattr] = v; return nattr++;
}
uint32_t attr_init(const char *name, uint32_t d) { return attr_new(name, d); }
uint32_t attr_init_float(const char *name, float d) { return attr_new(name, d); }
uint32_t attr_read(uint32_t id) { return (uint32_t)attr_store[id]; }
float attr_read_float(uint32_t id) { return (float)attr_store[id]; }

static void play_pwm_edges(void) {      // a chip just (re)started its PWM watch: play it the next period
  for (int p = 0; p < npins; p++) {
    if (!is_pwm(p) || !pwatched[p] || fan_duty <= 0 || fan_duty >= 100) continue;
    uint64_t T = 40000, base = now_ns, r1 = (now_ns / T + 1) * T, f = r1 + (uint64_t)((100.0 - fan_duty) / 100.0 * T);
    now_ns = r1; pwatch[p].pin_change(pwatch[p].user_data, p, HIGH);
    if (pwatched[p]) { now_ns = f; pwatch[p].pin_change(pwatch[p].user_data, p, LOW); }
    if (pwatched[p]) { now_ns = r1 + T; pwatch[p].pin_change(pwatch[p].user_data, p, HIGH); }
    now_ns = base;
  }
}
static void advance_to(uint64_t t) {    // fire timers in time order
  for (;;) {
    int k = -1; uint64_t tm = t;
    for (int i = 0; i < ntim; i++) if (tact[i] && tnext[i] <= tm) { tm = tnext[i]; k = i; }
    if (k < 0) break;
    now_ns = tm;
    if (trep[k]) tnext[k] += tper[k]; else tact[k] = false;
    tcfg[k].callback(tcfg[k].user_data);
    play_pwm_edges();
  }
  now_ns = t;
}

// ------------------------------------------------------------------ fake ESP32 + Adafruit BMP280 library
static i2c_config_t *find_dev(uint32_t a) { for (int i = 0; i < ndev; i++) if (dev[i].address == a) return &dev[i]; return NULL; }
static void i2c_read_regs(uint32_t a, uint8_t reg, uint8_t *buf, int n) {
  i2c_config_t *d = find_dev(a);
  d->connect(d->user_data, a, false); d->write(d->user_data, reg); d->disconnect(d->user_data);
  d->connect(d->user_data, a, true); for (int i = 0; i < n; i++) buf[i] = d->read(d->user_data); d->disconnect(d->user_data);
}
static void i2c_write_reg(uint32_t a, uint8_t reg, uint8_t v) {
  i2c_config_t *d = find_dev(a);
  d->connect(d->user_data, a, false); d->write(d->user_data, reg); d->write(d->user_data, v); d->disconnect(d->user_data);
}
typedef struct { uint32_t addr; uint16_t T1, P1; int16_t T2, T3, P2, P3, P4, P5, P6, P7, P8, P9; int32_t t_fine; } bmp_t;
static int bmp_begin(bmp_t *b, uint32_t a) {
  uint8_t id, c[24];
  b->addr = a;
  i2c_read_regs(a, 0xD0, &id, 1);
  if (id != 0x58) return 0;
  i2c_read_regs(a, 0x88, c, 24);
#define U16(i) ((uint16_t)(c[i] | (c[i + 1] << 8)))
  b->T1 = U16(0); b->T2 = U16(2); b->T3 = U16(4); b->P1 = U16(6); b->P2 = U16(8); b->P3 = U16(10);
  b->P4 = U16(12); b->P5 = U16(14); b->P6 = U16(16); b->P7 = U16(18); b->P8 = U16(20); b->P9 = U16(22);
  i2c_write_reg(a, 0xF5, (3 << 5) | (4 << 2));   // standby 62.5 ms (0b001 in the lib = 63 ms), IIR 16 - stored only
  i2c_write_reg(a, 0xF4, (2 << 5) | (5 << 2) | 3);
  return 1;
}
static int32_t read20(uint32_t a, uint8_t reg) { uint8_t r[3]; i2c_read_regs(a, reg, r, 3); return (((int32_t)r[0] << 16) | (r[1] << 8) | r[2]) >> 4; }
static float bmp_temp(bmp_t *b) {
  int32_t adc_T = read20(b->addr, 0xFA);
  int32_t var1 = ((((adc_T >> 3) - ((int32_t)b->T1 << 1))) * ((int32_t)b->T2)) >> 11;
  int32_t var2 = (((((adc_T >> 4) - ((int32_t)b->T1)) * ((adc_T >> 4) - ((int32_t)b->T1))) >> 12) * ((int32_t)b->T3)) >> 14;
  b->t_fine = var1 + var2;
  return ((b->t_fine * 5 + 128) >> 8) / 100.0f;
}
static float bmp_pressure(bmp_t *b) {        // Adafruit_BMP280::readPressure() (3.0.0)
  int64_t var1, var2, p;
  bmp_temp(b);
  int32_t adc_P = read20(b->addr, 0xF7);
  var1 = ((int64_t)b->t_fine) - 128000;
  var2 = var1 * var1 * (int64_t)b->P6;
  var2 = var2 + ((var1 * (int64_t)b->P5) << 17);
  var2 = var2 + (((int64_t)b->P4) << 35);
  var1 = ((var1 * var1 * (int64_t)b->P3) >> 8) + ((var1 * (int64_t)b->P2) << 12);
  var1 = (((((int64_t)1) << 47) + var1)) * ((int64_t)b->P1) >> 33;
  if (var1 == 0) return 0;
  p = 1048576 - adc_P;
  p = (((p << 31) - var2) * 3125) / var1;
  var1 = (((int64_t)b->P9) * (p >> 13) * (p >> 13)) >> 25;
  var2 = (((int64_t)b->P8) * p) >> 19;
  p = ((p + var1 + var2) >> 8) + (((int64_t)b->P7) << 4);
  return (float)p / 256;
}

// same duty -> speed table as the mocks (expected values)
static const double VT[][2] = {{6, 1.215}, {10, 1.426}, {15, 1.690}, {20, 1.955}, {25, 2.222}, {30, 2.488}, {35, 2.756},
  {40, 3.024}, {45, 3.292}, {50, 3.561}, {55, 3.831}, {60, 4.101}, {65, 4.371}, {70, 4.641}, {75, 4.912}, {80, 5.183},
  {85, 5.454}, {90, 5.725}, {95, 5.997}, {100, 6.269}};
static double speed_exp(double d) {
  if (d < 6) return 0;
  for (int i = 1; i < 20; i++) if (d <= VT[i][0]) return VT[i - 1][1] + (VT[i][1] - VT[i - 1][1]) * (d - VT[i - 1][0]) / (VT[i][0] - VT[i - 1][0]);
  return VT[19][1];
}

int main(void) {
  static const char *n5[] = {"address", "followPwm"}; static double v5[] = {118, 0};
  static const char *n10[] = {"address", "followPwm", "offsetPa"}; static double v10[] = {119, 1, 4.0};
  memcpy(attr_names, n5, sizeof n5); memcpy(attr_vals, v5, sizeof v5); nattr_cfg = 2; bmp_chip_init();
  memcpy(attr_names, n10, sizeof n10); memcpy(attr_vals, v10, sizeof v10); nattr_cfg = 3; bmp_chip_init();
  nattr_cfg = 0; tach_chip_init();

  bmp_t u5, u10;
  int ok5 = bmp_begin(&u5, 0x76), ok10 = bmp_begin(&u10, 0x77);
  printf("begin: 0x76 %s, 0x77 %s\n", ok5 ? "ok" : "FAIL", ok10 ? "ok" : "FAIL");

  // schedule: duty %, seconds; 'p' = send pzero at the end of this segment
  const struct { double duty, secs; int pzero_mid, pzero_end; } S[] = {
    {0, 12, 0, 0}, {58.15, 15, 1, 0}, {0, 15, 0, 1}, {76.65, 15, 0, 0}, {0, 15, 0, 0},
    {100, 15, 1, 0}, {0, 15, 0, 0}, {10, 15, 0, 0}, {0, 15, 0, 0}};
  const int NS = sizeof S / sizeof S[0];
  const float DP_K = 1.05f, ALPHA = 0.05f, DP_MIN = 0.3f, R_AIR = 287.05f;
  float dpZero = 0; int dpZeroOk = 0; double t_zero_first = -1;
  double last_nonzero = -1e9 /* never */, t0 = 0;
  uint64_t falls_prev = 0; double rpm = 0, next_rpm = 1.0;
  int fails = 0, pass = 0;
  double p5_min = 1e9, p5_max = 0;

  for (int s = 0; s < NS; s++) {
    fan_duty = S[s].duty;
    double sum_dp = 0, sum_v = 0, sum_rpm = 0, sum_p10 = 0; int n = 0;
    double t_rpm0 = -1; int nozero_rows = 0;
    for (double t = t0 + 0.1; t <= t0 + S[s].secs + 1e-9; t += 0.1) {
      advance_to((uint64_t)(t * 1e9 + 0.5));
      if (t + 1e-9 >= next_rpm) { rpm = (tach_falls - falls_prev) * 30.0; falls_prev = tach_falls; next_rpm += 1.0; }  // 2 PPR, 1 s
      if (fan_duty > 0) last_nonzero = t;
      float T5 = bmp_temp(&u5), p5 = bmp_pressure(&u5), p10 = bmp_pressure(&u10);
      if (p5 < p5_min) p5_min = p5;
      if (p5 > p5_max) p5_max = p5;
      float rho = p5 / (R_AIR * (T5 + 273.15f));
      float dpRaw = p5 - p10;
      int stopped = fan_duty == 0 && (t - (last_nonzero < 0 ? 0 : last_nonzero)) >= 8.0 - 1e-9 && rpm < 1.0;
      if (stopped) { dpZero = dpZeroOk ? dpZero + ALPHA * (dpRaw - dpZero) : dpRaw; if (!dpZeroOk) t_zero_first = t; dpZeroOk = 1; }
      if (!dpZeroOk) nozero_rows++;
      float dp = dpZeroOk ? dpRaw - dpZero : NAN;
      float v = isnan(dp) ? NAN : (dp < DP_MIN ? 0 : sqrtf(2 * dp / (rho * DP_K)));
      if (fan_duty == 0 && t_rpm0 < 0 && rpm < 1.0 && t - t0 > 0.05) t_rpm0 = t - t0;
      if (t - t0 > 5.0 && !isnan(dp)) { sum_dp += dp; sum_v += v; sum_rpm += rpm; sum_p10 += p10; n++; }
      if (S[s].pzero_mid && fabs(t - (t0 + S[s].secs / 2)) < 0.05) {
        if (fan_duty > 0 || rpm >= 1.0) printf("  t=%.1f s pzero -> refused: stop the fan and wait until rpm is 0 (duty %.2f %%, rpm %.0f)\n", t, fan_duty, rpm);
        else printf("  t=%.1f s pzero -> accepted (unexpected)\n", t);
      }
      if (S[s].pzero_end && fabs(t - (t0 + S[s].secs)) < 0.05) {
        if (fan_duty > 0 || rpm >= 1.0) printf("  t=%.1f s pzero -> refused (unexpected)\n", t);
        else { dpZero = dpRaw; dpZeroOk = 1; printf("  t=%.1f s pzero -> dp zero = %.2f Pa (p_settle - p_test with no flow; offsetPa 4 -> expect -4.0 +- 0.2)\n", t, dpZero); }
      }
    }
    double ve = speed_exp(S[s].duty), dpe = 1.05 * 0.5 * 1.18 * ve * ve;
    double m_dp = sum_dp / n, m_v = sum_v / n, m_rpm = sum_rpm / n;
    double rho_fw = 100653.25 / (287.05 * (25.08 + 273.15));
    double vdp_e = dpe < 0.3 ? 0 : sqrt(2 * dpe / (rho_fw * 1.05)), rpm_e = 3000.0 * ve / 6.269;
    int ok_dp = fabs(m_dp - dpe) <= 0.2, ok_rpm = fabs(m_rpm - rpm_e) <= 0.01 * rpm_e + 30;
    printf("seg %d t %5.1f-%5.1f s duty %6.2f %%: p_test %.2f Pa, dp %6.2f Pa (exp %6.2f), v_dp %5.3f m/s (exp %5.3f), rpm %5.0f (exp %5.0f)%s -> %s\n",
           s, t0, t0 + S[s].secs, S[s].duty, sum_p10 / n, m_dp, dpe, m_v, vdp_e, m_rpm, rpm_e,
           nozero_rows ? "  [DP_NOZERO in the first rows]" : "",
           (ok_dp && ok_rpm) ? "PASS" : "FAIL");
    if (S[s].duty == 0 && s > 0) printf("      rpm reads 0 at %.1f s after duty 0 (tach stops below 0.1 m/s; zero tracking resumes 8 s after duty 0)\n", t_rpm0);
    (ok_dp && ok_rpm) ? pass++ : fails++;
    t0 += S[s].secs;
  }
  printf("dp zero first learnt at t = %.1f s (expected 8.0-9.0 s: duty 0 from boot, tach stopped)\n", t_zero_first);
  printf("U5 (0x76) pressure over the whole run: %.2f .. %.2f Pa (expected constant 100653.25)\n", p5_min, p5_max);
  int ok_amb = fabs(p5_min - 100653.25) < 0.01 && fabs(p5_max - 100653.25) < 0.01;
  int ok_zero = t_zero_first >= 7.95 && t_zero_first <= 9.05;   // first 100 ms read at or after 8 s
  printf("summary: %d/%d segments PASS, U5 ambient %s, auto zero %s\n", pass, NS, ok_amb ? "PASS" : "FAIL", ok_zero ? "PASS" : "FAIL");
  return (fails || !ok_amb || !ok_zero || !ok5 || !ok10) ? 1 : 0;
}
