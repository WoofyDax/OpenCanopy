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

## Where it's at

- Not proven in the field yet. It's a work in progress.
- The code has only been tested on a PC with fake hardware.
- The circuit boards haven't been manufactured.
- It is **not** known to be waterproof. Leak test it empty first.

## Version history

| | [Version 1](v1-pir-bracket/) | [Version 2](v2-asm20/) | [Version 3](v3-compact-360/) (current) |
|---|---|---|---|
| | <img src="v1-pir-bracket/images/step3_assembled.png" width="240"> | <img src="v2-asm20/images/step2_assembled.png" width="240"> | <img src="v3-compact-360/images/step8.png" width="240"> |
| What | 3-way PIR sensor bracket | ASM20 3-camera holder | enclosed 360° camera, everything inside |
| Camera | Ricoh Theta | 3 × IMX219-160 IR-CUT with IR flash | 3 × IMX219-160 IR-CUT with a separate IR light strip |
| Computer | Raspberry Pi, placed anywhere | Raspberry Pi + camera adapter | Raspberry Pi 4 + camera adapter, inside |
| Printed parts | 1 | 1 | 3 |

Each folder is complete on its own.

The pictures in the guides are screenshots straight from CAD (OpenSCAD). Boards and sensors in them are simple stand-ins, so don't measure off them.

## License

MIT, see [LICENSE](LICENSE). Build it, change it, share it.
