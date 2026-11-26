float ntcTemperatureC(float mv) {
  if (mv < NTC_SHORT_MV || mv > NTC_OPEN_MV) return NAN;   // shorted, or open / missing
  float rNtc = NTC_R_TOP * mv / (NTC_SUPPLY_MV - mv);
  float invT = 1.0f / 298.15f + logf(rNtc / NTC_R25) / NTC_BETA;  // beta equation
  return 1.0f / invT - 273.15f;
}

void readSlowSensors() {
  // BMP180 #1: mean of the last 100 ms of conversions, then the shared EMA (both sensors alike)
  if (bmpOk) {
    float pa = bmp180TakePressure(baro1);
    if (!isnan(pa)) pPa = isnan(pPa) ? pa : pPa + BARO_EMA_ALPHA * (pa - pPa);
    if (millis() - baro1.lastGoodMs > BARO_STALE_MS) pPa = NAN;        // answering but no good data: never freeze
    tBmpC = (baro1.haveTemp && millis() - baro1.lastTempMs <= 3000) ? baro1.tC : NAN;
  }
  rho = (!isnan(pPa) && !isnan(tBmpC)) ? pPa / (R_AIR * (tBmpC + 273.15f)) : NAN;

  // Airspeed from the pressure pair
  if (bmp2Ok) {
    float pa = bmp180TakePressure(baro2);
    if (!isnan(pa)) pTestPa = isnan(pTestPa) ? pa : pTestPa + BARO_EMA_ALPHA * (pa - pTestPa);
    if (millis() - baro2.lastGoodMs > BARO_STALE_MS) pTestPa = NAN;
  }
  float dpRaw = (bmpOk && bmp2Ok && !isnan(pPa) && !isnan(pTestPa)) ? pPa - pTestPa : NAN;
  if (!isnan(dpRaw) && fanStoppedForDpZero()) {          // learn / track the zero with no flow
    dpZero = dpZeroOk ? dpZero + DP_ZERO_ALPHA * (dpRaw - dpZero) : dpRaw;
    dpZeroOk = true;
  }
  dpPa = (!isnan(dpRaw) && dpZeroOk) ? dpRaw - dpZero : NAN;
  if (isnan(dpPa) || isnan(rho))  vDp = NAN;
  else if (dpPa < DP_MIN_PA)      vDp = 0;
  else                            vDp = sqrtf(2.0f * dpPa / (rho * DP_K));

