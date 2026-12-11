# Version 3: compact 360° camera

[← back to the main page](../README.md)

Three wide-angle cameras inside a clear acrylic tube, with the Pi, the battery and the PIR sensors all in the same body. About 89 mm across and 180 mm tall.

<img src="images/step8.png" width="450">

**Not built yet.** The fit has only been checked in CAD. It is also not proven waterproof.

## What's in this folder

| Folder / file | What |
|---|---|
| [`stl/`](stl/) | print files, already turned the right way up |
| [`cad/`](cad/) | OpenSCAD source (`opencanopy_rev6.scad`; sizes come from `rev6_params.py`) |
| [`pcb/`](pcb/) | the two circuit boards (KiCad, gerbers, BOM, placement files) |
| [`code/pi/`](code/pi/) | recording script for the Raspberry Pi |
| [`code/mcu/`](code/mcu/) | firmware for the low-power chip on the trigger board |
| [`parts_list.csv`](parts_list.csv) | everything to buy |

## Print

| File | How it goes on the bed |
|---|---|
| `0_camera_hole_gauge.stl` | **print this first**, check it against a bare camera |
| `1_base_unit.stl` | upright, supports only in the vent recess |
| `2_camera_hub.stl` | big round plate down |
| `3_top_cap.stl` | closed end down, small supports in the three window recesses |

PLA for a test fit, black ASA for outdoors. 0.2 mm layers, 3-4 walls.

**Before printing everything:** take the IR LED boards off the cameras (4 small nuts and screws), then measure from the back of the camera board to the front of the lens. It needs to be **26.4 mm or less**.

## Main things to buy

- [Clear tube, 3-1/2" OD × 3-1/4" ID, cut to 6"](https://www.onlinemetals.com/en/buy/3-1-2-inch-od-x-3-1-4-inch-id-x-1-8-inch-wall-acrylic-round-tube-clear/pid/mp-00063189)
- [Arducam 4-camera adapter (B012001)](https://www.arducam.com/product/multi-camera-v2-1-adapter-raspberry-pi/)
- [2 × O-ring, 82 mm inside × 3 mm](https://crconline.com/itemdetail/MOR-82X3)
- [Gore vent PMF100320](https://uk.rs-online.com/web/p/enclosure-ventilation/2821505)
- 3 × AM312 mini PIR (this version uses the small ones, not the HC-SR501)
- [M3 threaded rod](https://www.zoro.com/zoro-select-fully-threaded-rod-m3-05mm-1-m-stainless-steel-18-8-plain-finish-m510700301000/i/G9463072/) cut into 3 × ~179 mm

The full list, including screws, is in [`parts_list.csv`](parts_list.csv).

## Assembly

The short version: the camera part does **not** sit on top of the bottom part. It hangs from the lid, and the tube joins the two halves.

### 1. Bottom piece

<img src="images/step1.png" width="400">

Print 1. Push the 1/4-20 threaded insert into the hole underneath and fit the vent.

### 2. Pi and camera adapter

<img src="images/step2.png" width="400">

Screw the Pi onto the four posts (4 × M2.5), USB sockets up. Plug the camera adapter onto it.

### 3. Battery and trigger board

<img src="images/step3.png" width="400">

Trigger board slides into the two edge guides, battery drops into the cradle, reed switch goes into its little post. For a first bench test you can skip all three and just power the Pi over USB-C.

### 4. Cameras onto the hub

<img src="images/step4.png" width="450">

Each camera gets 4 × M2 self-tapping screws. Ribbon connector at the top. Plug the ribbons in now.

### 5. Lid

<img src="images/step5.png" width="400">

PIR boards go into the guides behind the three windows, window discs (1 mm HDPE) are taped into the recesses from outside, and the IR light strip wraps around the ring under the lid. Then feed the wires through the holes in the hub and fix the hub to the lid with 3 × M3×10 screws from underneath.

### 6. O-ring and tube

<img src="images/step6.png" width="400">

Smear a little silicone grease on an O-ring, put it in the groove, then seat the tube on top of it.

### 7. Connect and lower

<img src="images/step7.png" width="400">

Plug the ribbons into the adapter board **before** closing. Use ribbons around 200 mm so you have slack. Second O-ring goes in the lid groove, then lower the lid onto the tube.

### 8. Clamp

<img src="images/step8.png" width="400">

Three threaded rods through the ears, nut and washer on each end. Tighten a bit at a time, going round, so the tube seats evenly.

## Software

On the Pi (Raspberry Pi OS Bookworm):

1. Add the lines in [`code/pi/config_txt_rev5.txt`](code/pi/config_txt_rev5.txt) to `/boot/firmware/config.txt`.
2. Copy `opencanopy_record.py` to `/opt/opencanopy/` and enable [`opencanopy.service`](code/pi/opencanopy.service).
3. `python3 test_record.py` runs the logic tests on any computer.

The script is written to work **with the trigger board**: it asks the board which sensor fired, records with that camera, then shuts the Pi down. Without the board it will not run, so for a bare bench test just use `rpicam-hello --list-cameras` and `rpicam-still --camera 0 -o test.jpg`.

Some files say rev5 or rev6. Those are my internal revision numbers within version 3: the electronics stayed at rev5 when only the case changed to rev6.

The trigger board firmware is in [`code/mcu/`](code/mcu/). It compiles with the ARM GNU toolchain (see the Makefile) and flashes with an ST-LINK. It has never run on real hardware.

## Stuff that went wrong along the way

Worth knowing if you change the design:

- The previous design was far too big (233 mm tall, 6 printed parts). Switching to a smaller tube and merging the bottom cap with the body fixed most of it.
- A collision check showed the Pi's screw posts were 0.2 mm too tall and poked into the board.
- The first export of the bottom piece came out as separate floating bits, because two cuts ended exactly on the same face. Cuts now go 1 mm past.
- The ribbon cables are modelled loosely. Expect to fiddle with the routing by hand.

## Still unverified

Lens length, O-ring size, battery pack size, adapter board height, how well the PIRs see through HDPE, and whether it keeps water out.
