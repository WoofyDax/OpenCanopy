# Version 5: low-cost ESP32 edition

[Back to the main page](../README.md)

Five small camera boards that work as one 360° night camera trap. Four look around, one looks straight up. It costs less than half as much as [version 4](../v4-esp32-360/), sees much more of what is around it, and joins the five photos into one picture.

<img src="images/hero.png" width="430">

**Not built yet.** The CAD, circuit board, firmware and stitching pass their computer checks. No picture has been taken with it, and it is not proven waterproof.

**[Read the booklet (PDF)](booklet/OpenCanopy_v5_Booklet.pdf)**: summary, abstract, full design, costs, limits, test plan.

## Version 4 against version 5

| | Version 4 | Version 5 |
|---|---|---|
| Parts, first camera | $485 | **$228** |
| Each one after that | about $392 | **about $201** |
| Cheapest full circle | | **$206**, then about $179 (four cameras, no view up) |
| How much of all directions it sees | 48 % | **86 %** |
| Up and down | 26° each way | **44° down to straight up** |
| Overlap at each seam | 15° | **38°** |
| Run time, 10 events an hour | 14 h on a $45 pack | **28 h on a $9 power bank** |
| Motion sensors | 6 | **9, plus a check every 5 minutes** |
| Length of a 30 cm animal at 3 m | **133 pixels** | 92 pixels |
| All directions photographed at night in | **about 0.8 s** | about 1.5 s |

Version 4 still wins on detail and speed, and its camera is documented to see infrared.

## Numbers

| | Min | Typical | Max | How I know |
|---|---|---|---|---|
| Battery life, 10 events an hour | 11.9 h | 28.3 h | 62.9 h | calculated |
| Battery life at the 25 per hour limit | 8.5 h | 20.6 h | 48.9 h | calculated |
| Height | | 164 mm | 180 mm limit | CAD |
| Width: head, base, widest point | 92 mm | 134.6 mm | 151.8 mm | CAD |
| Weight with battery | | 0.81 kg | 1.0 kg limit | estimated |
| First photo after motion | 0.35 s | 0.55 s | 1.2 s | estimated |
| Range it keeps | 0.5 m | | 5 m, 4 m at night | simulated |
| Peak current | | | 2.0 A of 2.4 A | calculated |

Prices don't include shipping, duty or tax. About half of the total was read on seller pages; the rest is from search results or estimates. [Parts list](parts_list.csv).

## What's in this folder

| Folder / file | What |
|---|---|
| [`booklet/`](booklet/) | the full write-up as a PDF |
| [`stl/`](stl/) | print files, already turned the right way up |
| [`step/`](step/), [`cad/`](cad/) | STEP files and the CadQuery source |
| [`pcb/`](pcb/) | the node board (KiCad, gerbers, BOM). One order of five makes one camera |
| [`code/`](code/) | ESP32 firmware, PC tests, settings file for the card |
| [`tools/`](tools/) | calibration and the 360° picture joiner, with an example |
| [`docs/`](docs/) | [requirements](docs/01_REQUIREMENTS.md), [test cases](docs/02_TEST_CASES.md), [parts check](docs/03_PARTS_CHECK.md), [wiring](docs/04_WIRING.md), [field card](docs/05_FIELD_CARD.md), [one picture from five](docs/06_ONE_PICTURE.md), [cost research](docs/07_COST_RESEARCH.md) |
| [`analysis/`](analysis/) | coverage, battery, light, range and cost maths |

## How it works

![Block diagram](images/block_diagram.svg)

A motion sensor wakes all five boards through one shared wire. By day every camera fires at once. At night they take turns, each with its own infrared lamp, starting with the side that sensed the animal. Each board works out how far away the animal is from where its feet are in the picture. If any of them says it's in range, board 1 collects the photos over the ribbon and saves them to one card.

![What it sees](images/coverage.svg)

| Exploded | Inside | Drawing |
|---|---|---|
| <img src="images/exploded.png" width="200"> | <img src="images/section.png" width="260"> | <img src="images/drawing_general_arrangement.png" width="360"> |

## Before you buy five of anything

Buy **one** camera, one board, one lamp and the power bank, about $41 before shipping. Then:

1. Point a TV remote at the lens and press a button. If you don't see a bright dot, you were sent the daylight version.
2. Photograph something 30 cm tall, 3 m away, in a completely dark room.
3. Measure how wide the lens really sees. It has to be at least 103°.
4. Leave the power bank running the board for three days. It must not switch itself off.

If step 1 or 2 fails, stop there. Nothing else in the design matters without it.

## Print

| File | How it goes on the bed |
|---|---|
| `coupon_1` to `coupon_4` | **print these first** |
| `1_shell.stl` | roof down, no supports |
| `2_board_tower.stl` | foot down, no supports |
| `3_camera_cradle_print_5.stl` | print five, flat, black if you have it |
| `4_base.stl` | as exported, sealing face down, supports under the three small lugs |
| `5_service_bay.stl` | floor down, supports under the three hooks |
| `template_*.stl` | thin outlines for cutting the two gaskets |

ASA for outdoors, 0.2 mm layers, 4 walls, 30 % infill. Everything fits a 180 × 180 × 120 mm printer.

## Put it together

1. Flash the same firmware on all five camera boards (`cd code`, `pio run -t upload`, socket marked USB-UART). Test each one alone with its camera and lamp.
2. Solder each camera board onto a node board and set its number with the solder jumpers.
3. Press the five connectors onto the ribbon. Slide four boards into the tower and the fifth into the rails under the roof.
4. Cut ten panes from the acrylic sheet: five 40.4 mm squares, five 30.4 mm.
5. Tape the lamps behind their holes. Seal the nine motion sensors in with neutral-cure silicone. Wait a day.
6. Shell upside down: plug everything in and lower the tower.
7. Through each window opening, plug the camera ribbon into its board, seat the camera in its cradle, glue the pane.
8. Drying packs, gasket, base, four screws. Battery and card in the bay, twist it on.
9. [Calibrate once](docs/06_ONE_PICTURE.md) outdoors.

Pin tables are in [wiring](docs/04_WIRING.md).

## Check my work

```
python cad/v5_build.py              # rebuilds every part and checks fit, views and locks
python code/test/run_tests.py       # 652 checks and 4,000 simulated scenes
python code/test/check_pins.py      # firmware pins against the board
python tools/test_stitch.py         # six crooked cameras, calibrated and joined (slow, about 30 minutes)
python tools/stitch.py tools/example
python analysis/analysis.py         # coverage, battery, light, range, cost
cd code && pio run                  # builds the firmware
```

## Known weak spots

- **The camera.** Sellers call it "850 nm night vision". I found nobody who tested one independently.
- **The power bank.** The trick that keeps it awake has to be tried on the exact model.
- **Board 1.** If one of the others dies, the rest carry on. If board 1 dies, nothing is saved.
- **The camera is hard to buy.** On 24 December 2026 its night version cost $45 each, not $9. Version 6 uses a camera that is easier to get.
- **A known fault.** A motion signal that arrives during the short pulse that keeps the power bank awake (0.4 s in every 15) can be missed. Found later with the simulator of [version 6](../v6-hanging-360/), where it is fixed.
- An animal closer than about 0.6 m right on a seam can look doubled in the joined picture.
- The range check was only tried on drawn scenes with flat ground.
- Three cheap trail cameras cost about the same and run for months. What they can't do is fire together and give you one picture.
