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
