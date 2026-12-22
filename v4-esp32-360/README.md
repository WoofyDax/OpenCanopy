# Version 4: ESP32 edition

[Back to the main page](../README.md)

Six fixed cameras on one ESP32-S3. It looks in every direction at once, has its own infrared light for each camera, and checks how far away the animal is before it saves anything. It is a second design next to [version 3](../v3-compact-360/), not a replacement.

<img src="images/hero.png" width="430">

**Not built yet.** The CAD, circuit board and firmware pass their computer checks. No picture has been taken with it, and it is not proven waterproof.

**[Read the booklet (PDF)](booklet/OpenCanopy_v4_Booklet.pdf)**: summary, abstract, full design, limits, test plan.

## Numbers

| | Min | Typical | Max | How I know |
|---|---|---|---|---|
| Battery life, 10 events an hour, 24 Wh pack | 9.7 h | 14.1 h | 16.4 h | calculated |
| Battery life, long-run setting | 35 h | 86 h | 152 h | calculated |
| Height | | 186 mm | 200 mm limit | CAD |
| Width: tube, body, widest point | 88.9 mm | 134.6 mm | 151.8 mm | CAD |
| Weight with battery | | 0.88 kg | 1.2 kg limit | estimated |
| First photo after motion | 0.18 s | 0.35 s | 0.7 s | estimated |
| Range it keeps | 0.6 m | | 5 m, 4 m at night | simulated |
| Peak current | | | 2.1 A of 3 A | calculated |
| Parts, first one | | $485 | | prices partly estimated |

## What's in this folder

| Folder / file | What |
|---|---|
| [`booklet/`](booklet/) | the full write-up as a PDF |
| [`stl/`](stl/) | print files, already turned the right way up |
| [`step/`](step/), [`cad/`](cad/) | STEP files and the CadQuery source |
| [`pcb/`](pcb/) | the carrier board (KiCad, gerbers, BOM) |
| [`code/`](code/) | ESP32 firmware, PC tests, settings file for the card |
| [`docs/`](docs/) | [requirements](docs/01_REQUIREMENTS.md), [test cases](docs/02_TEST_CASES.md), [parts check](docs/03_PARTS_CHECK.md), [wiring](docs/04_WIRING.md), [field card](docs/05_FIELD_CARD.md) |
| [`analysis/`](analysis/) | battery, light, range and storage maths |
| [`parts_list.csv`](parts_list.csv) | everything to buy, with links |

## How it works

![Block diagram](images/block_diagram.svg)

Three cameras sit in the lower ring and three in the upper ring, turned by 60°, so every direction is covered with 15° to spare at each seam. Each camera's lamp sits in the gap of the other ring, away from its lens.

A motion sensor wakes the chip. All six cameras are exposed in about a second and hold their pictures. The chip then looks at where the animal's feet are in the frame, works out the distance, and saves the set only if it is in range. Rejected triggers still leave one photo and a line in the log.

| Exploded | Inside | Drawing |
|---|---|---|
| <img src="images/exploded.png" width="200"> | <img src="images/section.png" width="260"> | <img src="images/drawing_general_arrangement.png" width="360"> |

## Before you buy six of anything

Buy one camera, one lamp, one motion sensor and the ESP32 board. Then:

1. Print the four coupons in `stl/` and try the real parts in them.
2. Photograph something 30 cm tall, 3 m away, in a completely dark room, through a piece of the tube.
3. Measure the lamp's current at 3.3 V. It should be under 0.9 A.

If step 2 doesn't work, stop there. Nothing else in the design matters without it.

## Print

| File | How it goes on the bed |
|---|---|
| `coupon_1` to `coupon_4` | **print these first** |
| `1_base.stl` | flat side down, no supports |
| `2_post_print_2.stl` | print two, lying on the flat, solid |
| `3_camera_core_lower.stl`, `4_camera_core_upper.stl` | as they are, no supports |
| `5_lid.stl` | as it is |
| `6_cap.stl` | upside down, supports in the two twist slots only |
| `7_service_bay.stl` | floor down, supports under the three hooks |

ASA for outdoors, 0.2 mm layers, 4 walls, 30 % infill. Everything fits a 180 × 180 × 120 mm printer.

## Put it together

1. Epoxy the two posts into the base. Feed the eight wires for the battery and card through the hole and fill it with epoxy.
2. Flash the ESP32 over USB (`cd code`, `pio run -t upload`) **before** it goes in.
3. Drop the carrier board over the posts and plug the ESP32 in, antenna end as marked.
4. Load the lower ring with three cameras and three lamps, slide it down, plug it in. Same for the upper ring.
5. Lid on, clock board tied to it.
6. Push the six motion sensors through the cap from inside and seal them with neutral-cure silicone. Wait a day.
7. Desiccant, O-rings, tube, cap. Press down and turn 23° until it stops.
8. Battery and card in the bay, twist it on.

Pin tables are in [wiring](docs/04_WIRING.md).

## Check my work

```
python cad/v4_build.py              # rebuilds every part and checks fit, views and locks
python code/test/run_tests.py       # 288 checks and 4,000 simulated scenes
python code/test/check_pins.py      # firmware pins against the board
python analysis/analysis.py         # battery, light, range, storage
cd code && pio run                  # builds the firmware
```

## Known weak spots

- Night pictures at 3 m are the biggest unknown.
- The range check was only tried on drawn scenes with flat ground. Slopes and branches will fool it sometimes.
- Motion sensors see less contrast when the air is as warm as the animal, which is normal in the Amazon.
- The lamp board's maker does not publish its current or size.
- It costs more than a $150 commercial 360° camera. Those turn one lens; this sees all sides in the same second and you can fix it yourself.
