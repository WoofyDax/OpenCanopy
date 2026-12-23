# Test cases

[Back to version 5](../README.md)

30 cases. 4 have passed, all of them checks that run on a computer. One is partly done. The rest need hardware and have **not been run**.

Write results in [test_results.csv](test_results.csv).

### TC-01: CAD fit, view and lock check

- **Covers:** R-01, R-02, R-21, R-27
- **You need:** PC
- **Do:** Run cad/v5_build.py
- **Passes if:** No overlaps, under 2 % of any lens's rays blocked, bay locks and releases, prints fit the bed
- **Status:** PASS (computer). 101 bodies, 0 overlaps, 2 of 6,355 view rays touched, see cad/fit_report.txt

### TC-02: Circuit board checks

- **Covers:** R-27, R-31
- **You need:** PC
- **Do:** KiCad electrical and design rule checks; compare firmware pins with the board net list
- **Passes if:** 0 errors, 0 unconnected, all pins match
- **Status:** PASS (computer). 0 electrical errors, 0 layout errors, 0 unconnected, 25 of 25 pins match

### TC-03: Firmware logic and ribbon tests

- **Covers:** R-09, R-13
- **You need:** PC
- **Do:** Run code/test/run_tests.py
- **Passes if:** All checks pass; 60 pictures arrive intact over a wire with errors; test video decodes
- **Status:** PASS (computer). 652 of 652 checks, 60 of 60 pictures, 8 of 8 video frames

### TC-04: Governor and stitching simulation

- **Covers:** R-04, R-06, R-09
- **You need:** PC
- **Do:** 4,000 random scenes; six simulated cameras built crooked, then calibrated
- **Passes if:** At least 80 % accepted from 1 to 4 m; at least 95 % of far and empty scenes rejected; seams within 0.5 degrees
- **Status:** PASS (computer). 96 % accepted from 1 to 4 m, 99.6 % of far and 99.8 % of empty scenes rejected; seams 8.5 degrees off as built, 0.16 degrees after calibration (worst of 6)

### TC-05: One board on the desk

- **Covers:** R-27, R-28
- **You need:** 1 camera board, USB cable
- **Do:** Compile; flash a bare board; watch the serial log
- **Passes if:** Compiles without errors; boot line printed; missing parts reported, no crash loop in 10 min
- **Status:** PARTLY RUN. Compiles: 502 kB, 57 % of RAM. Never run on a board

### TC-06: Fit coupons, then weigh

- **Covers:** R-22, R-27
- **You need:** 4 coupon prints, real parts, scale
- **Do:** Print coupons; fit a camera, pane, motion sensor, board and screw; weigh the finished unit
- **Passes if:** Parts drop in by hand with under 0.6 mm play; 1.0 kg or less
- **Status:** NOT RUN

### TC-07: One camera on the bench

- **Covers:** R-03
- **You need:** 1 camera, 1 board
- **Do:** Take 20 photos at 2048 x 1536; point a TV remote at the lens; measure the real width of view against a wall
- **Passes if:** 20 good files; the remote's infrared light visible; at least 103 degrees wide
- **Status:** NOT RUN

### TC-08: Lamp board

- **Covers:** R-10, R-11
- **You need:** Bench supply, meter, thermometer
- **Do:** Run at 3.3 V for 60 s in dark then in light; record current and temperature
- **Passes if:** At most 0.9 A and 70 C; off in daylight
- **Status:** NOT RUN

### TC-09: Motion sensor range and angle

- **Covers:** R-05
- **You need:** 1 AM312, tape, protractor
- **Do:** Walk past at 1 to 6 m and every 15 degrees; repeat with a 38 C water bottle; repeat in a 32 C room
- **Passes if:** Person at 4 m, bottle at 2 m, at least 80 degrees wide
- **Status:** NOT RUN

### TC-10: Node board

- **Covers:** R-27
- **You need:** 1 node board, meter
- **Do:** No short from 5 V to ground; lamp stays off while the board starts; 3.3 V regulator output
- **Passes if:** 3.2 to 3.4 V with one lamp lit; lamp dark at start-up
- **Status:** NOT RUN

### TC-11: Five boards on one ribbon

- **Covers:** R-12, R-28
- **You need:** Full electronics on the desk
- **Do:** 500 events by hand; check every file with a JPEG decoder
- **Passes if:** 7,500 of 7,500 files decode; no board drops out
- **Status:** NOT RUN

### TC-12: All-round and up-down view

- **Covers:** R-01, R-02
- **You need:** Marks every 10 degrees on a wall and on the ceiling
- **Do:** One set of photos; list which marks each camera sees
- **Passes if:** Every mark from 40 degrees below level to straight up is seen
- **Status:** NOT RUN

### TC-13: Calibration and seams

- **Covers:** R-01, R-04
- **You need:** The finished camera, outdoors, trees beyond 30 m
- **Do:** Two spots, 4 sets; run tools/calibrate.py and tools/stitch.py; measure a pole at 3 m that crosses each seam
- **Passes if:** Pole broken by less than 0.5 degrees (8 pixels); all marks at 0.3 m seen
- **Status:** NOT RUN

### TC-14: Trigger speed

- **Covers:** R-07, R-08
- **You need:** Phone at 240 frames per second, LED on the sensor line
- **Do:** Film the sensor LED and lamps; 30 triggers by day and by night
- **Passes if:** First photo within 1.2 s in 29 of 30; all five within 0.3 s by day, 2.0 s at night
- **Status:** NOT RUN

### TC-15: Power bank stays awake

- **Covers:** R-18
- **You need:** The exact power bank, USB meter with logging
- **Do:** Leave it in an empty room for 72 h with checks on, no triggers
- **Passes if:** Never switches off
- **Status:** NOT RUN

### TC-16: Range governor with real targets

- **Covers:** R-06, R-09, R-13
- **You need:** Tape measure, 30 cm and 80 cm targets, warm and cold bottle
- **Do:** Move targets at 0.3, 0.5, 1, 2, 3, 4, 5, 6.5 and 8 m, 10 times each, day and night
- **Passes if:** At least 80 % accepted from 1 to 4 m; at least 95 % rejected at 6.5 m and beyond; cold bottle found by the 5-minute check
- **Status:** NOT RUN

### TC-17: Zero-light image quality

- **Covers:** R-10
- **You need:** Windowless room, 30 cm toy animal, printed chart
- **Do:** Photograph at 1, 2, 3, 4 and 5 m through a finished window, straight ahead and 45 degrees to the side
- **Passes if:** 3 of 3 people who have not seen it name the animal at 3 m ahead and 2 m to the side
- **Status:** NOT RUN

### TC-18: Lamp glare

- **Covers:** R-10
- **You need:** Black cloth, dark room
- **Do:** Photograph the cloth with lamps on and off
- **Passes if:** Mean brightness rises by under 10 of 255 levels
- **Status:** NOT RUN

### TC-19: Card safety and space

- **Covers:** R-12, R-15
- **You need:** Spare cards
- **Do:** Pull the battery during writing 20 times; run at the event limit for 1 h
- **Passes if:** Card always readable; at most the file being written is lost; under 0.5 GB per hour
- **Status:** NOT RUN

### TC-20: Power profile

- **Covers:** R-16
- **You need:** USB power meter with logging
- **Do:** Record sleeping, event and check power
- **Passes if:** Asleep at most 0.7 W; energy per event at most 105 J
- **Status:** NOT RUN

### TC-21: Run time

- **Covers:** R-15, R-16, R-17
- **You need:** Full power bank, timer-driven warm target
- **Do:** 25 events per hour from full charge until it stops, three times
- **Passes if:** At least 8 h each time; 12 h is the goal
- **Status:** NOT RUN

### TC-22: Peak current

- **Covers:** R-19
- **You need:** USB meter or scope
- **Do:** Night event plus card write
- **Passes if:** Under 2.4 A; no restart
- **Status:** NOT RUN

### TC-23: Rain

- **Covers:** R-23
- **You need:** Garden sprayer, tissue paper, colour-change desiccant
- **Do:** Dry unit with tissue inside: 30 min spray from all sides, then 12 h rest. Then repeat with electronics
- **Passes if:** Tissue in the camera chamber dry; no fog on any window
- **Status:** NOT RUN

### TC-24: Heat

- **Covers:** R-24
- **You need:** Box at 40 C, lamp or sun
- **Do:** 4 h running with 10 events per hour
- **Passes if:** No restart; inside at most 60 C
- **Status:** NOT RUN

### TC-25: Handling

- **Covers:** R-25
- **You need:** Luggage scale, soft soil
- **Do:** Hang 5 kg from the cord eyes, both ways up; drop the unit 0.5 m three times
- **Passes if:** No crack; still sealed (repeat 10 min of TC-23)
- **Status:** NOT RUN

### TC-26: Field service by a new user

- **Covers:** R-20, R-29
- **You need:** Someone who has never seen it, gloves, field card
- **Do:** Set up, then swap battery and card in dim light
- **Passes if:** Set up in 5 min; swap in 2 min; status light turns green
- **Status:** NOT RUN

### TC-27: Clock

- **Covers:** R-14
- **You need:** Phone clock
- **Do:** Set, remove the battery for 8 h, check after 14 days
- **Passes if:** Within 60 s
- **Status:** NOT RUN

### TC-28: Side-by-side field trial

- **Covers:** R-05, R-06, R-13, R-30
- **You need:** Commercial trap, always-on reference camera
- **Do:** Three nights of 8 h next to a commercial trap, Dallas area
- **Passes if:** Report share of reference events caught by each; at most 20 % empty accepted events
- **Status:** NOT RUN

### TC-29: Three-day humid run

- **Covers:** R-23, R-24
- **You need:** Field site in Texas summer
- **Do:** 72 h with a visit every 8 h
- **Passes if:** No missed interval; no water; no fog
- **Status:** NOT RUN

### TC-30: Break it on purpose

- **Covers:** R-28
- **You need:** Full unit
- **Do:** Unplug one camera, then one whole board; remove the card; force a crash
- **Passes if:** The others keep recording; light shows the fault; back in 30 s
- **Status:** NOT RUN

## Gates

| Gate | Cases |
|---|---|
| 1. Order the rest of the parts | TC-01 to TC-04, then TC-05, TC-07, TC-08, TC-09, TC-15 and TC-17 with one camera, one lamp and the power bank |
| 2. Build the full unit | TC-06, TC-10, TC-11 |
| 3. Leave the bench | TC-12 to TC-14, TC-16, TC-18 to TC-22, TC-27, TC-30 |
| 4. Go outside | TC-23 to TC-26 |
| 5. Go to the rainforest | TC-28, TC-29 |
