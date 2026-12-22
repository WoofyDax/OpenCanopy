# Test cases

[Back to version 4](../README.md)

30 cases. 4 have passed, all of them checks that run on a computer. One is partly done. The rest need hardware and have **not been run**.

Write results in [test_results.csv](test_results.csv).

### TC-01: CAD fit, view and lock check

- **Covers:** R-01, R-02, R-18, R-23
- **You need:** PC
- **Do:** Run cad/v4_build.py
- **Passes if:** No overlaps, no part inside any view cone, both locks hold and release, prints fit the bed
- **Status:** PASS (computer). 65 bodies, 0 overlaps, 0 blocked views, see cad/fit_report.txt

### TC-02: Circuit board checks

- **Covers:** R-23, R-27
- **You need:** PC
- **Do:** KiCad electrical and design rule checks; compare firmware pins with the board net list
- **Passes if:** 0 errors, 0 unconnected, all pins match
- **Status:** PASS (computer). 0 ERC errors, 0 DRC errors, 0 unconnected, 27 of 27 pins match

### TC-03: Firmware logic tests

- **Covers:** R-07, R-11
- **You need:** PC
- **Do:** Run code/test/run_tests.py
- **Passes if:** All checks pass; test video opens and decodes
- **Status:** PASS (computer). 288 of 288 checks, 8 of 8 video frames

### TC-04: Governor simulation

- **Covers:** R-07
- **You need:** PC
- **Do:** 4,000 random scenes, half of them infrared night
- **Passes if:** At least 80 % accepted from 1 to 4 m; at least 95 % of far and empty scenes rejected
- **Status:** PASS (computer). See governor chart: day 96-100 %, night 86-100 % from 1 to 4 m; 99 % of far and empty scenes rejected

### TC-05: Build and first boot

- **Covers:** R-24, R-27
- **You need:** DevKit, USB cable
- **Do:** Compile; flash a bare DevKit; watch the serial log
- **Passes if:** Compiles without errors; boot line printed; missing parts reported, no crash loop in 10 min
- **Status:** PARTLY RUN. Compiles: 449 kB, 25 % of RAM. Never run on a board

### TC-06: Fit coupons, then weigh

- **Covers:** R-19, R-23
- **You need:** 4 coupon prints, real parts, scale
- **Do:** Print coupons; fit a camera, PIR, O-ring and post; weigh the finished unit
- **Passes if:** Parts drop in by hand with under 0.6 mm play; 1.2 kg or less
- **Status:** NOT RUN

### TC-07: One camera on the bench

- **Covers:** R-03
- **You need:** 1 camera, DevKit
- **Do:** Check pin order with a meter; take 20 photos; point a TV remote at the lens
- **Passes if:** 20 good 2048 x 1536 files; remote's infrared LED visible
- **Status:** NOT RUN

### TC-08: Lamp board characterisation

- **Covers:** R-08, R-09
- **You need:** Bench supply, meter, thermometer, lux meter
- **Do:** Run at 3.3 V for 60 s in dark then in light; record current and temperature
- **Passes if:** At most 0.9 A and 70 C; off in daylight; estimate of intensity under 4 W/sr
- **Status:** NOT RUN

### TC-09: Motion sensor range and angle

- **Covers:** R-04
- **You need:** 1 PIR, tape, protractor
- **Do:** Walk past at 1 to 8 m and every 15 degrees; repeat with a 38 C water bottle; repeat in a 32 C room
- **Passes if:** Person at 5 m, bottle at 3 m, at least 80 degrees wide; output 3.0 to 3.4 V
- **Status:** NOT RUN

### TC-10: Power board

- **Covers:** R-17
- **You need:** Carrier board, electronic load or resistors, scope
- **Do:** Check camera supply is off during reset; pulse 2.3 A for 0.5 s
- **Passes if:** Stays off at reset; 3.14 to 3.47 V during the pulse
- **Status:** NOT RUN

### TC-11: Six cameras on two buses

- **Covers:** R-06, R-24
- **You need:** Full electronics on the bench
- **Do:** 500 full sweeps; check every file with a JPEG decoder
- **Passes if:** 3,000 of 3,000 files decode; no time-outs
- **Status:** NOT RUN

### TC-12: All-round view

- **Covers:** R-01, R-02
- **You need:** Marks every 10 degrees on a 1 m circle
- **Do:** One sweep; list which marks each camera sees
- **Passes if:** All 36 marks seen; each seam overlaps by 8 degrees or more
- **Status:** NOT RUN

### TC-13: Close seams

- **Covers:** R-01
- **You need:** Marks on a 0.3 m circle
- **Do:** As TC-12 at 0.3 m from the axis
- **Passes if:** All marks seen
- **Status:** NOT RUN

### TC-14: Trigger speed

- **Covers:** R-05, R-06
- **You need:** Phone at 240 frames per second, LED on the sensor line
- **Do:** Film the sensor LED and lamps; 30 triggers
- **Passes if:** First lamp flash within 1.0 s in 29 of 30; last within 2.0 s
- **Status:** NOT RUN

### TC-15: Long-run mode

- **Covers:** R-15
- **You need:** USB power meter
- **Do:** Set long_run=1; 20 triggers
- **Passes if:** Wakes and records 20 of 20; first photo within 4 s; idle under 0.4 W
- **Status:** NOT RUN

### TC-16: Range governor with real targets

- **Covers:** R-07, R-11
- **You need:** Tape measure, 30 cm and 80 cm targets, warm bottle
- **Do:** Move targets at 0.3, 0.6, 1, 2, 3, 4, 5, 6.5 and 8 m, 10 times each, day and night
- **Passes if:** At least 80 % accepted from 1 to 4 m; at least 95 % rejected at 6.5 m and beyond; distance within 25 %
- **Status:** NOT RUN

### TC-17: Zero-light image quality

- **Covers:** R-08
- **You need:** Windowless room, 30 cm toy animal, printed chart
- **Do:** Photograph at 1, 2, 3, 4 and 5 m through the finished tube
- **Passes if:** 3 of 3 people who have not seen it name the animal at 3 m
- **Status:** NOT RUN

### TC-18: Lamp glare from the tube

- **Covers:** R-08
- **You need:** Black cloth, dark room
- **Do:** Photograph the cloth with lamps on and off
- **Passes if:** Mean brightness rises by under 10 of 255 levels
- **Status:** NOT RUN

### TC-19: Card safety and space

- **Covers:** R-10, R-13
- **You need:** Spare cards
- **Do:** Pull the battery during writing 20 times; run at the event limit for 1 h
- **Passes if:** Card always readable; at most the file being written is lost; under 1 GB per hour
- **Status:** NOT RUN

### TC-20: Power profile

- **Covers:** R-14
- **You need:** USB power meter with logging
- **Do:** Record idle, event and long-run power
- **Passes if:** Idle at most 1.6 W; energy per event at most 62 J
- **Status:** NOT RUN

### TC-21: Run time

- **Covers:** R-13, R-14, R-15
- **You need:** Full pack, timer-driven warm target
- **Do:** 10 events per hour from full charge until it stops, three times
- **Passes if:** At least 8 h each time; 12 h is the goal
- **Status:** NOT RUN

### TC-22: Peak current

- **Covers:** R-17
- **You need:** USB meter or scope
- **Do:** Night sweep plus card write
- **Passes if:** Under 3 A; no restart
- **Status:** NOT RUN

### TC-23: Rain

- **Covers:** R-20
- **You need:** Garden sprayer, tissue paper, colour-change desiccant
- **Do:** Dry unit with tissue inside: 30 min spray from all sides, then 12 h rest. Then repeat with electronics
- **Passes if:** Tissue in the optics chamber dry; no fog on the tube
- **Status:** NOT RUN

### TC-24: Heat

- **Covers:** R-21
- **You need:** Box at 40 C, lamp or sun
- **Do:** 4 h running with 10 events per hour
- **Passes if:** No restart; inside at most 60 C
- **Status:** NOT RUN

### TC-25: Handling

- **Covers:** R-22
- **You need:** Luggage scale, soft soil
- **Do:** Pull each post to 400 N in the coupon; drop the unit 0.5 m three times
- **Passes if:** No crack; still sealed (repeat 10 min of TC-23)
- **Status:** NOT RUN

### TC-26: Field service by a new user

- **Covers:** R-16, R-25
- **You need:** Someone who has never seen it, gloves, field card
- **Do:** Set up, then swap battery and card in dim light
- **Passes if:** Set up in 5 min; swap in 2 min; status light turns green
- **Status:** NOT RUN

### TC-27: Clock

- **Covers:** R-12
- **You need:** Phone clock
- **Do:** Set, remove the battery for 8 h, check after 14 days
- **Passes if:** Within 60 s
- **Status:** NOT RUN

### TC-28: Side-by-side field trial

- **Covers:** R-04, R-11, R-26
- **You need:** Commercial trap, always-on reference camera
- **Do:** Three nights of 8 h next to a commercial trap, Dallas area
- **Passes if:** Report share of reference events caught by each; at most 20 % empty accepted events
- **Status:** NOT RUN

### TC-29: Three-day humid run

- **Covers:** R-20, R-21
- **You need:** Field site in Texas summer
- **Do:** 72 h with a visit every 8 h
- **Passes if:** No missed interval; no water; no fog
- **Status:** NOT RUN

### TC-30: Break it on purpose

- **Covers:** R-24
- **You need:** Full unit
- **Do:** Unplug one camera; remove the card; force a crash
- **Passes if:** The other five keep recording; light shows the fault; back in 30 s
- **Status:** NOT RUN

## Gates

| Gate | Cases |
|---|---|
| 1. Order the rest of the parts | TC-01 to TC-04, then TC-07, TC-08, TC-09 and TC-17 with one camera and one lamp |
| 2. Build the full unit | TC-05, TC-06, TC-10, TC-11 |
| 3. Leave the bench | TC-12 to TC-16, TC-18 to TC-22, TC-27, TC-30 |
| 4. Go outside | TC-23 to TC-26 |
| 5. Go to the rainforest | TC-28, TC-29 |
