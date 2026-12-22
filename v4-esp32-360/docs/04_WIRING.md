# Wiring

[Back to version 4](../README.md)

![Block diagram](../images/block_diagram.svg)

Everything plugs into the [carrier board](../pcb/). Names and pin order are printed on it.

## Connectors

| On the board | Goes to | Pins, starting at the square pad |
|---|---|---|
| CAM0 to CAM5 | cameras. 0, 2, 4 are the lower tier, 1, 3, 5 the upper tier | 3.3 V, GND, SCK, MISO, MOSI, CS |
| PIR0 to PIR5 | motion sensor on the same side as that camera | signal, 3.3 V, GND |
| LAMP03, LAMP14, LAMP25 | two lamps each, on opposite sides | +, -, +, - |
| 3V G CK D0 CM D3 | microSD breakout pins 1 to 6 (3V, GND, CLK, DO, DI, CS) | straight across, through the potted hole |
| RTC | clock breakout pins 1 to 4 | 3.3 V, GND, SCL, SDA |
| REG 4920 | the 3.3 V converter plugs in here, body towards the antenna end | EN, IN, 3.3 V, GND |
| +5V, GND | battery lead, 20 AWG, through the potted hole | check polarity with a meter first |

## ESP32-S3 pins

| Function | GPIO |
|---|---|
| Motion sensors 0 to 5 | 1, 2, 3, 4, 5, 6 |
| Bus A clock, out, in (cameras 0, 2, 4) | 12, 11, 13 |
| Bus B clock, out, in (cameras 1, 3, 5) | 40, 41, 42 |
| Camera selects 0 to 5 | 10, 39, 14, 21, 9, 47 |
| Lamps 0+3, 1+4, 2+5 | 18, 8, 7 |
| Camera and lamp supply on | 46 |
| Card clock, command, data | 15, 16, 17 |
| Clock SCL, SDA | 0, 48 |

`code/test/check_pins.py` compares this list with the board and the firmware.

## Before the first power-on

1. Meter between +5V and GND: no short.
2. Power the board **without** cameras. Check 5 V at the ESP32 socket and 0 V on the camera supply until the firmware starts.
3. Plug in one camera and check VCC and GND at its connector before trusting the cable.
4. Then add the rest one at a time and read `boot.txt`.

Use a v1.1 DevKitC-1. On v1.0 boards the colour LED sits on GPIO 48, which this design uses for the clock.
