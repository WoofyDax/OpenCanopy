# Carrier board

[Back to version 4](../README.md)

Round, 73 mm, two layers. The ESP32-S3 DevKit plugs in on two 22-pin sockets and everything else plugs in around it.

<img src="carrier/pcb_top_render.png" width="460">

**Never made.** KiCad's checks come back with 0 electrical errors, 0 layout errors and nothing unconnected.

- `carrier/opencanopy_v4_carrier_gerbers.zip`: send this to the board factory. 2 layers, 1.6 mm, any colour.
- `carrier/BOM_opencanopy_v4_carrier.csv`: parts to solder.
- `carrier/opencanopy_v4_carrier.kicad_sch` and `.kicad_pcb`: open in KiCad 10. [Schematic as PDF](carrier/schematic.pdf).
- `gen_carrier.py`, `stitch.py`, `run_board.sh`: how the board was generated. They need helper scripts that are not in this folder, so treat the KiCad files as the source.

Solder order: 0805 resistors and capacitors, the three SOT-23 transistors, the fuse, then sockets, headers and the two tall capacitors. Mind the + marks.

The two 9 mm holes are for the posts that hold the camera together.
