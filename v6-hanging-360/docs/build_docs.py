"""Writes the markdown documents, the blank results sheet and the parts tables from spec.py, parts_list.csv and the analysis results."""
import csv, json, os, re
from spec import REQ, TC
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, ".."); A = json.load(open(os.path.join(R, "analysis", "results.json"))); B, D, C = A["battery"], A["dims"], A["cost"]
BOM = list(csv.DictReader(open(os.path.join(R, "parts_list.csv"), encoding="utf-8")))
def w(name, text): open(os.path.join(H, name), "w", encoding="utf-8", newline="\n").write(text.strip() + "\n")
def tab(head, rows): return "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n" + "\n".join("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows) + "\n"
G, T, K, W = A["governor"], A["timing"], A.get("calibration", {}), A["wind"]
BACK = "[Back to version 6](../README.md)\n\n"

w("01_REQUIREMENTS.md", "# Requirements\n\n" + BACK + "Each line starts from what the field team asked for and turns it into something you can measure. The test cases are in [02_TEST_CASES.md](02_TEST_CASES.md).\n\n" + tab(["ID", "Requirement", "Limit", "Why", "Tests", "Today"], [[r[0], r[2], r[3], r[4], r[5].replace("TC-", "TC‑"), r[6]] for r in REQ]) + "\nNumbers in square brackets are the references at the back of the [booklet](../booklet/OpenCanopy_v6_Booklet.pdf).")
done = [t for t in TC if t[6].startswith("PASS")]
w("02_TEST_CASES.md", f"# Test cases\n\n{BACK}{len(TC)} cases. {len(done)} have passed, all of them checks that run on a computer. One is partly done. The rest need hardware and have **not been run**.\n\nWrite results in [test_results.csv](test_results.csv).\n\n" + "\n".join(f"### {t[0]}: {t[1]}\n\n- **Covers:** {t[2].replace(' ', ', ')}\n- **You need:** {t[3]}\n- **Do:** {t[4]}\n- **Passes if:** {t[5]}\n- **Status:** {t[6]}" + (f". {t[7]}" if t[7] else "") + "\n" for t in TC) + "\n## Gates\n\n" + tab(["Gate", "Cases"], [["1. Order the rest of the parts", "TC-01 to TC-04, then TC-05, TC-07, TC-08, TC-09, TC-15 and TC-17 with one camera, one lamp and the power bank"], ["2. Build the full unit", "TC-06, TC-10, TC-11"], ["3. Leave the bench", "TC-12 to TC-14, TC-16, TC-18 to TC-22, TC-27, TC-30, TC-31"], ["4. Go outside", "TC-23 to TC-26, TC-32"], ["5. Go to the rainforest", "TC-28, TC-29"]]))
with open(os.path.join(H, "test_results.csv"), "w", newline="", encoding="utf-8") as f:
    q = csv.writer(f); q.writerow(["Case", "Title", "Requirements", "Pass rule", "Date", "Who", "Measured", "Pass or fail", "Notes"]); [q.writerow([t[0], t[1], t[2], t[5], "2026-12-25" if t[6].startswith("PASS") else "", "", t[7], "pass (computer)" if t[6].startswith("PASS") else "partly run" if t[6].startswith("PARTLY") else "", ""]) for t in TC]

w("03_PARTS_CHECK.md", "# What was checked about each part\n\n" + BACK + "A part that fits on paper can still surprise you, so each risky one has a small test before you buy the rest.\n\n" + tab(["Part", "What was checked", "Price", "Link"], [[f"{b['Qty']} x {b['Part']}" + (f" ({b['Maker number or listing']})" if b["Maker number or listing"] else ""), b["What was checked"] or "-", f"${float(b['Unit USD']):.2f} each, {b['Price status']}", f"[page]({b['Link']})" if b["Link"] else "-"] for b in BOM]) + """
## Still unknown, most important first

| What | Why it matters | Settled by |
|---|---|---|
| Does the "850 nm" camera really see infrared? | everything at night depends on it. Several sellers list this version, but I found no independent test | TC-07 and TC-17, one camera |
| How wide is a "160 degree" lens really? | the pictures still meet everywhere if the lenses reach 145 degrees corner to corner, which is 116 degrees across, even when they sit up to 4 degrees crooked | TC-07, one camera and a wall |
| Does your power bank stay on? | if it switches off, the camera is dead until somebody presses its button | TC-15, 72 hours on a shelf |
| Exact size and roundness of the tube | it sits in a printed groove at both ends | coupon 1 |
| Exact size of the camera board that arrives | makers differ by a millimetre or so | coupon 4 |
| Does the memory card in board 6 come out easily by hand? | it sits 2 cm up in the battery bay, behind a window | the finished lower cap and one board |
| Which way up the camera delivers its pictures | the distance estimate needs to know where the ground is. One line in config.txt turns it round | TC-07, one camera |
| Lamp current | sets the peak load | TC-08 |
| Does lamp light creep along the tube wall into a lens? | it would fog the night pictures. A black ring with foam sits between them | TC-18 |
| Shipping and import duty | several parts come from China; neither is in the total | the order page |

## Buying the right camera

Listings mix several versions of the same module under one price. Pick the option **75MM-160 850nm**: 75 mm ribbon, 160 degrees, night version. The **650 nm** one has an infrared-blocking filter and is blind at night, and the 21 mm ribbon is too short. The price shown first is usually for the cheapest option. Buyers have been sent the wrong one before, so test the first with a TV remote: point the remote at the lens and press a button. A bright dot in the picture means it sees infrared.
""")

CON = list(csv.DictReader(open(os.path.join(R, "wiring", "connections.csv"), encoding="utf-8")))
_h = open(os.path.join(R, "wiring", "harness.txt"), encoding="utf-8").read().split("\n"); HAR = tab(["Wires", "How many", "Length, mm"], [[m[1].strip().replace("board", "Board").replace("lamp", "Lamp").replace("extension", "Extension").replace("card", "Card").replace("battery", "Battery"), m[2], f"{m[3]} to {m[4]}" if m[3] != m[4] else m[3]] for m in (re.match(r"(.{26}) +(\d+) wires +(\d+) to +(\d+) mm", l) for l in _h) if m])
w("04_WIRING.md", "# Wiring\n\n" + BACK + """![Block diagram](../images/block_diagram.svg)

**One board does all the joining, and it comes finished from a factory.** The clock module and the battery lead go straight onto it, and every camera board and lamp gets a plug on it. What is left to solder is 81 wires, each into a hole with its number printed next to it, or onto a lamp.

## Wires on every camera board

The pin number is printed next to each hole. Each wire has a socket at one end, for the plug, and a bare end to solder. Up to 18 cm: cut the wires of the 40 cm socket-to-socket ribbon in half. Longer than that: take the 30 cm pin-to-socket ribbon and cut the pin off. Set eight wires of that second ribbon aside first, because they are used uncut.

""" + tab(["Hole", "Connection", "Goes to"], [[c["Pin or hole"], c["Connection"].replace("1", "") if c["Connection"].startswith("GATE") else c["Connection"], c["To"]] for c in CON if c["From"] == "Camera board 1"]) + """
Boards 5 and 6 have one motion sensor each, so they use no wire on pin 14.

Board 6 leads the others and gets three more wires, for the clock and the tilt sensor:

""" + tab(["Hole", "Connection", "Goes to"], [[c["Pin or hole"], c["Connection"], c["To"]] for c in CON if c["From"] == "Camera board 6"][-3:]) + """
| Board | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Looks | front | left, turned on edge | back | right, turned on edge | straight up | straight down |

Seen from above, boards 1 to 4 go round counter-clockwise. Their numbers are engraved in the lower cap.

## How long each wire has to be

Measured along its way through the CAD model by `wiring/harness.py`, with some room to work. A bit longer is fine, shorter is not. Every single wire is in [harness.csv](../wiring/harness.csv).

""" + HAR + """

**The top cap needs its own joints.** It goes on after the tube, and by then nobody can reach the hub any more. So board 5 and lamp 5 get short wires that end in sockets, and eight pin-to-socket wires (30 cm, uncut) run from their places on the hub up through the tube. They are plugged together at the top, just before the cap goes on. The same goes for the 24 wires from boards 1 to 4 to the ring of motion sensors.

## Hub board (46 x 81 mm)

<img src="../images/hub_board.jpg" width="340" alt="Hub board, drawn from its production files">

It arrives with every part on it. [How to order it](../pcb/README.md) takes about ten minutes. Then you only plug things in:

| Place on the board | What goes there |
|---|---|
| BOARD 1 to BOARD 6 | six wires from that camera board. The number under each pin is the number of the hole the wire is soldered to |
| BOARD 6, lower right (3V3, 19, 20) | the three extra wires of board 6. The three pins beside them, marked empty, stay empty |
| LAMP 1 to LAMP 6 | the two wires of that lamp, on - and +. Swapped, the lamp should simply stay dark |
| CLOCK | the clock module, pushed on so that it covers the printed box, its battery towards the board |
| 5 V IN | the two bare ends of the battery lead: **red to +, black to -**. Swapped, a diode and the fuse are there to protect the rest, but do not test that |

Look twice at the six board plugs. Pushed on the wrong way round, one of them would put 5 V on a pin that cannot take it.

In the tube the board stands upright with its parts to the front and the **5 V input at the bottom left**. Three M3 screws with washers hold it at the edges.

The battery lead comes up through a hole in the battery bay. Tie a knot in it inside the bay, so that a pull on the plug never reaches the screws of the terminal.

**The memory card** sits in the slot that board 6 already has. It looks down into the battery bay through a small window, so no card reader and no card wires are needed. When everything works, close the bay off from the tube: a thin bead of silicone all round the window before board 6 goes on, none in the slot, and silicone in the hole of the battery lead. Push the card in once from below while the silicone is soft, to see that the way is free.

Every connection is listed in [connections.csv](../wiring/connections.csv). The plugs are defined once, in `wiring/hub.py`; the circuit board, the wire lengths and the comparison with the firmware all read them from there.

## Give each board its number

Flash the same program on all six (`pio run -t upload`, socket marked USB-UART). Open the serial monitor and type the number, 1 to 6. The board remembers it.

## Before the first power-on

1. Meter between 5 V and GND on the hub: no short.
1. With everything plugged in and one lamp lit, the hub must still get 4.2 V or more. If not, shorten the battery cable or use thicker wire.
2. Meter along every line of the wiring list.
3. Cover the red power light on every camera board with a dot of black tape. It never goes out, and you do not want it near a lens.
4. Power **one** board over USB, on its own. It should print its number and "camera=ok".
5. Plug the boards into the hub one at a time. Board 6 writes what it finds to `boot.txt`.
6. Leave the USB cable out once the battery is connected. On board 6 the pins of the second USB socket (19 and 20) belong to the clock and the tilt sensor.
7. Once everything hangs together, put an empty file called `setlevel.txt` on the card, let the camera hang still and switch it on. It remembers this as "straight".
""")

w("05_FIELD_CARD.md", f"""# Field card

Print this page and keep it in the case.

**Hang it up**

1. Empty card, then the full power bank, in from below. If the bank has a button, press it. Close the door, tighten the thumb screw.
2. Throw a line over a branch and pull the camera up. Use dull, dark cord: the lamp on top lights it up at night. Best is a line between **two** branches or trunks: it twists less, and nothing at all is hidden from view.
3. Lens height 1 to 1.5 m for ground animals. No leaf or twig within half a metre.
4. Tie a thin line from one lower eye to something fixed. It stops most of the twisting.
5. Measure from the ground to the middle of the side cameras. That number goes in `config.txt` as `lens_height_m`.
6. Wipe the tube, the top window and the bottom window.
7. Look into the lower part of the tube from between cameras 2 and 3 (the numbers are on the lower cap): **six green blinks** means ready. From the other sides the light is hidden.

| Light at start-up | Meaning |
|---|---|
| green, 6 times | everything works |
| red | no card. Put one in: it starts by itself within 20 seconds |
| blue | clock is not set |
| amber | two or more cameras missing. The others still record |

**Every 8 hours**

1. Lower the camera on its line, or reach up from below. Dry your hands.
2. Thumb screw, door, power bank out. The card is behind the window in the front wall of the bay: pull it straight down. New card, printed side towards the battery bay, then the charged power bank. Close the door.
3. Pull it back up. Wait for green.
4. Never take the caps off. The lenses stay sealed.

**High in the canopy?** Set `canopy=1`. There is no ground in reach to measure distance from, so movement alone decides.

**Lizards and frogs?** They hardly set off motion sensors. Leave `check_min=5` on, or lower it to 2 for one night.

**Setting the clock** (once): put a file called `settime.txt` on the card with one line like `2027-05-14 18:30:00`, and switch on at that moment.

**Limits**

| | |
|---|---|
| Battery | {B['worst_10']:.0f} to {B['best_10']:.0f} h at 10 events an hour (calculated) |
| Best distance | 0.7 to 4 m; at night plan for 3 m straight ahead of a camera, 2 m between two |
| Not seen | nothing, except a thin line behind the cords |
| Wind | corrected for up to about 10 degrees of twist. In a {W['5']['lean_deg']:.0f} degree lean (about 5 m/s, 18 km/h) use the second line |
| Air | 10 to 40 C. Charge the power bank in the shade |
| Rain | not tested yet. Treat it as splash-shy |
""")

w("06_ONE_PICTURE.md", f"""# Turning six photos into one

{BACK}You need Python with `pip install numpy scipy opencv-python`.

**Once per camera, after it is glued shut**

1. Hang it outdoors by day over flat, open ground, such as a lawn. Measure the height of the side cameras. Trees or buildings further than 30 m away should be in view.
2. Walk past it so it records. Hang it in a second spot and do it again. Four photo sets are enough.
3. Copy the photos to a folder and run `python tools/calibrate.py FOLDER 1.2`, with your height in metres at the end. It takes about ten minutes and writes `rig.json`. Keep that file with the camera.

**For every event**

`python tools/stitch.py FOLDER --rig rig.json`

Each event becomes one `_360.jpg` that phone and computer photo viewers open as a look-around picture. If `log.csv` is next to the photos, the picture is levelled with the tilt written there.

Add `--views` to also get eight ordinary flat pictures. Add `--tiles` to get 34 smaller pieces, enlarged twice, for wildlife software such as [MegaDetector](https://github.com/agentmorris/MegaDetector). It finds small animals much better that way.

## Why it needs calibrating

Cheap lenses are glued in by hand. A lens that sits a tenth of a millimetre off-centre points about 3 degrees wrong. The program finds the same spots in neighbouring pictures and works out where each lens really looks.

The side cameras also look through the wall of the clear tube, and a curved wall bends light like a weak lens: by almost nothing in the middle of the picture and by up to 4 degrees at its edge. That part does not have to be guessed. The program works it out from the size of the tube.

I tested it on {A.get('calibration', {}).get('units', 6)} simulated cameras that were built crooked on purpose. Before calibration the pictures missed each other by {A.get('calibration', {}).get('before_p95_deg', '?')} degrees at the seams. Afterwards the worst one missed by {A.get('calibration', {}).get('after_p95_worst_deg', '?')} degrees. A second test photographs a forest built in 3D through the real shape of the tube, with every light ray bent by Blender instead of by my own formula: the joined picture is within {A['scene3d']['drift_day']['median']:.1f} degrees of the true one for half of it, and within {A['scene3d']['drift_day']['p95']:.1f} degrees for 95 % of it. **No real lens has been calibrated yet.**

## What it cannot fix

The lenses sit {A['parallax']['lens_spacing_mm'][0]} to {A['parallax']['lens_spacing_mm'][1]} mm apart, so something very close looks different from each one, like closing one eye and then the other. The program looks for the distance that makes both pictures agree at each seam, which hides most of it. An animal nearer than about 0.6 m right on a seam can still look doubled. The six original photos are always kept.
""")
print("docs written")
