# Node board

[Back to version 5](../README.md)

34 × 63 mm, two layers. One camera needs five of these, and five is the smallest order at most board makers.

<img src="node/pcb_top_render.png" width="320"> <img src="node/pcb_bottom_render.png" width="320">

**Never made.** KiCad's checks come back with 0 electrical errors, 0 layout errors and nothing unconnected. Two warnings are left on purpose: the camera board's holes are stretched into slots, because makers differ by about a millimetre in width.

- `node/opencanopy_v5_node_gerbers.zip`: send this to the board factory. 2 layers, 1.6 mm, any colour.
- `node/BOM_opencanopy_v5_node.csv`: parts to solder. Everything in the BOARD1_ONLY group goes on one board only.
- `node/opencanopy_v5_node.kicad_sch` and `.kicad_pcb`: open in KiCad 10. [Schematic as PDF](node/schematic.pdf).
- `gen_node.py`, `stitch.py`, `run_board.sh`: how the board was generated. They need helper scripts that are not in this folder, so treat the KiCad files as the source.

**Which side is which.** Resistors, the transistor, the ribbon plug, the clock and the regulator go on the side with the big "OpenCanopy v5" print. The camera board and the three sensor plugs go on the other side.

Solder order: 0805 resistors and capacitors, the SOT-23 transistor, the fuse, the ribbon header, the sensor plugs, the round capacitor, and the camera board last. Trim the pins behind the camera board flush, so they don't touch it.

No custom board? The same connections are listed in [wiring](../docs/04_WIRING.md) and can be made on stripboard.
