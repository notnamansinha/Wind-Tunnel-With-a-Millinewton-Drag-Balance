# ENR206 wind tunnel - electrical design notes (source of truth)

Revision R3.2, 31 Oct - 3 Nov 2026 - final purchased parts (frozen; no substitutions). R3.2 adds the second BMP280 (U10) of the
Amazon 2-pack as an airspeed sensor (no anemometer is available): see 'Airspeed pair' below.
Master connection list: `design/electrical_connections.csv` (every external part, every pin, net, status).
Status values: OK, HOLD (do not build until confirmed - only the heated probe now), DNP (do not populate), OPTIONAL.
`Circuit/build_circuit.py` refuses to build if the CSV uses a part that was not bought or more of a part than was bought.

## Parts (R3.1, frozen)
- Owned: ESP32 DevKit V1 30-pin micro-USB (U1); JHD162A 16x2 + black "MH" PCF8574 backpack, 0x27/0x3F, own pull-ups (DS1);
  green HX711, 4-pin header VCC/SCK/DT/GND (U4); GY-521 MPU6050 (U6, optional); SG90 (J4, optional); 830-point breadboard;
  1 kg bar load cell, red E+ / black E- / green A+ (S+) / white A- (S-) (LC1).
- Bought: Arctic P12 Pro (FAN1); RIVER FOX 12 V 2 A 5.5 x 2.1 adapter; LM2596 x2 (U2 = 5V_AUX, U9 = optional SG90 supply);
  GY-BMP280 6-pin, pack of 2 (U5 settling-chamber pod, U10 balance box); DC jack screw terminal (J1); 1 A 5x20 fuse x3 (F1 + 2 spares) in a PCB 5x20 holder with lid;
  1N5822 (D1); KCD1-101 (SW1); ONE 4-ch bidirectional level converter with 10 k pull-ups (U3); 2N2222A from ALJ, pinout E-B-C
  (Q1); metal-film resistors 1 k x1 (R1), 10 k x4 (R2 R3 R6 R9), 4.7 k x4 (R7 + spares for DNP R4/R5/R10/R11), 47 k x1 (R8);
  Murata 0.1 uF x3 (C3 C4 C5); Rubycon 100 uF 25 V x1 (C1); 10 k pot (RV1); HaiWang MF58 10 k B3950 glass NTC (RT1);
  INA219 CJMCU-219 0.1 ohm (U7); 1x40 header; 5x7 cm perfboard (24 x 18 holes expected - count them); Dupont M-F 30 cm x40 and M-M 20 cm x40; 140-pc 22 AWG solid
  U-kit; silicone 22 AWG red 2 m + black 2 m; M3 x 6 heat-set inserts.
- NOT bought, so not in the design: 1000 uF C2, a second level converter (old U8), F-F jumpers, an inline fuse holder, SS34.

## Architecture
- 12 V / 2 A adapter -> J1 DC jack -> F1 1 A fuse (PCB holder on the perfboard) -> D1 1N5822 Schottky (reverse polarity,
  ~0.4 V) -> SW1 KCD1-101 rocker -> 12V_SW.
- 12V_SW -> INA219 VIN+ ; VIN- -> 12V_FAN -> fan pin 2. INA219 measures fan power only.
- 12V_SW -> LM2596 U2 set to 5.00 V (measure before loads) -> 5V_AUX: LCD backpack, HX711, converter HV.
- ESP32 powered from laptop USB only (serial + power). Common ground everywhere. Never connect 5V_AUX to the ESP32 VIN/5V pin.
- 3.3 V devices from the ESP32 3V3 pin: BMP280, INA219 logic, MPU6050, NTC divider, knob, tach pull-up, converter LV.
- Fan control: GPIO25 -> R1 1k -> Q1 2N2222A base; R2 10k base-GND; emitter GND; collector -> fan pin 4 (open collector).
  ALJ 2N2222A pinout E-B-C: flat face toward you, legs down: E, B, C.
  25 kHz LEDC PWM, duty INVERTED in firmware (GPIO high = transistor on = fan PWM low).
  Fan pin 3 tach (open collector) -> R3 10k pull-up to 3.3 V -> GPIO27. RPM = 60 * f / PPR, PPR = 2 assumed (verify).
  If USB/firmware is lost, Q1 turns off and the fan input floats high = full speed. SW1 is the hardware stop.
- Knob: 10k pot 3V3-wiper-GND -> GPIO34 (ADC1), C3 100 nF. Off-at-start interlock: fan stays off until knob is turned to zero once.
- I2C bus 3.3 V on GPIO21 SDA / GPIO22 SCL: BMP280 U5 0x76, BMP280 U10 0x77, INA219 0x40, MPU6050 0x68; LCD (PCF8574 0x27 or PCF8574A 0x3F) through
  the converter channels 1-2 at 5 V. Pull-ups: the converter's 10 k on both sides plus the module pull-ups; R4/R5 4.7k DNP.
- BMP280 (6-pin): CSB-VCC and SDO-GND links soldered on the module's back pads = I2C mode, address 0x76. The two links
  cross (VCC-GND-SCL-SDA-CSB-SDO order), so raise / insulate one of them.
- Airspeed pair (R3.2): U10 = second GY-BMP280 with CSB-VCC AND SDO-VCC links (address 0x77; the links do not cross).
  U5 reads the settling-chamber static pressure (sealed P10 pod over a Ø2 wall tap at X 57), U10 the test-section static
  pressure (it sits in the sealed balance box, which is open to the test section only through the Ø8 sting hole).
  dp = p_U5 - p_U10 = DP_K * 0.5 rho v^2 with DP_K = 1.05 (1-D loss model in `airspeed_pair.md`: 1.023 low / 1.044 nominal /
  1.130 high at 5 m/s; contraction area term 0.9375 + J1 screen + contraction loss; theory, uncalibrated - the firmware uses 1.05). The firmware learns the zero with the fan stopped and prints p_test_Pa, dp_Pa, v_dp_mps.
  I2C pull-ups (PENDING_CHANGES row 6, APPLIED 4 Nov): keeping U10's own 10 k pair would make 1.632 k per line and an LCD-line sink
  of 3.22 mA through the BSS138 converter (> 3 mA). So U10's SDA / SCL pull-ups are LIFTED before it is fitted, and U5's pair too
  when the bus still measures under 2.2 k (MPU6050 fitted): 2.423 k per line, LCD-line sink 2.64 mA, rise 205 ns at 100 pF (case A);
  without the MPU6050 3.333 k, 2.31 mA (case B). Bus check before power: red on 3V3, black on SDA / SCL = 2.2-4.0 k
  (06_Simulations/2_SPICE_circuit/decks/06_i2c_rise_R3.2_hand_calc.md). Confirm with ngspice decks 06 / 07.
- MPU6050 (GY-521): AD0 is pulled low on the module (0x68); no wire (wire number W46 is kept as "not used").
- HX711 at 5 V (5V_AUX) for higher bridge excitation; DT/SCK through converter channels 3-4. GPIO26 SCK, GPIO33 DT.
  PD_SCK high time must stay < 50 us.
- Ambient NTC: 3V3 -> R6 10k -> NTC_AMB (GPIO35) -> RT1 HaiWang MF58 10 k, B 3950 K -> GND, C4 100 nF.
- Heated probe (HOLD - bead power rating unknown): 12V_SW -> R7 4.7k -> HEAT_NODE -> RT2 -> GND; HEAT_NODE -> R8 47k -> NTC_HEAT
  (GPIO32) -> R9 10k -> GND, C5 100 nF. Open-NTC worst case at 12.0 V: 12*10/(4.7+47+10) = 1.945 V at the ADC.
- Optional SG90 (J4): +5 V from LM2596 U9 (the optional SG90 supply; U2 is 5V_AUX) on switched 12 V, set to 5.0 V before the servo is connected (its own module
  capacitors replace C2). Signal straight from GPIO18 at 3.3 V (no level converter) - bench-check: a 3.3 V signal is not
  guaranteed by the SG90 listing. Servo current returns to U9 OUT- through the perfboard servo track only.
- Pin map valid for a classic ESP32 (WROOM-32 DevKit V1 30-pin). Not for C3/S3.

## Physical locations (R3.1 CAD, global mm: +X downstream, inlet X=0, centreline Y=0 Z=120, base underside Z=0)
- Test section X 249.7-389.7 (70 x 70 inside); model / load cell / sting at X 319.7.
- Breadboard (830-pt) at X 290-455, Y 60-115 beside the test section; ESP32 on it at X 300-351.
- Load cell + HX711 inside the sealed balance box under the test-section floor. The HX711 is foam-taped vertically to the inside
  face of the +Y box wall M28 at X 300-334, Y 31-35, Z 12-33, 4-pin header toward +X. Its 4 wires are 30 cm M-F jumpers that leave
  through the cable hole in M28 right next to it (X 341, Y 38, Z 42.5) - seal with Blu-Tack after wiring. The load-cell cable
  runs inside the box from the cell's fixed end (Y -67.5) to the HX711 pads (~15 cm).
- Ambient NTC through the lid at X 274.7 Y -18; heated probe at X 289.7 Y 18; beads about 22 mm below the lid.
- BMP280 U5 in the sealed P10 pod on the outside of the settling-chamber +Y wall, over the Ø2 static tap at X 57, Z 120
  (pod X 32-66, Z 106-134: 8 mm upstream of centred, so it clears the J1 flange and its +Y middle bolt; cavity X 35-63 over the
  tap). Its 4 leads leave through the Ø4 hole in the pod top (X 49): seal it.
- BMP280 U10 foam-taped inside the +Y balance-box wall at X 336-351, Y 32-35, Z 52-63.5 (above the cable hole); its 4 leads
  (30 cm M-F jumpers) leave through the M28 cable hole with the HX711 leads - seal with Blu-Tack.
- MPU6050 on the fan saddle S5 at X 585.4.
- INA219 X 462-488; LM2596 U2 (5V_AUX) X 520-563; LM2596 U9 (optional SG90 supply) beside it - not modelled.
- 12 V perfboard R24 X 568-638, Y 76-126 (top Z 12.6), 24 x 18 holes, column 1 toward the DC jack (+X), row A toward the panel (+Y).
- On the perfboard (CAD boxes computed from the hole plan by Wiring/wg_model.py cad_box()): F1 PCB 5x20 holder with lid, pins
  B3 / B12, X 602.2-629.2, Y 115.3-124.8, Z 12.6 (body 27 x 9.5 x 14); D1 1N5822 axial, F12 / F6, X 607.1-616.6, Y 107.2-112.5
  (body 9.5 x 5.3); J2, C1, R7, R8 (HOLD). The inline fuse holder at X 645 is removed. DC jack X 657-670 (base end).
  tunnel_spec.json still has R11 at X 600 / Y 113 and D1 at X 618 / Y 104 until the CAD owner moves them.
- Control panel Y 127-130, X 280-460: LCD centred X 330 Z 73, knob X 400, rocker X 440.

## Wiring stock rules (R3.1)
- Jumpers: Dupont 30 cm M-F and 20 cm M-M only (no F-F). M-F from module male headers (INA219, LCD, HX711) and from header pins
  soldered at perfboard exits and the LM2596 output pads; M-M for the ESP32 row-a arcs and the knob (one end cut, soldered).
- 22 AWG solid U-kit: the 4 flat wires under the ESP32 (FJ1-FJ4) and the short breadboard hops; BMP280 links on the module.
- Silicone 22 AWG, red/black only (signals tape-coded): every 12 V lead and the NTC runs. The rule also asks silicone for the
  BMP280 / MPU6050 runs longer than 20 cm - taken literally that FAILS the stock (base build needs ~2.7 m red of the 2.0 m bought).
- DEVIATION FROM THE RULE - APPROVED BY THE TEAM ON 31 OCT 2026: the ACTIVE plan in `Wiring/wire_list.csv` (column `stock`) runs the BMP280
  (W32-W35) and MPU6050 (W42-W45) leads on two chained 30 cm M-F jumpers each (column `literal_rule_stock` keeps the silicone
  version). Active plan: PASS for the base build and with the optional parts. The heated probe (HOLD) would still need
  ~0.6 m more red silicone. `make_wiring_guide.py` prints both budgets; the guide has a budget page.
- Level converter: measure the spacing between its two 6-pin rows first. LV pins always in breadboard row e (cols 36-41); HV pins
  in row g if the rows are 0.4 in apart, row h if 0.5 in apart. Rows g and h of cols 36-41 are kept free, so no wire moves.
- Wire numbers are stable (other documents cite them): W02, W46 and W79-W83 are "not used"; W87/W88 (U9 input) are new.

## Changes from the SPICE results (30 Oct)
- HX711 PD_SCK through the BSS138 converter only reaches ~3.6-3.8 V within a 1 us pulse: firmware bit-bangs the HX711 with a 6 us high / 6 us low clock (at least 5 us, still < 50 us), interrupts off during the 24-25 pulses.
- LCD side of the I2C converter: the MH backpack has its own pull-ups, so R10/R11 stay off (fitting them as well would exceed the 3 mA I2C sink limit); keep the bus at 100 kHz (PCF8574 limit).
- Tach: measure the fan tach pin open-circuit voltage before connecting; it must not be pulled up internally above 3.3 V.
- Ambient NTC: uncalibrated error up to +/-4.9 C from part tolerances - calibrate against a reference thermometer (2 points).

## Changes from the independent electrical check (30 Oct)
- D1 Schottky (now 1N5822) in series after F1: 12V_FUSED -> D1 -> 12V_PROT -> SW1. Protects against a reversed adapter.
- Start-up: USB may be plugged in with SW1 OFF (fan off). Firmware must re-detect the LCD and wait for the HX711 (with timeout) after SW1 is switched ON, and must never tare an unpowered HX711.
- Optional SG90: power and ground from LM2596 U9 (optional SG90 supply) via the perfboard servo tracks; servo current never uses the breadboard rails or the HX711/ESP32 grounds. Only the GPIO18 signal touches the breadboard.
- If the servo is not fitted, GPIO18 is driven LOW.

## LCD-side I2C rule (SPICE decks 6/7, final)
- Backpack WITH its own pull-ups (the owned MH PCF8574 board): leave R10/R11 off.
- Backpack WITHOUT pull-ups: fit R10/R11 4.7 k. Fitting them on top of backpack pull-ups would make the LCD side sink 3.79 mA (> 3 mA limit).
- Either way keep the LCD wires short (<= ~30 cm, ~100 pF): rise time 815 ns at 100 pF passes, 1052 ns at 200 pF does not. If the LCD misbehaves, lower Wire.setClock() to 50000.
