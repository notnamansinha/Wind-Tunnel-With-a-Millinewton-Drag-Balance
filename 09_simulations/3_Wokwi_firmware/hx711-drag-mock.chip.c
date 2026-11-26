// MOCK HX711 + 1 kg cell + 12 mm cube drag, for Wokwi (custom chip, Wokwi chips API). Test stimulus only (R3.1).
// It closes the loop through the real firmware:
//   GPIO25 PWM (inverted by Q1 in hardware) -> fan duty -> test-section speed (nominal loss case of
//   paper_design.py) -> cube drag 0.5 rho V^2 Cd A -> HX711 counts of the owned 1 kg bar cell -> + noise + drift.
// Numbers from Calibration_and_Data/measurement_chain.py (R3.1):
//   219 000 counts/N (1.0 mV/V, gain 128); drag = 19.2 counts/(m/s)^2 (rho 1.16, Cd 1.05, 144 mm2)
//   -> 307 counts at 4.0 m/s, 480 at 5.0 m/s, 755 at 6.27 m/s (100 % duty);
//   noise 25.4 counts rms per sample with the fan off (HX711 50 nV + bridge), ~26.4 at full speed (vibration).
// The speed follows the duty with a 1 s first-order lag (fan spin-up). DOUT behaves like an HX711 at 10 samples/s:
// LOW = ready, one bit per SCK rising edge (MSB first), HIGH on the 25th pulse.
// The duty is measured from one PWM period every 100 ms: the PWM pin is watched for rising-falling-rising edges
// (sim-time stamps), then the watch stops; no edge within 100 ms = steady level (0 % or 100 %).

#include "wokwi-api.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define OFFSET_COUNTS   84000.0f   // zero of the cell with the model, sting and clamp on it (arbitrary)
#define DRIFT_PER_S     0.06f      // thermal zero drift, counts/s
#define K_DRAG          19.204f    // counts per (m/s)^2 for the 12 mm cube
#define SIGMA_OFF       25.4f
#define SIGMA_ON_FULL   26.4f
#define FAN_STOP_PCT    6.0f
#define TAU_S           1.0f
#define PWM_INVERTED    1

typedef struct { float duty, v; } pt_t;
static const pt_t VTAB[] = {      // duty % -> test-section speed m/s, nominal loss case (measurement_chain.py)
  {6, 1.215f}, {10, 1.426f}, {15, 1.690f}, {20, 1.955f}, {25, 2.222f}, {30, 2.488f}, {35, 2.756f}, {40, 3.024f},
  {45, 3.292f}, {50, 3.561f}, {55, 3.831f}, {60, 4.101f}, {65, 4.371f}, {70, 4.641f}, {75, 4.912f}, {80, 5.183f},
  {85, 5.454f}, {90, 5.725f}, {95, 5.997f}, {100, 6.269f}};

typedef struct {
  pin_t sck, dout, pwm;
  int   bit;            // SCK pulses in the current read (0 = waiting)
  uint32_t sample;      // 24-bit word being shifted out
  timer_t conv;
  int   stage;          // PWM edge capture: 0 wait rise, 1 wait fall, 2 wait rise, 3 done
  uint64_t t_r1, t_f;   // sim ns of the first rising and the falling edge
  float duty;           // fan duty, %
  float v;              // lagged speed, m/s
  float v_reported;     // last speed printed to the chip console
  uint32_t rng;
} chip_state_t;

static float urand(chip_state_t *c) {             // xorshift32, uniform 0..1
  c->rng ^= c->rng << 13; c->rng ^= c->rng >> 17; c->rng ^= c->rng << 5;
  return (c->rng & 0xFFFFFF) / 16777216.0f;
}

static float grand(chip_state_t *c) {             // ~N(0,1): Irwin-Hall, 12 uniforms
  float s = 0;
  for (int i = 0; i < 12; i++) s += urand(c);
  return s - 6.0f;
}

static float speed_for(float duty) {
  if (duty < FAN_STOP_PCT) return 0.0f;
  int n = sizeof(VTAB) / sizeof(VTAB[0]);
  if (duty >= VTAB[n - 1].duty) return VTAB[n - 1].v;
  for (int i = 1; i < n; i++)
    if (duty <= VTAB[i].duty)
      return VTAB[i - 1].v + (VTAB[i].v - VTAB[i - 1].v) * (duty - VTAB[i - 1].duty) / (VTAB[i].duty - VTAB[i - 1].duty);
  return 0.0f;
}

static void on_sck_change(void *user_data, pin_t pin, uint32_t value) {
  chip_state_t *c = user_data;
  if (value != HIGH || (c->bit == 0 && pin_read(c->dout) == HIGH)) return;   // rising edges of a read only
  if (c->bit < 24) pin_write(c->dout, (c->sample >> (23 - c->bit)) & 1);
  c->bit++;
  if (c->bit >= 25) pin_write(c->dout, HIGH);                                // 25th pulse: DOUT high until next conversion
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
  if (c->stage != 3) {                                                       // no full period seen: steady level
    pin_watch_stop(c->pwm);
    set_duty_from_gpio_high(c, pin_read(c->pwm) == HIGH ? 1.0f : 0.0f);
  }
  c->stage = 0;
  const pin_watch_config_t w = { .user_data = c, .edge = BOTH, .pin_change = on_pwm_edge };
  pin_watch(c->pwm, &w);
}

static void on_conversion(void *user_data) {                                 // every 100 ms
  chip_state_t *c = user_data;
  start_pwm_capture(c);                                                      // duty from the last period, next capture
  float t = get_sim_nanos() / 1e9f;
  float vt = speed_for(c->duty);
  c->v += (vt - c->v) * (0.1f / TAU_S);
  float sigma = SIGMA_OFF + (SIGMA_ON_FULL - SIGMA_OFF) * (c->duty / 100.0f) * (c->duty / 100.0f);
  float counts = OFFSET_COUNTS + DRIFT_PER_S * t + K_DRAG * c->v * c->v + sigma * grand(c);
  int32_t s = (int32_t)(counts >= 0 ? counts + 0.5f : counts - 0.5f);
  if (c->bit == 0 || c->bit >= 25) {                                        // not in the middle of a read
    c->sample = (uint32_t)s & 0xFFFFFF;                                      // (a read in progress keeps its word)
    c->bit = 0;
    pin_write(c->dout, LOW);                                                 // data ready
  }
  float dv = c->v - c->v_reported;
  if ((dv > 0.25f || dv < -0.25f) && (vt - c->v < 0.02f && c->v - vt < 0.02f)) {   // report each settled speed once
    printf("MOCK HX711 t=%.1f s: duty %.1f %% -> V %.2f m/s -> cube drag %.0f counts (%.6f N)\n",
           t, c->duty, c->v, K_DRAG * c->v * c->v, K_DRAG * c->v * c->v / 218982.0f);
    c->v_reported = c->v;
  }
}

void chip_init(void) {
  chip_state_t *c = calloc(1, sizeof(chip_state_t));
  c->sck = pin_init("SCK", INPUT);
  c->dout = pin_init("DOUT", OUTPUT_HIGH);
  c->pwm = pin_init("PWM", INPUT);
  c->rng = 0x2061206u;

  const pin_watch_config_t watch = { .user_data = c, .edge = BOTH, .pin_change = on_sck_change };
  pin_watch(c->sck, &watch);

  const timer_config_t conv = { .callback = on_conversion, .user_data = c };
  c->conv = timer_init(&conv);
  timer_start(c->conv, 100000, true);                                        // 10 samples/s

  c->stage = 3;

  printf("MOCK HX711 drag: 1 kg cell, 12 mm cube, 19.2 counts/(m/s)^2, noise 25.4 counts, PWM on GPIO25 (inverted)\n");
}
