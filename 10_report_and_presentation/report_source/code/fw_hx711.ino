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
