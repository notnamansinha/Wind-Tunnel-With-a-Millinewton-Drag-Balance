"""Steps 20 to 26 and 28 to 29, rewritten after the completeness audits (26 Nov 2026). Imported by content.py."""


def steps_20_to_26(step):
    # ------------------------------------------------------------------------------------------ 20
    step("Balance Box, Sting and Model", """
<p>The box closes round the balance and keeps draughts off the load cell. Work in this order: once the duct is back on, you can only reach inside through the small cover.</p>
<ol>
<li>Paper-test both overload stops (Step 19) one last time.</li>
<li>Prepare the back M28, on the electronics side. Its cable-hole end is the downstream end. Make the Ø2 mm hole for pressure pod no. 2 now, 29 mm from the other (upstream) end and 59 mm up from the bottom edge, so no melted plastic falls in beside the cell later; Step 21 says how we made it. Pass the four load-cell wires out through its Ø6 mm cable hole, and tape the cable to the base inside the box in a slack loop, clear of P08 and the free end of the cell.</li>
<li>Glue the two M20 saddles (S2 and S3) into their slots.</li>
<li>Glue the back M28 between them, 38 mm behind the tunnel centreline, so that its outer face will line up with the edge of the test-section floor. Its cable hole goes at the downstream (S3) end, centred 12 mm from S3 and 39.5 mm above the base.</li>
<li>Glue the two M30 end plates (33 mm × 79 mm) in line with S2 and S3, running forward from the end of each saddle, which is 52 mm in front of the centreline. Glue the front M28 across their ends, 82 mm in front of the centreline; its outer face is then 25 mm from the front edge of the base.</li>
<li>Seal the cable hole airtight with hot glue (a leak here spoiled our pressure-based air speed, Step 27), and tape over the unused Ø6 mm hole in the front M28.</li>
<li>Tape over the Ø6 mm holes in S2 and S3. They are there so that you can reach the stop screws with a 2.5 mm hex key later.</li>
</ol>
<p>We glued our box shut before fitting any electronics, so the HX711 ended up on the outside of the back wall, next to the cable hole, and BMP180 no. 2 went into a pod on the outside of the same wall (Step 21). It works just as well and keeps everything within reach, so we would do it this way again.</p>
<p>Now the sting and the model:</p>
<ol>
<li>Cut the Ø2 mm rod to 48 mm with a hacksaw or hard-wire cutters (wear eye protection) and file both ends smooth.</li>
<li>With the duct still off, put a small drop of CA into the socket in P08 and push the sting in to the bottom, so that only its bottom 5 mm is glued. Check from two sides that it stands upright and let it set. Doing this before the duct goes on keeps CA from dripping onto the load cell.</li>
<li>Lower the duct onto all five saddles, threading the Ø8 mm floor hole over the sting (the top of P08 sits 6.0 mm below the floor). Look down through the clear floor: the sting should be in the middle of the hole with about 3 mm all round. If it is closer than 2 mm on one side, file the hole on that side. Then tack each saddle with a few dots of hot glue and re-tape any seam you disturbed.</li>
<li>Push the 12 mm cube P04 onto the top of the sting with one face square to the flow (a turned cube has a different drag coefficient); its socket is Ø2.2 mm and 5 mm deep. The middle of the cube is now on the axis of the tunnel, 120 mm above the underside of the base, and its lowest face is 29 mm above the floor. Keep the sphere for later.</li>
<li>Through the open cover, paper-test both stops again and check the clearance round the sting at the floor hole once more.</li>
<li>Lay the cover M29 (73 mm × 46.7 mm) on the tops of the front M28 and both M30s, with its tongue between S2 and S3 butting against the front edge of the floor. Never glue it. Tape all round it, and tape the floor to the tops of S2, S3 and the back M28.</li>
</ol>
<p>The sting must never touch the edge of the floor hole. After we sealed the tunnel, our sting had moved against one side of the hole and the drag read −11.4 mN, backwards, with four or five times the usual noise. Filing the hole a little fixed it (+3.98 mN). We now check that gap before every run.</p>
""", images=[("S15_01_box_dry_fit.png", "The balance-box panels and where they go"),
             ("S15_03_sting_model.png", "The duct back on, with the sting and cube fitted"),
             ("S15_04_sting_cad.png", "The sting passing through the floor hole into the clamp"),
             ("ph_14_balance_box_front.jpg", "The closed balance box under the test section, with the LCD in front")])

    # ------------------------------------------------------------------------------------------ 21
    step("Mount the Sensors on the Tunnel", """
<p>Each pressure sensor is checked before it goes into its pod (point 2 below), because once a pod is glued shut you can't get at the sensor again.</p>
<p><b>BMP180 no. 1, on the settling chamber</b></p>
<ol>
<li>Thread four thin wires in through the Ø4 mm hole in the top of a P10 pod first, then solder them to the BMP180's VIN, GND, SCL and SDA pads. Dupont connector housings won't fit through the hole. Male-female jumpers work: cut off the male end, thread the bare end in and solder it, and plug a male-male jumper into the female end outside to reach the breadboard (pod no. 1 needs about 500 mm in all, pod no. 2 about 150 mm). Note which colour is which pin.</li>
<li>Check the sensor now. Upload the firmware first (Step 24, points 1 to 4). Plug the four wires straight onto the ESP32, without the level converter: VIN to 3V3, GND to GND, SDA to GPIO21 (D21) and SCL to GPIO22 (D22). Open the serial monitor at 115 200 baud with the line ending set to Newline, type <code>i2cscan</code> and look for 0x77 with "BMP180 (ok)". If it says BMP280, this firmware can't use that board. Unplug the wires again.</li>
<li>Stick the board inside the pod with a piece of foam tape on its bare back. Leave the small vent hole on the sensor free.</li>
<li>Glue the pod to the outside of the electronics-side settling-chamber wall, over the Ø2 mm tap. Its upstream end goes 32 mm and its downstream end 66 mm from the inlet face, centred on the height of the tap, which keeps it 7 mm clear of the J1 flange. Run an unbroken bead of hot glue all round the rim, because the pod has to be airtight.</li>
<li>Seal the wire hole with hot glue, and tape over the tap on the far wall.</li>
</ol>
<p><b>BMP180 no. 2, on the balance box</b></p>
<ol>
<li>The Ø2 mm hole in the back box wall (M28) sits 29 mm from the upstream end of the wall and 59 mm above the top of the base; make it before you glue the wall in (Step 20). We had no drill handy and melted ours with the tip of a soldering iron, which works fine in acrylic. Let it cool and trim the raised lip with a craft knife so that the hole is clean.</li>
<li>Prepare and check the second pod and sensor the same way (points 1 to 3 above) and glue it airtight over the hole, wire hole on top. Its ends sit about 4 mm and 38 mm from the upstream end of the wall, and it covers the height from 45 mm to 73 mm above the base. The box is open to the test section through the floor hole, so this pod sees the test section's static pressure.</li>
</ol>
<p><b>HX711.</b> Stick it to the outside of the same box wall, right beside the cable hole (photo 5 shows ours), with foam tape. Solder the load-cell wires to its pads: red to E+, black to E−, green to A+ and white to A−; B+ and B− stay unused. Tape the cable down and put a dab of hot glue over the four pads. A loose wire here gave us readings stuck at −8 388 608, which is the HX711's way of saying that its input is off the scale.</p>
<p><b>MPU6050.</b> Glue the P09 plate (26 mm × 22 mm × 4 mm) to the downstream face of the fan saddle S5, centred on the tunnel, with its lower edge 22 mm above the top of the base. Hot-glue the GY-521 board flat on it with the pins free. It picks up the fan's vibration through the saddle, so keep it off the fan frame itself.</p>
<p><b>NTC.</b> It is already in the lid (Step 16). Keep it in the airflow. When it sat on the breadboard near the LM2596 it read 2 °C to 3 °C high; in the lid port it read 0.3 °C to 1.5 °C above the BMP180 during our runs. That is close enough for a check, and it is why we take the air density from the BMP180.</p>
""", images=[("S16_02_box_outside_mount.png", "Pod no. 2 (orange) and the HX711 (green) on the outside of the box wall"),
             ("ph_09_assembly_in_progress.jpg", "Melting a Ø2 mm sensor hole with the tip of a soldering iron"),
             ("S16_03_settling_pod.png", "Pod no. 1 on the settling chamber, over the Ø2 mm tap"),
             ("S16_04_mpu6050_plate.png", "The MPU6050 plate on the fan saddle"),
             ("ph_15_hx711_outside_box.jpg", "Our HX711 on the outside of the balance box"),
             ("ph_16_test_section_and_sensors.jpg", "Test section, balance box, HX711 and breadboards together")],
         photos=["Optional: close-ups of pod no. 1 on the settling chamber and the MPU6050 on the fan saddle."])

    # ------------------------------------------------------------------------------------------ 22
    step("Power Wiring", """
<p>The circuit runs on three supply voltages that share one ground.</p>
<ul>
<li>12 V from the bench supply goes straight to the fan and to the LM2596 buck converter. The supply's current limit takes the place of a fuse, and its output button is the on/off switch.</li>
<li>5 V from the LM2596 powers the LCD, the HX711 and the high-voltage side of the level converter.</li>
<li>3.3 V from the ESP32's own regulator (fed by the laptop's USB) powers both BMP180s, the MPU6050, the NTC divider, the tach pull-up and the low-voltage side of the level converter.</li>
</ul>
<ol>
<li>Set the bench supply to 12.0 V with a 1.0 A current limit and leave the output off.</li>
<li>Connect only the input of the LM2596 to the supply, checking the polarity, switch on, and turn its trimmer until the output reads 5.00 V on your multimeter. Do this before anything is connected to the output, then switch off again.</li>
<li>The ESP32 is too wide for one breadboard, so ours straddles two 830-point boards placed one above the other. We pulled the top power-rail strip off the bottom board so that the ESP32's lower pin row reaches its holes, and we turned the top board round, so its column numbers run from right to left (Step 23 explains why this matters for the hole numbers). We used the outer rail of the top board for 3.3 V and ground, and its middle rail for 5 V and ground.</li>
<li>Wire the rails (W1 to W9 in the wire list, Step 23): the ESP32's 3V3 pin to the 3.3 V rail; an ESP32 GND pin to the ground rail beside it; that ground rail to the ground rail of the 5 V strip (without this link the 3.3 V side has no ground in common with the LM2596); the LM2596 output to the 5 V strip. Many 830-point boards split each rail in the middle, so bridge every rail you use across the break.</li>
<li>Leave the ESP32's VIN pin unconnected: the USB cable is its only supply.</li>
<li>Connect the fan by pin number, because the P12 Pro's four wires are all black. On the plug, the plastic guide ribs on one side cover pins 1 to 3; pin 4 (PWM) is the odd one out beyond them, and pin 1 (ground) is at the opposite end. Pin 1 (ground) goes to the supply's negative terminal, pin 2 (+12 V) to the positive terminal, pin 3 (tach) to the breadboard as in Step 23, and pin 4 (PWM) stays unconnected. Before you connect pin 3, run the fan on pins 1 and 2 alone and measure pin 3 against ground: it must read below 3.3 V (usually close to 0 V). If it reads 12 V, you have the wrong pin, and that pin would destroy GPIO27. We pushed male jumper pins into the fan plug and used crocodile clips on the supply terminals, which also makes the +12 V lead easy to pull off.</li>
<li>Fit the 100 µF 25 V capacitor across the bench supply's terminals, where the fan's leads clip on, positive lead to +12 V. We didn't, and the laptop's USB connection dropped three times when we plugged the fan in.</li>
</ol>
<p>Keep every 12 V wire off the breadboard. 12 V on the 3.3 V rail destroys the ESP32 and the sensors in an instant.</p>
<p>With its PWM pin left open, the fan runs at full speed whenever its +12 V lead is connected. To stop it, for example to take a zero reading, we simply pull that lead off the supply terminal. Switching the supply off would also cut the 5 V to the HX711 and the LCD. For lower speeds we turned the supply voltage down; keep it above about 7 V, or the LM2596 can no longer make 5 V.</p>
<p>Don't power the LCD from the ESP32's 3.3 V pin. We did at first, the backlight overloaded the regulator, and the board reset about 60 times while booting.</p>
""", images=[("S17_01_circuit_as_built.png", "The circuit as built"),
             ("ph_17_breadboards_esp32.jpg", "Our ESP32 straddling the two breadboards")],
         attach=["05_Electronics_KiCad_and_Wiring.zip"],
         photos=["Optional: the bench supply showing 12.0 V and the 1 A limit."])

    # ------------------------------------------------------------------------------------------ 23
    step("Signal Wiring", """
<p>Every connection is in the two tables: the pin map, listed by module, and the wire-by-wire list with the breadboard holes we used.</p>
<p><b>Read this before you copy any hole number.</b> Our hole numbers only work if your boards sit exactly like ours. Our top board is turned round, so its columns are numbered from right to left: the ESP32's VIN pin is in top hole h37 and its EN pin in h23. On the bottom board, numbered left to right, its 3V3 pin is in column 24 and D23 in column 38. If your boards sit any other way, ignore the hole numbers and wire by pin name, using the From and To columns. Then check each wire against the pin labels printed on the ESP32 before you power up.</p>
<p>The connections that need a word of explanation:</p>
<ul>
<li>The HX711 runs on 5 V, so its two signal lines go through the level converter. Its data output DT goes from HV2 to LV2 and on to GPIO33; the clock comes from GPIO26 through LV3 to HV3 and on to SCK.</li>
<li>A BMP180 always answers at I²C address 0x77, so two of them can't share a bus. Ours did at first, both answered at once, and the readings were twenty times noisier than they should have been. BMP180 no. 1, the MPU6050 (0x68) and the LCD share the main bus on GPIO21 (SDA) and GPIO22 (SCL). BMP180 no. 2 has the second bus to itself on GPIO16 (SDA) and GPIO17 (SCL).</li>
<li>The LCD backpack also runs on 5 V, so its SDA and SCL go through the other two channels of the level converter (HV1 and HV4 to LV1 and LV4, then to GPIO21 and GPIO22).</li>
<li>Leave every module's own I²C pull-up resistors in place and add none. The main bus then has the pull-ups of BMP180 no. 1, the MPU6050 and the converter's low side in parallel, roughly 2 kΩ; bus 2 uses BMP180 no. 2's own pull-ups.</li>
<li>The NTC divider is a 10 kΩ resistor from 3.3 V to a junction, the NTC from the junction to ground, and the 100 nF capacitor from the junction to ground. The junction goes to GPIO35 and sits at 1.65 V at 25 °C.</li>
<li>The fan's tach output pulls low twice per revolution and needs a pull-up: a 10 kΩ resistor to 3.3 V, and a wire to GPIO27. Never pull it up to 12 V.</li>
<li>GPIO34 was meant for a speed knob that we left out. Tie it to ground with a jumper so that it doesn't float.</li>
<li>Keep the LCD's four leads short (ours were about 160 mm). The 5 V side of its I²C lines stops working reliably with long wires (Step 7).</li>
</ul>
<p>Module pins you won't use or might misread: on the HX711, B+ and B− stay unused; on the GY-521, XDA, XCL, AD0 and INT stay unconnected; the GY-68's supply pin is labelled VIN, and it goes to 3.3 V; both GND pins of the level converter are connected; the LCD backpack's backlight jumper stays on. The ESP32 board prints its pins as D21, D22 and so on, and GPIO16 and GPIO17 as RX2 and TX2.</p>
<p>A few things we learned the hard way:</p>
<ul>
<li>Count the breadboard columns twice. Our tach wire was one column off, in the GPIO14 column, and the fan showed 0 rpm while it was spinning.</li>
<li>The jumper on GPIO33 kept losing contact whenever we handled the fan lead. If yours does the same, move it to GPIO4 and change PIN_HX_DT in the firmware to 4.</li>
<li>Check what your pressure sensors really are with the i2cscan command (Step 24) before you seal them into their pods. Ours were sold as BMP280s and turned out to be BMP180s.</li>
</ul>
""", images=[("tbl_pin_map.png", "Every connection, listed by module"),
             ("tbl_wire_list.png", "Every wire, with the breadboard holes we used"),
             ("S18_02_esp32_pinout.png", "The ESP32 DevKit V1 pins we used (top view, USB at the bottom)"),
             ("ph_18_lcd_module.jpg", "The 16 × 2 LCD with its I²C backpack, before mounting")],
         attach=["05_Electronics_KiCad_and_Wiring.zip"])

    # ------------------------------------------------------------------------------------------ 24
    step("Firmware and Logger", """
<p>Before you plug the ESP32 in, unplug the fan's +12 V lead or switch the supply off. The firmware zeroes the load cell only after the fan has been still for 3 s, so it is simplest to start with the fan stopped.</p>
<ol>
<li>Plug the ESP32 into the laptop. If no COM port appears, install the USB driver for the chip printed next to the board's USB socket (CP2102 or CH340). Find the port in Windows Device Manager under Ports (COM &amp; LPT), or, once PlatformIO is installed (point 3), with <code>pio device list</code>.</li>
<li>Save the two attached files, NEW_ENR206_WindTunnel.ino and bmp180.h, together in a folder called NEW_ENR206_WindTunnel. The Arduino IDE insists that the folder and the sketch have the same name.</li>
<li>With PlatformIO, which is what we used: install VS Code and its PlatformIO extension. Next to the sketch folder (not inside it), make a text file called platformio.ini with the lines below, open a PlatformIO terminal in the folder that holds it and run <code>pio run -t upload --upload-port COM3</code>, with your own port in place of COM3. The libraries download on their own.</li>
<li>Or with the Arduino IDE 2: install "esp32 by Espressif" from the Boards Manager and select ESP32 Dev Module; install the libraries LiquidCrystal I2C (by Frank de Brabander) and Adafruit MPU6050 (click "Install all" for its helpers); open NEW_ENR206_WindTunnel.ino and upload it.</li>
<li>If the upload hangs at "Connecting...", hold down the BOOT button. If it fails with "Failed to communicate with the flash chip", unplug everything except the USB cable, upload again, then reconnect.</li>
</ol>
<p>Our platformio.ini, for the PlatformIO route:</p>
<pre>[platformio]
src_dir = NEW_ENR206_WindTunnel

[env:esp32dev]
platform = espressif32@7.0.1
board = esp32dev
framework = arduino
monitor_speed = 115200
upload_speed = 115200
lib_deps =
    marcoschwartz/LiquidCrystal_I2C@1.1.4
    adafruit/Adafruit MPU6050@2.2.9</pre>
<p>We kept the upload speed at 115 200 baud because our USB cable was marginal; you can leave that line out.</p>
<p>Power up in this order every time: fan lead off, USB in (the ESP32 boots), supply on, then plug the fan back in when you want air.</p>
<p>Open a serial monitor at 115 200 baud with the line ending set to Newline (or run <code>pio device monitor -b 115200 --echo</code>). The commands we used most:</p>
<ul>
<li><code>tare</code> zeroes the load cell. It is refused while the fan is turning, so unplug the fan lead first (<code>tare force</code> overrides this).</li>
<li><code>cal -293800</code> sets the balance scale in counts per newton (Step 26). It is saved in flash, and <code>cal</code> on its own prints the current value.</li>
<li><code>i2cscan</code> lists the devices on both I²C buses.</li>
<li><code>pzero</code> zeroes the pressure pair with the fan stopped.</li>
<li><code>view dash</code> shows a text dashboard with bar graphs once a second, <code>view plot</code> feeds the Arduino Serial Plotter, and <code>view csv</code> goes back to the CSV output that the logger needs.</li>
</ul>
<p>Don't type <code>duty</code> in this build. It drives the fan's PWM pin, which only does something once that pin is wired (Step 31), and while a duty is set the firmware refuses <code>tare</code> and <code>pzero</code>. If you typed it, type <code>stop</code>. The logger's start-up line also mentions <code>auto</code>, which this firmware doesn't have.</p>
<p>A few details in the firmware came straight out of our bench problems. Nothing in it waits or blocks, so the ten-per-second CSV never stalls. It only tares once the tach has been silent for 3 s, because an early version zeroed the balance at boot while the fan was still spinning and hid the drag completely. It throws away corrupt HX711 readings, the kind a loose wire produces. And it re-initialises the LCD every 30 s, because plugging in the fan sometimes filled the screen with random characters.</p>
<p>On the LCD, the top row shows the fan speed. The bottom row changes every 3 s between force, air speed, and air temperature with density. You may also see "RAW ±n" (raw counts, before you set <code>cal</code>), "F: TARE PENDING" (unplug the fan for 3 s), "v: STOP FAN 10s" (the pressure zero hasn't been learnt yet) or "F: HX711 NO DATA" (no readings from the HX711: is the supply on?) and "v: NEED 2 BMP180" (one of the pressure sensors isn't answering). If the top row shows 0 rpm while the fan is spinning, the tach wire is in the wrong hole; the "NO TACH" warning only appears when the PWM pin is driving the fan.</p>
<p>Two air speeds can show up that are not the one we trust. The LCD's v~ uses our early estimate of 0.00214 m/s per rpm (6.5 m/s at 3037 rpm); our final value is 0.00201 (Step 27). To make the LCD agree, change V_PER_RPM in the sketch to 6.1f / 3037.0f before uploading. The logger's v(dp) is the pressure-pair reading, which reads low in our tunnel because the balance box leaks (Step 27). Trust the fan speed × 0.00201.</p>
<p>The comments in the sketch and the logger describe our full design, with a fuse, a DC jack, a PWM driver, a current sensor and a different wire numbering. Where they differ from this Instructable, follow this Instructable's tables.</p>
<p>Every 0.1 s the ESP32 prints one CSV line with 19 columns: millis, duty_cmd_pct, rpm, tach_hz, hx_raw, force_N_or_NA, p_Pa, T_bmp_C, T_ntc_C, v_heat_mV, fan_V, fan_mA, fan_mW, rho, acc_rms_g, status_flags, p_test_Pa, dp_Pa and v_dp_mps. v_heat_mV, fan_V, fan_mA and fan_mW are always NA in this build (their sensors are not fitted).</p>
<p>For logging, install Python 3.8 or newer and run <code>pip install pyserial matplotlib numpy</code>. Close the serial monitor, run <code>python wind_tunnel_logger.py --list</code> (the logger is attached to this step) to find the port, then <code>python wind_tunnel_logger.py --port COM3 --plot --outdir data</code>. The logger saves every line to a new file in a folder called data, inside the folder you ran it from, named raw_YYYYmmdd_HHMMSS.csv after the date and time (it prints the name when it starts). It adds the PC's time as two extra columns at the front, pc_time_iso and pc_unix_s, and shows a live plot. Commands you type in its window (<code>tare</code>, <code>cal</code> and so on) are passed on to the ESP32. Type <code>quit</code> to stop.</p>
""", images=[("S19_01_firmware_flowchart.png", "The firmware's main loop")],
         attach=["03_ESP32_Firmware.zip", "04_Logger_Analysis_and_Raw_Data.zip"],
         photos=["A screenshot of the serial monitor in view dash mode.", "A screenshot of the logger's live plot during a run.", "The LCD showing fan speed and force with the fan running."])

    # ------------------------------------------------------------------------------------------ 25
    step("First Power-Up Checks", """
<p>Check every sensor before you calibrate anything. The values below are what our tunnel gave, and yours should be close.</p>
<ol>
<li>With the USB plugged in and the supply on, type <code>view dash</code> first, so that the ten-per-second CSV doesn't scroll the answer away, then type <code>i2cscan</code>. On the main bus you should see 0x27 (the LCD; 0x3F on some backpacks), 0x68 (MPU6050) and 0x77 (BMP180 no. 1), and on the second bus 0x77 (BMP180 no. 2). Scan with the supply on: with it off, the dead 5 V side of the level converter drags the main bus down (Step 7).</li>
<li>Type <code>view csv</code> to get the CSV back. The p_Pa column (BMP180 no. 1) and p_test_Pa (no. 2) are in pascals and should read about 101 000 Pa to 102 500 Pa near sea level, about 1200 Pa less for every 100 m of altitude, with about 2.7 Pa of noise per reading. T_bmp_C (BMP180 no. 1) should be room temperature. Our two sensors read 1280 Pa apart, which doesn't matter because the firmware works with the change in the difference between them.</li>
<li>The acc_rms_g column is the vibration level with gravity removed, in units of standard gravity. Expect about 0.006 (0.057 m/s²) with the fan off and 0.010 (0.10 m/s²) with it on. NA means the MPU6050 isn't found.</li>
<li>Once its bead is in the airflow, the NTC should read within about 1.5 °C of the BMP180.</li>
<li>Plug the fan in. We saw 3037 rpm to 3128 rpm at 11.8 V to 12.0 V; the P12 Pro is rated at (3000 ± 300) rpm.</li>
<li>The HX711 should deliver a valid number about ten times a second. Push the model gently downstream with a finger, and the count should change.</li>
<li>If the LCD shows only rectangles, turn the small blue contrast screw on the backpack.</li>
<li>Unplug the fan for 10 s once so that the firmware can learn its zeros. The status_flags column then reads 0x0010 until you set the calibration in Step 26, and 0x0000 after that.</li>
</ol>
<p>The status flags add up, so 0x5010, for example, is 0x4000 + 0x1000 + 0x0010. 0x0002: duty set over serial (type <code>stop</code>). 0x0004: tare in progress. 0x0008: no HX711 data. 0x0010: no calibration yet. 0x0020: BMP180 no. 1 missing. 0x2000: BMP180 no. 2 missing. 0x0080: MPU6050 missing. 0x0100: LCD missing. 0x0200: NTC open or shorted. 0x0400: duty set but no tach pulses. 0x1000: tare waiting (unplug the fan). 0x4000: no pressure zero yet (fan off for 10 s).</p>
<p><b>If a check fails</b></p>
<ul>
<li>Nothing at all on the main bus: the supply is off, so the 5 V side of the level converter is holding the bus down.</li>
<li>0x0008 or "F: HX711 NO DATA": is the supply on and the HX711 on 5 V? Is the ground link W3 in place? Is DT on HV2 and SCK on HV3?</li>
<li>hx_raw stuck at −8 388 608 or 8 388 607: a load-cell wire is loose at the HX711 (Step 21).</li>
<li>rpm 0 while the fan spins: the tach wire is one column off; it must reach GPIO27.</li>
<li>0x0020 or 0x2000: swap SDA and SCL on that BMP180 and check its 3.3 V. BMP180 no. 2 must be on RX2 (GPIO16) and TX2 (GPIO17). In the <code>i2cscan</code> answer, look for "BMP180 (ok)" on both buses.</li>
<li>0x0100: check the LCD's 5 V and its two lines through the converter; the firmware also tries address 0x3F.</li>
<li>0x0200: check the NTC divider on GPIO35: 10 kΩ to 3.3 V, NTC to ground.</li>
</ul>
""", photos=["The LCD showing a real reading, with the fan speed on the top row."])

    # ------------------------------------------------------------------------------------------ 26
    step("Calibrate the Force Balance", """
<p>The HX711 reports raw counts, so the balance needs a scale factor <i>S</i> in counts per newton. We calibrated ours in place with a thread, a pulley and a known mass.</p>
<ol>
<li>Take the lid off, unplug the fan, keep the supply on, and start the logger (Step 24). After handling anything, wait two minutes, because the cell creeps for a while.</li>
<li>Set the calibration bracket P14 across the test-section walls with its lips inside the walls, about 35 mm downstream of the sting. The pulley P15 turns on a 20 mm piece of the Ø2 mm rod held in P14, and its top is level with the model.</li>
<li>State 1: tie a sewing thread to the top of the sting, run it level downstream over the pulley, and hang a known mass <i>m</i> from the end. If your mass is the model itself, as ours was, take the model off the sting first. Log 30 s.</li>
<li>State 2: take the mass off the thread. We pushed our cube back onto the sting, where its weight acts straight down and adds nothing in the drag direction. Log another 30 s.</li>
<li>Write down the PC clock time at each change; the log's first column, pc_time_iso, holds that time on every line. Open the CSV in a spreadsheet (skip the lines starting with #, which are notes), select the hx_raw cells of each 30 s state and use AVERAGE, leaving out any reading more than 1000 counts away from the rest (a loose wire can produce a few readings that far off). hx_raw is the untared count, so a tare in between does no harm.</li>
<li>Work out <i>S</i> = (counts in state 1 − counts in state 2) / (<i>m</i> × 9.81 m/s²). Keep the sign you get and type <code>cal</code> followed by the number, in the logger window or the serial monitor. The firmware divides by <i>S</i>, so drag comes out positive whichever way round your cell is wired.</li>
</ol>
<p>Our averages were 3298.3 counts in state 1 and 6180.8 counts in state 2, with <i>m</i> = 1.00 g, so a force of 9.81 mN. Our two logs are 20261115_232626_wiggle_CAL_state1_cube_on_pulley.txt and 20261115_232737_wiggle_CAL_state2_cube_on_rod.txt in the 08_test_data_and_calibration folder on GitHub (Step 9). They come from our bring-up firmware, with one line "W,milliseconds,counts,flag" per reading, and we kept only the readings with flag 0. That gives <i>S</i> = (3298.3 − 6180.8) / 0.009 81 N = −293 800 counts per newton, and we typed <code>cal -293800</code>. One count is then 3.4 µN. A single reading scatters by 60 to 80 counts (0.2 mN to 0.3 mN), so always average: over 20 s the random error drops to about 0.03 mN. From this number our cell's sensitivity works out at about 1.3 mV/V.</p>
<p>Two things we would do better next time:</p>
<ul>
<li>Weigh the calibration mass on a 0.01 g scale. Our 1.00 g was the slicer's estimate for the printed cube; our own estimate of the printed cube is 1.25 g. If the real cube weighs <i>m</i> grams, the corrected value is −293 800 / <i>m</i>; at 1.25 g, every force in this Instructable would be 25 % larger. It is the biggest uncertainty in our results.</li>
<li>Use three to five masses between 0.1 g and 5 g, load them up and then back down, and fit a straight line through the readings.</li>
</ul>
""", images=[("S21_01_calibration_steps.png", "Our one-point calibration: the cube pulling on the thread, then back on the sting"),
             ("S21_02_pulley_bracket.png", "The calibration bracket P14"),
             ("S21_03_pulley.png", "The Ø24 mm calibration pulley P15")],
         photos=["The thread running level over the pulley with the mass hanging from it. This is the photo that explains the step."])


def steps_28_to_29(step):
    # ------------------------------------------------------------------------------------------ 28
    step("Running a Drag Test", """
<p>The zero of the load cell creeps by up to 0.7 mN over a few minutes, which is a big slice of a 4 mN drag. So rather than trusting one zero taken at the start, we switch the fan on and off every minute or two and only look at the jump in the reading at each switch. A slow drift moves the readings on both sides of a switch by almost the same amount, so it cancels out.</p>
<p>Before every run:</p>
<ul>
<li>The lid is on and taped, all three lid ports are closed, and the box seams and cable hole are sealed.</li>
<li>The sting is clear of the floor hole all round, and the paper strip slides freely at both overload stops.</li>
<li>The supply is on, the fan lead has been unplugged for 10 s, and you have typed <code>tare</code>.</li>
</ul>
<p>The run itself:</p>
<ol>
<li>Start the logger.</li>
<li>Follow a stopwatch: fan off at 0:00, plug it in firmly at 1:00, unplug it at 2:00, and so on, finishing with the fan off. Keep every on and off period at least 40 s long. Our runs lasted 7 min to 13 min.</li>
<li>Stop the logger.</li>
</ol>
<p>To get the drag, run our script on that run's log file, using the name the logger printed when it started, for example <code>python step_analysis.py data/raw_20261117_115840.csv --cal -293800 --v-per-rpm 0.00201</code>, with your own file name and <code>cal</code> value. Give it one file at a time: a wildcard would lump your calibration and check runs in with the drag run. It finds every fan switch from the rpm column, so it works with the fan stopped by pulling its lead. For each switch it averages the 20 s before it and the 20 s that start 15 s after it (the fan needs about 10 s to spin up and the cell a few seconds to settle); the difference is the drag for that switch. It prints every step, then the mean, standard deviation and standard error, and the air speed, dynamic pressure and drag coefficient. That drag coefficient includes the sting, so for the cube expect about 1.27; take off the sting's 0.60 mN and it comes to about 1.08. On our cube run it gives (3.99 ± 0.29) mN over 11 switches, against 3.96 mN from our full analysis, which handles corrupt readings slightly differently. The attached 20261117_115840_final_D3R1_cube_5brackets.txt is that cube run, so you can try the script before your tunnel is finished. Save both files in the same folder, open a terminal there and run <code>python step_analysis.py 20261117_115840_final_D3R1_cube_5brackets.txt --cal -293800 --v-per-rpm 0.00201</code>. make_figures.py and logdata.py, attached to Step 29, drew every graph in this Instructable from our logs; they are there to read, because they need our full log archive to run (Step 9).</p>
<p>A single reading scatters by 0.20 mN with the fan off and 0.41 mN with it on, because some of the fan's vibration reaches the cell through the base. Averaging over 20 s makes this negligible.</p>
<p>To test at lower speeds, turn the supply voltage down in steps (we went from 12 V towards 8 V) and hold each step for about a minute.</p>
""", images=[("S23_01_drag_timeseries.png", "A drag run with the cube (log D3R1): 11 switches, 11 steps. The fan-off level wanders by 0.7 mN, and the step method doesn't care."),
             ("S23_02_noise.png", "Scatter of single readings with the fan off and on")],
         attach=["04_Logger_Analysis_and_Raw_Data.zip"])

    # ------------------------------------------------------------------------------------------ 29
    step("Results", """
<p>The tunnel ran for several hours over three days, 15 to 17 November 2026, and every graph here comes straight from the raw logs.</p>
<ul>
<li>Air speed at full fan (3037 rpm): (6.1 ± 0.4) m/s, against a 5 m/s target. Scaled to the same fan speed, the CFD predicted 6.27 m/s and the loss model 6.35 m/s. Keep in mind that our measured speed comes from the two drags and textbook drag coefficients (Step 27), and that it would be 6.8 m/s if the calibration mass were 1.25 g.</li>
<li>Cube plus sting: 3.96 mN with a standard deviation of 0.30 mN over 11 steps (7.6 %); the standard error of the mean is 0.09 mN.</li>
<li>Sphere plus sting: 1.91 mN from two clean steps. The sting on its own: 0.60 mN, the mean of four steps that ranged from 0.22 mN to 1.09 mN.</li>
<li>With the sting subtracted, the sphere-to-cube drag ratio is 1.31 mN / 3.36 mN = 0.39. The textbook ratio is 0.40 / 1.05 = 0.38. Both bodies have the same area and sit in the same air, so this ratio depends neither on the calibration nor on the air speed, which makes it our best check of the balance.</li>
<li>With the cube fitted we turned the supply down to three steady fan speeds, 1964 rpm, 2209 rpm and 2246 rpm. On a plot of drag against the square of fan speed, a straight line through zero fits all four points to within 3.5 %. That tells us the force measurement is linear and that the air speed scales with the fan speed. This result doesn't depend on the calibration either.</li>
<li>Over those speeds the cube's drag coefficient came out at 1.02, 1.03 and 1.07 for Reynolds numbers from 3000 to 3430, inside the textbook 1.05 ± 0.05. Bear in mind that the full-fan point set the air speed, so it equals 1.05 by construction, and the lower-speed values inherit that scale; what they really show is that the drag follows the square of the speed, as it should for a sharp-edged cube, whose flow always breaks away at the front edges. The sphere gives <i>C</i><sub>D</sub> = 0.42 at a Reynolds number of 5230, inside the expected 0.38 to 0.43 for a smooth sphere at this speed.</li>
<li>Left running for 15 min, the fan held (3037 ± 1) rpm, the load cell drifted by only 0.013 mN per minute (about 0.03 mN over a 2 min cycle, under 1 % of the cube's drag), and the air temperature stayed at (27.03 ± 0.05) °C. Vibration at the fan saddle was 0.057 m/s² RMS with the fan off and 0.101 m/s² with it on.</li>
</ul>
<p>Our full course report, attached here, covers the theory, the results and the analysis in more depth.</p>
""", images=[("S24_01_drag_vs_rpm2.png", "Cube drag against the square of fan speed: a straight line to within 3.5 %"),
             ("S24_02_cd_vs_re.png", "Drag coefficient against Reynolds number. The hollow square set the air speed, so it isn't independent."),
             ("S24_03_stability_15min.png", "15 min with the fan on: fan speed, load-cell drift and temperature")],
         attach=["04_Logger_Analysis_and_Raw_Data.zip", "NEW_08_Final_Report_ENR206.pdf"])
