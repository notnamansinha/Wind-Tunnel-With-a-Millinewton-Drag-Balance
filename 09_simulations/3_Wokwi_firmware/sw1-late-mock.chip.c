// MOCK "SW1 switched on later" for Wokwi (custom chip, Wokwi chips API). Test stimulus only.
// Stands in for the two 5V_AUX loads that are UNPOWERED while SW1 is off:
//   - an LCD I2C backpack at 0x3F (PCF8574A address): NACKs while unpowered, ACKs and ignores
//     all bytes while powered (no display is modelled);
//   - an HX711: while unpowered DOUT is stuck LOW (as through the BSS138 to a dead 5 V side);
//     while powered it behaves like an HX711 at 10 samples/s: DOUT LOW = ready, one bit per
//     SCK rising edge (MSB first), DOUT HIGH on the 25th pulse. The sample value is fixed.
// "SW1 on" at POWER_ON_S, "SW1 off" again at POWER_OFF_S (simulated time).

#include "wokwi-api.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define POWER_ON_S   12
#define POWER_OFF_S  40
#define HX_VALUE     1000      // fixed sample, counts
#define LCD_ADDR     0x3F

typedef struct {
  pin_t sck;
  pin_t dout;
  int   bit;                   // SCK pulses seen in the current read (0 = waiting)
  timer_t tick;
} chip_state_t;

static bool powered(void) {
  uint64_t t = get_sim_nanos();
  return t >= (uint64_t)POWER_ON_S * 1000000000ULL && t < (uint64_t)POWER_OFF_S * 1000000000ULL;
}

// ---- I2C stand-in for the LCD backpack ----
static bool on_i2c_connect(void *user_data, uint32_t address, bool read) { return powered(); }
static uint8_t on_i2c_read(void *user_data) { return 0xFF; }
static bool on_i2c_write(void *user_data, uint8_t data) { return powered(); }
static void on_i2c_disconnect(void *user_data) { }

// ---- HX711 stand-in ----
static void on_sck_change(void *user_data, pin_t pin, uint32_t value) {
  chip_state_t *c = user_data;
  if (!powered()) { pin_write(c->dout, LOW); c->bit = 0; return; }   // stuck LOW
  if (value != HIGH) return;                                         // act on rising edges
  if (c->bit < 24) pin_write(c->dout, (HX_VALUE >> (23 - c->bit)) & 1);
  c->bit++;
  if (c->bit >= 25) pin_write(c->dout, HIGH);                        // 25th pulse: DOUT high
}

static void on_tick(void *user_data) {                               // every 100 ms
  chip_state_t *c = user_data;
  if (!powered()) { pin_write(c->dout, LOW); c->bit = 0; return; }
  if (c->bit == 0 || c->bit >= 25) {                                 // new conversion ready
    c->bit = 0;
    pin_write(c->dout, LOW);
  }
}

void chip_init(void) {
  chip_state_t *c = malloc(sizeof(chip_state_t));
  c->sck = pin_init("SCK", INPUT);
  c->dout = pin_init("DOUT", OUTPUT_LOW);
  c->bit = 0;

  const pin_watch_config_t watch = {
    .user_data = c,
    .edge = BOTH,
    .pin_change = on_sck_change,
  };
  pin_watch(c->sck, &watch);

  const timer_config_t tcfg = { .callback = on_tick, .user_data = c };
  c->tick = timer_init(&tcfg);
  timer_start(c->tick, 100000, true);                                // 100 ms, repeating

  const i2c_config_t i2c = {
    .user_data = c,
    .address = LCD_ADDR,
    .scl = pin_init("SCL", INPUT_PULLUP),
    .sda = pin_init("SDA", INPUT_PULLUP),
    .connect = on_i2c_connect,
    .read = on_i2c_read,
    .write = on_i2c_write,
    .disconnect = on_i2c_disconnect,
  };
  i2c_init(&i2c);
  printf("MOCK SW1-late: LCD 0x3F + HX711 unpowered until %d s, powered until %d s\n",
         POWER_ON_S, POWER_OFF_S);
}
