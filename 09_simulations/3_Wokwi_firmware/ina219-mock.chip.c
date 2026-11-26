// MOCK INA219 for Wokwi (custom chip, Wokwi chips API).
// ENR206 wind tunnel simulation - this is NOT a model of the fan or of the INA219 ADC.
// It holds FIXED measurement registers that represent the fan branch at 12.0 V and 300 mA
// through the module's 0.1 ohm shunt (30.00 mV). Like the real chip, the current and power
// registers are derived from the calibration register the firmware writes:
//   current_reg = shunt_reg * cal / 4096          (INA219 datasheet, current register)
//   power_reg   = current_reg * bus_reg / 5000    (bus_reg = bus voltage in 4 mV LSBs)
// With the Adafruit 32 V / 2 A calibration (cal = 4096): 300.0 mA, 12.000 V, 3600 mW.
// I2C address 0x40 (A0 = A1 = GND). 16-bit registers, MSB first. Values never change.

#include "wokwi-api.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define INA219_ADDR 0x40

#define REG_CONFIG  0
#define REG_SHUNT   1
#define REG_BUS     2
#define REG_POWER   3
#define REG_CURRENT 4
#define REG_CAL     5

// Fixed "measurements"
#define SHUNT_RAW   3000      // 3000 * 10 uV = 30.00 mV -> 300 mA in 0.1 ohm
#define BUS_MV      12000     // 12.000 V at VIN-

typedef struct {
  uint16_t config;
  uint16_t cal;
  uint8_t  ptr;
  bool     expect_ptr;
  int      byte_index;   // 0 = MSB, 1 = LSB
  uint8_t  write_msb;
} chip_state_t;

static uint16_t bus_reg(void) {
  // bits 15..3 = voltage / 4 mV, bit 1 = CNVR (conversion ready), bit 0 = OVF
  return (uint16_t)(((BUS_MV / 4) << 3) | 0x0002);
}

static int16_t current_reg(chip_state_t *c) {
  return (int16_t)(((int32_t)SHUNT_RAW * (int32_t)c->cal) / 4096);
}

static uint16_t power_reg(chip_state_t *c) {
  return (uint16_t)(((int32_t)current_reg(c) * (BUS_MV / 4)) / 5000);
}

static uint16_t read_reg(chip_state_t *c, uint8_t reg) {
  switch (reg) {
    case REG_CONFIG:  return c->config;
    case REG_SHUNT:   return (uint16_t)SHUNT_RAW;
    case REG_BUS:     return bus_reg();
    case REG_POWER:   return power_reg(c);
    case REG_CURRENT: return (uint16_t)current_reg(c);
    case REG_CAL:     return c->cal;
    default:          return 0;
  }
}

static void write_reg(chip_state_t *c, uint8_t reg, uint16_t value) {
  if (reg == REG_CONFIG) {
    if (value & 0x8000) {          // RST bit: back to power-on defaults
      c->config = 0x399F;
      c->cal = 0;
    } else {
      c->config = value;
    }
  } else if (reg == REG_CAL) {
    c->cal = value & 0xFFFE;       // bit 0 is always 0 on the real chip
  }
}

static bool on_i2c_connect(void *user_data, uint32_t address, bool read) {
  chip_state_t *c = user_data;
  c->byte_index = 0;
  if (!read) c->expect_ptr = true;
  return true;  // ACK
}

static uint8_t on_i2c_read(void *user_data) {
  chip_state_t *c = user_data;
  uint16_t v = read_reg(c, c->ptr);
  uint8_t out = (c->byte_index == 0) ? (v >> 8) : (v & 0xFF);
  c->byte_index ^= 1;              // pointer does not auto-increment on the INA219
  return out;
}

static bool on_i2c_write(void *user_data, uint8_t data) {
  chip_state_t *c = user_data;
  if (c->expect_ptr) {
    c->ptr = data;
    c->expect_ptr = false;
    c->byte_index = 0;
    return true;
  }
  if (c->byte_index == 0) {
    c->write_msb = data;
    c->byte_index = 1;
  } else {
    write_reg(c, c->ptr, (uint16_t)((c->write_msb << 8) | data));
    c->byte_index = 0;
  }
  return true;
}

static void on_i2c_disconnect(void *user_data) {
  chip_state_t *c = user_data;
  c->byte_index = 0;
}

void chip_init(void) {
  chip_state_t *c = malloc(sizeof(chip_state_t));
  c->config = 0x399F;
  c->cal = 0;
  c->ptr = 0;
  c->expect_ptr = false;
  c->byte_index = 0;
  c->write_msb = 0;

  const i2c_config_t cfg = {
    .user_data = c,
    .address = INA219_ADDR,
    .scl = pin_init("SCL", INPUT_PULLUP),
    .sda = pin_init("SDA", INPUT_PULLUP),
    .connect = on_i2c_connect,
    .read = on_i2c_read,
    .write = on_i2c_write,
    .disconnect = on_i2c_disconnect,
  };
  i2c_init(&cfg);
  printf("MOCK INA219 at 0x40: fixed 12.0 V, 30.00 mV shunt (300 mA with 0.1 ohm)\n");
}
