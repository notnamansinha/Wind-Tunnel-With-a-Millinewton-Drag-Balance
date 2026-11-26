void IRAM_ATTR onTachFalling() {
  uint32_t now = micros();
  if (now - tachLastEdgeUs < TACH_DEBOUNCE_US) return;  // too soon after the last edge
  if (digitalRead(PIN_TACH) != LOW) return;              // short glitch, already gone
  portENTER_CRITICAL_ISR(&tachMux);
  tachLastEdgeUs = now;
  tachCount = tachCount + 1;   // (++ on a volatile is deprecated in C++20)
  portEXIT_CRITICAL_ISR(&tachMux);
}

// Called every RPM_PERIOD_MS. Uses edge-to-edge timing for a finer result than counting.
void updateRpm(uint32_t windowMs) {
  portENTER_CRITICAL(&tachMux);
  uint32_t count    = tachCount;
  uint32_t lastEdge = tachLastEdgeUs;
  portEXIT_CRITICAL(&tachMux);

  uint32_t pulses = count - prevTachCount;
  uint32_t spanUs = lastEdge - prevTachEdgeUs;
  if (pulses > 0 && prevEdgeValid && spanUs > 0) {
    // 'pulses' whole periods between the two edges - correct even if the loop was held up
    tachHz = pulses * 1.0e6f / spanUs;
  } else if (pulses > 0) {
    tachHz = pulses * 1000.0f / windowMs;       // first window after a stop: plain count
  } else {
    tachHz = 0;
  }
  rpm = tachHz * 60.0f / TACH_PPR;
  if (pulses > 0) lastTachActivityMs = millis();
  rpmWindows++;

  prevTachCount  = count;
  prevTachEdgeUs = lastEdge;
  prevEdgeValid  = (pulses > 0);
