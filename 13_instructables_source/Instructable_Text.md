# Wind Tunnel With a Millinewton Drag Balance

Alternative titles: Build a Desktop Suction Wind Tunnel That Measures Drag (ESP32 + Load Cell) | A 70 mm Desktop Wind Tunnel That Weighs 4 mN of Drag
Category: Workshop > Science
Tags: wind tunnel, aerodynamics, drag, load cell, HX711, ESP32, BMP180, laser cutting, acrylic, 3D printing, fluid mechanics, sensors, STEM


## Intro

**Every file is also on GitHub**, organised in folders that follow the build, including all the raw logs from our tests, the KiCad project and the simulation sources: [github.com/notnamansinha/Wind-Tunnel-With-a-Millinewton-Drag-Balance](https://github.com/notnamansinha/Wind-Tunnel-With-a-Millinewton-Drag-Balance).

This is a small open-circuit wind tunnel that fits on a desk and measures the drag on a 12 mm model. It is 690 mm long, runs from a 12 V bench supply, and the force balance under the floor resolves a few tenths of a millinewton.

A 120 mm PC fan at the back pulls room air through an insect-net screen, a honeycomb made of plastic drinking straws, a second screen, a 4:1 contraction, a 70 mm × 70 mm clear test section and a 5° diffuser. The model sits on a thin steel sting that goes through the floor to a 1 kg bar load cell. An ESP32 reads the load cell, two pressure sensors, a thermistor, the fan's tachometer and an accelerometer ten times a second, shows the numbers on a 16 × 2 LCD and sends them to a laptop.

I'm Naman Kumar Sinha, a first-year engineering student at Ahmedabad University. Our team of four built this tunnel for the course ENR206 Sensors, Instruments and Experimentation in November 2026. The sizes come from the design method in the KTH thesis *Portable wind tunnel design* (Baydono and Sleiman, 2024), scaled down to a fan we could buy. From the first sketch to the last test run took us under three weeks.

There is a one-minute demo video of the build and the tunnel running, with its real sound: [youtu.be/pgWLS2pkmtU](https://youtu.be/pgWLS2pkmtU).

What it measured, from our raw logs of 15 to 17 November 2026:

- Air speed in the test section at full fan (3037 rpm): (6.1 ± 0.4) m/s. We designed for 5 m/s, and our own model had predicted 6.35 m/s.
- Drag of a 12 mm cube on its sting: 3.96 mN, with a standard deviation of 0.30 mN over 11 fan switches. That is roughly the weight of 0.4 g.
- The drag rises with the square of the fan speed to within 3.5 %, and the cube's drag coefficient stays between 1.02 and 1.07 (the textbook value is 1.05; the full-fan point also sets our air speed, so what this really shows is that the drag follows the square of the speed).
- A sphere and a cube of the same frontal area give a drag ratio of 0.39; the textbook ratio is 0.38. This check does not depend on how well the balance is calibrated.

The parts we bought cost about ₹2660 (Amazon.in and Robu.in), and about ₹800 of that went on parts the finished tunnel doesn't use (listed at the end of Supplies). The ESP32, HX711, LCD, MPU6050 and load cell were already ours, and the acrylic sheet, PLA and bench supply came from our university lab. Starting from nothing, budget roughly ₹1000 to ₹1500 more for those five boards at typical Indian online prices, plus the nine acrylic sheets and the PLA.

The files are attached to the steps where you need them: the Fusion 360 and STEP models in Step 3, the CFD, SPICE and Wokwi sources in Steps 5, 7 and 8, laser-cutting DXFs for the 45 acrylic pieces in Step 10, STL and 3MF files for the 13 printed parts in Step 11, the circuit diagrams in Steps 22 and 23, the ESP32 firmware and Python logger in Step 24, and the analysis scripts with one of our raw logs in Steps 28 and 29. Step 9 lists all of them.

**Contents.** Click a step to jump straight to it. Only want to build one? Read Step 1, then go straight to Step 9: Steps 2 to 8 explain how we designed it, and you don't need to run any of the simulations.

- **Before you start:** [Supplies](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Supplies,-Prices%20are)
- **Design and simulations:** [1 How It Works](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%201%3A%20How%20It%20Works) · [2 Design Constraints](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%202%3A%20Design%20Constraints) · [3 Sizing the Tunnel](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%203%3A%20Sizing%20the%20Tunnel) · [4 Will the Fan Be Fast Enough? Loss Budget and Fan Match](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%204%3A%20Will%20the%20Fan%20Be%20Fast%20Enough%3F%20Loss%20Budget%20and%20Fan%20Match) · [5 3-D CFD of the Air Path](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%205%3A%203%2DD%20CFD%20of%20the%20Air%20Path) · [6 Can the Balance Sense 4 Millinewtons? Measurement-Chain Model](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%206%3A%20Can%20the%20Balance%20Sense%204%20Millinewtons%3F%20Measurement%2DChain%20Model) · [7 Circuit Simulations and Power Budget](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%207%3A%20Circuit%20Simulations%20and%20Power%20Budget) · [8 Firmware in the Wokwi Simulator](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%208%3A%20Firmware%20in%20the%20Wokwi%20Simulator)
- **Files:** [9 Download the Files](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%209%3A%20Download%20the%20Files)
- **Build:** [10 Laser-Cut the Acrylic](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2010%3A%20Laser%2DCut%20the%20Acrylic) · [11 3D-Print the Parts](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2011%3A%203D%2DPrint%20the%20Parts) · [12 Base, Feet and Saddles](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2012%3A%20Base%2C%20Feet%20and%20Saddles) · [13 Settling Chamber](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2013%3A%20Settling%20Chamber) · [14 Straw Honeycomb](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2014%3A%20Straw%20Honeycomb) · [15 Contraction](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2015%3A%20Contraction) · [16 Test Section and Lid](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2016%3A%20Test%20Section%20and%20Lid) · [17 Diffuser and Fan](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2017%3A%20Diffuser%20and%20Fan) · [18 Screens, Joints and Sealing](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2018%3A%20Screens%2C%20Joints%20and%20Sealing) · [19 Force Balance](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2019%3A%20Force%20Balance) · [20 Balance Box, Sting and Model](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2020%3A%20Balance%20Box%2C%20Sting%20and%20Model) · [21 Mount the Sensors on the Tunnel](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2021%3A%20Mount%20the%20Sensors%20on%20the%20Tunnel)
- **Electronics and code:** [22 Power Wiring](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2022%3A%20Power%20Wiring) · [23 Signal Wiring](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2023%3A%20Signal%20Wiring) · [24 Firmware and Logger](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2024%3A%20Firmware%20and%20Logger) · [25 First Power-Up Checks](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2025%3A%20First%20Power%2DUp%20Checks)
- **Calibration and testing:** [26 Calibrate the Force Balance](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2026%3A%20Calibrate%20the%20Force%20Balance) · [27 Air Speed Without an Anemometer](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2027%3A%20Air%20Speed%20Without%20an%20Anemometer) · [28 Running a Drag Test](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2028%3A%20Running%20a%20Drag%20Test) · [29 Results](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2029%3A%20Results)
- **Limits, improvements and credits:** [30 Limitations, and How We Worked Around Them](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2030%3A%20Limitations%2C%20and%20How%20We%20Worked%20Around%20Them) · [31 Improvements We Couldn't Make, and How to Make Them](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2031%3A%20Improvements%20We%20Couldn%27t%20Make%2C%20and%20How%20to%20Make%20Them) · [32 Uses, References and Credits](https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/#:~:text=Step%2032%3A%20Uses%2C%20References%20and%20Credits)

**Difficulty:** intermediate. You need access to a laser cutter and a 3D printer, and you should be comfortable with a breadboard, basic soldering (about 14 joints) and uploading code to a microcontroller. **Our timeline:** parts ordered on 31 October, laser cutting on 3 and 4 November, printing and gluing over the following week of evenings, wiring and firmware on 15 November, and testing from 15 to 17 November.

Images: ph_00_cover_side_view.jpg, ph_02_inlet_end_view.jpg, ph_03_tunnel_daylight.jpg, S00_cad_overall.png, S23_01_drag_timeseries.png

## Supplies

Prices are what the listings showed on 31 October 2026, GST included. The attached 00_BOM_with_vendors.csv has every link and SKU, and marks what ended up in the finished tunnel.

**Sheet and filament**

- 3 mm cast acrylic, A3 (420 mm × 297 mm): 8 sheets for the body in any colour (ours is red) and 1 clear sheet for the test section. A 340 mm × 240 mm offcut is enough for the clear parts. 3 mm MDF works for the body too.
- About 150 g of PLA.

**Air path**

- Arctic P12 Pro 120 mm 4-pin fan (ACFAN00305A; 12 V, 0.33 A, 3000 rpm): Amazon.in, ₹779. [amazon.in/dp/B0DJDC74BP](https://www.amazon.in/dp/B0DJDC74BP)
- Plastic drinking straws, Ø6 mm × 200 mm (you need 106; buy a pack of 200 to allow for spoiled cuts). We first ordered paper straws but used plastic ones, because paper soaks up moisture from the air, softens and swells.
- Fibreglass insect net, 120 g/m², 18 × 16 mesh, 1.2 m × 0.9 m (4 ft × 3 ft) roll (you need two 150 mm × 150 mm squares): Amazon.in, ₹169. [amazon.in/dp/B0FJGCMFDD](https://www.amazon.in/dp/B0FJGCMFDD)
- Steel rod, Ø2 mm, at least 100 mm long (48 mm for the sting, 20 mm for the pulley axle, and a spare). Cut it with a small hacksaw or hard-wire cutters.
- 12 self-adhesive rubber feet, Ø15 mm × 6 mm

**Electronics**

- ESP32 DevKit V1, 30-pin, micro-USB, with an ESP32-WROOM-32 module (not a WROVER, which uses GPIO16 and GPIO17 for its own memory)
- 1 kg bar load cell, 80 mm × 12.7 mm × 12.7 mm, 4 wires
- HX711 load-cell amplifier board
- 2 × BMP180 pressure sensor boards, marked GY-68 or BMP180. The firmware works only with BMP180s, and the `i2cscan` command tells you which chip you have (Step 25). We ordered a "GY-BMP280" two-pack from Robodo on Amazon.in (₹111, [amazon.in/dp/B07DDJ3MFX](https://www.amazon.in/dp/B07DDJ3MFX)) and BMP180 boards arrived, so don't count on that listing: buy boards sold as BMP180.
- GY-521 MPU6050 accelerometer (optional)
- 16 × 2 LCD (JHD162A) with a PCF8574 I²C backpack
- 4-channel BSS138 level converter: Robu.in SKU 16919, ₹39
- LM2596 buck converter: Amazon.in (Electronic Spices), ₹98. [amazon.in/dp/B0BHNTGF23](https://www.amazon.in/dp/B0BHNTGF23)
- NTC thermistor, 10 kΩ, B = 3950 K (HaiWang MF58): Robu.in SKU R211389, ₹30
- 2 × 10 kΩ 1 % metal-film resistors: Robu.in SKU 582314
- 100 nF ceramic capacitor (Murata RDER71H104K0K1H03B): Robu.in SKU R181521, ₹17
- 100 µF 25 V electrolytic capacitor (Rubycon 25YXJ100M): Robu.in, ₹2.58. Please fit this one; we didn't, and regretted it (Step 22).
- 2 × 830-point breadboards
- Jumper wires: 40 × male-female 30 cm (Robu.in SKU 31328, ₹71), 2 packs of 20 male-male 20 cm (₹29 each), a 140-piece 22 AWG U-link kit (Robu.in SKU 28362, ₹109), and red and black 22 AWG silicone wire for the 12 V leads (₹25 per metre)
- A micro-USB data cable (some cheap cables only carry power)
- Rosin-core solder (about 0.8 mm) and 20 cm of 2 mm heat-shrink sleeve, for the pressure sensors, the HX711 and the NTC

**Fasteners and consumables**

- M3 × 6 brass heat-set inserts: 2 for the overload stops, plus 4 only if you screw the lid blocks down (Step 16): Robu.in SKU 261224, ₹91 for 25
- Screws you always need: 4 × M4 × 12 with Ø9 mm washers (load cell), 2 × M3 × 12 socket-head screws and 2 heat-set inserts (overload stops), and the 4 screws that come with the fan. Check the load cell's threaded holes before you buy: most 1 kg bar cells take M4 at both ends, but some take M5 at the cable end. If yours does, use M5 × 12 there; the free end, next to the overload stops, must take M4.
- Only if you bolt instead of gluing: 32 × M3 × 12 with 64 washers and 32 nuts (flanges), 8 × M3 × 10 with nuts (base splices), 6 × M3 × 12 with washers and nuts (P03 and P13 to the base), 4 × M3 × 8 and 4 inserts (lid). We glued all of these instead (Steps 12, 16, 18 and 19).
- Glue and tape as we used them: Fevibond (a rubber-based contact adhesive) to hold the acrylic panels, a hot-glue gun and Fevikwik (cyanoacrylate instant glue) to seal every joint from the outside, silver cloth duct tape over the seams, very thin double-sided tape for the screens, plus masking tape, double-sided foam tape, Blu-Tack, sewing thread, a strip of 80 g/m² office paper, nail varnish, and a little acetone for cleaning up CA. Solvent cement for acrylic is optional (Step 12).

**Tools**

- CO_2 laser cutter with a bed of at least 420 mm × 300 mm (or trim the A3 sheets to 400 mm long: every cut pattern fits in 392 mm × 286 mm)
- FDM 3D printer, bed at least 220 mm × 220 mm (we used an Anycubic Kobra 2 Neo)
- Bench power supply, 12 V, with an adjustable current limit of at least 1 A
- Multimeter, calipers, soldering iron (we also used its tip to melt the small sensor holes), craft knife, scissors, 120-grit sandpaper, a small file, a set square, screwdrivers, a 2.5 mm hex key, a small hacksaw or hard-wire cutters, 2 mm and 2.2 mm drill bits (turned by hand), a Ø6 mm drill bit shank for centring, a bamboo skewer and a stopwatch
- A 0.01 g scale for weighing the calibration mass (we didn't have one; Step 26 explains why you should)
- A laptop with Python 3 and either PlatformIO or the Arduino IDE 2

**Safety**

- Laser: run the extraction, never leave the cutter unattended (acrylic can catch fire) and never cut PVC, which releases chlorine gas.
- Soldering, heat-set inserts and melting holes in acrylic all give off fumes: work with good ventilation and eye protection.
- Hot glue and cyanoacrylate burn and bond skin. Keep acetone nearby for CA.
- Fevibond is solvent-based and flammable: use it with the window open and keep it away from the soldering iron and the glue gun.
- Wear eye protection when you cut the steel rod; the offcut flies.
- Electrical: keep the 12 V wiring off the breadboard and use the bench supply's current limit (Step 22).
- The fan has no finger guard. Keep fingers and loose wires away from the exhaust whenever it has power, or add a 120 mm guard (its small pressure loss is already in our budget, Step 4).

Our order also had a 12 V adapter, DC jacks, a fuse and holder, a diode, a rocker switch, a 10 kΩ pot, an INA219 current sensor, a 2N2222A transistor, a perfboard, some extra resistors and the paper straws we replaced, about ₹800 in all. The finished tunnel doesn't use any of them, because the bench supply's current limit and output button do the job of the fuse and switch. Skip them unless you want the extras in Step 31.

Images: tbl_bom_vendors.png
Attach: 00_BOM_with_vendors.csv

## Step 1: How It Works

*Pictures (tap one to enlarge): 1 Our tunnel with its sections labelled (air enters on the right); 2 The main sections and their sizes (all dimensions in mm); 3 Block diagram of the measurement system as built.*

This is a suction tunnel. The fan sits behind the test section and pulls the air through, so the air reaching the model has never been through the fan and carries none of its swirl.

Following the air from the inlet:

1. The inlet screen, a square of fibreglass net, keeps dust and insects out and breaks up the largest eddies.
2. The settling chamber is 140 mm × 140 mm inside and 70 mm long. It holds 529 short pieces of plastic straw, each Ø6 mm and 38 mm long, that straighten the flow.
3. A second net, the turbulence screen, closes the settling chamber.
4. The contraction narrows from 140 mm to 70 mm square over 164.7 mm. Its area ratio of 4 speeds the air up four times and evens out what unevenness is left.
5. The test section is 70 mm × 70 mm inside and 140 mm long, with all four sides in clear acrylic and a lid that comes off. The model sits in the middle of it.
6. The diffuser widens from 70 mm to 99 mm square over 165.7 mm, at 5° per wall, so the air slows down again before the fan and less pressure is wasted.
7. The fan is bolted to a flat plate at the end and blows out of the back.

The model is pushed onto a Ø2 mm steel sting that passes through a Ø8 mm hole in the test-section floor. Under the floor, in a closed box, the sting is glued into a clamp on the free end of the load cell. The cell lies on its side so that it bends along the flow. When the fan runs, the drag pushes the model downstream, the bar bends a tiny amount, and its strain gauges change their output by a few microvolts. The HX711 turns that into a 24-bit number ten times a second. Two adjustable stops sit 0.1 mm from the clamp so that a knock on the model cannot overload the cell.

The other sensors:

- BMP180 no. 1, in a sealed pod over a Ø2 mm hole in the settling chamber, gives the static pressure and temperature there, and from those the air density.
- BMP180 no. 2 sits in a second pod on the balance box. The plan was to get the air speed from the pressure difference between the two; Step 27 explains why we ended up using another method.
- An NTC thermistor through the lid measures the air temperature.
- The fan's own tachometer wire gives its speed (two pulses per turn).
- An MPU6050 on the fan saddle measures vibration.

The finished tunnel is 690 mm × 240 mm × 214 mm and has a mass of about 2.4 kg.

Images: ph_01_overview_labelled.jpg, S01_01_labelled_tunnel.png, S01_02_block_diagram.png

## Step 2: Design Constraints

Before any calculation we wrote down what we had to work within. Most of the design follows directly from this list.

The fan came first. A wind tunnel's fan has to push the whole flow against all the losses in the duct, and it was the one part we could not make. We chose the Arctic P12 Pro because it is a common 120 mm PC fan with a published pressure-flow curve, a tachometer output and PWM speed control, and it cost ₹779. From that point on, every size in the tunnel was worked out from the fan's Ø117 mm opening.

The machines set the next limits. The laser cutter takes A3 sheets on a 400 mm × 300 mm bed, so the 690 mm base had to be cut in three pieces and joined with splice plates, and no single part could be larger than 320 mm × 240 mm. The 3D printer has a 220 mm × 220 mm bed and the lab only had PLA, so all 13 printed parts were designed to fit on two plates and to work in PLA.

Then the sensors. We already owned a 1 kg bar load cell, and there was no budget for a more sensitive 100 g cell, so we had to show on paper that a 1 kg cell could resolve a drag of a few millinewtons (Step 6). We also had no anemometer or Pitot tube, so the air speed had to come from the tunnel's own sensors.

Finally, time and money. We had about two weeks between ordering parts and testing, and we aimed to keep the bought parts near ₹2000 (the final order came to ₹2660, including some parts we ended up not using). That ruled out curved contraction walls, a machined balance or a proper Pitot-static probe, and it is why the honeycomb is drinking straws and the screens are insect net.

Images: tbl_constraints.png

## Step 3: Sizing the Tunnel

*Pictures (tap one to enlarge): 1 The thesis rules next to the numbers we used; 2 The straw honeycomb: 23 × 23 straws, 38 mm long, filling the 140 mm duct; 3 Side profile of the air path and the mean air speed along it, from the continuity equation; 4 Laminar boundary-layer thickness along the test-section floor.*

We based the design on the bachelor thesis *Portable wind tunnel design* by D. Baydono and S. Sleiman (KTH Stockholm, 2024). It gathers the rules of Barlow, Rae and Pope and of Mehta and Bradshaw into one method: you choose the test section, then size the settling chamber, contraction, honeycomb, diffuser and fan around it. Their example tunnel has a 200 mm × 200 mm test section at 5 m/s, but they never built it.

We had to work the other way round, starting from the fan. The thesis wants the fan area to be two to three times the test-section area (its equations 20 and 21). With the P12 Pro's Ø117 mm opening that allows a square test section of at most 73.3 mm, so we chose 70 mm and kept the thesis ratio of length to side, 2:1, which gives a 140 mm long test section. The fan-to-test-section area ratio is then 2.19.

The contraction follows from its area ratio of 4, an inlet side *h*_in = 140 mm, an outlet side *h*_out = 70 mm and a wall angle *α* = 12°:

*L*_c = (*h*_in − *h*_out) / (2 tan *α*) = (140 mm − 70 mm) / (2 tan 12°) = 164.7 mm

For the diffuser, with area ratio *AR* = 2 and half-angle *θ* = 5°:

*L*_d = *D*_1 (√*AR* − 1) / (2 tan *θ*) = 70 mm × (√2 − 1) / (2 tan 5°) = 165.7 mm, with an exit side of 70 mm × √2 = 99 mm.

At 6° or 7° the diffuser would have been 137.9 mm or 118.1 mm long. We picked 5°, the smallest angle the rules allow, because the flow is least likely to separate from the walls there, and the tunnel still came out only 690 mm long. (The CFD in Step 5 shows that even 5° is not quite enough for a square diffuser with sharp corners.)

The settling chamber is half as long as its side: 70 mm.

The honeycomb is 529 cells cut from 106 drinking straws (Ø6 mm outside; we designed for a 0.3 mm wall, so about Ø5.4 mm inside) packed 23 × 23 across the 140 mm × 140 mm duct. We built it with plastic straws, which keep their shape in humid air. Cut to 38 mm, each cell is 7.0 times longer than it is wide, inside the recommended 6 to 10, and 85.5 % of the cross-section stays open. The porosity stays above the thesis minimum of 0.8 for straw walls up to 0.42 mm thick; at 0.5 mm it drops to 0.767, which we accepted. The NASA report by Bell and Mehta (1989) gives the same honeycomb rule and asks for screens with more than 57 % open area. Our 18 × 16 mesh net with strands of about 0.3 mm has 64 %.

The continuity equation then gives the speed in every section at the 5 m/s design point: 1.25 m/s in the settling chamber (1.46 m/s inside the straws), 5 m/s in the test section and 2.5 m/s at the diffuser exit. The flow needed is 0.0245 m³/s (51.9 cfm).

We also checked the boundary layer on the test-section walls with the laminar flat-plate formula *δ*_95 = 5*x* / √*Re*_*x*. At the measured 6.1 m/s the Reynolds number *Re*_*x* only reaches 54 000 at the end of the test section, so the layer stays laminar: 2.1 mm thick at the model and 3.0 mm at the exit. The cube's lowest face is 29 mm above the floor, well clear of it. While repeating this we noticed that the thesis quotes 0.055 cm for its own test section, where the same formula in SI units gives 5.5 mm; its code mixes centimetres and metres. That doesn't change its conclusion, but it is the reason we recomputed every number ourselves.

The 12 mm cube blocks 144 mm² of the 4900 mm² cross-section, 2.9 % (4.1 % including the exposed part of the sting), below the 5 % at which blockage corrections start to matter.

Every dimension of the tunnel lives in one Python file, tunnel_spec.py, and the thesis equations in another, paper_design.py (both attached to this step, with the Fusion 360 model and the assembly as a STEP file). The laser DXFs, the STL files and the simple drawings were generated from them, so those agree with each other. The Fusion 360 model and its STEP files are the earlier R3.1 model; for the parts, always use the DXFs and STLs.

Images: tbl_design_rules.png, S02_02_honeycomb_cad.png, S01_03_airspeed_along_tunnel.png, S02_03_boundary_layer.png
Attach: 06_CAD_Fusion360_and_STEP.zip

## Step 4: Will the Fan Be Fast Enough? Loss Budget and Fan Match

*Pictures (tap one to enlarge): 1 Best-estimate loss budget at 5 m/s, part by part; 2 Operating points for the three loss cases, and the measured speed; 3 Fan pressure against tunnel loss. The dot is the predicted operating point at 3037 rpm; the band is the speed we measured.; 4 The P12 Pro curve digitised from the data sheet, overlaid on the original as a check.*

The thesis stops once the fan is the right size. We added one more check, because a fan that is the right size can still be too weak: it has to supply the pressure the tunnel loses at the flow we want.

**Method.** Each part of the air path loses a pressure Δ*p*_i = *K*_i × ½*ρv*_i², where *v*_i is the local air speed and *K*_i a loss coefficient from Barlow, Rae and Pope or from Idelchik: wire-screen formulas for the nets, laminar duct flow for the straws, wall friction, the model's drag, and the diffuser's efficiency. Adding them up gives the tunnel's loss curve, which rises with the square of the flow. We built a low, a best and a high estimate, varying the screen strand thickness (0.25 mm to 0.36 mm), the straw wall (0.3 mm to 0.5 mm), leakage at the joints (0 % to 5 %) and a penalty for the uneven flow at the fan inlet (0 % to 15 %).

For the fan we digitised the pressure-flow curve on the Arctic P12 Pro data sheet ourselves: 67.3 Pa (6.86 mmH₂O) at zero flow, falling to zero at 0.0367 m³/s (77.8 cfm). The fan laws scale it to other speeds: the flow goes with the fan speed and the pressure with its square. Where the fan curve crosses the loss curve is the operating point.

**Results.** At the 5 m/s design flow the best-estimate loss is 9.3 Pa, while the fan still delivers 30.6 Pa at that flow, 3.3 times more than it needs. At the fan's rated full speed (3000 rpm, 100 % PWM) the operating point is 6.27 m/s, a 25 % margin over 5 m/s, and the fan would only need 2410 rpm (77 % PWM) to give 5 m/s. Even the high-loss case, at 19.1 Pa, reaches 5.32 m/s.

The loss budget shows where the pressure goes. The straws take the largest share, 2.54 Pa, because the air is squeezed through 529 small tubes; then the exhaust finger guard at 1.28 Pa, the diffuser at 1.17 Pa and the two screens at 0.94 Pa each. The contraction costs only 0.29 Pa. We dropped the finger guard from the order to save money but kept its loss in the model as a margin.

**How it compared with the real tunnel.** We measured (6.1 ± 0.4) m/s at 3037 rpm. At that fan speed the model gives 6.35 m/s (best), 6.64 m/s (low) and 5.39 m/s (high), so the measurement sits inside the band, 4 % below the best estimate. That is within our ±7 % measurement uncertainty, so the bench alone can't say whether the losses were higher than our best guess; the CFD in the next step suggests they were. The model was still good enough to choose the fan, mainly because the P12 Pro's curve is steep near free delivery: if the losses had been twice our estimate, full fan would still have given 5.58 m/s.

Images: chart_loss_budget.png, tbl_loss_cases.png, S03_01_fan_operating_point.png, S03_06_fan_curve_digitised.png
Attach: 06_CAD_Fusion360_and_STEP.zip

## Step 5: 3-D CFD of the Air Path

*Pictures (tap one to enlarge): 1 Grid study: results on the three grids and the 1-D loss model; 2 Mean velocity on the mid-plane, inlet to fan; 3 Speed and static pressure along the centreline; 4 Flow uniformity across the test section at the model station; 5 Near-wall reversed flow: none in the contraction, stalled corners in the diffuser; 6 The wake behind the cube; 7 Where the pressure is lost along the tunnel: CFD against the 1-D model; 8 Convergence history of the flow rate.*

The loss model treats each part separately and cannot tell whether the flow stays attached to the walls or how even it is across the test section. For that we simulated the whole air path in 3-D.

**Method.** We wrote a lattice-Boltzmann solver in Python and ran it on a laptop GPU (NVIDIA RTX 4050) through OpenCL: a D3Q19 lattice with a regularised BGK collision, a Smagorinsky large-eddy model (*C*_s = 0.10) and interpolated bounce-back walls, at about 1.8 billion lattice updates per second. The domain runs from just ahead of the inlet to 5 mm inside the fan, with no symmetry planes. The two screens are one-cell porous layers using the same screen formula as the loss model, the straws a 38 mm porous block fitted to the straw loss within 0.8 %, and the fan a boundary that always sits on the P12 Pro curve. A second set of runs holds the flow at the 5 m/s design value and reports the pressure the fan must supply. We ran three grids, 2.0 mm, 1.4 mm and 1.0 mm (11.6 million cells, 70 across the test section and 12 across the cube); the final set took 32 min of GPU time in total. The air mass balance closes to 0.39 % and the flow is steady to 0.13 %.

**Results at the fan's rated full speed (3000 rpm), finest grid, cube in place unless stated:**

- The test-section speed is 6.19 m/s, against 6.27 m/s from the loss model at the same fan speed, a 1.3 % difference. Against the like-for-like sealed 1-D case (no leakage or inlet penalty, 6.42 m/s) the CFD is 3.6 % lower.
- In the empty tunnel on the 1.4 mm grid, the core of the test section where the model sits is uniform to within 0.80 % over 42 mm × 42 mm (our pass mark was 2 %); over 56 mm × 56 mm, which reaches into the corner boundary layers, the deviation is 31 %.
- In the same empty-tunnel run the flow leaves the 12° straight-walled contraction fully attached, with no separation bubble at the joint.
- The diffuser is the weak spot. Its corners show mean reversed flow on 49 % of the wall perimeter with the model in place (61 % in the empty tunnel on the 1.4 mm grid), and it recovers a pressure coefficient of only 0.61 against an ideal 0.75.
- Behind the cube the separated wake is about 29.5 mm long on the finest grid, roughly 2.5 cube widths. The coarser grids disagree with each other on this, so treat it as rough.
- The total loss is 11.8 Pa at 5 m/s, 1.3 times the loss model's 9.3 Pa. Most of the difference is in the diffuser (+1.4 Pa) and the inlet screen (+0.43 Pa). So 5 m/s needs 2440 rpm, or 77.8 % PWM, instead of about 77 %.

**How much to trust it.** The speed rose with each refinement (6.00 m/s, 6.05 m/s, 6.19 m/s) and the loss at 5 m/s fell (14.0 Pa, 13.9 Pa, 11.8 Pa), and the last change is the largest, so neither has fully converged: 6.19 m/s is probably a lower bound, and the 1.3 times loss excess may shrink on a finer grid. The reason is the 2 mm to 3 mm laminar boundary layers, which get only two to four cells even on the finest grid. The diffuser's pressure recovery shows the same trend (0.33, 0.58 and 0.61 on the three grids). A higher sub-grid constant (0.14) lowered the speed to 6.12 m/s, raised the loss to 18.2 Pa and the stalled perimeter to 55 %, and cut the recovery to 0.49. The sharp inlet edge and the exhaust guard (1.7 Pa together at 5 m/s) are 1-D terms added to the CFD, not simulated. With just 12 cells across the cube, the CFD cannot give a reliable drag coefficient for it, so we did not use one. Other things the model leaves out: individual straws and screen wires, the fan's rotor and swirl, and any leaks. We also threw away two earlier sets of runs and one single run. In one set a numerical instability filled the test section with fake turbulence; in the other a bug in the inlet set-up drove the air to an impossible 11.8 m/s; the 1.0 mm empty-tunnel run showed 2.4 % spurious turbulence in the core. All three problems were found and fixed before the final runs.

**What it told us.** The fan choice was confirmed: scaled to our measured 3037 rpm, the CFD gives 6.27 m/s against (6.1 ± 0.4) m/s measured, about 3 % apart. The loss model was a little optimistic. The diffuser stall suggests a smaller angle, rounded corners or a curved wall would recover more pressure; we kept 5° because a 4° diffuser would have made the tunnel about 40 mm longer, and the speed margin was already comfortable.

Images: tbl_cfd_grids.png, S03_02_cfd_midplane_velocity.png, S03_03_cfd_centreline.png, S03_04_cfd_uniformity.png, S03_14_cfd_near_wall_separation.png, S03_05_cfd_cube_wake.png, S03_13_cfd_loss_vs_1d.png, S03_15_cfd_convergence.png
Attach: 07_Simulations_CFD_SPICE_Wokwi.zip

## Step 6: Can the Balance Sense 4 Millinewtons? Measurement-Chain Model

*Pictures (tap one to enlarge): 1 Predicted cube drag and signal-to-noise ratio against fan duty; 2 Predictions made before building, against the bench measurements.*

A 1 kg load cell measuring a few millinewtons sounds like a bad match, so before we committed to it we worked out whether the signal would rise above the noise.

**Sensitivity.** A bridge rated at 1.0 mV/V, excited at 4.3 V by the HX711, gives 4.3 mV at its full 1 kg (9.81 N), or 0.438 mV/N. At a gain of 128 the HX711's input range is ±(0.5 × 4.3 V / 128) = ±16.8 mV spread over 2^24 counts, so the balance should give about 219 000 counts per newton, 4.6 µN per count.

**Noise.** The HX711's own input noise (50 nV RMS at 10 samples per second) plus the Johnson noise of a 1 kΩ bridge comes to about 25 counts RMS, 0.12 mN, per reading with the fan off.

**Signal.** From the loss model's air speeds and a drag coefficient of 1.05, the cube's drag is 1.40 mN at 4 m/s, or 307 counts. That is a signal-to-noise ratio of 12 for a single reading, comfortably above our target of 5, and about 70 for a 30 s on/off step. The sphere has about 0.43 times the cube's drag and needs a little more averaging at the lowest speeds.

**Uncertainty.** With the pressure pair as the only speed reference, the model put the uncertainty of the cube's drag coefficient at ±19 % (k = 2), mostly from the pressure-pair constant *K*. A ratio between two bodies measured at the same fan speed does not depend on *K* at all, which is why we later leaned on the sphere-to-cube comparison.

The conclusion was to keep the 1 kg cell, the 12 mm cube, 30 s averaging and 10 samples per second, with no design change. Had the bench noise turned out worse, the fall-backs were a 13.7 mm cube, a flat plate, or 60 s segments.

**How the predictions held up.** The second table compares them with what we measured. The air speed and the drag of the cube and sphere landed within a few per cent once the small speed difference is allowed for. Our cell turned out about 1.3 times more sensitive than the assumed 1.0 mV/V, but its noise was higher still, so one reading scattered by 0.20 mN instead of the predicted 0.12 mN. Averaging over 20 s made up for it. Compared at the same fan speed (3037 rpm), which keeps the comparison independent of how we derived the air speed, the cube's drag came out 5 % and the sphere's 13 % below the model; both still depend on the 1.00 g calibration mass. One target was missed: with the fan running, a single reading scattered by about 120 counts against the 62 counts the model allowed, so the single-reading signal-to-noise ratio at full fan was about 10 rather than 29, and below 5 under about 4.4 m/s. Averaging over 20 s (0.03 mN) recovers it, which is why the step method matters. The bare sting came out much lower than predicted; that is the least certain number on both sides. The pressure pair fell short, for the reason explained in Step 27.

Images: tbl_force_snr.png, tbl_predicted_vs_measured.png
Attach: 06_CAD_Fusion360_and_STEP.zip

## Step 7: Circuit Simulations and Power Budget

*Pictures (tap one to enlarge): 1 SPICE checks and what each one changed; 2 Power budget of the finished tunnel; 3 KiCad design schematic, sheet 1 (sheets 2 to 5 are in the attachment); 4 HX711 clock through the BSS138 level converter; 5 Fan tach signal at GPIO27; 6 NTC divider voltage against temperature, with tolerance corners; 7 I²C rise times against bus capacitance; 8 RC filters at the analog inputs; 9 Fan PWM driver waveforms (design option); 10 Switch-on surge through the fuse (original design); 11 LTspice against ngspice on the same deck.*

We simulated every interface between a sensor and the ESP32 in ngspice, and re-ran two decks in LTspice as a cross-check (the fan PWM driver and a heated-probe circuit, both for parts we later left out; the two simulators agree within 0.1 %), using the manufacturers' models for the 2N2222A, the BSS138 MOSFET (both onsemi and Fairchild versions) and the 1N5822 diode. The circuit was drawn as a KiCad schematic (a root sheet and four sub-sheets) and passed its electrical rules check. The decks model the original parts list (BMP280s, INA219, fuse and diode); the as-built circuit is simpler. Each deck ends in a list of pass/fail checks against data-sheet limits; the table sums them up.

Three results changed the design.

- **The HX711 clock.** The usual HX711 library uses 1 µs clock pulses. Through the BSS138 level converter those pulses only reach 3.56 V on the 5 V side, too close to the HX711's threshold. With 6 µs pulses they reach 4.99 V. The Wokwi simulation (next step) showed why 5 µs wasn't safe either: the ESP32's microsecond delay rounds down, so some 5 µs pulses came out at 4.53 µs. Our firmware therefore uses 6 µs.
- **The I²C sink current.** When the LCD's backpack pulls its data line low through the level converter, it has to sink the current of every pull-up resistor on both sides. In SPICE this came to 2.93 mA against the 3 mA limit; a hand calculation with a second pressure sensor's pull-ups added gave 3.22 mA. The design therefore removed the extra pull-ups. In the final build the second BMP180 sits on its own bus, so its pull-ups don't load the LCD line at all, and every module keeps its own pull-ups (Step 23).
- **Losing the 5 V supply.** With the 12 V supply off, the dead 5 V side of the level converter drags the 3.3 V I²C bus down to about 2.05 V, below what the ESP32 reliably reads as high. So I²C cannot be trusted while the supply is off, and the firmware treats a missing LCD or HX711 as "supply off": it stops the fan command and keeps re-scanning for the devices.

Other checks became rules in this guide rather than design changes. The fan's tach input stays inside the ESP32's limits with a pull-up to 3.3 V, but a fan with its own pull-up to 12 V would put 3.96 V on the pin, hence "never pull the tach up to 12 V". An uncalibrated NTC can be off by up to ±4.9 °C, hence the comparison with the BMP180. The 25 kHz PWM ripple is attenuated by 23 dB at the analog pins, and the ADC settles properly as long as it samples slowly, which the 10 Hz firmware does. The PWM transistor deck showed the fan's input floats high, so the fan runs at full speed whenever the ESP32 resets; that is where "switch the supply off before flashing" comes from.

Two decks describe parts we finally left out: the 2N2222A PWM driver, which Step 31 explains how to add back, and the fuse with its switch-on surge (its I²t stayed at 65 % of the melting value in the worst case), which you only need if you power the tunnel from a mains adapter instead of a current-limited bench supply. The checks that still fail concern parts we didn't fit (a stalled servo would draw 816 mA, or 1146 mA with the fan starting), the NTC below 3 °C, and the 5 V LCD line with more than about 100 pF of wiring per side, so keep the LCD leads short.

**Power budget.** As built, the 12 V supply carries 359 mA typically and 423 mA at most, well inside a 1 A current limit; most of it is the fan's 330 mA. The LM2596's 5 V rail carries 38.5 mA typically and up to 134 mA if the LCD backlight is the bright kind. The laptop's USB port supplies 63 mA to 117 mA of its 500 mA.

Images: tbl_spice_checks.png, tbl_power_budget.png, S03_07_kicad_sheet1.png, S03_09_spice_level_shifter.png, S03_08_spice_tach_input.png, S03_10_spice_ntc.png, S03_19_spice_i2c_rise.png, S03_18_spice_rc_filters.png, S03_16_spice_fan_pwm_waveforms.png, S03_20_spice_power_inrush.png, S03_21_ltspice_vs_ngspice.png
Attach: 07_Simulations_CFD_SPICE_Wokwi.zip, 05_Electronics_KiCad_and_Wiring.zip

## Step 8: Firmware in the Wokwi Simulator

*Pictures (tap one to enlarge): 1 What we checked in Wokwi; 2 Simulated drag steps passed through the firmware and the logger; 3 The simulated LCD showing the force at full fan; 4 Wokwi run with the mock fan at 3000 rpm and the MPU6050 removed; 5 Fault test: no tach pulses, tach fault raised.*

While the parts were still on order, we tested the firmware in Wokwi, an online ESP32 simulator. Wokwi has no HX711 load cell with drag, no fan tachometer and no BMP280 that behaves like ours, so we wrote small mock chips for them in C. The HX711 mock produces the drag our model predicted at each fan duty; the fan mock outputs tach pulses at a set frequency. Wokwi's logic analyser recorded every pin, and we parsed the recordings to check the timing.

What it showed:

- The fan PWM ran at 25.000 kHz (median period 40.000 µs over almost half a million periods), and the duty ramped from 0 % to 50 % at the designed 20 % per second.
- Every HX711 read was exactly 25 clock pulses. The useful catch was the clock timing: asked for 5 µs pulses, the ESP32 produced some as short as 4.53 µs, because its microsecond delay rounds down. We changed to 6 µs, which gave 5.76 µs to 7.23 µs, safely between the HX711's minimum and its 50 µs power-down limit. That fix went straight into the real firmware.
- With the mock producing the predicted cube drag at 4.00 m/s, 5.00 m/s and 6.27 m/s, the firmware read 311.8, 475.0 and 749.8 counts against 307.3, 480.1 and 755.0 expected, with no protocol errors. Replaying that simulated log through our step analysis gave back 1.40 mN, 2.20 mN and 3.40 mN, so the whole chain from sensor to result worked before we had touched hardware.
- Fault cases behaved as intended: an open NTC raised its flag, a missing MPU6050 was skipped, a stalled fan raised a tach fault, and the tare waited while the LCD and HX711 were missing.

The sketch here is the pre-build version of our firmware, written for BMP280s and an INA219 current sensor; the firmware for the finished tunnel is the one in Step 24. The sketch and the three mock chips are attached for reading. To run them, Wokwi also needs the project's diagram.json and each chip's .chip.json file, which Instructables won't take; the complete project is in our GitHub repository (Step 9). In Wokwi's Library Manager, add LiquidCrystal I2C, Adafruit BMP280 Library, Adafruit INA219, Adafruit MPU6050, Adafruit Unified Sensor and Adafruit BusIO.

We also swept the mock tach at 1200 rpm, 1800 rpm and 2400 rpm, and checked the pressure-pair and HX711 calculations on the PC against hand-worked values (all passed). The simulator has two limits. Wokwi's ADC model adds an offset of about 142 mV and a 4 % gain error, so a simulated 24 °C read as 18.2 °C; we checked the temperature maths separately, and on the real board the NTC read 0.3 °C to 1.5 °C above the BMP180. And Wokwi shows an undriven pin as high, so it could not show the fan running flat out while the ESP32 resets; the SPICE deck caught that instead. These runs used the earlier version of the firmware with a BMP280, a speed knob and a current sensor, so they are evidence for the timing and the data chain rather than for the final pin-out.

Images: tbl_wokwi_checks.png, S03_11_wokwi_drag_steps.png, S03_12_wokwi_lcd_force.png, S03_22_wokwi_run_tach_3000rpm.jpg, S03_23_wokwi_fault_no_tach.jpg
Attach: 07_Simulations_CFD_SPICE_Wokwi.zip, 03_ESP32_Firmware.zip

## Step 9: Download the Files

Instructables doesn't accept .zip files, so each file is attached to the step where you use it. This is the full list. All drawings are in millimetres at 1:1, so please don't scale anything.

- **This step and Supplies:** 00_BOM_with_vendors.csv, every part with quantity, vendor, SKU, price and link, and whether it is in the finished tunnel. This step also has NEW_08_Final_Report_ENR206.pdf, our 25-page course report with the theory, the full results and the analysis behind every number here (it is attached to Step 29 as well).
- **Step 3:** the Fusion 360 model (ENR206_Wind_Tunnel_R3.1.f3d), the whole assembly as one STEP file, and the two Python files that hold every dimension (tunnel_spec.py) and the thesis equations with our loss model from Step 4 (paper_design.py).
- **Step 5:** the 3-D lattice-Boltzmann CFD solver (lbm3d.py) with its case set-up, run and post-processing scripts.
- **Step 7:** the SPICE test bench (run_all.py writes every deck and runs it in ngspice), the power-budget script, and the KiCad schematic as a PDF.
- **Step 8:** the Wokwi sketch and the custom chips we wrote to imitate the HX711 with a drag signal, the fan's tach and the pressure sensors, for reading (Step 8 says what else Wokwi needs).
- **Step 10:** the nine nested sheets exactly as we cut them (MDF_sheet_01_of_08 to MDF_sheet_08_of_08 for the body, ACRYLIC_sheet_01_of_01 for the clear parts), a test coupon to cut first, and the cut list. "MDF" in the names is left over from an MDF version; ours were acrylic.
- **Step 11:** two ready-made plates for a 220 mm × 220 mm bed as 3MF, every printed part on its own as STL, and the print settings.
- **Steps 22 and 23:** the as-built circuit diagram, the block diagram and the ESP32 pin-out, all as PDF.
- **Step 24:** the firmware as it runs in our tunnel (NEW_ENR206_WindTunnel.ino and bmp180.h) and the laptop logger.
- **Step 28:** the step-method analysis script and our cube run to try it on.
- **Step 29:** the scripts that drew every graph in this Instructable from our logs, and the report again. They are there to read: to run, they need our full log archive.

Some of our files are in formats Instructables won't take: all 123 raw logs from our three days of testing, the KiCad project itself, the SPICE decks and their outputs, the Wokwi project file, one DXF per part for re-cuts, and a STEP file for each printed part. They are all in our GitHub repository, in folders that follow the build: [github.com/notnamansinha/Wind-Tunnel-With-a-Millinewton-Drag-Balance](https://github.com/notnamansinha/Wind-Tunnel-With-a-Millinewton-Drag-Balance). If anything is missing, email me (the address is in Step 32).

In the DXFs, the CUT layer is cut through and the ENGRAVE layer is a light score (flow arrows and foot marks). The part numbers are not in the files: the sheet map in Step 10 shows which piece is which.

Attach: 00_BOM_with_vendors.csv, 01_Laser_Cut_Files_DXF.zip, 02_3D_Print_Files_STL_3MF.zip, 03_ESP32_Firmware.zip, 04_Logger_Analysis_and_Raw_Data.zip, 05_Electronics_KiCad_and_Wiring.zip, 06_CAD_Fusion360_and_STEP.zip, 07_Simulations_CFD_SPICE_Wokwi.zip, NEW_08_Final_Report_ENR206.pdf

## Step 10: Laser-Cut the Acrylic

*Pictures (tap one to enlarge): 1 Every laser-cut part with its quantity and size in mm; 2 The nine sheets as we cut them, with the part numbers marked; 3 Where each laser-cut part goes; 4 The laser at work (animated); 5 Cut acrylic pieces, still in their protective paper, with the part numbers written on.*

The structure is 45 pieces of 26 different parts, all cut from 3 mm sheet: 41 body pieces on eight A3 sheets and four clear pieces for the test section.

1. Use cast acrylic rather than extruded. It cuts with a cleaner edge and bonds better with solvent cement. We cut the body from red acrylic and the test section (floor M13, side walls M14 and lid M15) from clear. The body can also be 3 mm MDF, which is why the body sheet files are called MDF_sheet.
2. Cut the test coupon first. The saddle tabs are 12 mm × 3 mm and their slots in the base are 12.2 mm × 3.2 mm; the flange holes are Ø3.4 mm for M3 screws. Loose tabs are fine, because every joint is glued. If a tab won't go into its slot, ask for a smaller kerf offset, or file the slots after cutting. Check that an M3 screw passes through the Ø3.4 mm hole.
3. Cut the eight body sheets (MDF_sheet_01_of_08 to MDF_sheet_08_of_08, sheets 1 to 8 on the sheet map) and the clear sheet (ACRYLIC_sheet_01_of_01, sheet 9), all attached here. We simply used the lab cutter's standard setting for 3 mm sheet; if your cutter has no preset, find the power and speed on the test coupon first. Send only the CUT and ENGRAVE layers.
4. The part numbers are not engraved. As each piece comes off the bed, write its number on the protective paper (or on a strip of masking tape on the hidden face). The sheet maps in the images show where every part is. In our photos and video the pieces look brown because the acrylic is still covered in that paper.
5. Sort the pieces into six bags: base (M01, M02, M03, 2 × M04); settling chamber (2 × M05, M06, 2 × M07, 2 × M08, 4 × M09); contraction (M05, 2 × M10, 2 × M11, M12); test section (2 × M12, M13, 2 × M14, M15); diffuser and fan (M12, 2 × M16, 2 × M17, M18, M25); saddles and balance box (M19, 2 × M20, M21, M22, 2 × M28, M29, 2 × M30). There are no laser parts M24 (that number is the steel sting, Step 20), M26 or M27, and M23 is a control panel we never cut.
6. Measure the sheet thickness with calipers. The design assumes 3.0 mm. If yours is over 3.2 mm, file the saddle slots (3.2 mm wide) to fit; if it is under 3.0 mm, sand the P12 plug's stem flush with the inside of the lid later.

A few parts look alike. M07 is 70 mm × 146 mm, while M08 is 70 mm × 140 mm and has a Ø2 mm hole and a flow arrow. The contraction panels M10 and M11, and the diffuser panels M16 and M17, differ by 6 mm in width, so measure them. M05 and M06 are identical 176 mm squares, so any one of them can be the M06.

Leave the protective film on until a piece is glued. Only cut acrylic with the extraction running, never leave the cutter unattended, and never put PVC in a laser cutter: it gives off chlorine gas.

Images: tbl_laser_cut_list.png, S05_02_sheet_maps.png, S05_02_exploded_laser_parts.png, gif_laser_cutting.gif, ph_08_laser_parts_labelled.jpg
Attach: 01_Laser_Cut_Files_DXF.zip

## Step 11: 3D-Print the Parts

*Pictures (tap one to enlarge): 1 The printed parts with their quantities and settings; 2 Print plate 1: 12 parts; 3 Print plate 2: 6 parts; 4 Where each printed part goes (in orange); 5 Pressing the heat-set inserts into P07 and P13.*

There are 13 different printed parts, P03 to P15 (there is no P01 or P02), 19 pieces in all, or 17 without the optional P11. All are PLA. We printed them on an Anycubic Kobra 2 Neo in two plates, and the files for both plates are ready to slice.

- Plate 1 (2 × P06, 4 × P07, P10, 2 × P11, P12, P13, P14): 0.20 mm layers, 4 walls, 6 top and 5 bottom layers, 60 % infill, no supports.
- Plate 2 (P03, P08, P09, P04, P05, P15): 0.16 mm layers, 4 walls, 7 top and 6 bottom layers, 60 % infill, tree supports touching the build plate only (they are for the sphere).
- Both plates: 205 °C nozzle, 60 °C bed, a 5 mm brim, and the part fan at 100 % from layer 3.
- In the slicer, change P08, P15 and both P10 pods to 100 % infill (the pods have to be airtight) and the two models, P04 and P05, to 20 %.
- Print the pressure pod P10 twice, one for each BMP180 (the plate file holds one, so duplicate it in the slicer). The single-part files are in the position each part sits in the tunnel, not the print position: if you print from them, lay each part as it lies on the plates (P08 and P14 bridge-down, P12 cap-down, P10 open side down). You can leave out P11, the control-panel bracket; we never built the panel.
- The attached PRINT_SETTINGS.csv is our per-part design list and differs in places (layer height, walls and infill). The plate settings above are what we actually printed, and they worked.

What the parts are: P03 is the pedestal that holds the fixed end of the load cell, P08 the clamp on its free end that holds the sting, and P13 the frame for the overload stops. P04 is the 12 mm cube and P05 the Ø13.54 mm sphere; both have a frontal area of 144 mm². P06 are collars for the lid ports, P07 the lid screw blocks, P09 the MPU6050 plate, P10 the sealed pressure pods and P12 the plug for the large lid port. P14 and P15 are the bracket and Ø24 mm pulley used for calibration.

After printing:

1. Remove the brims. P03 and P13 have to sit flat on the base.
2. Clear the Ø2.2 mm sockets in the cube and the sphere by turning a 2.2 mm drill bit in them by hand. Clear the Ø2.05 mm sting socket in P08 the same way with a 2 mm bit and test-fit the rod now: once the box is closed you can't reach it.
3. Try the fits. The P12 stem should push into the Ø12 mm lid port (a turn of tape helps if it is loose), and, once the test section is built (Step 16), the lips of P14 should drop inside its walls (sand them if they are tight).
4. Fit the M3 × 6 heat-set inserts with a soldering iron at 190 °C to 200 °C, which is right for PLA: always one into each post of P13, from the outside, for the overload-stop screws, and one into the top hole of each P07 only if you will screw the lid down. Press slowly and keep the insert square. P13 has only 2.9 mm of plastic over each hole, so go gently there, and let the inserts cool for a minute before loading them.

P03 and P08 have slots instead of round holes, so they fit any 1 kg bar cell whose mounting holes are between 4.5 mm and 20.5 mm from its ends. We never measured our cell and didn't need to.

PLA starts to soften at about 55 °C, so keep the finished tunnel out of direct sun and out of hot cars.

Images: tbl_print_list.png, S06_02_plate1.png, S06_03_plate2.png, S06_04_where_prints_go.png, S06_05_heat_set_inserts.png
Attach: 02_3D_Print_Files_STL_3MF.zip

## Step 12: Base, Feet and Saddles

*Pictures (tap one to enlarge): 1 The base: three pieces joined by two splice plates on top; 2 Positions of the 12 rubber feet (mm); 3 Saddles S1, S4 and S5 glued square to the base.*

**Before you glue anything.** Fevibond is a contact adhesive. Spread a thin coat on both surfaces, wait about 10 minutes until it is dry to the touch, line the parts up with the set square, and press them together. It grabs at once and can't be slid afterwards, so dry-fit every joint with masking tape first. After about an hour, run a bead of hot glue or Fevikwik along the outside of the joint to make it strong and airtight, and leave it overnight before you put any load on it. We always glued from the outside so that nothing sticks into the air path. Solvent cement is a neater alternative for acrylic, and wood glue for MDF. Use CA sparingly on the clear parts and keep the air moving, because its fumes can leave a white bloom on acrylic.

**Front and back.** Stand so that the engraved flow arrows point from your left to your right. The edge nearest you is the front; the far edge is the back, the electronics (+Y) side, where the pressure pods, the HX711 and the breadboards go. The tunnel's centreline runs along the base 110 mm from the front edge.

1. Lay the three base pieces in a row with the engraved side up and all the flow arrows pointing the same way: M01 (220 mm × 240 mm) at the inlet end, M02 (320 mm × 240 mm) in the middle and M03 (150 mm × 240 mm) at the fan end. Don't swap M02 with another piece; it carries the saddle slots and the holes for the balance.
2. Push the joints tight. They fall 220 mm and 540 mm from the M01 end. Glue an M04 splice plate (50 mm × 180 mm) on top of each joint with its holes over the holes in the base. If you have screws, add four M3 × 10 per splice with the nuts underneath. Weigh the joints down while the glue sets.
3. Turn the base over onto a cloth and stick on the 12 rubber feet. The + marks are engraved on the top face, so copy them through or measure: two rows, 10 mm in from the front edge and 30 mm in from the back (electronics) edge, at 58 mm, 305 mm, 340 mm, 375 mm, 499 mm and 600 mm from the M01 end. If you bolted the splices, keep clear of the nuts at 208 mm, 233 mm, 528 mm and 553 mm.
4. Turn the base back over and glue in three of the saddles, each at exactly 90° to the base. A set square and a strip of tape hold them while the glue sets. M19 (S1, the widest) goes at the inlet end, M21 (S4) under the diffuser and M22 (S5) at the fan end. The tabs of each saddle fit only its own slots.
5. Leave the two M20 saddles (S2 and S3) out for now. They double as the ends of the balance box and go in at Step 20.

The finished base is 690 mm × 240 mm and should stand on all 12 feet without rocking. The saddle centres are 38 mm (S1), 478.5 mm (S4) and 579.9 mm (S5) from the inlet face of the tunnel, which is 20 mm in from the end of M01. If you sight along the base, the three cradles should line up.

Images: S07_01_base_splices.png, S07_02_feet.png, S07_03_saddles.png

## Step 13: Settling Chamber

*Pictures (tap one to enlarge): 1 The settling chamber built on its outlet flange; 2 Inlet flange and the four straw stops (see-through view).*

1. Lay one M05 flange (176 mm × 176 mm) flat on the bench. This will be the outlet end of the settling chamber, and you build the box standing on it.
2. Glue the two M08 side walls (70 mm × 140 mm) upright on it, with their inside faces flush with the 140 mm opening and their flow arrows pointing down towards the flange. Each M08 has a Ø2 mm pressure-tap hole, which should now be 16 mm from the flange.
3. Glue the M07 top and bottom (70 mm × 146 mm) across the edges of the walls so that they cover the 3 mm edges of the M08s. The inside of the box must be 140 mm × 140 mm and square.
4. Glue the second M05 onto the open end. This is the inlet, and its opening should be flush with the inside of the walls.
5. Cut a 38 mm spacer from a scrap strip. Use it to glue the four M09 triangles (12 mm legs) into the inside corners with their front faces 38 mm from the inlet face. The straw bundle rests against these stops.

Don't sand or file the two Ø2 mm tap holes, and push any glue out of them before it sets. A burr on a pressure tap changes the reading. The tap on the electronics (+Y) side gets pressure pod no. 1 in Step 21; the one on the other side is simply taped over from the outside.

When you hold a 38 mm piece against the inlet face, it should end exactly at each stop.

Images: S08_01_settling_box.png, S08_02_inlet_flange_stops.png

## Step 14: Straw Honeycomb

*Pictures (tap one to enlarge): 1 106 straws cut into 529 cells of 38 mm; 2 Our honeycomb seen through the inlet screen.*

You need 529 cells, 38 mm long. Each 200 mm straw gives five, so 106 straws are enough and a pack of 200 leaves plenty of spares for the ones you crush. Use plastic straws. We started with paper ones, but paper soaks up moisture from the air, softens and swells, which slowly closes the cells.

1. Measure the wall of one straw with calipers. Up to 0.5 mm is fine (the design assumes 0.3 mm), and plastic straws are usually thinner than that, which leaves a little more open area. Much thicker walls block too much of the duct, so look for thinner straws. Also lay ten straws side by side: they must measure 60 mm or less, or 23 of them won't fit across the 138 mm bundle.
2. Make a simple jig with a stop 38 mm from a cutting line. Cut each straw into five 38 mm cells with sharp scissors or by rolling it under a craft knife; a bamboo skewer inside keeps it round while you cut.
3. Stand the cells up in a 23 × 23 square inside a 138 mm square. The corner of a cardboard box makes a good former. Wrap one layer of masking tape round the bundle and don't glue the straws to each other.
4. Push the bundle in from the inlet until it sits against the four corner stops. Its front face is then flush with the inlet face.

Throw away any cell that is crushed or oval, because it will disturb the flow. The bundle should be snug with no gaps at the walls, and you should see light through every cell.

Images: S09_01_straw_honeycomb.png, ph_06_inlet_screen_straws.jpg

## Step 15: Contraction

1. Sand only the narrow (70 mm) end of each of the four panels to the 12° wall angle, so that it sits flat against the small flange. On 3 mm sheet that is a bevel taking about 0.6 mm off the outer edge.
2. Stand the third M05 flat; it is the wide end of the contraction. Glue on the two M11 side panels (140 mm narrowing to 70 mm), then the M10 top and bottom (146 mm narrowing to 76 mm) over the edges of the sides. The flow arrows on M10 point towards the narrow end.
3. Glue an M12 flange (106 mm × 106 mm) onto the narrow end, with its 70 mm × 70 mm opening flush with the duct.
4. Fill the small wedge-shaped gaps at the wide end with glue and wipe the inside smooth.

The narrow end should measure 70 mm × 70 mm inside, and the contraction should be 164.7 mm long along the flow (168.3 mm along a panel). Run a finger along the inside from one flange to the other: you shouldn't feel any step.

Images: S10_01_contraction.png

## Step 16: Test Section and Lid

*Pictures (tap one to enlarge): 1 The clear test section: floor, two walls and two flanges; 2 The lid and its four screw blocks; 3 Port collars, the plug and the NTC probe; 4 Our test section: cube on the sting, NTC lead in the lid collar, white plug in the large port, lid taped down; 5 The 12 mm cube on its Ø2 mm sting, which passes through the Ø8 mm floor hole.*

1. Peel back only about 5 mm of film where you will glue. Lay the clear floor M13 (140 mm × 76 mm, with the Ø8 mm sting hole in the middle, 70 mm from each end) flat, and stand the two M14 side walls (140 mm × 70 mm) on it, flush with its long edges. Glue them with Fevibond as in Step 12, holding each wall square with the set square, then run a thin bead of Fevikwik along the outside of each joint.
2. Glue an M12 flange to each end, with the 70 mm × 70 mm opening flush with the inside faces.
3. Don't glue the lid, M15 (139 mm × 104 mm). It has three ports: a Ø12 mm one above the model and two Ø6 mm ones upstream of it.
4. The lid blocks are optional. If you use them, screw the four P07 blocks loosely to the lid with M3 × 8 screws, put the lid on, and glue the blocks to the outside of the side walls, flush with the tops of the walls, one at each end of each wall, centred under the lid's four corner holes (9.5 mm from each end of the lid). Glue them to the walls only, never to the lid. The lid then lifts straight up between the flanges, and its corner notches clear the flange bolts. Without screws, as on our tunnel: put the lid on, slide each block up under the lid's overhanging edge with a strip of paper between block and lid, and Fevikwik the block to the wall only.
5. Glue a P06 collar over each Ø6 mm port. A Ø6 mm drill shank through the collar and the lid keeps it centred while the glue sets.
6. Extend the NTC's two leads to about 460 mm first: solder on thin wire (or the cut-off ends of two male-female jumpers) and slide heat-shrink over each joint. Then push the thermistor through the upstream collar until the bead is 22 mm below the lid, and seal around it with Blu-Tack. Tape the other Ø6 mm port shut.
7. Push P12 into the Ø12 mm port so that it is flush with the inside of the lid.

On our tunnel the lid blocks are fixed with Fevikwik and the lid is simply held down with tape along the seams, which also seals it. Before every run, tape the two long seams and the two 0.5 mm gaps at the ends, and make sure all three ports are closed. On our first day one of the small ports was open and the tunnel lost a lot of its speed.

Images: S11_01_test_section.png, S11_02_lid_blocks.png, S11_03_ports_plug_ntc.png, ph_11_test_section_cube.jpg, ph_12_cube_on_sting.jpg

## Step 17: Diffuser and Fan

*Pictures (tap one to enlarge): 1 The diffuser, 70 mm to 99 mm; 2 The fan on its plate, with the air arrow pointing away from the tunnel; 3 Our fan on its plate, seen from behind; 4 The fan end of the finished tunnel.*

1. Sand only the narrow (70 mm) ends of the four diffuser panels to the 5° wall angle, about 0.3 mm off the outer edge.
2. Glue the two M17 sides, then the M16 top and bottom over their edges, between an M12 flange at the narrow end and M18 (147 mm × 147 mm) at the wide end. Keep glue out of the four Ø9 mm notches in the corners of the M18 opening; the heads of the fan screws sit in them.
3. Smooth the inside as you did for the contraction. The exit should be 99 mm × 99 mm inside, and the diffuser 165.7 mm long along the flow.
4. Look for the two arrows moulded into the fan frame. The air-flow arrow has to point away from the tunnel, because the fan pulls air through the tunnel and blows it out of the back.
5. Screw the fan to the fan plate M25 (147 mm × 147 mm with a Ø117 mm hole) through its four corner holes, which are 105 mm apart: screws in from the plate's upstream face, fan on its downstream face. We used the four screws that come with the fan; M4 × 35 bolts with rubber washers and nylock nuts also work. Then run a bead of Fevikwik or hot glue round any gap between the fan frame and the plate, so that the fan can only pull air through the tunnel.

There is no finger guard on the fan. Keep fingers and loose wires away from the back of it whenever the supply is on.

Images: S12_01_diffuser.png, S12_02_fan_plate.png, ph_05_fan_rear.jpg, ph_04_fan_end_view.jpg

## Step 18: Screens, Joints and Sealing

*Pictures (tap one to enlarge): 1 The two screens and the five flange joints, pulled apart along the flow; 2 The duct sitting on its saddles with the seams taped; 3 The finished structure; 4 The duct seams wrapped in duct tape; masking tape on the lid and inlet.*

Cut two 150 mm × 150 mm squares of the fibreglass net. They are clamped in the first two joints:

- at the inlet, between the M06 frame and the inlet M05 (the net also keeps the straws from falling out);
- at joint J1, between the settling chamber and the contraction, which is two M05 flanges face to face.

The other three joints have no net. J2 and J3, at the two ends of the test section, are pairs of M12 flanges, and J4 is the diffuser's M18 against the fan plate M25.

The design bolts every joint with M3 × 12 screws, each with a washer under the head and a washer and nut behind: 8 at the inlet, 8 at J1, 4 each at J2 and J3 and 8 at J4, so 32 in all. Pull each net taut as you tighten, starting at the corners, and stop at finger-tight plus a quarter turn. Turn the J1 bolt in the middle of the electronics side head upstream (it then clears pressure pod no. 1 by 3.5 mm), and the two upper bolts of J2 and J3 head towards the test section, so that the lid's corner notches clear them. Then wrap tape round the outside of every seam. Bolted joints can be taken apart later.

We glued the flange joints instead of relying on bolts. For each net we stuck a strip of very thin double-sided tape on the flange face, pressed the net onto it, then squashed the mating flange down on top so that no air could leak round the edge. Every joint was glued from the outside with hot glue and Fevikwik, then wrapped in silver duct tape. That is airtight and stiff, but it can never be opened again, so if you glue, make sure the straws and both nets are in first. Once J4 is glued, the fan can't be unscrewed either, because its screw heads are trapped in the notches of M18. To keep a glued joint lined up while it sets, push pieces of bamboo skewer through two opposite corner bolt holes as pins (pierce the net there).

Whichever way you go, the flanges must sit flat against each other with no step inside the duct. Run a finger through each joint to check.

Lower the finished duct into saddles S1, S4 and S5 with the flow arrows pointing to the fan. The test section hangs between S1 and S4 for now. Don't glue the duct to the saddles yet, because it has to come off again while you build the balance.

Images: S13_01_screens_joints.png, S13_02_duct_on_saddles.png, S13_03_structure_done.png, ph_07_taped_joints_top_view.jpg

## Step 19: Force Balance

*Pictures (tap one to enlarge): 1 P03 and P08 have slots that fit any 1 kg bar cell; 2 Pedestal P03 and stop frame P13 fixed to the base; 3 The load cell on its side, with the sting clamp P08 over the free end; 4 Setting the overload stops with a strip of 80 g/m² paper; 5 The finished balance before the box is closed; 6 Our balance before the box was closed: load cell, P08 and the stop frame; 7 Looking down through the clear floor into our balance box.*

Lift the duct off the saddles while you build the balance on the base.

1. Fix the pedestal P03 to M02 with its U-shaped cradle facing up. The design bolts it through its four holes (M3 × 12 from the top, washer and nut underneath), and the holes are already cut in M02. We glued ours down with Fevibond instead, lined up over those holes, and it has held firm. Before the glue grabs, push two M3 screws or pieces of bamboo skewer through P03's holes into the holes in M02 as locating pins, so that it can't slide.
2. Fix the stop frame P13, with its two inserts, to M02 over its two holes between the slots for S2 and S3, the same way as P03: glue it with Fevibond, using two skewer pieces through its holes as pins, or bolt it with two M3 × 12 screws, washers and nuts. The tunnel's centreline runs midway between these two holes.
3. Lay the load cell on its side across the tunnel, so that its threaded holes point along the flow. The arrow on its label should point towards the fan, and the end with the cable is the fixed end.
4. Put the fixed end into the P03 cradle, flush with the outer end, and screw it in with two M4 × 12 screws and standard Ø9 mm washers through either side's slot. Use screws here, not glue: the cell must be held rigidly at this end. Each screw should go at least 6 mm into the cell's 12.7 mm deep threaded hole.
5. Put the clamp P08 over the free end, bridge on top and flush with the end of the cell, and fix it with two M4 × 12 screws and washers through the slot on its upstream side.
6. The slot in P03 and P08 is 13.5 mm wide for a 12.7 mm bar. Pack it with tape if it is loose, sand it if it is tight, and only add a drop of CA if you really need to. Hold the cell by its end blocks only. The middle of the bar, where the strain gauges are, must not touch anything.
7. Now set the overload stops. Screw an M3 × 12 socket-head screw into each post of P13 from the outside. Slip a strip of 80 g/m² office paper, about 0.1 mm thick, between the screw tip and the side of P08, turn the screw in until the paper just drags, then back it off until the paper slides freely. Do both sides, and lock each screw with a drop of nail varnish.

Push P08 gently along the flow. It should move a hair and spring back with nothing rubbing, and the paper should slide freely on both sides. A 4 mN drag moves the end of the bar by only a few micrometres, so the stops never touch it in normal use.

Use M4 screws with ordinary washers here. A large washer or an M5 head can foul the P13 post.

Images: S14_01_universal_cell_parts.png, S14_02_pedestal_stop_frame.png, S14_03_load_cell_clamp.png, S14_04_overload_stops.png, S14_05_force_balance_cad.png, ph_10_assembly_top_view.jpg, ph_13_balance_inside.jpg

## Step 20: Balance Box, Sting and Model

*Pictures (tap one to enlarge): 1 The balance-box panels and where they go; 2 The duct back on, with the sting and cube fitted; 3 The sting passing through the floor hole into the clamp; 4 The closed balance box under the test section, with the LCD in front.*

The box closes round the balance and keeps draughts off the load cell. Work in this order: once the duct is back on, you can only reach inside through the small cover.

1. Paper-test both overload stops (Step 19) one last time.
2. Prepare the back M28, on the electronics side. Its cable-hole end is the downstream end. Make the Ø2 mm hole for pressure pod no. 2 now, 29 mm from the other (upstream) end and 59 mm up from the bottom edge, so no melted plastic falls in beside the cell later; Step 21 says how we made it. Pass the four load-cell wires out through its Ø6 mm cable hole, and tape the cable to the base inside the box in a slack loop, clear of P08 and the free end of the cell.
3. Glue the two M20 saddles (S2 and S3) into their slots.
4. Glue the back M28 between them, 38 mm behind the tunnel centreline, so that its outer face will line up with the edge of the test-section floor. Its cable hole goes at the downstream (S3) end, centred 12 mm from S3 and 39.5 mm above the base.
5. Glue the two M30 end plates (33 mm × 79 mm) in line with S2 and S3, running forward from the end of each saddle, which is 52 mm in front of the centreline. Glue the front M28 across their ends, 82 mm in front of the centreline; its outer face is then 25 mm from the front edge of the base.
6. Seal the cable hole airtight with hot glue (a leak here spoiled our pressure-based air speed, Step 27), and tape over the unused Ø6 mm hole in the front M28.
7. Tape over the Ø6 mm holes in S2 and S3. They are there so that you can reach the stop screws with a 2.5 mm hex key later.

We glued our box shut before fitting any electronics, so the HX711 ended up on the outside of the back wall, next to the cable hole, and BMP180 no. 2 went into a pod on the outside of the same wall (Step 21). It works just as well and keeps everything within reach, so we would do it this way again.

Now the sting and the model:

1. Cut the Ø2 mm rod to 48 mm with a hacksaw or hard-wire cutters (wear eye protection) and file both ends smooth.
2. With the duct still off, put a small drop of CA into the socket in P08 and push the sting in to the bottom, so that only its bottom 5 mm is glued. Check from two sides that it stands upright and let it set. Doing this before the duct goes on keeps CA from dripping onto the load cell.
3. Lower the duct onto all five saddles, threading the Ø8 mm floor hole over the sting (the top of P08 sits 6.0 mm below the floor). Look down through the clear floor: the sting should be in the middle of the hole with about 3 mm all round. If it is closer than 2 mm on one side, file the hole on that side. Then tack each saddle with a few dots of hot glue and re-tape any seam you disturbed.
4. Push the 12 mm cube P04 onto the top of the sting with one face square to the flow (a turned cube has a different drag coefficient); its socket is Ø2.2 mm and 5 mm deep. The middle of the cube is now on the axis of the tunnel, 120 mm above the underside of the base, and its lowest face is 29 mm above the floor. Keep the sphere for later.
5. Through the open cover, paper-test both stops again and check the clearance round the sting at the floor hole once more.
6. Lay the cover M29 (73 mm × 46.7 mm) on the tops of the front M28 and both M30s, with its tongue between S2 and S3 butting against the front edge of the floor. Never glue it. Tape all round it, and tape the floor to the tops of S2, S3 and the back M28.

The sting must never touch the edge of the floor hole. After we sealed the tunnel, our sting had moved against one side of the hole and the drag read −11.4 mN, backwards, with four or five times the usual noise. Filing the hole a little fixed it (+3.98 mN). We now check that gap before every run.

Images: S15_01_box_dry_fit.png, S15_03_sting_model.png, S15_04_sting_cad.png, ph_14_balance_box_front.jpg

## Step 21: Mount the Sensors on the Tunnel

*Pictures (tap one to enlarge): 1 Pod no. 2 (orange) and the HX711 (green) on the outside of the box wall; 2 Melting a Ø2 mm sensor hole with the tip of a soldering iron; 3 Pod no. 1 on the settling chamber, over the Ø2 mm tap; 4 The MPU6050 plate on the fan saddle; 5 Our HX711 on the outside of the balance box; 6 Test section, balance box, HX711 and breadboards together.*

Each pressure sensor is checked before it goes into its pod (point 2 below), because once a pod is glued shut you can't get at the sensor again.

**BMP180 no. 1, on the settling chamber**

1. Thread four thin wires in through the Ø4 mm hole in the top of a P10 pod first, then solder them to the BMP180's VIN, GND, SCL and SDA pads. Dupont connector housings won't fit through the hole. Male-female jumpers work: cut off the male end, thread the bare end in and solder it, and plug a male-male jumper into the female end outside to reach the breadboard (pod no. 1 needs about 500 mm in all, pod no. 2 about 150 mm). Note which colour is which pin.
2. Check the sensor now. Upload the firmware first (Step 24, points 1 to 4). Plug the four wires straight onto the ESP32, without the level converter: VIN to 3V3, GND to GND, SDA to GPIO21 (D21) and SCL to GPIO22 (D22). Open the serial monitor at 115 200 baud with the line ending set to Newline, type `i2cscan` and look for 0x77 with "BMP180 (ok)". If it says BMP280, this firmware can't use that board. Unplug the wires again.
3. Stick the board inside the pod with a piece of foam tape on its bare back. Leave the small vent hole on the sensor free.
4. Glue the pod to the outside of the electronics-side settling-chamber wall, over the Ø2 mm tap. Its upstream end goes 32 mm and its downstream end 66 mm from the inlet face, centred on the height of the tap, which keeps it 7 mm clear of the J1 flange. Run an unbroken bead of hot glue all round the rim, because the pod has to be airtight.
5. Seal the wire hole with hot glue, and tape over the tap on the far wall.

**BMP180 no. 2, on the balance box**

1. The Ø2 mm hole in the back box wall (M28) sits 29 mm from the upstream end of the wall and 59 mm above the top of the base; make it before you glue the wall in (Step 20). We had no drill handy and melted ours with the tip of a soldering iron, which works fine in acrylic. Let it cool and trim the raised lip with a craft knife so that the hole is clean.
2. Prepare and check the second pod and sensor the same way (points 1 to 3 above) and glue it airtight over the hole, wire hole on top. Its ends sit about 4 mm and 38 mm from the upstream end of the wall, and it covers the height from 45 mm to 73 mm above the base. The box is open to the test section through the floor hole, so this pod sees the test section's static pressure.

**HX711.** Stick it to the outside of the same box wall, right beside the cable hole (photo 5 shows ours), with foam tape. Solder the load-cell wires to its pads: red to E+, black to E−, green to A+ and white to A−; B+ and B− stay unused. Tape the cable down and put a dab of hot glue over the four pads. A loose wire here gave us readings stuck at −8 388 608, which is the HX711's way of saying that its input is off the scale.

**MPU6050.** Glue the P09 plate (26 mm × 22 mm × 4 mm) to the downstream face of the fan saddle S5, centred on the tunnel, with its lower edge 22 mm above the top of the base. Hot-glue the GY-521 board flat on it with the pins free. It picks up the fan's vibration through the saddle, so keep it off the fan frame itself.

**NTC.** It is already in the lid (Step 16). Keep it in the airflow. When it sat on the breadboard near the LM2596 it read 2 °C to 3 °C high; in the lid port it read 0.3 °C to 1.5 °C above the BMP180 during our runs. That is close enough for a check, and it is why we take the air density from the BMP180.

Images: S16_02_box_outside_mount.png, ph_09_assembly_in_progress.jpg, S16_03_settling_pod.png, S16_04_mpu6050_plate.png, ph_15_hx711_outside_box.jpg, ph_16_test_section_and_sensors.jpg

## Step 22: Power Wiring

*Pictures (tap one to enlarge): 1 The circuit as built; 2 Our ESP32 straddling the two breadboards.*

The circuit runs on three supply voltages that share one ground.

- 12 V from the bench supply goes straight to the fan and to the LM2596 buck converter. The supply's current limit takes the place of a fuse, and its output button is the on/off switch.
- 5 V from the LM2596 powers the LCD, the HX711 and the high-voltage side of the level converter.
- 3.3 V from the ESP32's own regulator (fed by the laptop's USB) powers both BMP180s, the MPU6050, the NTC divider, the tach pull-up and the low-voltage side of the level converter.

1. Set the bench supply to 12.0 V with a 1.0 A current limit and leave the output off.
2. Connect only the input of the LM2596 to the supply, checking the polarity, switch on, and turn its trimmer until the output reads 5.00 V on your multimeter. Do this before anything is connected to the output, then switch off again.
3. The ESP32 is too wide for one breadboard, so ours straddles two 830-point boards placed one above the other. We pulled the top power-rail strip off the bottom board so that the ESP32's lower pin row reaches its holes, and we turned the top board round, so its column numbers run from right to left (Step 23 explains why this matters for the hole numbers). We used the outer rail of the top board for 3.3 V and ground, and its middle rail for 5 V and ground.
4. Wire the rails (W1 to W9 in the wire list, Step 23): the ESP32's 3V3 pin to the 3.3 V rail; an ESP32 GND pin to the ground rail beside it; that ground rail to the ground rail of the 5 V strip (without this link the 3.3 V side has no ground in common with the LM2596); the LM2596 output to the 5 V strip. Many 830-point boards split each rail in the middle, so bridge every rail you use across the break.
5. Leave the ESP32's VIN pin unconnected: the USB cable is its only supply.
6. Connect the fan by pin number, because the P12 Pro's four wires are all black. On the plug, the plastic guide ribs on one side cover pins 1 to 3; pin 4 (PWM) is the odd one out beyond them, and pin 1 (ground) is at the opposite end. Pin 1 (ground) goes to the supply's negative terminal, pin 2 (+12 V) to the positive terminal, pin 3 (tach) to the breadboard as in Step 23, and pin 4 (PWM) stays unconnected. Before you connect pin 3, run the fan on pins 1 and 2 alone and measure pin 3 against ground: it must read below 3.3 V (usually close to 0 V). If it reads 12 V, you have the wrong pin, and that pin would destroy GPIO27. We pushed male jumper pins into the fan plug and used crocodile clips on the supply terminals, which also makes the +12 V lead easy to pull off.
7. Fit the 100 µF 25 V capacitor across the bench supply's terminals, where the fan's leads clip on, positive lead to +12 V. We didn't, and the laptop's USB connection dropped three times when we plugged the fan in.

Keep every 12 V wire off the breadboard. 12 V on the 3.3 V rail destroys the ESP32 and the sensors in an instant.

With its PWM pin left open, the fan runs at full speed whenever its +12 V lead is connected. To stop it, for example to take a zero reading, we simply pull that lead off the supply terminal. Switching the supply off would also cut the 5 V to the HX711 and the LCD. For lower speeds we turned the supply voltage down; keep it above about 7 V, or the LM2596 can no longer make 5 V.

Don't power the LCD from the ESP32's 3.3 V pin. We did at first, the backlight overloaded the regulator, and the board reset about 60 times while booting.

Images: S17_01_circuit_as_built.png, ph_17_breadboards_esp32.jpg
Attach: 05_Electronics_KiCad_and_Wiring.zip

## Step 23: Signal Wiring

*Pictures (tap one to enlarge): 1 Every connection, listed by module; 2 Every wire, with the breadboard holes we used; 3 The ESP32 DevKit V1 pins we used (top view, USB at the bottom); 4 The 16 × 2 LCD with its I²C backpack, before mounting.*

Every connection is in the two tables: the pin map, listed by module, and the wire-by-wire list with the breadboard holes we used.

**Read this before you copy any hole number.** Our hole numbers only work if your boards sit exactly like ours. Our top board is turned round, so its columns are numbered from right to left: the ESP32's VIN pin is in top hole h37 and its EN pin in h23. On the bottom board, numbered left to right, its 3V3 pin is in column 24 and D23 in column 38. If your boards sit any other way, ignore the hole numbers and wire by pin name, using the From and To columns. Then check each wire against the pin labels printed on the ESP32 before you power up.

The connections that need a word of explanation:

- The HX711 runs on 5 V, so its two signal lines go through the level converter. Its data output DT goes from HV2 to LV2 and on to GPIO33; the clock comes from GPIO26 through LV3 to HV3 and on to SCK.
- A BMP180 always answers at I²C address 0x77, so two of them can't share a bus. Ours did at first, both answered at once, and the readings were twenty times noisier than they should have been. BMP180 no. 1, the MPU6050 (0x68) and the LCD share the main bus on GPIO21 (SDA) and GPIO22 (SCL). BMP180 no. 2 has the second bus to itself on GPIO16 (SDA) and GPIO17 (SCL).
- The LCD backpack also runs on 5 V, so its SDA and SCL go through the other two channels of the level converter (HV1 and HV4 to LV1 and LV4, then to GPIO21 and GPIO22).
- Leave every module's own I²C pull-up resistors in place and add none. The main bus then has the pull-ups of BMP180 no. 1, the MPU6050 and the converter's low side in parallel, roughly 2 kΩ; bus 2 uses BMP180 no. 2's own pull-ups.
- The NTC divider is a 10 kΩ resistor from 3.3 V to a junction, the NTC from the junction to ground, and the 100 nF capacitor from the junction to ground. The junction goes to GPIO35 and sits at 1.65 V at 25 °C.
- The fan's tach output pulls low twice per revolution and needs a pull-up: a 10 kΩ resistor to 3.3 V, and a wire to GPIO27. Never pull it up to 12 V.
- GPIO34 was meant for a speed knob that we left out. Tie it to ground with a jumper so that it doesn't float.
- Keep the LCD's four leads short (ours were about 160 mm). The 5 V side of its I²C lines stops working reliably with long wires (Step 7).

Module pins you won't use or might misread: on the HX711, B+ and B− stay unused; on the GY-521, XDA, XCL, AD0 and INT stay unconnected; the GY-68's supply pin is labelled VIN, and it goes to 3.3 V; both GND pins of the level converter are connected; the LCD backpack's backlight jumper stays on. The ESP32 board prints its pins as D21, D22 and so on, and GPIO16 and GPIO17 as RX2 and TX2.

A few things we learned the hard way:

- Count the breadboard columns twice. Our tach wire was one column off, in the GPIO14 column, and the fan showed 0 rpm while it was spinning.
- The jumper on GPIO33 kept losing contact whenever we handled the fan lead. If yours does the same, move it to GPIO4 and change PIN_HX_DT in the firmware to 4.
- Check what your pressure sensors really are with the i2cscan command (Step 24) before you seal them into their pods. Ours were sold as BMP280s and turned out to be BMP180s.

Images: tbl_pin_map.png, tbl_wire_list.png, S18_02_esp32_pinout.png, ph_18_lcd_module.jpg
Attach: 05_Electronics_KiCad_and_Wiring.zip

## Step 24: Firmware and Logger

Before you plug the ESP32 in, unplug the fan's +12 V lead or switch the supply off. The firmware zeroes the load cell only after the fan has been still for 3 s, so it is simplest to start with the fan stopped.

1. Plug the ESP32 into the laptop. If no COM port appears, install the USB driver for the chip printed next to the board's USB socket (CP2102 or CH340). Find the port in Windows Device Manager under Ports (COM & LPT), or, once PlatformIO is installed (point 3), with `pio device list`.
2. Save the two attached files, NEW_ENR206_WindTunnel.ino and bmp180.h, together in a folder called NEW_ENR206_WindTunnel. The Arduino IDE insists that the folder and the sketch have the same name.
3. With PlatformIO, which is what we used: install VS Code and its PlatformIO extension. Next to the sketch folder (not inside it), make a text file called platformio.ini with the lines below, open a PlatformIO terminal in the folder that holds it and run `pio run -t upload --upload-port COM3`, with your own port in place of COM3. The libraries download on their own.
4. Or with the Arduino IDE 2: install "esp32 by Espressif" from the Boards Manager and select ESP32 Dev Module; install the libraries LiquidCrystal I2C (by Frank de Brabander) and Adafruit MPU6050 (click "Install all" for its helpers); open NEW_ENR206_WindTunnel.ino and upload it.
5. If the upload hangs at "Connecting...", hold down the BOOT button. If it fails with "Failed to communicate with the flash chip", unplug everything except the USB cable, upload again, then reconnect.

Our platformio.ini, for the PlatformIO route:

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

We kept the upload speed at 115 200 baud because our USB cable was marginal; you can leave that line out.

Power up in this order every time: fan lead off, USB in (the ESP32 boots), supply on, then plug the fan back in when you want air.

Open a serial monitor at 115 200 baud with the line ending set to Newline (or run `pio device monitor -b 115200 --echo`). The commands we used most:

- `tare` zeroes the load cell. It is refused while the fan is turning, so unplug the fan lead first (`tare force` overrides this).
- `cal -293800` sets the balance scale in counts per newton (Step 26). It is saved in flash, and `cal` on its own prints the current value.
- `i2cscan` lists the devices on both I²C buses.
- `pzero` zeroes the pressure pair with the fan stopped.
- `view dash` shows a text dashboard with bar graphs once a second, `view plot` feeds the Arduino Serial Plotter, and `view csv` goes back to the CSV output that the logger needs.

Don't type `duty` in this build. It drives the fan's PWM pin, which only does something once that pin is wired (Step 31), and while a duty is set the firmware refuses `tare` and `pzero`. If you typed it, type `stop`. The logger's start-up line also mentions `auto`, which this firmware doesn't have.

A few details in the firmware came straight out of our bench problems. Nothing in it waits or blocks, so the ten-per-second CSV never stalls. It only tares once the tach has been silent for 3 s, because an early version zeroed the balance at boot while the fan was still spinning and hid the drag completely. It throws away corrupt HX711 readings, the kind a loose wire produces. And it re-initialises the LCD every 30 s, because plugging in the fan sometimes filled the screen with random characters.

On the LCD, the top row shows the fan speed. The bottom row changes every 3 s between force, air speed, and air temperature with density. You may also see "RAW ±n" (raw counts, before you set `cal`), "F: TARE PENDING" (unplug the fan for 3 s), "v: STOP FAN 10s" (the pressure zero hasn't been learnt yet) or "F: HX711 NO DATA" (no readings from the HX711: is the supply on?) and "v: NEED 2 BMP180" (one of the pressure sensors isn't answering). If the top row shows 0 rpm while the fan is spinning, the tach wire is in the wrong hole; the "NO TACH" warning only appears when the PWM pin is driving the fan.

Two air speeds can show up that are not the one we trust. The LCD's v~ uses our early estimate of 0.00214 m/s per rpm (6.5 m/s at 3037 rpm); our final value is 0.00201 (Step 27). To make the LCD agree, change V_PER_RPM in the sketch to 6.1f / 3037.0f before uploading. The logger's v(dp) is the pressure-pair reading, which reads low in our tunnel because the balance box leaks (Step 27). Trust the fan speed × 0.00201.

The comments in the sketch and the logger describe our full design, with a fuse, a DC jack, a PWM driver, a current sensor and a different wire numbering. Where they differ from this Instructable, follow this Instructable's tables.

Every 0.1 s the ESP32 prints one CSV line with 19 columns: millis, duty_cmd_pct, rpm, tach_hz, hx_raw, force_N_or_NA, p_Pa, T_bmp_C, T_ntc_C, v_heat_mV, fan_V, fan_mA, fan_mW, rho, acc_rms_g, status_flags, p_test_Pa, dp_Pa and v_dp_mps. v_heat_mV, fan_V, fan_mA and fan_mW are always NA in this build (their sensors are not fitted).

For logging, install Python 3.8 or newer and run `pip install pyserial matplotlib numpy`. Close the serial monitor, run `python wind_tunnel_logger.py --list` (the logger is attached to this step) to find the port, then `python wind_tunnel_logger.py --port COM3 --plot --outdir data`. The logger saves every line to a new file in a folder called data, inside the folder you ran it from, named raw_YYYYmmdd_HHMMSS.csv after the date and time (it prints the name when it starts). It adds the PC's time as two extra columns at the front, pc_time_iso and pc_unix_s, and shows a live plot. Commands you type in its window (`tare`, `cal` and so on) are passed on to the ESP32. Type `quit` to stop.

Images: S19_01_firmware_flowchart.png
Attach: 03_ESP32_Firmware.zip, 04_Logger_Analysis_and_Raw_Data.zip

## Step 25: First Power-Up Checks

Check every sensor before you calibrate anything. The values below are what our tunnel gave, and yours should be close.

1. With the USB plugged in and the supply on, type `view dash` first, so that the ten-per-second CSV doesn't scroll the answer away, then type `i2cscan`. On the main bus you should see 0x27 (the LCD; 0x3F on some backpacks), 0x68 (MPU6050) and 0x77 (BMP180 no. 1), and on the second bus 0x77 (BMP180 no. 2). Scan with the supply on: with it off, the dead 5 V side of the level converter drags the main bus down (Step 7).
2. Type `view csv` to get the CSV back. The p_Pa column (BMP180 no. 1) and p_test_Pa (no. 2) are in pascals and should read about 101 000 Pa to 102 500 Pa near sea level, about 1200 Pa less for every 100 m of altitude, with about 2.7 Pa of noise per reading. T_bmp_C (BMP180 no. 1) should be room temperature. Our two sensors read 1280 Pa apart, which doesn't matter because the firmware works with the change in the difference between them.
3. The acc_rms_g column is the vibration level with gravity removed, in units of standard gravity. Expect about 0.006 (0.057 m/s²) with the fan off and 0.010 (0.10 m/s²) with it on. NA means the MPU6050 isn't found.
4. Once its bead is in the airflow, the NTC should read within about 1.5 °C of the BMP180.
5. Plug the fan in. We saw 3037 rpm to 3128 rpm at 11.8 V to 12.0 V; the P12 Pro is rated at (3000 ± 300) rpm.
6. The HX711 should deliver a valid number about ten times a second. Push the model gently downstream with a finger, and the count should change.
7. If the LCD shows only rectangles, turn the small blue contrast screw on the backpack.
8. Unplug the fan for 10 s once so that the firmware can learn its zeros. The status_flags column then reads 0x0010 until you set the calibration in Step 26, and 0x0000 after that.

The status flags add up, so 0x5010, for example, is 0x4000 + 0x1000 + 0x0010. 0x0002: duty set over serial (type `stop`). 0x0004: tare in progress. 0x0008: no HX711 data. 0x0010: no calibration yet. 0x0020: BMP180 no. 1 missing. 0x2000: BMP180 no. 2 missing. 0x0080: MPU6050 missing. 0x0100: LCD missing. 0x0200: NTC open or shorted. 0x0400: duty set but no tach pulses. 0x1000: tare waiting (unplug the fan). 0x4000: no pressure zero yet (fan off for 10 s).

**If a check fails**

- Nothing at all on the main bus: the supply is off, so the 5 V side of the level converter is holding the bus down.
- 0x0008 or "F: HX711 NO DATA": is the supply on and the HX711 on 5 V? Is the ground link W3 in place? Is DT on HV2 and SCK on HV3?
- hx_raw stuck at −8 388 608 or 8 388 607: a load-cell wire is loose at the HX711 (Step 21).
- rpm 0 while the fan spins: the tach wire is one column off; it must reach GPIO27.
- 0x0020 or 0x2000: swap SDA and SCL on that BMP180 and check its 3.3 V. BMP180 no. 2 must be on RX2 (GPIO16) and TX2 (GPIO17). In the `i2cscan` answer, look for "BMP180 (ok)" on both buses.
- 0x0100: check the LCD's 5 V and its two lines through the converter; the firmware also tries address 0x3F.
- 0x0200: check the NTC divider on GPIO35: 10 kΩ to 3.3 V, NTC to ground.


## Step 26: Calibrate the Force Balance

*Pictures (tap one to enlarge): 1 Our one-point calibration: the cube pulling on the thread, then back on the sting; 2 The calibration bracket P14; 3 The Ø24 mm calibration pulley P15.*

The HX711 reports raw counts, so the balance needs a scale factor *S* in counts per newton. We calibrated ours in place with a thread, a pulley and a known mass.

1. Take the lid off, unplug the fan, keep the supply on, and start the logger (Step 24). After handling anything, wait two minutes, because the cell creeps for a while.
2. Set the calibration bracket P14 across the test-section walls with its lips inside the walls, about 35 mm downstream of the sting. The pulley P15 turns on a 20 mm piece of the Ø2 mm rod held in P14, and its top is level with the model.
3. State 1: tie a sewing thread to the top of the sting, run it level downstream over the pulley, and hang a known mass *m* from the end. If your mass is the model itself, as ours was, take the model off the sting first. Log 30 s.
4. State 2: take the mass off the thread. We pushed our cube back onto the sting, where its weight acts straight down and adds nothing in the drag direction. Log another 30 s.
5. Write down the PC clock time at each change; the log's first column, pc_time_iso, holds that time on every line. Open the CSV in a spreadsheet (skip the lines starting with #, which are notes), select the hx_raw cells of each 30 s state and use AVERAGE, leaving out any reading more than 1000 counts away from the rest (a loose wire can produce a few readings that far off). hx_raw is the untared count, so a tare in between does no harm.
6. Work out *S* = (counts in state 1 − counts in state 2) / (*m* × 9.81 m/s²). Keep the sign you get and type `cal` followed by the number, in the logger window or the serial monitor. The firmware divides by *S*, so drag comes out positive whichever way round your cell is wired.

Our averages were 3298.3 counts in state 1 and 6180.8 counts in state 2, with *m* = 1.00 g, so a force of 9.81 mN. Our two logs are 20261115_232626_wiggle_CAL_state1_cube_on_pulley.txt and 20261115_232737_wiggle_CAL_state2_cube_on_rod.txt in the 08_test_data_and_calibration folder on GitHub (Step 9). They come from our bring-up firmware, with one line "W,milliseconds,counts,flag" per reading, and we kept only the readings with flag 0. That gives *S* = (3298.3 − 6180.8) / 0.009 81 N = −293 800 counts per newton, and we typed `cal -293800`. One count is then 3.4 µN. A single reading scatters by 60 to 80 counts (0.2 mN to 0.3 mN), so always average: over 20 s the random error drops to about 0.03 mN. From this number our cell's sensitivity works out at about 1.3 mV/V.

Two things we would do better next time:

- Weigh the calibration mass on a 0.01 g scale. Our 1.00 g was the slicer's estimate for the printed cube; our own estimate of the printed cube is 1.25 g. If the real cube weighs *m* grams, the corrected value is −293 800 / *m*; at 1.25 g, every force in this Instructable would be 25 % larger. It is the biggest uncertainty in our results.
- Use three to five masses between 0.1 g and 5 g, load them up and then back down, and fit a straight line through the readings.

Images: S21_01_calibration_steps.png, S21_02_pulley_bracket.png, S21_03_pulley.png

## Step 27: Air Speed Without an Anemometer

*Pictures (tap one to enlarge): 1 Drag at full fan; every dot is one fan switch; 2 Full-fan air speed estimates: our two drag-based methods, the pressure-pair reading of 16 November (before we found the box leak), the CFD and the loss model.*

We didn't have an anemometer or a Pitot tube, so the air speed had to come from the tunnel's own sensors. We used two methods and kept a third as a rough cross-check.

**Two reference bodies.** The cube (drag coefficient *C*_D = 1.05 face-on, from Hoerner) and the sphere (*C*_D ≈ 0.40 at these Reynolds numbers, from White) have the same frontal area, *A* = 144 mm², and sit on the same sting. At the same fan speed their drags are

*F*_cube = *C*_D,cube *q A* + *F*_sting and *F*_sphere = *C*_D,sphere *q A* + *F*_sting,

where *q* = ½*ρv*² is the dynamic pressure. Subtracting one from the other removes the unknown drag of the sting:

*q* = (*F*_cube − *F*_sphere) / ((*C*_D,cube − *C*_D,sphere) *A*) = (3.96 mN − 1.91 mN) / (0.65 × 144 mm²) = 21.8 Pa

*v* = √(2*q* / *ρ*) = 6.10 m/s, using *ρ* = 1.172 kg/m³ from BMP180 no. 1.

The same two equations put the sting's own share at 0.65 mN, and when we measured the sting alone we got 0.60 mN. The two bodies act as known standards.

**Fan speed.** By the fan laws the air speed is proportional to the fan speed, so once you know it at full speed you know it everywhere: *v* = *c n*, where *n* is the fan speed and *c* = 6.10 m/s / 3037 rpm = 2.01 × 10^−3 (m/s)/rpm. The tach is very steady, (3037 ± 1) rpm over 15 min, so this is the air speed we use at lower supply voltages. The LCD in our firmware still uses 6.5 m/s at 3037 rpm from our first analysis on the bench; change V_PER_RPM to 6.1f / 3037.0f if you want the final value.

**The pressure pair.** The original plan was to take the air speed from the pressure difference between BMP180 no. 1 in the settling chamber and no. 2 on the balance box, which connects to the test section through the floor hole: *v* = √(2Δ*p* / (*ρ K*_p)), with *K*_p = 1.04 from our loss model. In practice our box leaked to the room through its cable hole. The pressure step at each fan switch was only (8.6 ± 3.6) Pa, about 0.39 of the dynamic pressure in our final analysis (0.37 in the first bench analysis, which is what the firmware uses) and very scattered, so we treat this reading as a rough check only. If you seal your box better than we did, it should become a proper second method.

Images: S22_01_body_comparison.png, S22_02_airspeed_methods.png

## Step 28: Running a Drag Test

*Pictures (tap one to enlarge): 1 A drag run with the cube (log D3R1): 11 switches, 11 steps. The fan-off level wanders by 0.7 mN, and the step method doesn't care.; 2 Scatter of single readings with the fan off and on.*

The zero of the load cell creeps by up to 0.7 mN over a few minutes, which is a big slice of a 4 mN drag. So rather than trusting one zero taken at the start, we switch the fan on and off every minute or two and only look at the jump in the reading at each switch. A slow drift moves the readings on both sides of a switch by almost the same amount, so it cancels out.

Before every run:

- The lid is on and taped, all three lid ports are closed, and the box seams and cable hole are sealed.
- The sting is clear of the floor hole all round, and the paper strip slides freely at both overload stops.
- The supply is on, the fan lead has been unplugged for 10 s, and you have typed `tare`.

The run itself:

1. Start the logger.
2. Follow a stopwatch: fan off at 0:00, plug it in firmly at 1:00, unplug it at 2:00, and so on, finishing with the fan off. Keep every on and off period at least 40 s long. Our runs lasted 7 min to 13 min.
3. Stop the logger.

To get the drag, run our script on that run's log file, using the name the logger printed when it started, for example `python step_analysis.py data/raw_20261117_115840.csv --cal -293800 --v-per-rpm 0.00201`, with your own file name and `cal` value. Give it one file at a time: a wildcard would lump your calibration and check runs in with the drag run. It finds every fan switch from the rpm column, so it works with the fan stopped by pulling its lead. For each switch it averages the 20 s before it and the 20 s that start 15 s after it (the fan needs about 10 s to spin up and the cell a few seconds to settle); the difference is the drag for that switch. It prints every step, then the mean, standard deviation and standard error, and the air speed, dynamic pressure and drag coefficient. That drag coefficient includes the sting, so for the cube expect about 1.27; take off the sting's 0.60 mN and it comes to about 1.08. On our cube run it gives (3.99 ± 0.29) mN over 11 switches, against 3.96 mN from our full analysis, which handles corrupt readings slightly differently. The attached 20261117_115840_final_D3R1_cube_5brackets.txt is that cube run, so you can try the script before your tunnel is finished. Save both files in the same folder, open a terminal there and run `python step_analysis.py 20261117_115840_final_D3R1_cube_5brackets.txt --cal -293800 --v-per-rpm 0.00201`. make_figures.py and logdata.py, attached to Step 29, drew every graph in this Instructable from our logs; they are there to read, because they need our full log archive to run (Step 9).

A single reading scatters by 0.20 mN with the fan off and 0.41 mN with it on, because some of the fan's vibration reaches the cell through the base. Averaging over 20 s makes this negligible.

To test at lower speeds, turn the supply voltage down in steps (we went from 12 V towards 8 V) and hold each step for about a minute.

Images: S23_01_drag_timeseries.png, S23_02_noise.png
Attach: 04_Logger_Analysis_and_Raw_Data.zip

## Step 29: Results

*Pictures (tap one to enlarge): 1 Cube drag against the square of fan speed: a straight line to within 3.5 %; 2 Drag coefficient against Reynolds number. The hollow square set the air speed, so it isn't independent.; 3 15 min with the fan on: fan speed, load-cell drift and temperature.*

The tunnel ran for several hours over three days, 15 to 17 November 2026, and every graph here comes straight from the raw logs.

- Air speed at full fan (3037 rpm): (6.1 ± 0.4) m/s, against a 5 m/s target. Scaled to the same fan speed, the CFD predicted 6.27 m/s and the loss model 6.35 m/s. Keep in mind that our measured speed comes from the two drags and textbook drag coefficients (Step 27), and that it would be 6.8 m/s if the calibration mass were 1.25 g.
- Cube plus sting: 3.96 mN with a standard deviation of 0.30 mN over 11 steps (7.6 %); the standard error of the mean is 0.09 mN.
- Sphere plus sting: 1.91 mN from two clean steps. The sting on its own: 0.60 mN, the mean of four steps that ranged from 0.22 mN to 1.09 mN.
- With the sting subtracted, the sphere-to-cube drag ratio is 1.31 mN / 3.36 mN = 0.39. The textbook ratio is 0.40 / 1.05 = 0.38. Both bodies have the same area and sit in the same air, so this ratio depends neither on the calibration nor on the air speed, which makes it our best check of the balance.
- With the cube fitted we turned the supply down to three steady fan speeds, 1964 rpm, 2209 rpm and 2246 rpm. On a plot of drag against the square of fan speed, a straight line through zero fits all four points to within 3.5 %. That tells us the force measurement is linear and that the air speed scales with the fan speed. This result doesn't depend on the calibration either.
- Over those speeds the cube's drag coefficient came out at 1.02, 1.03 and 1.07 for Reynolds numbers from 3000 to 3430, inside the textbook 1.05 ± 0.05. Bear in mind that the full-fan point set the air speed, so it equals 1.05 by construction, and the lower-speed values inherit that scale; what they really show is that the drag follows the square of the speed, as it should for a sharp-edged cube, whose flow always breaks away at the front edges. The sphere gives *C*_D = 0.42 at a Reynolds number of 5230, inside the expected 0.38 to 0.43 for a smooth sphere at this speed.
- Left running for 15 min, the fan held (3037 ± 1) rpm, the load cell drifted by only 0.013 mN per minute (about 0.03 mN over a 2 min cycle, under 1 % of the cube's drag), and the air temperature stayed at (27.03 ± 0.05) °C. Vibration at the fan saddle was 0.057 m/s² RMS with the fan off and 0.101 m/s² with it on.

Our full course report, attached here, covers the theory, the results and the analysis in more depth.

Images: S24_01_drag_vs_rpm2.png, S24_02_cd_vs_re.png, S24_03_stability_15min.png
Attach: 04_Logger_Analysis_and_Raw_Data.zip, NEW_08_Final_Report_ENR206.pdf

## Step 30: Limitations, and How We Worked Around Them

*Pictures (tap one to enlarge): 1 Each limitation, its effect on the results, and how we handled it; 2 Faults we hit on the bench, and how we fixed them.*

These are the limits we know about in the finished tunnel, what each does to our numbers, and what we did about it. The first table sums them up. The second lists the faults we hit on the bench and how we fixed them.

**The force scale.** We calibrated with a single mass, our 12 mm cube, and took its mass, 1.00 g, from the slicer because we had no 0.01 g scale. Our own estimate of the printed cube is 1.25 g. If that is right, every force we quote would be 25 % larger, and the air speed from the two reference bodies about 12 % higher (6.8 m/s rather than 6.1 m/s). We worked around it by leaning on results that need no scale at all: the sphere-to-cube ratio (0.39), the straight line of drag against the square of fan speed, and the shape of the drag coefficient against Reynolds number. Weighing the mass would remove this uncertainty in five minutes.

**No independent air-speed reference.** Without a Pitot tube or an anemometer, our air speed rests on the textbook drag coefficients of a cube (1.05 ± 0.05) and a sphere (0.40 ± 0.03). Together with the scatter of the drag steps that gives ±0.4 m/s, about ±7 %. We checked it three other ways: the 3-D CFD (6.27 m/s) and the loss model (6.35 m/s), both scaled to our 3037 rpm, and, roughly, the pressure pair. All of them agree within the uncertainty, and the drag-against-speed² line confirms that the fan-speed scaling holds below full speed.

**The pressure pair.** Our balance box leaked to the room through its cable hole, so the second pressure sensor saw only part of the suction. The pressure step at each fan switch was (8.6 ± 3.6) Pa, about 0.39 of the dynamic pressure instead of the 1.04 our loss model predicts. We refitted the constant in the firmware (*K*_p = 0.37), show the fan-speed air speed on the LCD instead, and use the pair only as a rough cross-check.

**Zero drift and fan vibration.** The load cell's zero wandered by up to 0.7 mN over a few minutes, and the fan's vibration doubled the scatter of single readings (0.20 mN with the fan off, 0.41 mN with it on). The step method in Step 28 cancels slow drift, and averaging 20 s windows over 11 switches brought the standard error of the cube's drag down to 0.09 mN, about 2 %.

**The sting.** The Ø2 mm sting has some drag of its own. Measured alone it gave 0.60 mN, but from only four noisy steps that ranged from 0.22 mN to 1.09 mN. Subtracting it is the weakest link in the cube-alone and sphere-alone numbers: with the lowest and highest sting values, the sphere-to-cube ratio spans 0.29 to 0.45. The two-body method avoids the problem because the sting cancels out, and the sting share it predicts (0.65 mN) agrees with the measurement.

**Speed range and Reynolds number.** With the PWM pin unconnected, the only way to slow the fan was to turn the supply down, and below about 7 V the LM2596 can no longer make 5 V. So we tested only from 1964 rpm to 3037 rpm, 3.9 m/s to 6.1 m/s, which means Reynolds numbers of 3000 to 4600 for the 12 mm cube. That is far below real cars or drones, and far below the sphere's drag crisis at around 3 × 10^5. We chose a sharp-edged cube as the main test body because its drag coefficient hardly depends on the Reynolds number, so it is a fair test of the balance even at these speeds.

**Blockage.** The cube and the exposed sting block 4.1 % of the test section. We applied no correction; a standard blockage correction would lower our drag coefficients by a few per cent.

**The build itself.** Because every joint is glued, the load cell, P03 and P08 can never come out again; the stops can only be checked through the cover and adjusted through the Ø6 mm holes in S2 and S3. We put everything we might need to reach, the HX711 and the second pressure sensor, on the outside of the box, and filed the floor hole from above when the sting touched it. The 100 µF capacitor was never fitted, so plugging in the fan sometimes dropped the USB link; we plugged it in firmly in one go, and the firmware recovers by itself. The GPIO33 jumper stayed unreliable and needed re-seating more than once.

**What we did not measure.** We never measured the flow uniformity or turbulence level in the test section; the 0.8 % uniformity is a CFD figure. The NTC was never calibrated and read 0.3 °C to 1.5 °C above the BMP180, so we used the BMP180 for the air density, and because the BMP180's absolute accuracy is only about ±1 hPa we worked with pressure differences wherever we could.

Images: tbl_limitations.png, tbl_troubleshooting.png
Attach: 08_Final_Report_ENR206.pdf

## Step 31: Improvements We Couldn't Make, and How to Make Them

These are the changes we would make with more time, money or equipment. The table puts rough numbers on each one; the paragraphs below explain the ones that matter most.

**Higher Reynolds numbers.** The Reynolds number is *Re* = *vd* / *ν*, where *ν* = 1.58 × 10^−5 m²/s for air at 27 °C, so there are only two ways up: a bigger model or faster air.

- A bigger model. At the usual 5 % blockage limit the test section can take a 15.6 mm cube instead of 12 mm. At 6.1 m/s that gives *Re* ≈ 6000 instead of 4600 and 1.7 times the drag, which also helps the signal-to-noise ratio. With the sting the blockage is then about 6 %, so apply a blockage correction.
- Faster air. The tunnel's losses rise with the square of the speed, so the speed only rises with the square root of the fan's pressure. A 120 mm high-static-pressure fan (server fans reach three to five times the P12 Pro's pressure) would give roughly 1.7 to 2.2 times the speed, about 10 m/s to 13 m/s, and *Re* ≈ 8000 to 10 000 for the 12 mm cube. Expect more noise and vibration, and a supply of 1 A to 3 A.
- Lower losses. The straws and the two screens take almost half of the pressure budget (4.4 Pa of 9.3 Pa at 5 m/s), and the CFD showed the diffuser corners stalling. Slightly shorter straws, a coarser inlet screen, and a diffuser with rounded corners or a 4° angle would each give a few per cent more speed.
- A bigger tunnel. By the same fan-area rule, a 140 mm fan supports about an 85 mm test section; a 17 mm model at 6 m/s would then reach *Re* ≈ 6500.

Even with all of these, a desktop tunnel stays at a few thousand to about ten thousand. The sphere's drag crisis needs *Re* ≈ 3 × 10^5, for example a 100 mm ball at about 47 m/s, which is a job for a large university tunnel.

**Better force measurements.**

- Weigh the calibration masses on a 0.01 g scale and calibrate with three to five of them, loading up and then down. This removes the 25 % scale uncertainty and is the biggest single improvement for the least effort.
- Fit a sting shroud: a fixed tube round the sting, from the floor to just under the model, attached to the tunnel and not to the balance. The air then never touches the sting, which removes its 0.6 mN and its uncertainty.
- Isolate the fan, on rubber grommets or on its own stand joined to the diffuser by a soft sleeve, so that its vibration cannot reach the load cell. That should bring the fan-on scatter (0.41 mN) back towards the fan-off value (0.20 mN).
- Use a smaller load cell. A 100 g bar cell gives about ten times the counts per newton and would resolve the bare sting and the lowest speeds properly; it needs its own mounts and overload stops.
- Log more switches. The standard error falls with the square root of their number, so 44 switches would halve it.

**Better air-speed measurements.** A Pitot-static tube in the Ø12 mm lid port, read by a low-range digital differential pressure sensor (±125 Pa types are specified to about 3 % of reading), would measure the dynamic pressure directly and give the air speed to about 1.5 %. Seal the balance box properly at the same time (putty round the cable, a gasket under the cover) and refit the pressure-pair constant against the Pitot reading.

**Control and automation.** Wire the fan's PWM input through a 2N2222A transistor (1 kΩ base resistor and 10 kΩ pull-down, as on the power and fan sheet of the KiCad schematic attached to Step 7). The firmware's `duty` command already drives GPIO25 at 25 kHz, so you could sweep from about 1.2 m/s to 6 m/s and map the drag coefficient over *Re* ≈ 900 to 4600, with a script running the on/off schedule and the step analysis by itself. Fit the 100 µF capacitor and move the circuit onto a soldered board to get rid of the loose-jumper faults.

**Flow quality and new experiments.** Traverse a hot-wire probe across the test section to measure the real uniformity and turbulence level, and compare them with the CFD's 0.8 %. Replace the straight contraction walls with a curved fifth-order profile for a thinner boundary layer. Add a second load cell for lift and test aerofoils or car sections, or put smoke or wool tufts in the clear test section to see the wake behind the cube.

Images: tbl_improvements.png
Attach: 05_Electronics_KiCad_and_Wiring.zip, 03_ESP32_Firmware.zip

## Step 32: Uses, References and Credits

**What it is good for**

- Teaching fluid mechanics with real data: drag growing with the square of speed, a cube against a sphere, drag coefficients and Reynolds numbers. The clear test section also works for smoke or tuft visualisation.
- Teaching instrumentation: a strain-gauge bridge with a 24-bit ADC, pressure sensors on two I²C buses, a thermistor divider, a tach input and an accelerometer, each with its own problem to solve (level shifting, pull-ups, filtering, address clashes, zero drift).
- Testing small shapes up to about 15 mm across, such as printed car or drone sections, sensor housings, fins or textured spheres.
- Checking small airflow sensors (a hot-wire probe, a vane anemometer, a low-range differential pressure sensor) through the Ø12 mm lid port between 4 m/s and 6 m/s, using the fan-speed air speed as the reference.

**References**

- D. Baydono and S. Sleiman, *Portable wind tunnel design: How to design a portable wind tunnel*, degree project, KTH Royal Institute of Technology, Stockholm, 2024. [kth.diva-portal.org](https://kth.diva-portal.org/smash/record.jsf?pid=diva2:1880442)
- J. H. Bell and R. D. Mehta, *Design and calibration of the mixing layer wind tunnel*, JIAA TR-89, Stanford University / NASA, 1989. [ntrs.nasa.gov](https://ntrs.nasa.gov/api/citations/19890017495/downloads/19890017495.pdf)
- J. B. Barlow, W. H. Rae and A. Pope, *Low-Speed Wind Tunnel Testing*, 3rd ed., Wiley, 1999.
- R. D. Mehta and P. Bradshaw, "Design rules for small low speed wind tunnels", *The Aeronautical Journal*, vol. 83, no. 827, pp. 443–449, 1979.
- I. E. Idelchik, *Handbook of Hydraulic Resistance*, 3rd ed., Begell House, 1996.
- S. F. Hoerner, *Fluid-Dynamic Drag*, published by the author, 1965.
- F. M. White, *Fluid Mechanics*, 7th ed., McGraw-Hill, 2011.
- ARCTIC, P12 Pro specification sheet and mounting pattern. [arctic.de](https://www.arctic.de/en/P12-Pro/ACFAN00305A), [support.arctic.de/p12-pro](https://support.arctic.de/p12-pro)
- Data sheets: Bosch Sensortec BMP180, Avia Semiconductor HX711, Espressif ESP32, InvenSense MPU-6000/6050, Texas Instruments PCF8574. SparkFun's HX711 hookup guide for the load-cell wire colours: [learn.sparkfun.com](https://learn.sparkfun.com/tutorials/load-cell-amplifier-hx711-breakout-hookup-guide)

**Projects that helped us**

- [How to Build an Accurate Wind Tunnel Connected to the Cloud](https://www.instructables.com/How-to-Build-an-Accurate-Wind-Tunnel-Connected-to-/) by Reuben and Parineet, which measures lift with a load cell and a Pitot tube. Their last step mentions drag measurement as something they wanted to add, and that is what this tunnel focuses on.
- [3D Printed Wind Tunnel With Live Force Data](https://www.instructables.com/3D-Printed-Wind-Tunnel-With-Live-Force-Data/)
- [A Force Balance to Measure Lift and Drag in Small Wind Tunnels](https://www.instructables.com/A-Force-Balance-to-Measure-Lift-and-Drag-in-Small-/)
- [DIY Wind Tunnel](https://www.instructables.com/DIY-Wind-Tunnel-3/)
- [JEJUM-TECH Open-Source Wind Tunnel Kit](https://github.com/JEJUM-TECH/Open-Source-Wind-Tunnel-Kit) on GitHub

**About me**

I'm Naman Kumar Sinha, an engineering student at Ahmedabad University. This Instructable comes from our ENR206 course project; the laser cutting and 3D printing were done in the university's Tinkering Lab.

- LinkedIn: [linkedin.com/in/notnamansinha](https://www.linkedin.com/in/notnamansinha)
- GitHub: [github.com/notnamansinha](https://github.com/notnamansinha)
- Email: notnamansinha@gmail.com

**Licence**

This Instructable, its photos and drawings, and the design files (DXF, STL, 3MF, STEP, Fusion 360 and KiCad) are open source, shared under the Creative Commons Attribution-ShareAlike 4.0 licence (CC BY-SA 4.0). You may copy, adapt, share and build on them for any purpose, as long as you credit the source and share your changes under the same licence. The firmware and Python scripts are under the MIT licence, so you can reuse the code freely. The KTH thesis, the books and the data sheets cited above belong to their authors.

If you have questions, ask in the comments and I'll do my best to answer. And if you build one, please share a photo with "I Made It"!

