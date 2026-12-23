# Wiring

[Back to version 5](../README.md)

![Block diagram](../images/block_diagram.svg)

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

| On the board | Goes to | Pins, starting at the square pad |
|---|---|---|
| MOTION A | the sensor that looks the same way as the camera | 3.3 V, signal, GND |
| MOTION B | the sensor on the corner to the left of it (seen from outside: to the right). Board 5 has none | 3.3 V, signal, GND |
| LAMP | that camera's lamp | +, - |
| RIBBON | all five boards, red stripe at the square pad | 5 V, 5 V, GND, GND, wake, GND, talk A, 3.3 V lamp, talk B, 3.3 V lamp |
| CLOCK (board 1) | small DS3231 board, plugs straight on | +, D, C, -, - |
| CARD (board 1) | microSD reader pins 1 to 6 (3V, GND, CLK, DO, DI, CS) | through the potted hole into the service bay |
| REG (board 1) | Adafruit 4920, body towards the antenna end | EN, IN, 3.3 V, GND |
| 5V GND (board 1) | lead from the power bank | check polarity with a meter first |

## ESP32-S3 pins

| Function | GPIO |
|---|---|
| Motion sensor A, B | 1, 14 |
| Shared wake wire | 21 |
| Lamp switch | 47 |
| Talk wire A (board 1 speaks), B (the others answer) | 42, 41 |
| Card clock, command, data (board 1); number jumpers (boards 2 to 5) | 39, 38, 40 |
| Clock SDA, SCL (board 1) | 19, 20 |
| Camera ribbon, fixed on the camera board | 4 to 13 and 15 to 18 |

`code/test/check_pins.py` compares this list with the circuit board and the firmware.

## Before the first power-on

1. Meter between 5 V and GND on the ribbon: no short.
2. Cover the red power light on every camera board with a dot of black tape. It never goes out, and you do not want it near a lens.
3. Power **one** board over USB, on its own. It should print its number and "camera=ok".
4. Add the ribbon and one board at a time. Board 1 writes what it finds to `boot.txt`.
5. Leave the USB cable out once the battery is connected. Pins 19 and 20 belong to the clock on board 1, so use the socket marked USB-UART, not USB-OTG.
