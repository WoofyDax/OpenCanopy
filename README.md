# OpenCanopy

A motion-triggered 360° wildlife camera that hangs in a tree. Six small cameras in a clear tube see every direction at once, by day and in complete darkness.

<p align="center"><img src="v6-hanging-360/images/hero.jpg" width="460"></p>

## [Version 6: the hanging tube](v6-hanging-360/)

This is the current design.

- Six cameras: four around, one up, one down. **Nothing is left out**
- Each camera has its own infrared lamp, so it works with no light at all
- The software undoes twist and swing when the wind moves the camera, and judges how far away the animal is
- One circuit board joins everything. **It arrives with its parts already on it**, and the rest plugs in ([order files](v6-hanging-360/pcb/))
- About $281 in parts for the first one and $223 for later ones, before shipping, with a [link for every part](v6-hanging-360/parts_list.csv)
- Battery life works out at about 28 hours on an $8 power bank

It's finished in CAD, and the real firmware runs on six simulated boards. **It hasn't been built yet.** The pictures are renderings of the CAD in front of a real forest panorama, not photos.

| Taken apart | Inside | From below |
|---|---|---|
| <img src="v6-hanging-360/images/exploded.jpg" width="170"> | <img src="v6-hanging-360/images/section.jpg" width="270"> | <img src="v6-hanging-360/images/under.jpg" width="280"> |

[Booklet (PDF)](v6-hanging-360/booklet/OpenCanopy_v6_Booklet.pdf) · [Print files](v6-hanging-360/stl/) · [CAD](v6-hanging-360/cad/) · [Wiring](v6-hanging-360/docs/04_WIRING.md) · [Circuit board](v6-hanging-360/pcb/) · [Code](v6-hanging-360/code/) · [Parts list](v6-hanging-360/parts_list.csv) · [Requirements](v6-hanging-360/docs/01_REQUIREMENTS.md) · [Test cases](v6-hanging-360/docs/02_TEST_CASES.md)

## [Version 5: the low-cost box](v5-lowcost-360/)

About **$228** in parts for the first one and about $201 for each one after. Five small ESP32 camera boards behind flat windows: four look around, one looks up. It stands on a stake and doesn't see the ground straight below. Finished design, not built.

[Booklet (PDF)](v5-lowcost-360/booklet/OpenCanopy_v5_Booklet.pdf) · [Cost research](v5-lowcost-360/docs/07_COST_RESEARCH.md)

## [Version 4: the first ESP32 edition](v4-esp32-360/)

A simpler, low-power take on the same idea. Six fixed cameras see every side at once, each has its own infrared light, and the chip checks how far away the animal is before saving. Battery life works out at about 14 hours on a small USB pack. It's a finished design that hasn't been built yet.

[Booklet (PDF)](v4-esp32-360/booklet/OpenCanopy_v4_Booklet.pdf) · [Requirements](v4-esp32-360/docs/01_REQUIREMENTS.md) · [Test cases](v4-esp32-360/docs/02_TEST_CASES.md) · [Block diagram](v4-esp32-360/images/block_diagram.svg)

## [Version 3: the Raspberry Pi camera](v3-compact-360/)

Three wide-angle cameras, a Raspberry Pi 4, battery and motion sensors inside one body, about 89 × 180 mm. Three printed parts and two custom circuit boards, with a step-by-step build guide.

[Build guide](v3-compact-360/) · [Print files](v3-compact-360/stl/) · [Circuit boards](v3-compact-360/pcb/) · [Code](v3-compact-360/code/)

## Where it's at

- Not proven in the field yet. It's a work in progress.
- The code has only been tested on a PC with fake hardware.
- None of the circuit boards of versions 3 to 6 has been manufactured yet.
- It is **not** known to be waterproof. Leak test it empty first.

## Version history

| | [Version 1](v1-pir-bracket/) | [Version 2](v2-asm20/) | [Version 3](v3-compact-360/) (Raspberry Pi) | [Version 4](v4-esp32-360/) (ESP32) | [Version 5](v5-lowcost-360/) (low-cost) | [Version 6](v6-hanging-360/) (current) |
|---|---|---|---|---|---|---|
| | <img src="v1-pir-bracket/images/step3_assembled.png" width="240"> | <img src="v2-asm20/images/step2_assembled.png" width="240"> | <img src="v3-compact-360/images/step8.png" width="240"> | <img src="v4-esp32-360/images/hero.png" width="200"> | <img src="v5-lowcost-360/images/hero.png" width="200"> | <img src="v6-hanging-360/images/hero.jpg" width="200"> |
| What | 3-way PIR sensor bracket | ASM20 3-camera holder | enclosed 360° camera, everything inside | six fixed cameras on one ESP32, each with its own night light | five small camera boards that work as one, with one looking up | six small camera boards in a hanging tube, seeing every direction |
| Camera | Ricoh Theta | 3 × IMX219-160 IR-CUT with IR flash | 3 × IMX219-160 IR-CUT with a separate IR light strip | 6 × Arducam Mega NoIR, no infrared filter | 5 × OV5640 160° night version | 6 × OV2640 160° night version |
| Computer | Raspberry Pi, placed anywhere | Raspberry Pi + camera adapter | Raspberry Pi 4 + camera adapter, inside | ESP32-S3 on a round carrier board | 5 × ESP32-S3 camera boards on one ribbon | 6 × ESP32-S3 camera boards, wired by hand |
| Printed parts | 1 | 1 | 3 | 7 | 5 | 6 |

Each folder is complete on its own.

The pictures of versions 1 to 3 are screenshots straight from CAD (OpenSCAD). Boards and sensors in them are simple stand-ins, so don't measure off them.

## License

MIT, see [LICENSE](LICENSE). Build it, change it, share it.
