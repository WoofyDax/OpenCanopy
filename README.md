# OpenCanopy

A motion-triggered 360° wildlife camera. Three wide-angle cameras in a clear tube, with PIR sensors that wake it up when something walks past.

<p align="center"><img src="v3-compact-360/images/step8.png" width="480"></p>

## [Build guide: version 3](v3-compact-360/)

This is the current design and the one to build.

- 3 × IMX219-160 IR-CUT cameras, spaced to see all the way round
- Raspberry Pi 4, battery and PIR sensors all inside one body, about 89 × 180 mm
- IR light strip for night
- 3 printed parts
- 2 custom circuit boards, with firmware and Pi code

| Base | Cameras | Lid | Closing it up |
|---|---|---|---|
| <img src="v3-compact-360/images/step3.png" width="200"> | <img src="v3-compact-360/images/step4.png" width="200"> | <img src="v3-compact-360/images/step5.png" width="200"> | <img src="v3-compact-360/images/step7.png" width="200"> |

[Print files](v3-compact-360/stl/) · [CAD](v3-compact-360/cad/) · [Circuit boards](v3-compact-360/pcb/) · [Code](v3-compact-360/code/) · [Parts list](v3-compact-360/parts_list.csv)

## [New: version 5, the low-cost edition](v5-lowcost-360/)

About **$228** in parts for the first one and about $201 for each one after, or $206 with four cameras. Five small ESP32 camera boards work as one: four look around, one looks up, and a program joins the photos into a single 360° picture. It sees more of what's above and below than any earlier version, and battery life works out at about 28 hours on a $9 power bank. It's a finished design that hasn't been built yet.

[Booklet (PDF)](v5-lowcost-360/booklet/OpenCanopy_v5_Booklet.pdf) · [Cost research](v5-lowcost-360/docs/07_COST_RESEARCH.md) · [Requirements](v5-lowcost-360/docs/01_REQUIREMENTS.md) · [Test cases](v5-lowcost-360/docs/02_TEST_CASES.md) · [Block diagram](v5-lowcost-360/images/block_diagram.svg)

## [Also here: version 4, the first ESP32 edition](v4-esp32-360/)

A simpler, low-power take on the same idea. Six fixed cameras see every side at once, each has its own infrared light, and the chip checks how far away the animal is before saving. Battery life works out at about 14 hours on a small USB pack. It's a finished design that hasn't been built yet.

[Booklet (PDF)](v4-esp32-360/booklet/OpenCanopy_v4_Booklet.pdf) · [Requirements](v4-esp32-360/docs/01_REQUIREMENTS.md) · [Test cases](v4-esp32-360/docs/02_TEST_CASES.md) · [Block diagram](v4-esp32-360/images/block_diagram.svg)

## Where it's at

- Not proven in the field yet. It's a work in progress.
- The code has only been tested on a PC with fake hardware.
- The circuit boards haven't been manufactured.
- It is **not** known to be waterproof. Leak test it empty first.

## Version history

| | [Version 1](v1-pir-bracket/) | [Version 2](v2-asm20/) | [Version 3](v3-compact-360/) (current) | [Version 4](v4-esp32-360/) (ESP32) | [Version 5](v5-lowcost-360/) (low-cost) |
|---|---|---|---|---|---|
| | <img src="v1-pir-bracket/images/step3_assembled.png" width="240"> | <img src="v2-asm20/images/step2_assembled.png" width="240"> | <img src="v3-compact-360/images/step8.png" width="240"> | <img src="v4-esp32-360/images/hero.png" width="200"> | <img src="v5-lowcost-360/images/hero.png" width="200"> |
| What | 3-way PIR sensor bracket | ASM20 3-camera holder | enclosed 360° camera, everything inside | six fixed cameras on one ESP32, each with its own night light | five small camera boards that work as one, with one looking up |
| Camera | Ricoh Theta | 3 × IMX219-160 IR-CUT with IR flash | 3 × IMX219-160 IR-CUT with a separate IR light strip | 6 × Arducam Mega NoIR, no infrared filter | 5 × OV5640 160° night version |
| Computer | Raspberry Pi, placed anywhere | Raspberry Pi + camera adapter | Raspberry Pi 4 + camera adapter, inside | ESP32-S3 on a round carrier board | 5 × ESP32-S3 camera boards on one ribbon |
| Printed parts | 1 | 1 | 3 | 7 | 5 |

Each folder is complete on its own.

The pictures in the guides are screenshots straight from CAD (OpenSCAD). Boards and sensors in them are simple stand-ins, so don't measure off them.

## License

MIT, see [LICENSE](LICENSE). Build it, change it, share it.
