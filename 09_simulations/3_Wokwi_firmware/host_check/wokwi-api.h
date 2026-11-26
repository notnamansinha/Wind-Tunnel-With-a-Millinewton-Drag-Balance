// Minimal host stand-in for the Wokwi chips API, enough to run the MOCK chips under gcc (host check only).
// R3.1: pins, pin watches, timers (hx711-drag-mock). R3.2: + I2C device and attributes (bmp280-mock, fan-tach-mock).
#pragma once
#include <stdint.h>
#include <stdbool.h>
typedef int32_t pin_t;
typedef int32_t timer_t_;
#define timer_t timer_t_
enum { LOW = 0, HIGH = 1 };
enum { INPUT = 0, OUTPUT = 1, INPUT_PULLUP = 2, INPUT_PULLDOWN = 3, ANALOG = 4, OUTPUT_LOW = 16, OUTPUT_HIGH = 17 };
enum { RISING = 1, FALLING = 2, BOTH = 3 };
typedef struct { void *user_data; uint32_t edge; void (*pin_change)(void *user_data, pin_t pin, uint32_t value); } pin_watch_config_t;
typedef struct { void *user_data; void (*callback)(void *user_data); } timer_config_t;
pin_t pin_init(const char *name, uint32_t mode);
void pin_write(pin_t pin, uint32_t value);
uint32_t pin_read(pin_t pin);
bool pin_watch(pin_t pin, const pin_watch_config_t *config);
void pin_watch_stop(pin_t pin);
timer_t timer_init(const timer_config_t *config);
void timer_start(timer_t timer, uint32_t micros, bool repeat);
uint64_t get_sim_nanos(void);

typedef struct {
  void *user_data;
  uint32_t address;
  pin_t scl;
  pin_t sda;
  bool (*connect)(void *user_data, uint32_t address, bool read);
  uint8_t (*read)(void *user_data);
  bool (*write)(void *user_data, uint8_t data);
  void (*disconnect)(void *user_data);
  uint32_t reserved[8];
} i2c_config_t;
typedef uint32_t i2c_dev_t;
i2c_dev_t i2c_init(const i2c_config_t *config);

uint32_t attr_init(const char *name, uint32_t default_value);
uint32_t attr_init_float(const char *name, float default_value);
uint32_t attr_read(uint32_t attr_id);
float attr_read_float(uint32_t attr_id);
