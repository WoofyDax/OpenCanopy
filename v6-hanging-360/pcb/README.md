# Hub board

One board, 46 x 81 mm, two layers. It joins the six camera boards, six lamps, the battery and the clock, and it carries the fuse, the lamp converter and the tilt sensor. You order it **with all parts on it**; there is nothing to solder on it.

<img src="../images/hub_board.jpg" width="340" alt="Hub board, drawn from its production files">

It has not been made yet. KiCad finds no errors, and every part was compared with the part library of the factory, but the first boards are test pieces. Measure them before you plug anything in: [TC-10](../docs/02_TEST_CASES.md).

## How to order it

You need three files from [`hub/`](hub/):

| File | What it is |
|---|---|
| `opencanopy_v6_hub_gerbers.zip` | the board itself |
| `BOM_opencanopy_v6_hub.csv` | the parts, each with its number in the factory's store |
| `CPL_opencanopy_v6_hub.csv` | where each part goes and how it is turned |

1. Open [cart.jlcpcb.com/quote](https://cart.jlcpcb.com/quote) and upload the zip. It should find 2 layers and about 46 x 81 mm. Leave everything as it is: 5 pieces, 1.6 mm thick.
2. Switch on **PCB Assembly**. Choose *Economic*, *top side*, **2 pieces**.
3. Next page: upload the BOM and the CPL file.
4. The parts list should show 16 lines, all found. If one is out of stock, take the nearest part with the same value and the same size.
5. Look at the picture of the placed parts. The dots or bars that mark pin 1 must be where they are in the picture above: this is the moment to catch a chip that is turned. The green terminal has its wire openings towards the lower edge.
6. Read the price before you pay.

I expect about **$48** for the order, plus shipping and duty: two finished boards and three bare ones. That is my sum from the factory's [price page](https://jlcpcb.com/help/article/pcb-assembly-price) of December 2026, not a quote. One camera needs one board, so an order is enough for two.

On 26 December 2026 the order page read these files correctly: two layers, 45.7 x 81.3 mm. It asked $2 for the five bare boards and offered shipping from $3.12 (Global Standard Direct Line). The price with parts shows only after you sign in. *HASL (with lead)* as surface finish cost the same as the default and copes better with damp air.

Any other factory that assembles boards can use the same three files. The part numbers are LCSC numbers, and the maker's own part number is in the BOM as well.

## What is on it

| Part | Job |
|---|---|
| Screw terminal, 3 A resettable fuse, diode | 5 V in. If + and - are swapped, the diode takes the current until the power bank or the fuse cuts it off |
| TLV62569 and coil | makes 3.3 V, up to 2 A, for the lamps. The clock and the tilt sensor get theirs from board 6 |
| Six AO3400A transistors | one switch per lamp, held off while the camera boards start |
| MMA8452Q | tilt sensor |
| Eleven pin rows | a plug for each camera board and lamp, a second one for board 6, and the place marked CLOCK, where the DS3231 module is pushed on |

[Schematic (PDF)](hub/schematic.pdf)

## Changing it

The board is written as a program. `bash run_board.sh` draws it, routes it and lets KiCad check it; `bash export_fab.sh` makes the three files and the pictures. Both need KiCad 10 and, for the routing, [Freerouting](https://github.com/freerouting/freerouting) and Java. Set `FREEROUTING` to the path of its jar file (I used 2.5.0), and `KICAD_BIN` if KiCad isn't in its usual Windows folder. The router doesn't always find the same way, so a new run can look a little different. Look at the result of the rule check before you order it.

| File | What it does |
|---|---|
| `../wiring/hub.py` | the table of plugs. Change a plug here and the wire list and the firmware check follow |
| `tools/` | general helpers for KiCad, shared with the boards of the earlier versions |
| `gen_hub.py`, `prewire.py`, `stitch.py`, `nozone_dsn.py` | draw the schematic and the board, the thick power tracks and the ground |
| `fab.py` | writes the BOM and CPL and compares every part with the factory's library (`lib/lcsc_pads.json`) |
| `copper.py` | works out how much voltage is lost in the copper |
