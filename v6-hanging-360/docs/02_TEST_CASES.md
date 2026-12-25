# Test cases

[Back to version 6](../README.md)

32 cases. 4 have passed, all of them checks that run on a computer. One is partly done. The rest need hardware and have **not been run**.

Write results in [test_results.csv](test_results.csv).

### TC-01: CAD fit, view and door check

- **Covers:** R-01, R-22, R-28
- **You need:** PC
- **Do:** Run cad/build.py, cad/tolerance.py and cad/printable.py
- **Passes if:** No overlaps; every direction from 1 m outward seen by a lens; drum, battery and door go in and out; every board can be moved into its mount, every screw reached and no solder joint covered; prints fit the bed; at least 99 % of randomly off-size parts still go together
- **Status:** PASS (computer). 130 bodies, 0 overlaps, 15 board mounts reachable, 200,000 directions tried at five distances (cad/fit_report.txt); 200,000 cameras with random part sizes and 40 with crooked lenses (cad/tolerance_report.txt)

### TC-02: Wiring checks

- **Covers:** R-28, R-32
- **You need:** PC
- **Do:** Run pcb/run_board.sh, pcb/export_fab.sh, wiring/hub.py, wiring/harness.py and code/test/check_pins.py
- **Passes if:** KiCad finds no error on the hub board and it matches its schematic; every part matches the pads of the part number on order; every wire long enough, all pins match
- **Status:** PASS (computer). 0 errors, 0 unconnected pins, 45 of 45 parts match; at most 0.04 V lost in the copper; 25 of 25 pins and 6 of 6 directions match

### TC-03: Firmware logic and picture transfer

- **Covers:** R-09, R-14
- **You need:** PC
- **Do:** Run code/test/run_tests.py
- **Passes if:** All checks pass; 60 pictures arrive intact over a wire with errors; test video decodes
- **Status:** PASS (computer). 16,305 of 16,305 checks, 60 of 60 pictures, 8 of 8 video frames

### TC-04: Governor, sway and stitching simulation

- **Covers:** R-04, R-06, R-09, R-10
- **You need:** PC
- **Do:** 4,000 random scenes, half of them in wind; six simulated cameras built crooked, then calibrated; a 3D forest seen through the tube
- **Passes if:** At least 80 % accepted from 1 to 4 m; at least 95 % of far and empty scenes rejected; seams within 0.5 degrees
- **Status:** PASS (computer). 90 % accepted from 1 to 4 m, 100 % of far and 100 % of empty scenes rejected; with wind 100 % of empty scenes still rejected (5 % without the correction); seams 8.8 degrees off as built, 0.23 after calibration (worst of 6)

### TC-05: Six virtual boards, then one real one

- **Covers:** R-28, R-29
- **You need:** PC; 1 camera board, USB cable
- **Do:** Run the real program on six simulated boards (code/test/sim); then flash a bare board and watch the serial log
- **Passes if:** All scenarios pass; boot line printed; missing parts reported, no crash loop in 10 min
- **Status:** PARTLY RUN. 60 of 60 simulator checks pass; compiles, 526 kB. Never run on a board

### TC-06: Fit coupons, then weigh

- **Covers:** R-23, R-28
- **You need:** 5 coupon prints, real parts, scale
- **Do:** Pull the lens cup and the light sensor off one lamp and measure it; print coupons; fit the tube, a camera, lamp, motion sensor, board and the door; weigh the finished unit
- **Passes if:** Parts go in by hand with under 0.6 mm play; 1.0 kg or less
- **Status:** NOT RUN

### TC-07: One camera on the bench

- **Covers:** R-02, R-03
- **You need:** 1 camera, 1 board
- **Do:** Take 20 photos; point a TV remote at the lens; hold the camera with its ribbon pointing down and see whether the photo is upright; measure the real width of view against a wall
- **Passes if:** 20 good files, sharp at 1 and at 3 m; the remote's infrared light visible; upright, or camera_flip=1 set; at least 116 degrees wide (between 104 and 116 a small gap may remain)
- **Status:** NOT RUN

### TC-08: Lamp board

- **Covers:** R-11, R-12
- **You need:** Bench supply, meter, thermometer
- **Do:** Light sensor removed: run at 3.3 V for 60 s in dark, then in light; record current and temperature
- **Passes if:** At most 0.9 A and 70 C; it lights both times
- **Status:** NOT RUN

### TC-09: Motion sensor range and angle

- **Covers:** R-05
- **You need:** 1 AM312, tape, protractor
- **Do:** Walk past at 1 to 6 m and every 15 degrees; repeat with a 38 C water bottle; repeat in a 32 C room
- **Passes if:** Person at 4 m, bottle at 2 m, at least 80 degrees wide
- **Status:** NOT RUN

### TC-10: Hub board

- **Covers:** R-28
- **You need:** The hub board as delivered, bench supply, meter, one lamp
- **Do:** Before anything is plugged in: no short from 5 V to ground; supply at 5 V, limited to 0.2 A: 3.3 V on every lamp plug; then limited to 1.5 A: one lamp, switched on by joining pin 47 of its board plug to 3.3 V
- **Passes if:** 3.2 to 3.4 V without and with a lamp lit; lamps dark while pin 47 is open
- **Status:** NOT RUN

### TC-11: Six boards on the desk

- **Covers:** R-13, R-29
- **You need:** Full electronics on the desk
- **Do:** 500 events by hand; check every file with a JPEG decoder
- **Passes if:** 9,000 of 9,000 files decode; no board drops out
- **Status:** NOT RUN

### TC-12: Every direction

- **Covers:** R-01, R-02
- **You need:** Marks every 10 degrees on walls, floor and ceiling
- **Do:** One set of photos; list which marks each camera sees
- **Passes if:** Every mark is seen
- **Status:** NOT RUN

### TC-13: Calibration and seams

- **Covers:** R-01, R-04
- **You need:** The finished camera, outdoors, trees beyond 30 m
- **Do:** Two spots, 4 sets; run tools/calibrate.py and tools/stitch.py; measure a pole at 3 m that crosses each seam
- **Passes if:** Pole broken by less than 0.5 degrees (6 pixels); all marks at 0.5 m seen
- **Status:** NOT RUN

### TC-14: Trigger speed

- **Covers:** R-07, R-08
- **You need:** Phone at 240 frames per second, LED on the sensor line
- **Do:** Film the sensor LED and lamps; 30 triggers by day and by night
- **Passes if:** First photo within 1.2 s in 29 of 30; all six within 0.3 s by day, 2.0 s at night
- **Status:** NOT RUN

### TC-15: Power bank stays awake

- **Covers:** R-19
- **You need:** The exact power bank, USB meter with logging
- **Do:** Leave it in an empty room for 72 h with checks on, no triggers
- **Passes if:** Never switches off
- **Status:** NOT RUN

### TC-16: Range governor with real targets

- **Covers:** R-06, R-09, R-14
- **You need:** Tape measure, 30 cm and 80 cm targets, warm and cold bottle
- **Do:** Move targets at 0.3, 0.5, 1, 2, 3, 4, 5, 6.5 and 8 m, 10 times each, day and night
- **Passes if:** At least 80 % accepted from 1 to 4 m; at least 95 % rejected at 6.5 m and beyond; cold bottle found by the 5-minute check
- **Status:** NOT RUN

### TC-17: Zero-light image quality

- **Covers:** R-11
- **You need:** Windowless room, 30 cm toy animal, printed chart
- **Do:** Photograph at 1, 2, 3, 4 and 5 m through the finished tube, straight ahead and 45 degrees to the side
- **Passes if:** 3 of 3 people who have not seen it name the animal at 3 m ahead and 2 m to the side
- **Status:** NOT RUN

### TC-18: Lamp glare in the tube

- **Covers:** R-11
- **You need:** Black cloth, dark room
- **Do:** Photograph the cloth with lamps on and off
- **Passes if:** Mean brightness rises by under 10 of 255 levels
- **Status:** NOT RUN

### TC-19: Card safety and space

- **Covers:** R-13, R-16
- **You need:** Spare cards
- **Do:** Pull the battery during writing 20 times; swap the card 5 times with the power on, and once switch on without a card and put it in later; run at the event limit for 1 h
- **Passes if:** Card always readable; at most the file being written is lost; the new card is found by itself within 20 s; under 0.5 GB per hour
- **Status:** NOT RUN

### TC-20: Power profile

- **Covers:** R-17
- **You need:** USB power meter with logging
- **Do:** Record sleeping, event and check power
- **Passes if:** On average at most 0.9 W with no events; at most 60 J per event
- **Status:** NOT RUN

### TC-21: Run time

- **Covers:** R-16, R-17, R-18
- **You need:** Full power bank, timer-driven warm target
- **Do:** 25 events per hour from full charge until it stops, three times
- **Passes if:** At least 8 h each time; 12 h is the goal
- **Status:** NOT RUN

### TC-22: Peak current

- **Covers:** R-20
- **You need:** USB meter or scope
- **Do:** Night event plus card write; measure the 5 V at the hub at the same time
- **Passes if:** Under 2.4 A; 4.2 V or more at the hub; no restart
- **Status:** NOT RUN

### TC-23: Rain

- **Covers:** R-24
- **You need:** Garden sprayer, tissue paper, colour-change desiccant
- **Do:** Dry unit with tissue inside: 30 min spray from all sides, then 12 h rest. Then repeat with electronics
- **Passes if:** Tissue in the camera chamber dry; no fog on tube or panes
- **Status:** NOT RUN

### TC-24: Heat

- **Covers:** R-25
- **You need:** Box at 40 C, lamp or sun
- **Do:** 4 h running with 10 events per hour
- **Passes if:** No restart; inside at most 60 C
- **Status:** NOT RUN

### TC-25: Hanging and handling

- **Covers:** R-26
- **You need:** Luggage scale, branch, soft soil
- **Do:** Pull 5 kg on the cords for 10 min; leave it hanging for 72 h; drop the unit 0.5 m three times
- **Passes if:** No crack, no slipped knot, caps have not moved; still sealed (repeat 10 min of TC-23)
- **Status:** NOT RUN

### TC-26: Field service by a new user

- **Covers:** R-21, R-30
- **You need:** Someone who has never seen it, gloves, field card
- **Do:** Hang it up, then swap battery and card in dim light
- **Passes if:** Set up in 5 min; swap in 2 min; status light turns green
- **Status:** NOT RUN

### TC-27: Clock

- **Covers:** R-15
- **You need:** Phone clock
- **Do:** Set, remove the battery for 8 h, check after 14 days
- **Passes if:** Within 60 s
- **Status:** NOT RUN

### TC-28: Side-by-side field trial

- **Covers:** R-05, R-06, R-14, R-31
- **You need:** Commercial trap, always-on reference camera
- **Do:** Three nights of 8 h next to a commercial trap, Dallas area
- **Passes if:** Report share of reference events caught by each; at most 20 % empty accepted events
- **Status:** NOT RUN

### TC-29: Three-day humid run

- **Covers:** R-24, R-25
- **You need:** Field site in Texas summer
- **Do:** 72 h with a visit every 8 h
- **Passes if:** No missed interval; no water; no fog
- **Status:** NOT RUN

### TC-30: Break it on purpose

- **Covers:** R-29
- **You need:** Full unit
- **Do:** Unplug one camera, then one whole board; remove the card; force a crash
- **Passes if:** The others keep recording; light shows the fault; back in 30 s
- **Status:** NOT RUN

### TC-31: Tilt sensor

- **Covers:** R-09
- **You need:** Phone with a level app
- **Do:** Hang it still with setlevel.txt on the card; then tip it 10 degrees towards each camera in turn
- **Passes if:** log.csv agrees with the phone within 2 degrees, and names the right side
- **Status:** NOT RUN

### TC-32: Wind

- **Covers:** R-10
- **You need:** Fan or gusty day, tape measure
- **Do:** Hang it on 1 m of cord; 100 triggers with nothing there while it sways; then 40 with a target at 2 m. Repeat with steady=0
- **Passes if:** At most 10 % of empty triggers kept; at least 70 % of targets kept; sway_deg in the log follows a phone video within 2 degrees
- **Status:** NOT RUN

## Gates

| Gate | Cases |
|---|---|
| 1. Order the rest of the parts | TC-01 to TC-04, then TC-05, TC-07, TC-08, TC-09, TC-15 and TC-17 with one camera, one lamp and the power bank |
| 2. Build the full unit | TC-06, TC-10, TC-11 |
| 3. Leave the bench | TC-12 to TC-14, TC-16, TC-18 to TC-22, TC-27, TC-30, TC-31 |
| 4. Go outside | TC-23 to TC-26, TC-32 |
| 5. Go to the rainforest | TC-28, TC-29 |
