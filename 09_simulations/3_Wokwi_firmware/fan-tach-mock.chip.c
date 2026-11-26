// MOCK fan tach that follows the fan PWM duty, for Wokwi (custom chip, Wokwi chips API). Test stimulus only (R3.2).
// Replaces the fixed 100 Hz clock generator in diagram_drag_steps.json so that rpm reads 0 when the fan has
// stopped. The firmware learns the airspeed (dp) zero only with duty 0 for 8 s AND rpm 0, and 'pzero' is refused
// while rpm > 0, so a fixed clock would keep DP_NOZERO (0x4000) set for the whole run.
//   duty (GPIO25, inverted by Q1) -> test-section speed v (same table, 6 % stop band and 1 s first-order lag as
//   hx711-drag-mock.chip.c) -> tach frequency = 100 Hz * v / 6.269 m/s (100 Hz = 3000 rpm at the assumed
//   2 PPR at 100 % duty, the R3.1 clock value). Below v = 0.1 m/s the rotor counts as stopped: TACH stays HIGH
//   (open-collector output released, pull-up R3). From 6.27 m/s that takes about 4.1 s after duty 0.
// The duty is measured like hx711-drag-mock: one PWM period every 100 ms.

#include "wokwi-api.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define FAN_STOP_PCT  6.0f
#define TAU_S         1.0f
#define PWM_INVERTED  1
#define TACH_HZ_FULL  100.0f     // at 100 % duty
#define V_FULL        6.269f     // m/s at 100 % duty
#define V_STOPPED     0.1f       // m/s: below this no tach pulses

typedef struct { float duty, v; } pt_t;
static const pt_t VTAB[] = {      // duty % -> test-section speed m/s, nominal loss case (= hx711-drag-mock)
  {6, 1.215f}, {10, 1.426f}, {15, 1.690f}, {20, 1.955f}, {25, 2.222f}, {30, 2.488f}, {35, 2.756f}, {40, 3.024f},
  {45, 3.292f}, {50, 3.561f}, {55, 3.831f}, {60, 4.101f}, {65, 4.371f}, {70, 4.641f}, {75, 4.912f}, {80, 5.183f},
  {85, 5.454f}, {90, 5.725f}, {95, 5.997f}, {100, 6.269f}};

typedef struct {
  pin_t pwm, tach;
  timer_t tick, edge;
  int   stage;              // PWM capture: 0 wait rise, 1 wait fall, 2 wait rise, 3 done
  uint64_t t_r1, t_f;
  float duty, v;
  bool  running;            // tach edge timer active
  bool  level;              // current TACH level
} chip_state_t;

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
  if (c->stage != 3) {
    pin_watch_stop(c->pwm);
    set_duty_from_gpio_high(c, pin_read(c->pwm) == HIGH ? 1.0f : 0.0f);
  }
  c->stage = 0;
  const pin_watch_config_t w = { .user_data = c, .edge = BOTH, .pin_change = on_pwm_edge };
  pin_watch(c->pwm, &w);
}

static uint32_t half_period_us(const chip_state_t *c) {
  float f = TACH_HZ_FULL * c->v / V_FULL;
  return (uint32_t)(500000.0f / f);
}

static void on_edge(void *user_data) {             // one-shot: toggle TACH, re-arm with the current speed
  chip_state_t *c = user_data;
  if (c->v < V_STOPPED) {                          // rotor stopped: release the line (HIGH) and stop
    c->level = true; pin_write(c->tach, HIGH); c->running = false;
    printf("MOCK tach t=%.1f s: stopped (duty %.1f %%), rpm reads 0\n", get_sim_nanos() / 1e9, c->duty);
    return;
  }
  c->level = !c->level;
  pin_write(c->tach, c->level ? HIGH : LOW);
  timer_start(c->edge, half_period_us(c), false);
}

static void on_tick(void *user_data) {             // every 100 ms
  chip_state_t *c = user_data;
  start_pwm_capture(c);
  float vt = speed_for(c->duty);
  c->v += (vt - c->v) * (0.1f / TAU_S);
  if (!c->running && c->v >= V_STOPPED) {          // spin-up: start the pulse train
    c->running = true;
    printf("MOCK tach t=%.1f s: running (duty %.1f %%)\n", get_sim_nanos() / 1e9, c->duty);
    timer_start(c->edge, half_period_us(c), false);
  }
}

void chip_init(void) {
  chip_state_t *c = calloc(1, sizeof(chip_state_t));
  c->pwm = pin_init("PWM", INPUT);
  c->tach = pin_init("TACH", OUTPUT_HIGH);
  c->level = true;
  const timer_config_t tk = { .callback = on_tick, .user_data = c };
  c->tick = timer_init(&tk);
  const timer_config_t te = { .callback = on_edge, .user_data = c };
  c->edge = timer_init(&te);
  c->stage = 3;
  timer_start(c->tick, 100000, true);
  printf("MOCK fan tach: follows the GPIO25 duty (inverted), 100 Hz = 3000 rpm (2 PPR) at 100 %%, 0 rpm when stopped\n");
}
