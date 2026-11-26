// Host check of hx711-drag-mock.chip.c: a fake ESP32 drives the PWM pin (25 kHz, inverted duty) and reads the
// HX711 protocol (wait DOUT LOW, 25 SCK pulses, MSB first) at 10 Hz through an off/on/off schedule; prints step means.
#include <stdio.h>
#include <string.h>
#include <math.h>
#include "wokwi-api.h"
static uint64_t now_ns;
static const char *names[8]; static uint32_t level[8]; static int npins;
static pin_watch_config_t watch[8]; static bool watched[8];
static timer_config_t tcfg[4]; static uint64_t tper[4], tnext[4]; static int ntim;
static double fan_duty = 0;            // what the "firmware" commands
pin_t pin_init(const char *n, uint32_t m) { names[npins] = n; level[npins] = (m == OUTPUT_HIGH); return npins++; }
static int idx(const char *n) { for (int i = 0; i < npins; i++) if (!strcmp(names[i], n)) return i; return -1; }
void pin_write(pin_t p, uint32_t v) { level[p] = v; }
uint32_t pin_read(pin_t p) {
  if (p == idx("PWM")) {               // GPIO25: 25 kHz, GPIO duty = 100 - fan duty (Q1 inverts)
    double ph = fmod(now_ns / 1000.0, 40.0) / 40.0;
    return ph < (100.0 - fan_duty) / 100.0;
  }
  return level[p];
}
bool pin_watch(pin_t p, const pin_watch_config_t *c) { watch[p] = *c; watched[p] = true; return true; }
void pin_watch_stop(pin_t p) { watched[p] = false; }
timer_t timer_init(const timer_config_t *c) { tcfg[ntim] = *c; return ntim++; }
void timer_start(timer_t t, uint32_t us, bool r) { tper[t] = us * 1000ULL; tnext[t] = now_ns + tper[t]; }
uint64_t get_sim_nanos(void) { return now_ns; }
void chip_init(void);
static void sck(int v) { int p = idx("SCK"); level[p] = v; if (watched[p]) watch[p].pin_change(watch[p].user_data, p, v); }
static void advance_to(uint64_t t) {   // fire timers in order
  for (;;) {
    int k = -1; uint64_t tm = t;
    for (int i = 0; i < ntim; i++) if (tper[i] && tnext[i] <= tm) { tm = tnext[i]; k = i; }
    if (k < 0) break;
    now_ns = tm; tnext[k] += tper[k]; tcfg[k].callback(tcfg[k].user_data);
    int pw = idx("PWM");                 // the chip just (re)started its PWM watch: play the next edges to it
    if (watched[pw] && fan_duty > 0 && fan_duty < 100) {
      uint64_t T = 40000, base = now_ns, r1 = (now_ns / T + 1) * T, f = r1 + (uint64_t)((100.0 - fan_duty) / 100.0 * T);
      now_ns = r1; watch[pw].pin_change(watch[pw].user_data, pw, HIGH);
      if (watched[pw]) { now_ns = f; watch[pw].pin_change(watch[pw].user_data, pw, LOW); }
      if (watched[pw]) { now_ns = r1 + T; watch[pw].pin_change(watch[pw].user_data, pw, HIGH); }
      now_ns = base;
    }
  }
  now_ns = t;
}
int main(void) {
  chip_init();
  const double sched[][2] = {{0, 10}, {58.15, 10}, {0, 10}, {76.65, 10}, {0, 10}, {100, 10}, {0, 10}};
  double t0 = 0; int nseg = 7;
  double sum[7] = {0}; int n[7] = {0}; int bad = 0, notready = 0;
  for (int s = 0; s < nseg; s++) {
    fan_duty = sched[s][0];
    for (double t = t0 + 0.0005; t < t0 + sched[s][1]; t += 0.1) {
      advance_to((uint64_t)(t * 1e9));
      if (pin_read(idx("DOUT")) != LOW) { notready++; continue; }   // first call is before the first conversion
      uint32_t v = 0;
      for (int i = 0; i < 24; i++) { sck(1); now_ns += 6000; v = (v << 1) | pin_read(idx("DOUT")); sck(0); now_ns += 6000; }
      sck(1); now_ns += 6000; sck(0); now_ns += 6000;
      if (pin_read(idx("DOUT")) != HIGH) bad++;
      int32_t x = (v & 0x800000) ? (int32_t)(v | 0xFF000000u) : (int32_t)v;
      if (t - t0 >= 3.0) { sum[s] += x; n[s]++; }       // 3 s settling, as reduce_bracketed.py
    }
    t0 += sched[s][1];
  }
  printf("segment means (counts, after 3 s settling):\n");
  for (int s = 0; s < nseg; s++) printf("  seg %d duty %6.2f %%: n %d mean %.1f\n", s, sched[s][0], n[s], sum[s] / n[s]);
  const double expect[] = {307.3, 480.1, 755.0};
  for (int k = 0; k < 3; k++) {
    int on = 1 + 2 * k;
    double step = sum[on] / n[on] - 0.5 * (sum[on - 1] / n[on - 1] + sum[on + 1] / n[on + 1]);
    printf("step %d (duty %.2f %%): %.1f counts, expected %.1f (cube drag at %.2f m/s) -> %s\n", k + 1, sched[on][0], step, expect[k],
           (const double[]){4.0, 5.0, 6.27}[k], fabs(step - expect[k]) < 15 ? "PASS" : "FAIL");
  }
  printf("reads skipped because DOUT was not ready: %d (expected 1: the read at t = 0.0005 s, before the first 100 ms conversion)\n", notready);
  printf("protocol errors (DOUT not HIGH after the 25th pulse): %d\n", bad);
  return 0;
}
