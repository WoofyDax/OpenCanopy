# PIR breakout board

A tiny 30 × 26 mm, 2-layer board so the sensor wires aren't all twisted together on the Pi header. For version 1. It is optional.

<img src="pir_breakout_layout.svg" width="350">

- `J1` (5 pins, to the Pi): 5V, GND, PIR1, PIR2, PIR3
- `J2` `J3` `J4` (3 pins, one per sensor): 5V, OUT, GND

Upload `pir_breakout_gerbers.zip` to any PCB maker. Solder on straight 2.54 mm pin headers. It passes KiCad's design rule check, but it **has not been manufactured or tested**. There's no schematic file, the pin list above is the whole circuit.
