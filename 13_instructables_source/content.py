"""Text of the Instructable, step by step. build_page.py turns it into the review page and a Markdown copy.

Each step: title, body (HTML using only p / ul / ol / li / b / i / sub / sup / code / a / br, all of which paste into the
Instructables editor), images [(file in ../images, caption)], attach [file in ../attachments], photos [shots still to take],
confirm [facts the team should confirm before publishing; not pasted].

Writing and unit conventions used throughout (SI / ISO 80000):
- a space between number and unit (70 mm, 27 °C, 3.5 %), none for plane angles (12°)
- each number carries its unit in a size: 70 mm × 70 mm; ranges written out: 5.4 m/s to 6.6 m/s
- uncertainty as (6.1 ± 0.4) m/s; true minus sign; × for multiplication; thousands grouped by a space from 5 digits
- quantity symbols in italics (v, q, ρ, F, C_D), descriptive subscripts upright; g is the gram, never "g-force"
"""

TITLE = "Wind Tunnel With a Millinewton Drag Balance"
ALT_TITLES = [
    "Build a Desktop Suction Wind Tunnel That Measures Drag (ESP32 + Load Cell)",
    "A 70 mm Desktop Wind Tunnel That Weighs 4 mN of Drag",
]
CATEGORY = "Workshop > Science"
TAGS = "wind tunnel, aerodynamics, drag, load cell, HX711, ESP32, BMP180, laser cutting, acrylic, 3D printing, fluid mechanics, sensors, STEM"

MU = "−"  # minus sign

INTRO = {
    "title": "Intro",
    "body": """
<p><b>Every file is also on GitHub</b>, organised in folders that follow the build, including all the raw logs from our tests, the KiCad project and the simulation sources: <a href="https://github.com/notnamansinha/Wind-Tunnel-With-a-Millinewton-Drag-Balance">github.com/notnamansinha/Wind-Tunnel-With-a-Millinewton-Drag-Balance</a>.</p>
<p>This is a small open-circuit wind tunnel that fits on a desk and measures the drag on a 12 mm model. It is 690 mm long, runs from a 12 V bench supply, and the force balance under the floor resolves a few tenths of a millinewton.</p>
<p>A 120 mm PC fan at the back pulls room air through an insect-net screen, a honeycomb made of plastic drinking straws, a second screen, a 4:1 contraction, a 70 mm × 70 mm clear test section and a 5° diffuser. The model sits on a thin steel sting that goes through the floor to a 1 kg bar load cell. An ESP32 reads the load cell, two pressure sensors, a thermistor, the fan's tachometer and an accelerometer ten times a second, shows the numbers on a 16 × 2 LCD and sends them to a laptop.</p>
<p>I'm Naman Kumar Sinha, a first-year engineering student at Ahmedabad University. Our team of four built this tunnel for the course ENR206 Sensors, Instruments and Experimentation in November 2026. The sizes come from the design method in the KTH thesis <i>Portable wind tunnel design</i> (Baydono and Sleiman, 2024), scaled down to a fan we could buy. From the first sketch to the last test run took us under three weeks.</p>
<p>There is a one-minute demo video of the build and the tunnel running, with its real sound: <a href="https://youtu.be/pgWLS2pkmtU">youtu.be/pgWLS2pkmtU</a>.</p>
<p>What it measured, from our raw logs of 15 to 17 November 2026:</p>
<ul>
<li>Air speed in the test section at full fan (3037 rpm): (6.1 ± 0.4) m/s. We designed for 5 m/s, and our own model had predicted 6.35 m/s.</li>
<li>Drag of a 12 mm cube on its sting: 3.96 mN, with a standard deviation of 0.30 mN over 11 fan switches. That is roughly the weight of 0.4 g.</li>
<li>The drag rises with the square of the fan speed to within 3.5 %, and the cube's drag coefficient stays between 1.02 and 1.07 (the textbook value is 1.05; the full-fan point also sets our air speed, so what this really shows is that the drag follows the square of the speed).</li>
<li>A sphere and a cube of the same frontal area give a drag ratio of 0.39; the textbook ratio is 0.38. This check does not depend on how well the balance is calibrated.</li>
</ul>
<p>The parts we bought cost about ₹2660 (Amazon.in and Robu.in), and about ₹800 of that went on parts the finished tunnel doesn't use (listed at the end of Supplies). The ESP32, HX711, LCD, MPU6050 and load cell were already ours, and the acrylic sheet, PLA and bench supply came from our university lab. Starting from nothing, budget roughly ₹1000 to ₹1500 more for those five boards at typical Indian online prices, plus the nine acrylic sheets and the PLA.</p>
<p>The files are attached to the steps where you need them: the Fusion 360 and STEP models in Step 3, the CFD, SPICE and Wokwi sources in Steps 5, 7 and 8, laser-cutting DXFs for the 45 acrylic pieces in Step 10, STL and 3MF files for the 13 printed parts in Step 11, the circuit diagrams in Steps 22 and 23, the ESP32 firmware and Python logger in Step 24, and the analysis scripts with one of our raw logs in Steps 28 and 29. Step 9 lists all of them.</p>
<!--TOC-->
<p><b>Difficulty:</b> intermediate. You need access to a laser cutter and a 3D printer, and you should be comfortable with a breadboard, basic soldering (about 14 joints) and uploading code to a microcontroller. <b>Our timeline:</b> parts ordered on 31 October, laser cutting on 3 and 4 November, printing and gluing over the following week of evenings, wiring and firmware on 15 November, and testing from 15 to 17 November.</p>
""",
    "images": [("ph_00_cover_side_view.jpg", "Cover photo: the finished tunnel from the side (air enters on the right)"),
               ("ph_02_inlet_end_view.jpg", "From the inlet end: the screen with the straw honeycomb behind it"),
               ("ph_03_tunnel_daylight.jpg", "The tunnel on the bench"),
               ("S00_cad_overall.png", "The complete tunnel in CAD: 690 mm × 240 mm × 214 mm"),
               ("S23_01_drag_timeseries.png", "One of our drag runs: 11 fan switches, 11 drag steps")],
    "attach": [],
    "photos": ["Embed the demo video (https://youtu.be/pgWLS2pkmtU, Unlisted on your channel, with sound) in this intro with the editor's video button."],
    "confirm": [],
}

SUPPLIES = {
    "title": "Supplies",
    "body": """
<p>Prices are what the listings showed on 31 October 2026, GST included. The attached 00_BOM_with_vendors.csv has every link and SKU, and marks what ended up in the finished tunnel.</p>
<p><b>Sheet and filament</b></p>
<ul>
<li>3 mm cast acrylic, A3 (420 mm × 297 mm): 8 sheets for the body in any colour (ours is red) and 1 clear sheet for the test section. A 340 mm × 240 mm offcut is enough for the clear parts. 3 mm MDF works for the body too.</li>
<li>About 150 g of PLA.</li>
</ul>
<p><b>Air path</b></p>
<ul>
<li>Arctic P12 Pro 120 mm 4-pin fan (ACFAN00305A; 12 V, 0.33 A, 3000 rpm): Amazon.in, ₹779. <a href="https://www.amazon.in/dp/B0DJDC74BP">amazon.in/dp/B0DJDC74BP</a></li>
<li>Plastic drinking straws, Ø6 mm × 200 mm (you need 106; buy a pack of 200 to allow for spoiled cuts). We first ordered paper straws but used plastic ones, because paper soaks up moisture from the air, softens and swells.</li>
<li>Fibreglass insect net, 120 g/m², 18 × 16 mesh, 1.2 m × 0.9 m (4 ft × 3 ft) roll (you need two 150 mm × 150 mm squares): Amazon.in, ₹169. <a href="https://www.amazon.in/dp/B0FJGCMFDD">amazon.in/dp/B0FJGCMFDD</a></li>
<li>Steel rod, Ø2 mm, at least 100 mm long (48 mm for the sting, 20 mm for the pulley axle, and a spare). Cut it with a small hacksaw or hard-wire cutters.</li>
<li>12 self-adhesive rubber feet, Ø15 mm × 6 mm</li>
</ul>
<p><b>Electronics</b></p>
<ul>
<li>ESP32 DevKit V1, 30-pin, micro-USB, with an ESP32-WROOM-32 module (not a WROVER, which uses GPIO16 and GPIO17 for its own memory)</li>
<li>1 kg bar load cell, 80 mm × 12.7 mm × 12.7 mm, 4 wires</li>
<li>HX711 load-cell amplifier board</li>
<li>2 × BMP180 pressure sensor boards, marked GY-68 or BMP180. The firmware works only with BMP180s, and the <code>i2cscan</code> command tells you which chip you have (Step 25). We ordered a "GY-BMP280" two-pack from Robodo on Amazon.in (₹111, <a href="https://www.amazon.in/dp/B07DDJ3MFX">amazon.in/dp/B07DDJ3MFX</a>) and BMP180 boards arrived, so don't count on that listing: buy boards sold as BMP180.</li>
<li>GY-521 MPU6050 accelerometer (optional)</li>
<li>16 × 2 LCD (JHD162A) with a PCF8574 I²C backpack</li>
<li>4-channel BSS138 level converter: Robu.in SKU 16919, ₹39</li>
<li>LM2596 buck converter: Amazon.in (Electronic Spices), ₹98. <a href="https://www.amazon.in/dp/B0BHNTGF23">amazon.in/dp/B0BHNTGF23</a></li>
<li>NTC thermistor, 10 kΩ, B = 3950 K (HaiWang MF58): Robu.in SKU R211389, ₹30</li>
<li>2 × 10 kΩ 1 % metal-film resistors: Robu.in SKU 582314</li>
<li>100 nF ceramic capacitor (Murata RDER71H104K0K1H03B): Robu.in SKU R181521, ₹17</li>
<li>100 µF 25 V electrolytic capacitor (Rubycon 25YXJ100M): Robu.in, ₹2.58. Please fit this one; we didn't, and regretted it (Step 22).</li>
<li>2 × 830-point breadboards</li>
<li>Jumper wires: 40 × male-female 30 cm (Robu.in SKU 31328, ₹71), 2 packs of 20 male-male 20 cm (₹29 each), a 140-piece 22 AWG U-link kit (Robu.in SKU 28362, ₹109), and red and black 22 AWG silicone wire for the 12 V leads (₹25 per metre)</li>
<li>A micro-USB data cable (some cheap cables only carry power)</li>
<li>Rosin-core solder (about 0.8 mm) and 20 cm of 2 mm heat-shrink sleeve, for the pressure sensors, the HX711 and the NTC</li>
</ul>
<p><b>Fasteners and consumables</b></p>
<ul>
<li>M3 × 6 brass heat-set inserts: 2 for the overload stops, plus 4 only if you screw the lid blocks down (Step 16): Robu.in SKU 261224, ₹91 for 25</li>
<li>Screws you always need: 4 × M4 × 12 with Ø9 mm washers (load cell), 2 × M3 × 12 socket-head screws and 2 heat-set inserts (overload stops), and the 4 screws that come with the fan. Check the load cell's threaded holes before you buy: most 1 kg bar cells take M4 at both ends, but some take M5 at the cable end. If yours does, use M5 × 12 there; the free end, next to the overload stops, must take M4.</li>
<li>Only if you bolt instead of gluing: 32 × M3 × 12 with 64 washers and 32 nuts (flanges), 8 × M3 × 10 with nuts (base splices), 6 × M3 × 12 with washers and nuts (P03 and P13 to the base), 4 × M3 × 8 and 4 inserts (lid). We glued all of these instead (Steps 12, 16, 18 and 19).</li>
<li>Glue and tape as we used them: Fevibond (a rubber-based contact adhesive) to hold the acrylic panels, a hot-glue gun and Fevikwik (cyanoacrylate instant glue) to seal every joint from the outside, silver cloth duct tape over the seams, very thin double-sided tape for the screens, plus masking tape, double-sided foam tape, Blu-Tack, sewing thread, a strip of 80 g/m² office paper, nail varnish, and a little acetone for cleaning up CA. Solvent cement for acrylic is optional (Step 12).</li>
</ul>
<p><b>Tools</b></p>
<ul>
<li>CO<sub>2</sub> laser cutter with a bed of at least 420 mm × 300 mm (or trim the A3 sheets to 400 mm long: every cut pattern fits in 392 mm × 286 mm)</li>
<li>FDM 3D printer, bed at least 220 mm × 220 mm (we used an Anycubic Kobra 2 Neo)</li>
<li>Bench power supply, 12 V, with an adjustable current limit of at least 1 A</li>
<li>Multimeter, calipers, soldering iron (we also used its tip to melt the small sensor holes), craft knife, scissors, 120-grit sandpaper, a small file, a set square, screwdrivers, a 2.5 mm hex key, a small hacksaw or hard-wire cutters, 2 mm and 2.2 mm drill bits (turned by hand), a Ø6 mm drill bit shank for centring, a bamboo skewer and a stopwatch</li>
<li>A 0.01 g scale for weighing the calibration mass (we didn't have one; Step 26 explains why you should)</li>
<li>A laptop with Python 3 and either PlatformIO or the Arduino IDE 2</li>
</ul>
<p><b>Safety</b></p>
<ul>
<li>Laser: run the extraction, never leave the cutter unattended (acrylic can catch fire) and never cut PVC, which releases chlorine gas.</li>
<li>Soldering, heat-set inserts and melting holes in acrylic all give off fumes: work with good ventilation and eye protection.</li>
<li>Hot glue and cyanoacrylate burn and bond skin. Keep acetone nearby for CA.</li>
<li>Fevibond is solvent-based and flammable: use it with the window open and keep it away from the soldering iron and the glue gun.</li>
<li>Wear eye protection when you cut the steel rod; the offcut flies.</li>
<li>Electrical: keep the 12 V wiring off the breadboard and use the bench supply's current limit (Step 22).</li>
<li>The fan has no finger guard. Keep fingers and loose wires away from the exhaust whenever it has power, or add a 120 mm guard (its small pressure loss is already in our budget, Step 4).</li>
</ul>
<p>Our order also had a 12 V adapter, DC jacks, a fuse and holder, a diode, a rocker switch, a 10 kΩ pot, an INA219 current sensor, a 2N2222A transistor, a perfboard, some extra resistors and the paper straws we replaced, about ₹800 in all. The finished tunnel doesn't use any of them, because the bench supply's current limit and output button do the job of the fuse and switch. Skip them unless you want the extras in Step 31.</p>
""",
    "images": [("tbl_bom_vendors.png", "Bill of materials with vendors (the same data is in the attached CSV)")],
    "attach": ["00_BOM_with_vendors.csv"],
    "photos": ["A flat-lay of the bought parts before assembly: fan, straws, net, sensors, LM2596, level converter, jumpers."],
    "confirm": [],
}

STEPS = []


def step(title, body, images=(), attach=(), photos=(), confirm=()):
    STEPS.append({"title": title, "body": body, "images": list(images), "attach": list(attach),
                  "photos": list(photos), "confirm": list(confirm)})


# ---------------------------------------------------------------------------------------------- 1
step("How It Works", """
<p>This is a suction tunnel. The fan sits behind the test section and pulls the air through, so the air reaching the model has never been through the fan and carries none of its swirl.</p>
<p>Following the air from the inlet:</p>
<ol>
<li>The inlet screen, a square of fibreglass net, keeps dust and insects out and breaks up the largest eddies.</li>
<li>The settling chamber is 140 mm × 140 mm inside and 70 mm long. It holds 529 short pieces of plastic straw, each Ø6 mm and 38 mm long, that straighten the flow.</li>
<li>A second net, the turbulence screen, closes the settling chamber.</li>
<li>The contraction narrows from 140 mm to 70 mm square over 164.7 mm. Its area ratio of 4 speeds the air up four times and evens out what unevenness is left.</li>
<li>The test section is 70 mm × 70 mm inside and 140 mm long, with all four sides in clear acrylic and a lid that comes off. The model sits in the middle of it.</li>
<li>The diffuser widens from 70 mm to 99 mm square over 165.7 mm, at 5° per wall, so the air slows down again before the fan and less pressure is wasted.</li>
<li>The fan is bolted to a flat plate at the end and blows out of the back.</li>
</ol>
<p>The model is pushed onto a Ø2 mm steel sting that passes through a Ø8 mm hole in the test-section floor. Under the floor, in a closed box, the sting is glued into a clamp on the free end of the load cell. The cell lies on its side so that it bends along the flow. When the fan runs, the drag pushes the model downstream, the bar bends a tiny amount, and its strain gauges change their output by a few microvolts. The HX711 turns that into a 24-bit number ten times a second. Two adjustable stops sit 0.1 mm from the clamp so that a knock on the model cannot overload the cell.</p>
<p>The other sensors:</p>
<ul>
<li>BMP180 no. 1, in a sealed pod over a Ø2 mm hole in the settling chamber, gives the static pressure and temperature there, and from those the air density.</li>
<li>BMP180 no. 2 sits in a second pod on the balance box. The plan was to get the air speed from the pressure difference between the two; Step 27 explains why we ended up using another method.</li>
<li>An NTC thermistor through the lid measures the air temperature.</li>
<li>The fan's own tachometer wire gives its speed (two pulses per turn).</li>
<li>An MPU6050 on the fan saddle measures vibration.</li>
</ul>
<p>The finished tunnel is 690 mm × 240 mm × 214 mm and has a mass of about 2.4 kg.</p>
""", images=[("ph_01_overview_labelled.jpg", "Our tunnel with its sections labelled (air enters on the right)"),
             ("S01_01_labelled_tunnel.png", "The main sections and their sizes (all dimensions in mm)"),
             ("S01_02_block_diagram.png", "Block diagram of the measurement system as built")],
     photos=[])

# ---------------------------------------------------------------------------------------------- 2 to 8
from content_design import design_steps  # noqa: E402
design_steps(step)

# ---------------------------------------------------------------------------------------------- 4
step("Download the Files", """
<p>Instructables doesn't accept .zip files, so each file is attached to the step where you use it. This is the full list. All drawings are in millimetres at 1:1, so please don't scale anything.</p>
<ul>
<li><b>This step and Supplies:</b> 00_BOM_with_vendors.csv, every part with quantity, vendor, SKU, price and link, and whether it is in the finished tunnel. This step also has NEW_08_Final_Report_ENR206.pdf, our 25-page course report with the theory, the full results and the analysis behind every number here (it is attached to Step 29 as well).</li>
<li><b>Step 3:</b> the Fusion 360 model (ENR206_Wind_Tunnel_R3.1.f3d), the whole assembly as one STEP file, and the two Python files that hold every dimension (tunnel_spec.py) and the thesis equations with our loss model from Step 4 (paper_design.py).</li>
<li><b>Step 5:</b> the 3-D lattice-Boltzmann CFD solver (lbm3d.py) with its case set-up, run and post-processing scripts.</li>
<li><b>Step 7:</b> the SPICE test bench (run_all.py writes every deck and runs it in ngspice), the power-budget script, and the KiCad schematic as a PDF.</li>
<li><b>Step 8:</b> the Wokwi sketch and the custom chips we wrote to imitate the HX711 with a drag signal, the fan's tach and the pressure sensors, for reading (Step 8 says what else Wokwi needs).</li>
<li><b>Step 10:</b> the nine nested sheets exactly as we cut them (MDF_sheet_01_of_08 to MDF_sheet_08_of_08 for the body, ACRYLIC_sheet_01_of_01 for the clear parts), a test coupon to cut first, and the cut list. "MDF" in the names is left over from an MDF version; ours were acrylic.</li>
<li><b>Step 11:</b> two ready-made plates for a 220 mm × 220 mm bed as 3MF, every printed part on its own as STL, and the print settings.</li>
<li><b>Steps 22 and 23:</b> the as-built circuit diagram, the block diagram and the ESP32 pin-out, all as PDF.</li>
<li><b>Step 24:</b> the firmware as it runs in our tunnel (NEW_ENR206_WindTunnel.ino and bmp180.h) and the laptop logger.</li>
<li><b>Step 28:</b> the step-method analysis script and our cube run to try it on.</li>
<li><b>Step 29:</b> the scripts that drew every graph in this Instructable from our logs, and the report again. They are there to read: to run, they need our full log archive.</li>
</ul>
<p>Some of our files are in formats Instructables won't take: all 123 raw logs from our three days of testing, the KiCad project itself, the SPICE decks and their outputs, the Wokwi project file, one DXF per part for re-cuts, and a STEP file for each printed part. They are all in our GitHub repository, in folders that follow the build: <a href="https://github.com/notnamansinha/Wind-Tunnel-With-a-Millinewton-Drag-Balance">github.com/notnamansinha/Wind-Tunnel-With-a-Millinewton-Drag-Balance</a>. If anything is missing, email me (the address is in Step 32).</p>
<p>In the DXFs, the CUT layer is cut through and the ENGRAVE layer is a light score (flow arrows and foot marks). The part numbers are not in the files: the sheet map in Step 10 shows which piece is which.</p>
""", attach=["00_BOM_with_vendors.csv", "01_Laser_Cut_Files_DXF.zip", "02_3D_Print_Files_STL_3MF.zip", "03_ESP32_Firmware.zip",
             "04_Logger_Analysis_and_Raw_Data.zip", "05_Electronics_KiCad_and_Wiring.zip", "06_CAD_Fusion360_and_STEP.zip",
             "07_Simulations_CFD_SPICE_Wokwi.zip", "NEW_08_Final_Report_ENR206.pdf"],
     photos=["Optional: a screenshot of the unzipped folders."])

# ---------------------------------------------------------------------------------------------- 5
step("Laser-Cut the Acrylic", """
<p>The structure is 45 pieces of 26 different parts, all cut from 3 mm sheet: 41 body pieces on eight A3 sheets and four clear pieces for the test section.</p>
<ol>
<li>Use cast acrylic rather than extruded. It cuts with a cleaner edge and bonds better with solvent cement. We cut the body from red acrylic and the test section (floor M13, side walls M14 and lid M15) from clear. The body can also be 3 mm MDF, which is why the body sheet files are called MDF_sheet.</li>
<li>Cut the test coupon first. The saddle tabs are 12 mm × 3 mm and their slots in the base are 12.2 mm × 3.2 mm; the flange holes are Ø3.4 mm for M3 screws. Loose tabs are fine, because every joint is glued. If a tab won't go into its slot, ask for a smaller kerf offset, or file the slots after cutting. Check that an M3 screw passes through the Ø3.4 mm hole.</li>
<li>Cut the eight body sheets (MDF_sheet_01_of_08 to MDF_sheet_08_of_08, sheets 1 to 8 on the sheet map) and the clear sheet (ACRYLIC_sheet_01_of_01, sheet 9), all attached here. We simply used the lab cutter's standard setting for 3 mm sheet; if your cutter has no preset, find the power and speed on the test coupon first. Send only the CUT and ENGRAVE layers.</li>
<li>The part numbers are not engraved. As each piece comes off the bed, write its number on the protective paper (or on a strip of masking tape on the hidden face). The sheet maps in the images show where every part is. In our photos and video the pieces look brown because the acrylic is still covered in that paper.</li>
<li>Sort the pieces into six bags: base (M01, M02, M03, 2 × M04); settling chamber (2 × M05, M06, 2 × M07, 2 × M08, 4 × M09); contraction (M05, 2 × M10, 2 × M11, M12); test section (2 × M12, M13, 2 × M14, M15); diffuser and fan (M12, 2 × M16, 2 × M17, M18, M25); saddles and balance box (M19, 2 × M20, M21, M22, 2 × M28, M29, 2 × M30). There are no laser parts M24 (that number is the steel sting, Step 20), M26 or M27, and M23 is a control panel we never cut.</li>
<li>Measure the sheet thickness with calipers. The design assumes 3.0 mm. If yours is over 3.2 mm, file the saddle slots (3.2 mm wide) to fit; if it is under 3.0 mm, sand the P12 plug's stem flush with the inside of the lid later.</li>
</ol>
<p>A few parts look alike. M07 is 70 mm × 146 mm, while M08 is 70 mm × 140 mm and has a Ø2 mm hole and a flow arrow. The contraction panels M10 and M11, and the diffuser panels M16 and M17, differ by 6 mm in width, so measure them. M05 and M06 are identical 176 mm squares, so any one of them can be the M06.</p>
<p>Leave the protective film on until a piece is glued. Only cut acrylic with the extraction running, never leave the cutter unattended, and never put PVC in a laser cutter: it gives off chlorine gas.</p>
""", images=[("tbl_laser_cut_list.png", "Every laser-cut part with its quantity and size in mm"),
             ("S05_02_sheet_maps.png", "The nine sheets as we cut them, with the part numbers marked"),
             ("S05_02_exploded_laser_parts.png", "Where each laser-cut part goes"),
             ("gif_laser_cutting.gif", "The laser at work (animated)"),
             ("ph_08_laser_parts_labelled.jpg", "Cut acrylic pieces, still in their protective paper, with the part numbers written on")],
     attach=["01_Laser_Cut_Files_DXF.zip"])

# ---------------------------------------------------------------------------------------------- 6
step("3D-Print the Parts", """
<p>There are 13 different printed parts, P03 to P15 (there is no P01 or P02), 19 pieces in all, or 17 without the optional P11. All are PLA. We printed them on an Anycubic Kobra 2 Neo in two plates, and the files for both plates are ready to slice.</p>
<ul>
<li>Plate 1 (2 × P06, 4 × P07, P10, 2 × P11, P12, P13, P14): 0.20 mm layers, 4 walls, 6 top and 5 bottom layers, 60 % infill, no supports.</li>
<li>Plate 2 (P03, P08, P09, P04, P05, P15): 0.16 mm layers, 4 walls, 7 top and 6 bottom layers, 60 % infill, tree supports touching the build plate only (they are for the sphere).</li>
<li>Both plates: 205 °C nozzle, 60 °C bed, a 5 mm brim, and the part fan at 100 % from layer 3.</li>
<li>In the slicer, change P08, P15 and both P10 pods to 100 % infill (the pods have to be airtight) and the two models, P04 and P05, to 20 %.</li>
<li>Print the pressure pod P10 twice, one for each BMP180 (the plate file holds one, so duplicate it in the slicer). The single-part files are in the position each part sits in the tunnel, not the print position: if you print from them, lay each part as it lies on the plates (P08 and P14 bridge-down, P12 cap-down, P10 open side down). You can leave out P11, the control-panel bracket; we never built the panel.</li>
<li>The attached PRINT_SETTINGS.csv is our per-part design list and differs in places (layer height, walls and infill). The plate settings above are what we actually printed, and they worked.</li>
</ul>
<p>What the parts are: P03 is the pedestal that holds the fixed end of the load cell, P08 the clamp on its free end that holds the sting, and P13 the frame for the overload stops. P04 is the 12 mm cube and P05 the Ø13.54 mm sphere; both have a frontal area of 144 mm². P06 are collars for the lid ports, P07 the lid screw blocks, P09 the MPU6050 plate, P10 the sealed pressure pods and P12 the plug for the large lid port. P14 and P15 are the bracket and Ø24 mm pulley used for calibration.</p>
<p>After printing:</p>
<ol>
<li>Remove the brims. P03 and P13 have to sit flat on the base.</li>
<li>Clear the Ø2.2 mm sockets in the cube and the sphere by turning a 2.2 mm drill bit in them by hand. Clear the Ø2.05 mm sting socket in P08 the same way with a 2 mm bit and test-fit the rod now: once the box is closed you can't reach it.</li>
<li>Try the fits. The P12 stem should push into the Ø12 mm lid port (a turn of tape helps if it is loose), and, once the test section is built (Step 16), the lips of P14 should drop inside its walls (sand them if they are tight).</li>
<li>Fit the M3 × 6 heat-set inserts with a soldering iron at 190 °C to 200 °C, which is right for PLA: always one into each post of P13, from the outside, for the overload-stop screws, and one into the top hole of each P07 only if you will screw the lid down. Press slowly and keep the insert square. P13 has only 2.9 mm of plastic over each hole, so go gently there, and let the inserts cool for a minute before loading them.</li>
</ol>
<p>P03 and P08 have slots instead of round holes, so they fit any 1 kg bar cell whose mounting holes are between 4.5 mm and 20.5 mm from its ends. We never measured our cell and didn't need to.</p>
<p>PLA starts to soften at about 55 °C, so keep the finished tunnel out of direct sun and out of hot cars.</p>
""", images=[("tbl_print_list.png", "The printed parts with their quantities and settings"),
             ("S06_02_plate1.png", "Print plate 1: 12 parts"),
             ("S06_03_plate2.png", "Print plate 2: 6 parts"),
             ("S06_04_where_prints_go.png", "Where each printed part goes (in orange)"),
             ("S06_05_heat_set_inserts.png", "Pressing the heat-set inserts into P07 and P13")],
     attach=["02_3D_Print_Files_STL_3MF.zip"],
     photos=["Both plates on the printer bed.", "All printed parts laid out and labelled."],
     confirm=[])

# ---------------------------------------------------------------------------------------------- 7
step("Base, Feet and Saddles", """
<p><b>Before you glue anything.</b> Fevibond is a contact adhesive. Spread a thin coat on both surfaces, wait about 10 minutes until it is dry to the touch, line the parts up with the set square, and press them together. It grabs at once and can't be slid afterwards, so dry-fit every joint with masking tape first. After about an hour, run a bead of hot glue or Fevikwik along the outside of the joint to make it strong and airtight, and leave it overnight before you put any load on it. We always glued from the outside so that nothing sticks into the air path. Solvent cement is a neater alternative for acrylic, and wood glue for MDF. Use CA sparingly on the clear parts and keep the air moving, because its fumes can leave a white bloom on acrylic.</p>
<p><b>Front and back.</b> Stand so that the engraved flow arrows point from your left to your right. The edge nearest you is the front; the far edge is the back, the electronics (+Y) side, where the pressure pods, the HX711 and the breadboards go. The tunnel's centreline runs along the base 110 mm from the front edge.</p>
<ol>
<li>Lay the three base pieces in a row with the engraved side up and all the flow arrows pointing the same way: M01 (220 mm × 240 mm) at the inlet end, M02 (320 mm × 240 mm) in the middle and M03 (150 mm × 240 mm) at the fan end. Don't swap M02 with another piece; it carries the saddle slots and the holes for the balance.</li>
<li>Push the joints tight. They fall 220 mm and 540 mm from the M01 end. Glue an M04 splice plate (50 mm × 180 mm) on top of each joint with its holes over the holes in the base. If you have screws, add four M3 × 10 per splice with the nuts underneath. Weigh the joints down while the glue sets.</li>
<li>Turn the base over onto a cloth and stick on the 12 rubber feet. The + marks are engraved on the top face, so copy them through or measure: two rows, 10 mm in from the front edge and 30 mm in from the back (electronics) edge, at 58 mm, 305 mm, 340 mm, 375 mm, 499 mm and 600 mm from the M01 end. If you bolted the splices, keep clear of the nuts at 208 mm, 233 mm, 528 mm and 553 mm.</li>
<li>Turn the base back over and glue in three of the saddles, each at exactly 90° to the base. A set square and a strip of tape hold them while the glue sets. M19 (S1, the widest) goes at the inlet end, M21 (S4) under the diffuser and M22 (S5) at the fan end. The tabs of each saddle fit only its own slots.</li>
<li>Leave the two M20 saddles (S2 and S3) out for now. They double as the ends of the balance box and go in at Step 20.</li>
</ol>
<p>The finished base is 690 mm × 240 mm and should stand on all 12 feet without rocking. The saddle centres are 38 mm (S1), 478.5 mm (S4) and 579.9 mm (S5) from the inlet face of the tunnel, which is 20 mm in from the end of M01. If you sight along the base, the three cradles should line up.</p>
""", images=[("S07_01_base_splices.png", "The base: three pieces joined by two splice plates on top"),
             ("S07_02_feet.png", "Positions of the 12 rubber feet (mm)"),
             ("S07_03_saddles.png", "Saddles S1, S4 and S5 glued square to the base")],
     photos=["Optional: the base with saddles S1, S4 and S5 in place."])

# ---------------------------------------------------------------------------------------------- 8
step("Settling Chamber", """
<ol>
<li>Lay one M05 flange (176 mm × 176 mm) flat on the bench. This will be the outlet end of the settling chamber, and you build the box standing on it.</li>
<li>Glue the two M08 side walls (70 mm × 140 mm) upright on it, with their inside faces flush with the 140 mm opening and their flow arrows pointing down towards the flange. Each M08 has a Ø2 mm pressure-tap hole, which should now be 16 mm from the flange.</li>
<li>Glue the M07 top and bottom (70 mm × 146 mm) across the edges of the walls so that they cover the 3 mm edges of the M08s. The inside of the box must be 140 mm × 140 mm and square.</li>
<li>Glue the second M05 onto the open end. This is the inlet, and its opening should be flush with the inside of the walls.</li>
<li>Cut a 38 mm spacer from a scrap strip. Use it to glue the four M09 triangles (12 mm legs) into the inside corners with their front faces 38 mm from the inlet face. The straw bundle rests against these stops.</li>
</ol>
<p>Don't sand or file the two Ø2 mm tap holes, and push any glue out of them before it sets. A burr on a pressure tap changes the reading. The tap on the electronics (+Y) side gets pressure pod no. 1 in Step 21; the one on the other side is simply taped over from the outside.</p>
<p>When you hold a 38 mm piece against the inlet face, it should end exactly at each stop.</p>
""", images=[("S08_01_settling_box.png", "The settling chamber built on its outlet flange"),
             ("S08_02_inlet_flange_stops.png", "Inlet flange and the four straw stops (see-through view)")],
     photos=["Looking into the settling chamber from the inlet, showing the four corner stops."])

# ---------------------------------------------------------------------------------------------- 9
step("Straw Honeycomb", """
<p>You need 529 cells, 38 mm long. Each 200 mm straw gives five, so 106 straws are enough and a pack of 200 leaves plenty of spares for the ones you crush. Use plastic straws. We started with paper ones, but paper soaks up moisture from the air, softens and swells, which slowly closes the cells.</p>
<ol>
<li>Measure the wall of one straw with calipers. Up to 0.5 mm is fine (the design assumes 0.3 mm), and plastic straws are usually thinner than that, which leaves a little more open area. Much thicker walls block too much of the duct, so look for thinner straws. Also lay ten straws side by side: they must measure 60 mm or less, or 23 of them won't fit across the 138 mm bundle.</li>
<li>Make a simple jig with a stop 38 mm from a cutting line. Cut each straw into five 38 mm cells with sharp scissors or by rolling it under a craft knife; a bamboo skewer inside keeps it round while you cut.</li>
<li>Stand the cells up in a 23 × 23 square inside a 138 mm square. The corner of a cardboard box makes a good former. Wrap one layer of masking tape round the bundle and don't glue the straws to each other.</li>
<li>Push the bundle in from the inlet until it sits against the four corner stops. Its front face is then flush with the inlet face.</li>
</ol>
<p>Throw away any cell that is crushed or oval, because it will disturb the flow. The bundle should be snug with no gaps at the walls, and you should see light through every cell.</p>
""", images=[("S09_01_straw_honeycomb.png", "106 straws cut into 529 cells of 38 mm"),
             ("ph_06_inlet_screen_straws.jpg", "Our honeycomb seen through the inlet screen")],
     photos=["Optional: cutting a straw on the 38 mm jig."])

# ---------------------------------------------------------------------------------------------- 10
step("Contraction", """
<ol>
<li>Sand only the narrow (70 mm) end of each of the four panels to the 12° wall angle, so that it sits flat against the small flange. On 3 mm sheet that is a bevel taking about 0.6 mm off the outer edge.</li>
<li>Stand the third M05 flat; it is the wide end of the contraction. Glue on the two M11 side panels (140 mm narrowing to 70 mm), then the M10 top and bottom (146 mm narrowing to 76 mm) over the edges of the sides. The flow arrows on M10 point towards the narrow end.</li>
<li>Glue an M12 flange (106 mm × 106 mm) onto the narrow end, with its 70 mm × 70 mm opening flush with the duct.</li>
<li>Fill the small wedge-shaped gaps at the wide end with glue and wipe the inside smooth.</li>
</ol>
<p>The narrow end should measure 70 mm × 70 mm inside, and the contraction should be 164.7 mm long along the flow (168.3 mm along a panel). Run a finger along the inside from one flange to the other: you shouldn't feel any step.</p>
""", images=[("S10_01_contraction.png", "The contraction, 140 mm to 70 mm")],
     photos=["The contraction standing on its wide flange."])

# ---------------------------------------------------------------------------------------------- 11
step("Test Section and Lid", """
<ol>
<li>Peel back only about 5 mm of film where you will glue. Lay the clear floor M13 (140 mm × 76 mm, with the Ø8 mm sting hole in the middle, 70 mm from each end) flat, and stand the two M14 side walls (140 mm × 70 mm) on it, flush with its long edges. Glue them with Fevibond as in Step 12, holding each wall square with the set square, then run a thin bead of Fevikwik along the outside of each joint.</li>
<li>Glue an M12 flange to each end, with the 70 mm × 70 mm opening flush with the inside faces.</li>
<li>Don't glue the lid, M15 (139 mm × 104 mm). It has three ports: a Ø12 mm one above the model and two Ø6 mm ones upstream of it.</li>
<li>The lid blocks are optional. If you use them, screw the four P07 blocks loosely to the lid with M3 × 8 screws, put the lid on, and glue the blocks to the outside of the side walls, flush with the tops of the walls, one at each end of each wall, centred under the lid's four corner holes (9.5 mm from each end of the lid). Glue them to the walls only, never to the lid. The lid then lifts straight up between the flanges, and its corner notches clear the flange bolts. Without screws, as on our tunnel: put the lid on, slide each block up under the lid's overhanging edge with a strip of paper between block and lid, and Fevikwik the block to the wall only.</li>
<li>Glue a P06 collar over each Ø6 mm port. A Ø6 mm drill shank through the collar and the lid keeps it centred while the glue sets.</li>
<li>Extend the NTC's two leads to about 460 mm first: solder on thin wire (or the cut-off ends of two male-female jumpers) and slide heat-shrink over each joint. Then push the thermistor through the upstream collar until the bead is 22 mm below the lid, and seal around it with Blu-Tack. Tape the other Ø6 mm port shut.</li>
<li>Push P12 into the Ø12 mm port so that it is flush with the inside of the lid.</li>
</ol>
<p>On our tunnel the lid blocks are fixed with Fevikwik and the lid is simply held down with tape along the seams, which also seals it. Before every run, tape the two long seams and the two 0.5 mm gaps at the ends, and make sure all three ports are closed. On our first day one of the small ports was open and the tunnel lost a lot of its speed.</p>
""", images=[("S11_01_test_section.png", "The clear test section: floor, two walls and two flanges"),
             ("S11_02_lid_blocks.png", "The lid and its four screw blocks"),
             ("S11_03_ports_plug_ntc.png", "Port collars, the plug and the NTC probe"),
             ("ph_11_test_section_cube.jpg", "Our test section: cube on the sting, NTC lead in the lid collar, white plug in the large port, lid taped down"),
             ("ph_12_cube_on_sting.jpg", "The 12 mm cube on its Ø2 mm sting, which passes through the Ø8 mm floor hole")])

# ---------------------------------------------------------------------------------------------- 12
step("Diffuser and Fan", """
<ol>
<li>Sand only the narrow (70 mm) ends of the four diffuser panels to the 5° wall angle, about 0.3 mm off the outer edge.</li>
<li>Glue the two M17 sides, then the M16 top and bottom over their edges, between an M12 flange at the narrow end and M18 (147 mm × 147 mm) at the wide end. Keep glue out of the four Ø9 mm notches in the corners of the M18 opening; the heads of the fan screws sit in them.</li>
<li>Smooth the inside as you did for the contraction. The exit should be 99 mm × 99 mm inside, and the diffuser 165.7 mm long along the flow.</li>
<li>Look for the two arrows moulded into the fan frame. The air-flow arrow has to point away from the tunnel, because the fan pulls air through the tunnel and blows it out of the back.</li>
<li>Screw the fan to the fan plate M25 (147 mm × 147 mm with a Ø117 mm hole) through its four corner holes, which are 105 mm apart: screws in from the plate's upstream face, fan on its downstream face. We used the four screws that come with the fan; M4 × 35 bolts with rubber washers and nylock nuts also work. Then run a bead of Fevikwik or hot glue round any gap between the fan frame and the plate, so that the fan can only pull air through the tunnel.</li>
</ol>
<p>There is no finger guard on the fan. Keep fingers and loose wires away from the back of it whenever the supply is on.</p>
""", images=[("S12_01_diffuser.png", "The diffuser, 70 mm to 99 mm"),
             ("S12_02_fan_plate.png", "The fan on its plate, with the air arrow pointing away from the tunnel"),
             ("ph_05_fan_rear.jpg", "Our fan on its plate, seen from behind"),
             ("ph_04_fan_end_view.jpg", "The fan end of the finished tunnel")])

# ---------------------------------------------------------------------------------------------- 13
step("Screens, Joints and Sealing", """
<p>Cut two 150 mm × 150 mm squares of the fibreglass net. They are clamped in the first two joints:</p>
<ul>
<li>at the inlet, between the M06 frame and the inlet M05 (the net also keeps the straws from falling out);</li>
<li>at joint J1, between the settling chamber and the contraction, which is two M05 flanges face to face.</li>
</ul>
<p>The other three joints have no net. J2 and J3, at the two ends of the test section, are pairs of M12 flanges, and J4 is the diffuser's M18 against the fan plate M25.</p>
<p>The design bolts every joint with M3 × 12 screws, each with a washer under the head and a washer and nut behind: 8 at the inlet, 8 at J1, 4 each at J2 and J3 and 8 at J4, so 32 in all. Pull each net taut as you tighten, starting at the corners, and stop at finger-tight plus a quarter turn. Turn the J1 bolt in the middle of the electronics side head upstream (it then clears pressure pod no. 1 by 3.5 mm), and the two upper bolts of J2 and J3 head towards the test section, so that the lid's corner notches clear them. Then wrap tape round the outside of every seam. Bolted joints can be taken apart later.</p>
<p>We glued the flange joints instead of relying on bolts. For each net we stuck a strip of very thin double-sided tape on the flange face, pressed the net onto it, then squashed the mating flange down on top so that no air could leak round the edge. Every joint was glued from the outside with hot glue and Fevikwik, then wrapped in silver duct tape. That is airtight and stiff, but it can never be opened again, so if you glue, make sure the straws and both nets are in first. Once J4 is glued, the fan can't be unscrewed either, because its screw heads are trapped in the notches of M18. To keep a glued joint lined up while it sets, push pieces of bamboo skewer through two opposite corner bolt holes as pins (pierce the net there).</p>
<p>Whichever way you go, the flanges must sit flat against each other with no step inside the duct. Run a finger through each joint to check.</p>
<p>Lower the finished duct into saddles S1, S4 and S5 with the flow arrows pointing to the fan. The test section hangs between S1 and S4 for now. Don't glue the duct to the saddles yet, because it has to come off again while you build the balance.</p>
""", images=[("S13_01_screens_joints.png", "The two screens and the five flange joints, pulled apart along the flow"),
             ("S13_02_duct_on_saddles.png", "The duct sitting on its saddles with the seams taped"),
             ("S13_03_structure_done.png", "The finished structure"),
             ("ph_07_taped_joints_top_view.jpg", "The duct seams wrapped in duct tape; masking tape on the lid and inlet")])

# ---------------------------------------------------------------------------------------------- 14
step("Force Balance", """
<p>Lift the duct off the saddles while you build the balance on the base.</p>
<ol>
<li>Fix the pedestal P03 to M02 with its U-shaped cradle facing up. The design bolts it through its four holes (M3 × 12 from the top, washer and nut underneath), and the holes are already cut in M02. We glued ours down with Fevibond instead, lined up over those holes, and it has held firm. Before the glue grabs, push two M3 screws or pieces of bamboo skewer through P03's holes into the holes in M02 as locating pins, so that it can't slide.</li>
<li>Fix the stop frame P13, with its two inserts, to M02 over its two holes between the slots for S2 and S3, the same way as P03: glue it with Fevibond, using two skewer pieces through its holes as pins, or bolt it with two M3 × 12 screws, washers and nuts. The tunnel's centreline runs midway between these two holes.</li>
<li>Lay the load cell on its side across the tunnel, so that its threaded holes point along the flow. The arrow on its label should point towards the fan, and the end with the cable is the fixed end.</li>
<li>Put the fixed end into the P03 cradle, flush with the outer end, and screw it in with two M4 × 12 screws and standard Ø9 mm washers through either side's slot. Use screws here, not glue: the cell must be held rigidly at this end. Each screw should go at least 6 mm into the cell's 12.7 mm deep threaded hole.</li>
<li>Put the clamp P08 over the free end, bridge on top and flush with the end of the cell, and fix it with two M4 × 12 screws and washers through the slot on its upstream side.</li>
<li>The slot in P03 and P08 is 13.5 mm wide for a 12.7 mm bar. Pack it with tape if it is loose, sand it if it is tight, and only add a drop of CA if you really need to. Hold the cell by its end blocks only. The middle of the bar, where the strain gauges are, must not touch anything.</li>
<li>Now set the overload stops. Screw an M3 × 12 socket-head screw into each post of P13 from the outside. Slip a strip of 80 g/m² office paper, about 0.1 mm thick, between the screw tip and the side of P08, turn the screw in until the paper just drags, then back it off until the paper slides freely. Do both sides, and lock each screw with a drop of nail varnish.</li>
</ol>
<p>Push P08 gently along the flow. It should move a hair and spring back with nothing rubbing, and the paper should slide freely on both sides. A 4 mN drag moves the end of the bar by only a few micrometres, so the stops never touch it in normal use.</p>
<p>Use M4 screws with ordinary washers here. A large washer or an M5 head can foul the P13 post.</p>
""", images=[("S14_01_universal_cell_parts.png", "P03 and P08 have slots that fit any 1 kg bar cell"),
             ("S14_02_pedestal_stop_frame.png", "Pedestal P03 and stop frame P13 fixed to the base"),
             ("S14_03_load_cell_clamp.png", "The load cell on its side, with the sting clamp P08 over the free end"),
             ("S14_04_overload_stops.png", "Setting the overload stops with a strip of 80 g/m² paper"),
             ("S14_05_force_balance_cad.png", "The finished balance before the box is closed"),
             ("ph_10_assembly_top_view.jpg", "Our balance before the box was closed: load cell, P08 and the stop frame"),
             ("ph_13_balance_inside.jpg", "Looking down through the clear floor into our balance box")],
     photos=[],
     confirm=[])

# ---------------------------------------------------------------------------------------------- 20 to 26
from content_build2 import steps_20_to_26, steps_28_to_29  # noqa: E402
steps_20_to_26(step)

# ---------------------------------------------------------------------------------------------- 22
step("Air Speed Without an Anemometer", """
<p>We didn't have an anemometer or a Pitot tube, so the air speed had to come from the tunnel's own sensors. We used two methods and kept a third as a rough cross-check.</p>
<p><b>Two reference bodies.</b> The cube (drag coefficient <i>C</i><sub>D</sub> = 1.05 face-on, from Hoerner) and the sphere (<i>C</i><sub>D</sub> ≈ 0.40 at these Reynolds numbers, from White) have the same frontal area, <i>A</i> = 144 mm², and sit on the same sting. At the same fan speed their drags are</p>
<p><i>F</i><sub>cube</sub> = <i>C</i><sub>D,cube</sub> <i>q A</i> + <i>F</i><sub>sting</sub> and <i>F</i><sub>sphere</sub> = <i>C</i><sub>D,sphere</sub> <i>q A</i> + <i>F</i><sub>sting</sub>,</p>
<p>where <i>q</i> = ½<i>ρv</i>² is the dynamic pressure. Subtracting one from the other removes the unknown drag of the sting:</p>
<p><i>q</i> = (<i>F</i><sub>cube</sub> − <i>F</i><sub>sphere</sub>) / ((<i>C</i><sub>D,cube</sub> − <i>C</i><sub>D,sphere</sub>) <i>A</i>) = (3.96 mN − 1.91 mN) / (0.65 × 144 mm²) = 21.8 Pa</p>
<p><i>v</i> = √(2<i>q</i> / <i>ρ</i>) = 6.10 m/s, using <i>ρ</i> = 1.172 kg/m³ from BMP180 no. 1.</p>
<p>The same two equations put the sting's own share at 0.65 mN, and when we measured the sting alone we got 0.60 mN. The two bodies act as known standards.</p>
<p><b>Fan speed.</b> By the fan laws the air speed is proportional to the fan speed, so once you know it at full speed you know it everywhere: <i>v</i> = <i>c n</i>, where <i>n</i> is the fan speed and <i>c</i> = 6.10 m/s / 3037 rpm = 2.01 × 10<sup>−3</sup> (m/s)/rpm. The tach is very steady, (3037 ± 1) rpm over 15 min, so this is the air speed we use at lower supply voltages. The LCD in our firmware still uses 6.5 m/s at 3037 rpm from our first analysis on the bench; change V_PER_RPM to 6.1f / 3037.0f if you want the final value.</p>
<p><b>The pressure pair.</b> The original plan was to take the air speed from the pressure difference between BMP180 no. 1 in the settling chamber and no. 2 on the balance box, which connects to the test section through the floor hole: <i>v</i> = √(2Δ<i>p</i> / (<i>ρ K</i><sub>p</sub>)), with <i>K</i><sub>p</sub> = 1.04 from our loss model. In practice our box leaked to the room through its cable hole. The pressure step at each fan switch was only (8.6 ± 3.6) Pa, about 0.39 of the dynamic pressure in our final analysis (0.37 in the first bench analysis, which is what the firmware uses) and very scattered, so we treat this reading as a rough check only. If you seal your box better than we did, it should become a proper second method.</p>
""", images=[("S22_01_body_comparison.png", "Drag at full fan; every dot is one fan switch"),
             ("S22_02_airspeed_methods.png", "Full-fan air speed estimates: our two drag-based methods, the pressure-pair reading of 16 November (before we found the box leak), the CFD and the loss model")])

# ---------------------------------------------------------------------------------------------- 28, 29
steps_28_to_29(step)

# ---------------------------------------------------------------------------------------------- 30, 31
from content_closing import closing_steps  # noqa: E402
closing_steps(step)

# ---------------------------------------------------------------------------------------------- 26
step("Uses, References and Credits", """
<p><b>What it is good for</b></p>
<ul>
<li>Teaching fluid mechanics with real data: drag growing with the square of speed, a cube against a sphere, drag coefficients and Reynolds numbers. The clear test section also works for smoke or tuft visualisation.</li>
<li>Teaching instrumentation: a strain-gauge bridge with a 24-bit ADC, pressure sensors on two I²C buses, a thermistor divider, a tach input and an accelerometer, each with its own problem to solve (level shifting, pull-ups, filtering, address clashes, zero drift).</li>
<li>Testing small shapes up to about 15 mm across, such as printed car or drone sections, sensor housings, fins or textured spheres.</li>
<li>Checking small airflow sensors (a hot-wire probe, a vane anemometer, a low-range differential pressure sensor) through the Ø12 mm lid port between 4 m/s and 6 m/s, using the fan-speed air speed as the reference.</li>
</ul>
<p><b>References</b></p>
<ul>
<li>D. Baydono and S. Sleiman, <i>Portable wind tunnel design: How to design a portable wind tunnel</i>, degree project, KTH Royal Institute of Technology, Stockholm, 2024. <a href="https://kth.diva-portal.org/smash/record.jsf?pid=diva2:1880442">kth.diva-portal.org</a></li>
<li>J. H. Bell and R. D. Mehta, <i>Design and calibration of the mixing layer wind tunnel</i>, JIAA TR-89, Stanford University / NASA, 1989. <a href="https://ntrs.nasa.gov/api/citations/19890017495/downloads/19890017495.pdf">ntrs.nasa.gov</a></li>
<li>J. B. Barlow, W. H. Rae and A. Pope, <i>Low-Speed Wind Tunnel Testing</i>, 3rd ed., Wiley, 1999.</li>
<li>R. D. Mehta and P. Bradshaw, "Design rules for small low speed wind tunnels", <i>The Aeronautical Journal</i>, vol. 83, no. 827, pp. 443–449, 1979.</li>
<li>I. E. Idelchik, <i>Handbook of Hydraulic Resistance</i>, 3rd ed., Begell House, 1996.</li>
<li>S. F. Hoerner, <i>Fluid-Dynamic Drag</i>, published by the author, 1965.</li>
<li>F. M. White, <i>Fluid Mechanics</i>, 7th ed., McGraw-Hill, 2011.</li>
<li>ARCTIC, P12 Pro specification sheet and mounting pattern. <a href="https://www.arctic.de/en/P12-Pro/ACFAN00305A">arctic.de</a>, <a href="https://support.arctic.de/p12-pro">support.arctic.de/p12-pro</a></li>
<li>Data sheets: Bosch Sensortec BMP180, Avia Semiconductor HX711, Espressif ESP32, InvenSense MPU-6000/6050, Texas Instruments PCF8574. SparkFun's HX711 hookup guide for the load-cell wire colours: <a href="https://learn.sparkfun.com/tutorials/load-cell-amplifier-hx711-breakout-hookup-guide">learn.sparkfun.com</a></li>
</ul>
<p><b>Projects that helped us</b></p>
<ul>
<li><a href="https://www.instructables.com/How-to-Build-an-Accurate-Wind-Tunnel-Connected-to-/">How to Build an Accurate Wind Tunnel Connected to the Cloud</a> by Reuben and Parineet, which measures lift with a load cell and a Pitot tube. Their last step mentions drag measurement as something they wanted to add, and that is what this tunnel focuses on.</li>
<li><a href="https://www.instructables.com/3D-Printed-Wind-Tunnel-With-Live-Force-Data/">3D Printed Wind Tunnel With Live Force Data</a></li>
<li><a href="https://www.instructables.com/A-Force-Balance-to-Measure-Lift-and-Drag-in-Small-/">A Force Balance to Measure Lift and Drag in Small Wind Tunnels</a></li>
<li><a href="https://www.instructables.com/DIY-Wind-Tunnel-3/">DIY Wind Tunnel</a></li>
<li><a href="https://github.com/JEJUM-TECH/Open-Source-Wind-Tunnel-Kit">JEJUM-TECH Open-Source Wind Tunnel Kit</a> on GitHub</li>
</ul>
<p><b>About me</b></p>
<p>I'm Naman Kumar Sinha, an engineering student at Ahmedabad University. This Instructable comes from our ENR206 course project; the laser cutting and 3D printing were done in the university's Tinkering Lab.</p>
<ul>
<li>LinkedIn: <a href="https://www.linkedin.com/in/notnamansinha">linkedin.com/in/notnamansinha</a></li>
<li>GitHub: <a href="https://github.com/notnamansinha">github.com/notnamansinha</a></li>
<li>Email: notnamansinha@gmail.com</li>
</ul>
<p><b>Licence</b></p>
<p>This Instructable, its photos and drawings, and the design files (DXF, STL, 3MF, STEP, Fusion 360 and KiCad) are open source, shared under the Creative Commons Attribution-ShareAlike 4.0 licence (CC BY-SA 4.0). You may copy, adapt, share and build on them for any purpose, as long as you credit the source and share your changes under the same licence. The firmware and Python scripts are under the MIT licence, so you can reuse the code freely. The KTH thesis, the books and the data sheets cited above belong to their authors.</p>
<p>If you have questions, ask in the comments and I'll do my best to answer. And if you build one, please share a photo with "I Made It"!</p>
""", photos=[],
     confirm=["When you publish, pick Attribution-ShareAlike (CC BY-SA) in the Instructables licence menu so it matches the text."])

# ---------------------------------------------------------------------------------------------- navigation
# Instructables gives steps no anchors, so the contents list uses text-fragment links (#:~:text=...) that scroll the
# browser to the step heading. Every step with two or more pictures also gets a numbered list of them; the same
# numbers are printed on the picture cards (make_cards.py).
import urllib.parse  # noqa: E402

PAGE_URL = "https://www.instructables.com/Desktop-Wind-Tunnel-With-a-Millinewton-Drag-Balanc/"


def _jump(text, suffix=None):
    def q(t):
        return urllib.parse.quote(t, safe="").replace("-", "%2D")
    return PAGE_URL + "#:~:text=" + q(text) + ((",-" + q(suffix)) if suffix else "")


_GROUPS = [("Design and simulations", range(1, 9)), ("Files", [9]), ("Build", range(10, 22)),
           ("Electronics and code", range(22, 26)), ("Calibration and testing", range(26, 30)),
           ("Limits, improvements and credits", range(30, 33))]
_toc = ['<p><b>Contents.</b> Click a step to jump straight to it. Only want to build one? Read Step 1, then go straight to Step 9: Steps 2 to 8 explain how we designed it, and you don\'t need to run any of the simulations.</p>', "<ul>",
        '<li><b>Before you start:</b> <a href="%s">Supplies</a></li>' % _jump("Supplies", "Prices are")]
for _name, _nums in _GROUPS:
    _links = ['<a href="%s">%d %s</a>' % (_jump("Step %d: %s" % (n, STEPS[n - 1]["title"])), n, STEPS[n - 1]["title"])
              for n in _nums]
    _toc.append("<li><b>%s:</b> %s</li>" % (_name, " · ".join(_links)))
_toc.append("</ul>")
INTRO["body"] = INTRO["body"].replace("<!--TOC-->", "\n".join(_toc))

for _s in STEPS:
    if len(_s["images"]) >= 2:
        _items = "; ".join("%d %s" % (k + 1, cap) for k, (_f, cap) in enumerate(_s["images"]))
        _s["body"] = "\n<p><i>Pictures (tap one to enlarge): %s.</i></p>%s" % (_items, _s["body"])
