"""Writes the markdown documents, the blank results sheet and the README tables from spec.py, parts_list.csv and the analysis results."""
import csv, json, os
from spec import REQ, TC
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, ".."); A = json.load(open(os.path.join(R, "analysis", "results.json"))); B, D = A["battery"], A["dims"]
BOM = list(csv.DictReader(open(os.path.join(R, "parts_list.csv"), encoding="utf-8"))); pin = json.load(open(os.path.join(R, "pcb", "carrier", "pinmap.json"))); net = {n: g for j in pin.values() for g, n in j if n and isinstance(g, int)}
def w(name, text): open(os.path.join(H, name), "w", encoding="utf-8", newline="\n").write(text.strip() + "\n")
def tab(head, rows): return "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n" + "\n".join("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows) + "\n"

w("01_REQUIREMENTS.md", "# Requirements\n\n[Back to version 4](../README.md)\n\nEach line starts from what the field team asked for and turns it into something you can measure. The test cases are in [02_TEST_CASES.md](02_TEST_CASES.md).\n\n" + tab(["ID", "Requirement", "Limit", "Why", "Tests", "Today"], [[r[0], r[2], r[3], r[4], r[5].replace("TC-", "TC‑"), r[6]] for r in REQ]) + "\nNumbers in square brackets are the references at the back of the [booklet](../booklet/OpenCanopy_v4_Booklet.pdf).")
done = [t for t in TC if t[6].startswith("PASS")]
w("02_TEST_CASES.md", f"# Test cases\n\n[Back to version 4](../README.md)\n\n30 cases. {len(done)} have passed, all of them checks that run on a computer. One is partly done. The rest need hardware and have **not been run**.\n\nWrite results in [test_results.csv](test_results.csv).\n\n" + "\n".join(f"### {t[0]}: {t[1]}\n\n- **Covers:** {t[2].replace(' ', ', ')}\n- **You need:** {t[3]}\n- **Do:** {t[4]}\n- **Passes if:** {t[5]}\n- **Status:** {t[6]}" + (f". {t[7]}" if t[7] else "") + "\n" for t in TC) + "\n## Gates\n\n" + tab(["Gate", "Cases"], [["1. Order the rest of the parts", "TC-01 to TC-04, then TC-07, TC-08, TC-09 and TC-17 with one camera and one lamp"], ["2. Build the full unit", "TC-05, TC-06, TC-10, TC-11"], ["3. Leave the bench", "TC-12 to TC-16, TC-18 to TC-22, TC-27, TC-30"], ["4. Go outside", "TC-23 to TC-26"], ["5. Go to the rainforest", "TC-28, TC-29"]]))
with open(os.path.join(H, "test_results.csv"), "w", newline="", encoding="utf-8") as f:
    q = csv.writer(f); q.writerow(["Case", "Title", "Requirements", "Pass rule", "Date", "Who", "Measured", "Pass or fail", "Notes"]); [q.writerow([t[0], t[1], t[2], t[5], "2026-12-22" if t[6].startswith("PASS") else "", "", t[7], "pass (computer)" if t[6].startswith("PASS") else "partly run" if t[6].startswith("PARTLY") else "", ""]) for t in TC]

w("03_PARTS_CHECK.md", "# What was checked about each part\n\n[Back to version 4](../README.md)\n\nChecked against the maker's or seller's own pages and files. A part that fits on paper can still surprise you, so each risky one has a small test before you buy the rest.\n\n" + tab(["Part", "What was checked", "Price", "Link"], [[f"{b['Qty']} x {b['Part']}" + (f" ({b['Maker number']})" if b["Maker number"] and "carrier" not in b["Maker number"] and "pcb" not in b["Maker number"] else ""), b["What was checked"] or "-", f"${float(b['Unit USD']):.2f} each, {b['Price status']}", f"[page]({b['Link']})" if b["Link"] else "-"] for b in BOM]) + """
## Still unknown

| What | Why it matters | Settled by |
|---|---|---|
| Lamp board current and size | sets the peak load and the bracket | TC-08, one lamp |
| Where the cable leaves the camera board, and lens holder size | pocket and cable window | coupon 1, one camera |
| Exact shape of the motion sensor lens | hole in the cap | coupon 2, one sensor |
| NoIR camera price and stock | $180 of the budget | the order page |
| How well any of this sees at 3 m in real darkness | the whole point | TC-17 |
| Which edge of the battery pack has the sockets | the bay leaves 17 mm for a right-angle plug on one side | hold the pack against the printed bay |
""")

w("04_WIRING.md", "# Wiring\n\n[Back to version 4](../README.md)\n\n![Block diagram](../images/block_diagram.svg)\n\nEverything plugs into the [carrier board](../pcb/). Names and pin order are printed on it.\n\n## Connectors\n\n" + tab(["On the board", "Goes to", "Pins, starting at the square pad"], [["CAM0 to CAM5", "cameras. 0, 2, 4 are the lower tier, 1, 3, 5 the upper tier", "3.3 V, GND, SCK, MISO, MOSI, CS"], ["PIR0 to PIR5", "motion sensor on the same side as that camera", "signal, 3.3 V, GND"], ["LAMP03, LAMP14, LAMP25", "two lamps each, on opposite sides", "+, -, +, -"], ["3V G CK D0 CM D3", "microSD breakout pins 1 to 6 (3V, GND, CLK, DO, DI, CS)", "straight across, through the potted hole"], ["RTC", "clock breakout pins 1 to 4", "3.3 V, GND, SCL, SDA"], ["REG 4920", "the 3.3 V converter plugs in here, body towards the antenna end", "EN, IN, 3.3 V, GND"], ["+5V, GND", "battery lead, 20 AWG, through the potted hole", "check polarity with a meter first"]]) + "\n## ESP32-S3 pins\n\n" + tab(["Function", "GPIO"], [["Motion sensors 0 to 5", ", ".join(str(net[f"PIR{i}"]) for i in range(6))], ["Bus A clock, out, in (cameras 0, 2, 4)", f"{net['SCK_A']}, {net['MOSI_A']}, {net['MISO_A']}"], ["Bus B clock, out, in (cameras 1, 3, 5)", f"{net['SCK_B']}, {net['MOSI_B']}, {net['MISO_B']}"], ["Camera selects 0 to 5", ", ".join(str(net[f"CS{i}"]) for i in range(6))], ["Lamps 0+3, 1+4, 2+5", f"{net['IR_A']}, {net['IR_B']}, {net['IR_C']}"], ["Camera and lamp supply on", net["CAM_EN"]], ["Card clock, command, data", f"{net['SD_CLK']}, {net['SD_CMD']}, {net['SD_D0']}"], ["Clock SCL, SDA", f"{net['SCL']}, {net['SDA']}"]]) + "\n`code/test/check_pins.py` compares this list with the board and the firmware.\n\n## Before the first power-on\n\n1. Meter between +5V and GND: no short.\n2. Power the board **without** cameras. Check 5 V at the ESP32 socket and 0 V on the camera supply until the firmware starts.\n3. Plug in one camera and check VCC and GND at its connector before trusting the cable.\n4. Then add the rest one at a time and read `boot.txt`.\n\nUse a v1.1 DevKitC-1. On v1.0 boards the colour LED sits on GPIO 48, which this design uses for the clock.")

w("05_FIELD_CARD.md", f"""# Field card

Print this page and keep it in the case.

**Set up**

1. Fresh battery and empty card in the bottom bay. Twist it on until it stops.
2. Stake, clamp or hang it. No tree trunk, leaf or rope in front of any lens.
3. Make it level. One degree of tilt moves the distance estimate by about 9 % at 3 m.
4. Measure from the ground to the bottom of the camera. That number goes in `config.txt` as `mount_height_m`.
5. Look at the light: **five green blinks** means ready.

| Light at start-up | Meaning |
|---|---|
| green, 5 times | everything works |
| red | no card |
| blue | clock is not set |
| amber | a camera is missing. The others still record |

**Every 8 hours**

1. Dry your hands. Keep the camera upright.
2. Twist the bay off. Swap the card. Swap the battery.
3. Twist it back on. Wait for green.
4. Never open the top. The lenses stay sealed.

**Setting the clock** (once): put a file called `settime.txt` on the card with one line like `2027-05-14 18:30:00`, and switch on at that moment.

**Limits**

| | |
|---|---|
| Battery | {B['worst_10']:.0f} to {B['best_10']:.0f} h at 10 events an hour (calculated) |
| Best distance | 1 to 4 m; at night plan for 3 m |
| Air | 10 to 40 C. Charge the pack in the shade, below 45 C |
| Rain | not tested yet. Treat it as splash-shy |
""")
print("docs written")
