# Version 2: ASM20

[← back to the main page](../README.md) · the newer, better design is [version 3](../v3-compact-360/)

Three IMX219-160 IR-CUT cameras (the same ones as version 3, but keeping their IR "flash" boards on) slide into holders around a printed tube. The electronics go in the middle of the tube.

<img src="images/step2_assembled.png" width="550">

## Files

- [`cad/ASM20_mm.stl`](cad/ASM20_mm.stl) ← **print this one**
- [`cad/ASM20_original_meters.stl`](cad/ASM20_original_meters.stl) is the original CAD export. It was saved in **metres**, so a slicer shows it about 1000 times too small.
- [`code/`](code/) is the recording script

The print is about 67 × 59 × 51 mm. The tube is 38 mm across on the inside.

## Parts

| Qty | Part |
|---|---|
| 1 | printed ASM20 |
| 3 | Waveshare IMX219-160 IR-CUT camera, with the IR boards on |
| 1 | Raspberry Pi |
| 1 | Arducam 4-camera adapter ([B012001](https://www.arducam.com/product/multi-camera-v2-1-adapter-raspberry-pi/)), because a Pi 4 only has one camera port |
| 3 | camera ribbons, long enough to reach your Pi |
| 1 | microSD card and a USB-C power supply |
| 1 | motion sensor (optional) |

A full size Pi 4 is wider than the tube, so don't expect the whole board to fit inside it. The middle is for wiring and small stuff. Check what fits before you commit.

There's no custom circuit board for this version.

## Assembly

The camera and flash shapes in these screenshots are simple stand-ins.

### 1. Print the holder

<img src="images/iso.png" width="450">

Print it the way it sits here, flat on the bed. Clean any strings out of the three slots.

<img src="images/holder.png" width="450">

### 2. Slide in the cameras

<img src="images/step1_add_cameras.png" width="550">

Drop each camera board into a slot from the top, lens facing out, with the two IR lamps sitting either side. If it's tight, sand the slot a little instead of forcing the board. If it rattles, use a dab of hot glue.

<img src="images/top_with_cameras.png" width="450">

### 3. Ribbons

Run the three ribbons up and over to the adapter. Camera on port 1, 2, 3 (labelled A, B, C on some adapters) in order going round, so the file names make sense.

## The flash

The IR boards have their own light sensor and come on by themselves in the dark. No code needed. If one comes on too early or late, there is a tiny adjustment screw on the board.

## Code

Add the lines from [`code/config_txt.txt`](code/config_txt.txt) to `/boot/firmware/config.txt`, reboot, then:

```bash
rpicam-hello --list-cameras     # you should see three
python3 record_3cam.py
```

It records 10 seconds from camera 1, then 2, then 3, and keeps going until the card is nearly full. The adapter can only run one camera at a time, so they are never recorded at the same moment.

| Setting | What it does |
|---|---|
| `OC_SECONDS=30` | longer clips |
| `OC_MODE=photo` | stills instead of video |
| `OC_PAUSE=60` | wait a minute between rounds |
| `OC_PIR_PIN=17` | only record when a motion sensor on GPIO17 fires (needs `python3-gpiozero`) |

Tests run on any computer with `python3 test_record_3cam.py`. **It has not been run on a real Pi with cameras yet.**
