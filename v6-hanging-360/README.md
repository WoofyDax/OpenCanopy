# Version 6: the hanging tube

[Back to the main page](../README.md)

A 360° night camera trap that hangs in a tree and sees **every** direction: around, up and down. Six small cameras in a clear tube, one trigger, one memory card, and one circuit board that arrives ready made.

<img src="images/hero.jpg" width="430">

**Not built yet.** The CAD, wiring, firmware and stitching pass their computer checks, the assembly has been gone through step by step in the CAD model, and the real firmware runs on six simulated boards. No picture has been taken with it, and it is not proven waterproof.

**[Read the booklet (PDF)](booklet/OpenCanopy_v6_Booklet.pdf)**: summary, abstract, the science behind it, full design, costs, limits, risks, test plan, schedule and budget.

## The three ESP32 versions

| | [Version 4](../v4-esp32-360/) | [Version 5](../v5-lowcost-360/) | Version 6 |
|---|---|---|---|
| How much of all directions it sees | 48 % | 86 % | **100 %** (99.7 % hung from a single branch) |
| Shape | clear tube | box with flat windows on a stake | **clear tube on four cords** |
| Circuit boards to order | one large one | five small ones | **one, arrives assembled** |
| Parts, first camera | $485 | **$228** | $281 |
| Each one after that | about $392 | **about $201** | about $223 |
| Run time, 10 events an hour | 14 h on a $45 pack | 28 h on a $9 power bank | **28 h on an $8 power bank** |
| Works while the wind moves it | no | no | **yes, in simulation** |
| Knows when it hangs crooked | no | no | **yes, tilt sensor** |

If you only need to look around and up, version 5 is cheaper. If it goes into a tree, use this one.

## Numbers

| | Min | Typical | Max | How I know |
|---|---|---|---|---|
| Battery life, 10 events an hour | 12.2 h | 28.3 h | 54.6 h | calculated |
| Battery life at the 25 per hour limit | 10.2 h | 23.6 h | 43.6 h | calculated |
| Height | | 224 mm | 240 mm limit | CAD |
| Width: tube, rain hat, cord eyes | 100 mm | 118 mm | 133 mm | CAD |
| Weight with battery | | 0.88 kg | 1.0 kg limit | estimated |
| All six directions photographed | together, by day | 1.8 s at night | 2.0 s limit | simulator |
| Range it keeps | 0.5 m | | 5 m, 4 m at night | simulated |
| A 30 cm animal in the picture | 43 px at 5 m | 72 px at 3 m | 213 px at 1 m | calculated |
| Peak current | | | 2.2 A of 2.4 A | calculated |

Prices don't include shipping, duty or tax. Most of them were read on the seller's page on 26 December 2026. The hub board, $48 for the smallest order of two, is my estimate from the maker's price list. **[Parts list with links](parts_list.csv)**: it also names the option to pick, because the first price a listing shows is often for another version.

## What's in this folder

| Folder / file | What |
|---|---|
| [`booklet/`](booklet/) | the full write-up as a PDF |
| [`stl/`](stl/) | print files, already turned the right way up |
| [`step/`](step/), [`cad/`](cad/) | STEP files and the CadQuery source |
| [`pcb/`](pcb/) | the hub board: KiCad files, the files to order it with, and [how to order it](pcb/README.md) |
| [`wiring/`](wiring/) | every connection and the length of every wire |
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

Buy **one** camera, one board, one pack of lamps and the power banks, about $40 before shipping. Then:

1. Point a TV remote at the lens and press a button. If you don't see a bright dot, you were sent the daylight version.
2. Photograph something 30 cm tall, 3 m away, in a completely dark room.
3. Hold the camera with its ribbon pointing down and take a photo. If it comes out upside down, set `camera_flip=1` in `config.txt`.
4. Measure how wide the lens really sees. From 116° across, nothing is missed even if the lenses end up a little crooked. Below 104°, send it back.
5. Leave the power bank running the board for three days. It must not switch itself off.

If step 1 or 2 fails, stop there. Nothing else in the design matters without it.

## Print

| File | How it goes on the bed |
|---|---|
| `coupon_1` to `coupon_5` | **print these first** |
| `1_bottom_cap.stl` | as exported, supports under the four eyes and the door recess |
| `2_door.stl` | flat |
| `3_board_rack.stl` | floor down, no supports |
| `4_camera_drum.stl` | slots down, **black**. No supports needed, but the underside of the ring is steep (58°): print it slowly, or allow supports outside the wall |
| `5_top_cap.stl` | as exported (upper face on the bed), supports under the sensor ring and eyes |
| `6_lens_plate_print_2.stl` | print two |

ASA for outdoors, 0.2 mm layers, 4 walls, 30 % infill. Everything fits a 180 × 180 × 120 mm printer. The door gasket is cast in place from silicone; the template file is there if you prefer to cut one from 3 mm sponge.

## Put it together

1. Flash the same firmware on all six camera boards (`cd code`, `pio run -t upload`, socket marked USB-UART). Type each one's number, 1 to 6, into the serial monitor. Test each alone with its camera and lamp.
2. [Order the hub board](pcb/README.md) with the files in `pcb/hub`. When it arrives, measure it before you plug anything in ([TC-10](docs/02_TEST_CASES.md)), then push the clock onto it.
3. Pull the black lens cup and the light sensor off each lamp board, down to the bare LED (see below). Seal sensors and panes into both caps with neutral-cure silicone, fix lamps and lens plates. Wait a day.
4. Solder the 81 wires to the camera boards and lamps, cut to the [lengths in the table](docs/04_WIRING.md#how-long-each-wire-has-to-be). Every board is held at its edges by M3 screws with washers.
5. **Lower cap:** camera 6 with its lens plate and lamp. A thin bead of silicone all round the card window, then press board 6 onto it, without a card and without silicone in the slot. Try the card once from below while it is still soft. Hub in front of it. Battery lead up through its hole, a knot inside the bay, silicone in the hole, red to + and black to -.
6. **Rack onto the sleeve first**, two M3 x 12 screws. After that, boards 2 and 4: lower edge into the groove, push upright, one M3 x 6 at the top. Then boards 1 and 3 from outside, two M3 x 6 each. Their wires go down through the openings to the hub.
7. **Top cap:** camera 5 with its lens plate, lamp, then board 5 with four M3 x 12.
8. Lower the black drum over the rack; the four lenses slip into its slots, the lamp wires go down through the rack. A drop of glue locks each lens, two dabs hold the drum. Plug everything together, top cap beside it, and test all six boards.
9. Cut the tube to 193 mm. Unplug the top cap. Silicone in the lower groove, tube on, bringing the 24 sensor wires and the 8 extension wires up through it. Drying packs in. Plug in the top cap, test again, silicone, cap on.
10. Thread the four cords from below and hang it up for a day. Its own weight presses the joints together.
11. Hang it still once with an empty `setlevel.txt` on the card, then [calibrate once](docs/06_ONE_PICTURE.md) outdoors.

## Check my work

```
python cad/build.py                 # rebuilds every part, checks fit and traces 200,000 directions
python wiring/harness.py            # is every wire on the list long enough?
python cad/tolerance.py             # what if parts are a little off-size and lenses sit crooked?
python wiring/hub.py                # the plugs of the hub board
bash pcb/run_board.sh               # draws and routes the hub board, then KiCad checks it (needs KiCad 10)
python code/test/run_tests.py       # 16,000 checks, 4,000 simulated scenes, half of them in wind, and junk data
python code/test/check_pins.py      # pins and directions: firmware, wiring list and CAD
python code/test/sim/run_sim.py     # the real firmware on six simulated boards (slow the first time)
python tools/test_stitch.py         # six crooked cameras, calibrated and joined (slow, about 40 minutes)
python tools/test_scene3d.py        # a 3D forest seen through the tube (needs Blender and a graphics card)
python tools/stitch.py tools/example
python analysis/analysis.py         # coverage, battery, light, range, cost
cd code && pio run                  # builds the firmware
```

## Known weak spots

- **The camera.** Sellers call it "850 nm night vision". I found nobody who tested one independently. It has 2 megapixels. The sharper OV5640 works with the same firmware and fits the same slots, but its night version cost $45 each when I looked.
- **The lamps.** The board carries a lens cup and a light sensor that are too tall for the tube. Both have to come off. Do it with one lamp first, and check that it still lights (TC-06, TC-08).
- **The power bank.** The trick that keeps it awake has to be tried on the exact model.
- **Real wind.** The correction for swaying was tested on drawn scenes. Real leaves move too, each in its own way. Tie a guide line to one lower eye.
- **Lamp light in the tube.** A black ring with foam keeps it away from the lenses. Whether that is enough has to be seen in a dark room.
- **The hub board.** It has never been made. KiCad finds no errors and every part matches the maker's library, but the first two are test pieces: measure them on their own first (TC-10).
- **The card window.** The memory card sits in board 6, which closes a small window between the battery bay and the tube. Silicone fills the gap around it, but a little damp air can still pass through the slot itself. The drying packs have to deal with that; the rain and humidity tests will show whether they can. To take board 6 out again, cut the silicone with a thin blade.
- **Board 6.** If one of the others dies, the rest carry on. If board 6 dies, nothing is saved.
- **Small, far animals.** Wildlife software finds a 30 cm animal reliably only up to about 1.5 m, or 2 m with the enlarging option. A person sees more.
- An animal closer than about 0.6 m right on a seam can look doubled in the joined picture.
- Three cheap trail cameras cost about the same and run for months. What they can't do is fire together and give you one picture of everything.
