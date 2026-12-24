# Version 6: the hanging tube

[Back to the main page](../README.md)

A 360° night camera trap that hangs in a tree and sees **every** direction: around, up and down. Six small cameras in a clear tube, one trigger, one memory card, no custom circuit board.

<img src="images/hero.jpg" width="430">

**Not built yet.** The CAD, wiring, firmware and stitching pass their computer checks, and the real firmware runs on six simulated boards. No picture has been taken with it, and it is not proven waterproof.

**[Read the booklet (PDF)](booklet/OpenCanopy_v6_Booklet.pdf)**: summary, abstract, the science behind it, full design, costs, limits, risks, test plan, schedule and budget.

## The three ESP32 versions

| | [Version 4](../v4-esp32-360/) | [Version 5](../v5-lowcost-360/) | Version 6 |
|---|---|---|---|
| How much of all directions it sees | 48 % | 86 % | **100 %** (99.7 % hung from a single branch) |
| Shape | clear tube | box with flat windows on a stake | **clear tube on four cords** |
| Custom circuit board | yes | yes, five small ones | **none** |
| Parts, first camera | $485 | **$228** | $270 |
| Each one after that | about $392 | **about $201** | about $241, or $204 at the lowest prices seen |
| Run time, 10 events an hour | 14 h on a $45 pack | 28 h on a $9 power bank | **29 h on a $9 power bank** |
| Works while the wind moves it | no | no | **yes, in simulation** |
| Knows when it hangs crooked | no | no | **yes, tilt sensor** |

If you only need to look around and up, version 5 is cheaper. If it goes into a tree, use this one.

## Numbers

| | Min | Typical | Max | How I know |
|---|---|---|---|---|
| Battery life, 10 events an hour | 12.4 h | 28.8 h | 55.5 h | calculated |
| Battery life at the 25 per hour limit | 10.2 h | 23.6 h | 43.2 h | calculated |
| Height | | 218 mm | 240 mm limit | CAD |
| Width: tube, rain hat, cord eyes | 100 mm | 118 mm | 133 mm | CAD |
| Weight with battery | | 0.84 kg | 1.0 kg limit | estimated |
| All six directions photographed | together, by day | 1.8 s at night | 2.0 s limit | simulator |
| Range it keeps | 0.5 m | | 5 m, 4 m at night | simulated |
| A 30 cm animal in the picture | 55 px at 5 m | 92 px at 3 m | 273 px at 1 m | calculated |
| Peak current | | | 2.2 A of 2.4 A | calculated |

Prices don't include shipping, duty or tax. A bit more than half of the total was read on seller pages; the rest is from search results or estimates. [Parts list](parts_list.csv).

## What's in this folder

| Folder / file | What |
|---|---|
| [`booklet/`](booklet/) | the full write-up as a PDF |
| [`stl/`](stl/) | print files, already turned the right way up |
| [`step/`](step/), [`cad/`](cad/) | STEP files and the CadQuery source |
| [`wiring/`](wiring/) | stripboard drawings, every connection, and the program that checks them |
| [`code/`](code/) | ESP32 firmware, PC tests, the six-board simulator, settings file for the card |
| [`tools/`](tools/) | calibration and the 360° picture joiner, with an example |
| [`docs/`](docs/) | [requirements](docs/01_REQUIREMENTS.md), [test cases](docs/02_TEST_CASES.md), [parts check](docs/03_PARTS_CHECK.md), [wiring](docs/04_WIRING.md), [field card](docs/05_FIELD_CARD.md), [one picture from six](docs/06_ONE_PICTURE.md) |
| [`analysis/`](analysis/) | coverage, battery, light, range, cost, and how well wildlife software finds small animals |

## How it works

![Block diagram](images/block_diagram.svg)

A motion sensor wakes all six boards through one shared wire. By day every camera fires at once. At night they take turns, each with its own infrared lamp, starting with the side that sensed the animal. Each board undoes any twist or swing since it last looked, finds what moved, and works out how far away it is from where its feet are in the picture. If one of them says it's in range, board 6 collects the photos and saves them to one card.

![What it sees](images/coverage.svg)

| Exploded | Inside | Battery and card come out below |
|---|---|---|
| <img src="images/exploded.jpg" width="180"> | <img src="images/section.jpg" width="300"> | <img src="images/service.jpg" width="260"> |

![Joined picture from the simulated forest](images/stitch_example.jpg)

*A 3D forest, photographed by the simulated camera and joined from six photos. Top: day. Bottom: night, with only the camera's own lamps. The four arcs overhead are its own cords, hung from a single branch. Strung between two branches, they hide nothing.*

## Before you buy six of anything

Buy **one** camera, one board, one lamp and the power bank, about $40 before shipping. Then:

1. Point a TV remote at the lens and press a button. If you don't see a bright dot, you were sent the daylight version.
2. Photograph something 30 cm tall, 3 m away, in a completely dark room.
3. Measure how wide the lens really sees. It has to be at least 104° across.
4. Leave the power bank running the board for three days. It must not switch itself off.

If step 1 or 2 fails, stop there. Nothing else in the design matters without it.

## Print

| File | How it goes on the bed |
|---|---|
| `coupon_1` to `coupon_5` | **print these first** |
| `1_bottom_cap.stl` | as exported, supports under the four eyes and the door recess |
| `2_door.stl` | flat |
| `3_board_rack.stl` | floor down, no supports |
| `4_camera_drum.stl` | slots down, no supports, **black** |
| `5_top_cap.stl` | as exported (upper face on the bed), supports under the sensor ring and eyes |
| `6_lens_plate_print_2.stl` | print two |

ASA for outdoors, 0.2 mm layers, 4 walls, 30 % infill. Everything fits a 180 × 180 × 120 mm printer. The door gasket is cast in place from silicone; the template file is there if you prefer to cut one from 3 mm sponge.

## Put it together

1. Flash the same firmware on all six camera boards (`cd code`, `pio run -t upload`, socket marked USB-UART). Type each one's number, 1 to 6, into the serial monitor. Test each alone with its camera and lamp.
2. Build the two stripboards from the drawings in [wiring](docs/04_WIRING.md). Check every line with a meter.
3. Pull the black lens cup and the light sensor off each lamp board, down to the bare LED (see below). Seal sensors and panes into both caps with neutral-cure silicone, fix lamps and lens plates. Wait a day.
4. Solder the wires to the boards. Boards 1 to 4 clip into the rack, 5 goes under the top cap, 6 beside the battery sleeve.
5. Rack onto the sleeve, two screws. Plug everything into the hub and test all six together.
6. Lower the black drum over the rack; the four lenses slip into its slots. A drop of glue locks each one.
7. Cut the tube to 187 mm. Silicone in the lower groove, tube on, drying packs in, top cap on.
8. Thread the four cords from below and hang it up for a day. Its own weight presses the joints together.
9. Hang it still once with an empty `setlevel.txt` on the card, then [calibrate once](docs/06_ONE_PICTURE.md) outdoors.

## Check my work

```
python cad/build.py                 # rebuilds every part, checks fit and traces 200,000 directions
python wiring/stripboard.py         # draws and checks both stripboards
python code/test/run_tests.py       # 12,000 checks and 4,000 simulated scenes, half of them in wind
python code/test/check_pins.py      # pins and directions: firmware, wiring list and CAD
python code/test/sim/run_sim.py     # the real firmware on six simulated boards (slow the first time)
python tools/test_stitch.py         # six crooked cameras, calibrated and joined (slow, about 40 minutes)
python tools/test_scene3d.py        # a 3D forest seen through the tube (needs Blender and a graphics card)
python tools/stitch.py tools/example
python analysis/analysis.py         # coverage, battery, light, range, cost
cd code && pio run                  # builds the firmware
```

## Known weak spots

- **The camera.** Sellers call it "850 nm night vision". I found nobody who tested one independently.
- **The lamps.** The seller doesn't publish their size. Going by the photo, the board is about 28.5 × 21 mm and carries a lens cup and a light sensor that are too tall for the tube. Both have to come off. Do it with one lamp first, and check that it still lights (TC-06, TC-08).
- **The power bank.** The trick that keeps it awake has to be tried on the exact model.
- **Real wind.** The correction for swaying was tested on drawn scenes. Real leaves move too, each in its own way. Tie a guide line to one lower eye.
- **Lamp light in the tube.** A black ring with foam keeps it away from the lenses. Whether that is enough has to be seen in a dark room.
- **Board 6.** If one of the others dies, the rest carry on. If board 6 dies, nothing is saved.
- **Small, far animals.** Wildlife software finds a 30 cm animal reliably only up to about 2 m. A person sees more.
- An animal closer than about 0.6 m right on a seam can look doubled in the joined picture.
- Three cheap trail cameras cost about the same and run for months. What they can't do is fire together and give you one picture of everything.
