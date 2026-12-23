"""Writes the markdown documents, the blank results sheet and the parts tables from spec.py, parts_list.csv and the analysis results."""
import csv, json, os
from spec import REQ, TC
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, ".."); A = json.load(open(os.path.join(R, "analysis", "results.json"))); B, D, C = A["battery"], A["dims"], A["cost"]
BOM = list(csv.DictReader(open(os.path.join(R, "parts_list.csv"), encoding="utf-8")))
def w(name, text): open(os.path.join(H, name), "w", encoding="utf-8", newline="\n").write(text.strip() + "\n")
def tab(head, rows): return "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n" + "\n".join("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows) + "\n"
BACK = "[Back to version 5](../README.md)\n\n"

w("01_REQUIREMENTS.md", "# Requirements\n\n" + BACK + "Each line starts from what the field team asked for and turns it into something you can measure. The test cases are in [02_TEST_CASES.md](02_TEST_CASES.md).\n\n" + tab(["ID", "Requirement", "Limit", "Why", "Tests", "Today"], [[r[0], r[2], r[3], r[4], r[5].replace("TC-", "TC‑"), r[6]] for r in REQ]) + "\nNumbers in square brackets are the references at the back of the [booklet](../booklet/OpenCanopy_v5_Booklet.pdf).")
done = [t for t in TC if t[6].startswith("PASS")]
w("02_TEST_CASES.md", f"# Test cases\n\n{BACK}{len(TC)} cases. {len(done)} have passed, all of them checks that run on a computer. One is partly done. The rest need hardware and have **not been run**.\n\nWrite results in [test_results.csv](test_results.csv).\n\n" + "\n".join(f"### {t[0]}: {t[1]}\n\n- **Covers:** {t[2].replace(' ', ', ')}\n- **You need:** {t[3]}\n- **Do:** {t[4]}\n- **Passes if:** {t[5]}\n- **Status:** {t[6]}" + (f". {t[7]}" if t[7] else "") + "\n" for t in TC) + "\n## Gates\n\n" + tab(["Gate", "Cases"], [["1. Order the rest of the parts", "TC-01 to TC-04, then TC-05, TC-07, TC-08, TC-09, TC-15 and TC-17 with one camera, one lamp and the power bank"], ["2. Build the full unit", "TC-06, TC-10, TC-11"], ["3. Leave the bench", "TC-12 to TC-14, TC-16, TC-18 to TC-22, TC-27, TC-30"], ["4. Go outside", "TC-23 to TC-26"], ["5. Go to the rainforest", "TC-28, TC-29"]]))
with open(os.path.join(H, "test_results.csv"), "w", newline="", encoding="utf-8") as f:
    q = csv.writer(f); q.writerow(["Case", "Title", "Requirements", "Pass rule", "Date", "Who", "Measured", "Pass or fail", "Notes"]); [q.writerow([t[0], t[1], t[2], t[5], "2026-12-23" if t[6].startswith("PASS") else "", "", t[7], "pass (computer)" if t[6].startswith("PASS") else "partly run" if t[6].startswith("PARTLY") else "", ""]) for t in TC]

w("03_PARTS_CHECK.md", "# What was checked about each part\n\n" + BACK + "A part that fits on paper can still surprise you, so each risky one has a small test before you buy the rest.\n\n" + tab(["Part", "What was checked", "Price", "Link"], [[f"{b['Qty']} x {b['Part']}" + (f" ({b['Maker number or listing']})" if b["Maker number or listing"] and "pcb" not in b["Maker number or listing"] else ""), b["What was checked"] or "-", f"${float(b['Unit USD']):.2f} each, {b['Price status']}", f"[page]({b['Link']})" if b["Link"] else "-"] for b in BOM]) + """
## Still unknown, most important first

| What | Why it matters | Settled by |
|---|---|---|
| Does the "850 nm" OV5640 camera really see infrared? | everything at night depends on it. The seller says so; I found no independent test | TC-07 and TC-17, one camera |
| How wide is a "160 degree" lens really? | five cameras cover every direction only if it is at least 103 degrees wide | TC-07, one camera and a wall |
| Does your power bank stay on? | if it switches off, the camera is dead until somebody presses its button | TC-15, 72 hours on a shelf |
| Exact size of the camera board that arrives | makers differ by a millimetre or so; the circuit board has slotted holes for that | coupon 4 |
| Lamp current and size | sets the peak load and how the lamp is taped in | TC-08, one lamp |
| Outside shape of the motion sensor | hole in the wall | coupon 2 |
| Shipping and import duty | several parts come from China; neither is in the total | the order page |

## Buying the right camera

Listings mix two versions of the same module. **650 nm** is the normal one with an infrared-blocking filter and is blind at night. You want the one marked **850 nm** or **night vision**. Buyers have been sent the wrong one before, so test the first with a TV remote: point the remote at the lens and press a button. A bright dot in the picture means it sees infrared.
""")

w("04_WIRING.md", "# Wiring\n\n" + BACK + """![Block diagram](../images/block_diagram.svg)

There are five identical [node boards](../pcb/). Each carries one camera board, two motion sensors and one lamp. A 10-wire ribbon with press-on connectors joins all five.

## Give each board its number

Put a blob of solder on the small jumpers:

| Board | Looks | ID1 | ID2 | ID4 | Extra parts |
|---|---|---|---|---|---|
| 1 | front | open | open | open | clock, card reader, lamp regulator, fuse, battery lead, R8, R9, R10 |
| 2 | left | **closed** | open | open | none |
| 3 | back | open | **closed** | open | none |
| 4 | right | **closed** | **closed** | open | none |
| 5 | straight up | open | open | **closed** | none |

Seen from above, the boards go round counter-clockwise.

## Plugs

""" + tab(["On the board", "Goes to", "Pins, starting at the square pad"], [["MOTION A", "the sensor that looks the same way as the camera", "3.3 V, signal, GND"], ["MOTION B", "the sensor on the corner to the left of it (seen from outside: to the right). Board 5 has none", "3.3 V, signal, GND"], ["LAMP", "that camera's lamp", "+, -"], ["RIBBON", "all five boards, red stripe at the square pad", "5 V, 5 V, GND, GND, wake, GND, talk A, 3.3 V lamp, talk B, 3.3 V lamp"], ["CLOCK (board 1)", "small DS3231 board, plugs straight on", "+, D, C, -, -"], ["CARD (board 1)", "microSD reader pins 1 to 6 (3V, GND, CLK, DO, DI, CS)", "through the potted hole into the service bay"], ["REG (board 1)", "Adafruit 4920, body towards the antenna end", "EN, IN, 3.3 V, GND"], ["5V GND (board 1)", "lead from the power bank", "check polarity with a meter first"]]) + "\n## ESP32-S3 pins\n\n" + tab(["Function", "GPIO"], [["Motion sensor A, B", "1, 14"], ["Shared wake wire", "21"], ["Lamp switch", "47"], ["Talk wire A (board 1 speaks), B (the others answer)", "42, 41"], ["Card clock, command, data (board 1); number jumpers (boards 2 to 5)", "39, 38, 40"], ["Clock SDA, SCL (board 1)", "19, 20"], ["Camera ribbon, fixed on the camera board", "4 to 13 and 15 to 18"]]) + """
`code/test/check_pins.py` compares this list with the circuit board and the firmware.

## Before the first power-on

1. Meter between 5 V and GND on the ribbon: no short.
2. Cover the red power light on every camera board with a dot of black tape. It never goes out, and you do not want it near a lens.
3. Power **one** board over USB, on its own. It should print its number and "camera=ok".
4. Add the ribbon and one board at a time. Board 1 writes what it finds to `boot.txt`.
5. Leave the USB cable out once the battery is connected. Pins 19 and 20 belong to the clock on board 1, so use the socket marked USB-UART, not USB-OTG.
""")

w("05_FIELD_CARD.md", f"""# Field card

Print this page and keep it in the case.

**Set up**

1. Full power bank and empty card in the bottom bay. Twist it on until it stops.
2. Stake, clamp or hang it. No tree trunk, leaf or rope in front of any window.
3. Make it level. One degree of tilt moves the distance estimate by about 9 % at 3 m.
4. Measure from the ground to the middle of the side windows. That number goes in `config.txt` as `lens_height_m`.
5. Wipe all ten windows.
6. Look into the front window from above: **five green blinks** means ready.

| Light at start-up | Meaning |
|---|---|
| green, 5 times | everything works |
| red | no card |
| blue | clock is not set |
| amber | two or more cameras missing. The others still record |

**Every 8 hours**

1. Dry your hands.
2. Twist the bay off. Swap the card. Swap the power bank and charge the empty one.
3. Twist it back on. Wait for green.
4. Never open the top. The lenses stay sealed.

**Hanging in a tree?** Turn it upside down, hang it by the three cord eyes and set `upside_down=1`. The fifth camera now looks straight down.

**Lizards and frogs?** They hardly set off motion sensors. Leave `check_min=5` on, or lower it to 2 for one night.

**Setting the clock** (once): put a file called `settime.txt` on the card with one line like `2027-05-14 18:30:00`, and switch on at that moment.

**Limits**

| | |
|---|---|
| Battery | {B['worst_10']:.0f} to {B['best_10']:.0f} h at 10 events an hour (calculated) |
| Best distance | 0.7 to 4 m; at night plan for 3 m straight ahead of a window, 2 m between two windows |
| Not seen | a cone straight below, where the mount is |
| Air | 10 to 40 C. Charge the power bank in the shade |
| Rain | not tested yet. Treat it as splash-shy |
""")

w("06_ONE_PICTURE.md", f"""# Turning five photos into one

{BACK}You need Python with `pip install numpy scipy opencv-python`.

**Once per camera, after it is glued shut**

1. Stand it outdoors by day. Trees or buildings further than 30 m away should be in view.
2. Walk past it so it records. Move it to a second spot and do it again. Four photo sets are enough.
3. Copy the photos to a folder and run `python tools/calibrate.py FOLDER`. It takes a few minutes and writes `rig.json`. Keep that file with the camera.

**For every event**

`python tools/stitch.py FOLDER --rig rig.json`

Each event becomes one `_360.jpg` that phone and computer photo viewers open as a look-around picture. Black means no camera looks there.

## Why it needs calibrating

Cheap lenses are glued in by hand. A lens that sits a tenth of a millimetre off-centre points about 3 degrees wrong. The program finds the same spots in neighbouring pictures and works out where each lens really looks.

I tested it on {A.get('calibration', {}).get('units', 6)} simulated cameras that were built crooked on purpose. Before calibration the pictures missed each other by {A.get('calibration', {}).get('before_p95_deg', '?')} degrees at the seams. Afterwards the worst one missed by {A.get('calibration', {}).get('after_p95_worst_deg', '?')} degrees. **No real lens has been calibrated yet.**

## What it cannot fix

The lenses sit {A['parallax']['lens_spacing_mm']} mm apart, so something very close looks different from each one, like closing one eye and then the other. The program looks for the distance that makes both pictures agree at each seam, which hides most of it. An animal nearer than about 0.6 m right on a seam can still look doubled. The five original photos are always kept.
""")
print("docs written")
