# Wiring

[Back to version 6](../README.md)

![Block diagram](../images/block_diagram.svg)

**There is no custom circuit board.** Wires are soldered straight to the numbered holes of the six camera boards. Two pieces of stripboard, cut from one $12 sheet, do the rest.

## Wires on every camera board

The pin number is printed next to each hole. Use the 40 cm socket-to-socket ribbon and cut each wire to the length in the table: one socket end for the plug, one bare end to solder. The leftovers make the links on the stripboards.

| Hole | Connection | Goes to |
|---|---|---|
| 5V | 5V | hub plug pin 1 |
| GND | GND | hub plug pin 2, and the GND pin of its motion sensors |
| 21 | TRIG | hub plug pin 3 |
| 42 | BUS_A | hub plug pin 4 |
| 41 | BUS_B | hub plug pin 5 |
| 47 | GATE | hub plug pin 6 |
| 3V3 | 3V3 | + pin of its motion sensors |
| 1 | MOTION_A | signal pin of the first motion sensor |
| 14 | MOTION_B | signal pin of the second motion sensor (boards 1 to 4) |

Boards 5 and 6 have one motion sensor each, so they use no wire on pin 14.

Board 6 leads the others and gets seven more wires:

| Hole | Connection | Goes to |
|---|---|---|
| 3V3 | 3V3 | clock board plug pin 1 |
| 19 | SDA | clock board plug pin 2 |
| 20 | SCL | clock board plug pin 3 |
| GND | GND | clock board plug pin 5 |
| 39 | SD_CLK | clock board plug pin 6 |
| 40 | SD_D0 | clock board plug pin 7 |
| 38 | SD_CMD | clock board plug pin 8 |

| Board | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Looks | front | left, turned on edge | back | right, turned on edge | straight up | straight down |

Seen from above, boards 1 to 4 go round counter-clockwise. Their numbers are engraved in the lower cap.

## How long each wire has to be

Measured along its way through the CAD model by `wiring/harness.py`, with some room to work. A bit longer is fine, shorter is not. Every single wire is in [harness.csv](../wiring/harness.csv).

| Wires | How many | Length, mm |
|---|---|---|
| Board 1 to hub | 6 | 100 to 132 |
| Board 1 to sensors | 6 | 156 to 211 |
| Lamp 1 | 2 | 167 to 170 |
| Board 2 to hub | 6 | 112 to 145 |
| Board 2 to sensors | 6 | 173 to 210 |
| Lamp 2 | 2 | 179 to 181 |
| Board 3 to hub | 6 | 117 to 156 |
| Board 3 to sensors | 6 | 156 to 211 |
| Lamp 3 | 2 | 247 |
| Board 4 to hub | 6 | 112 to 140 |
| Board 4 to sensors | 6 | 173 to 210 |
| Lamp 4 | 2 | 214 to 215 |
| Board 5 | 6 | 35 to 60 |
| Extension to the top cap | 8 | 257 to 268 |
| Board 5 to sensors | 3 | 40 to 80 |
| Lamp 5 | 2 | 52 |
| Board 6 to hub | 6 | 107 to 121 |
| Board 6 to sensors | 3 | 129 to 169 |
| Lamp 6 | 2 | 84 |
| Board 6 to clock | 7 | 147 to 180 |
| Card reader | 6 | 53 to 62 |
| Battery lead | 2 | 166 |


**The top cap needs its own joints.** It goes on after the tube, and by then nobody can reach the hub any more. So board 5 and lamp 5 get short wires that end in sockets, and eight pin-to-socket wires (30 cm, uncut) run from their places on the hub up through the tube. They are plugged together at the top, just before the cap goes on. The same goes for the 24 wires from boards 1 to 4 to the ring of motion sensors.

## Hub board (46 x 81 mm)

![Hub, parts side](../images/stripboard_hub.svg)

![Hub, copper side](../images/stripboard_hub_copper.svg)

The six transistors must face the way the picture shows: metal tab to the right for lamps 1 to 3, to the left for lamps 4 to 6.

In the tube the hub stands upright with its parts to the front and the **5 V input at the top left**. Three M3 screws with washers hold it at the edges. Trim the solder tails on the back to 1.5 mm, because board 6 sits right behind it.

## Clock board (28 x 58 mm)

![Clock board, parts side](../images/stripboard_clock.svg)

![Clock board, copper side](../images/stripboard_clock_copper.svg)

It stands upright in the tube with its parts facing camera 1, card reader wires at the bottom. Two M3 x 6 screws with washers hold it; put in the lower one before you plug on the clock.

Every joint is listed in [connections.csv](../wiring/connections.csv). `wiring/stripboard.py` draws these pictures and checks them: it follows every strip, cut and wire and compares the result with the list of connections. Then it leaves out each cut and each wire in turn, to make sure the check would notice.

## Give each board its number

Flash the same program on all six (`pio run -t upload`, socket marked USB-UART). Open the serial monitor and type the number, 1 to 6. The board remembers it.

## Before the first power-on

1. Meter between 5 V and GND on the hub: no short.
1. With everything plugged in and one lamp lit, the hub must still get 4.2 V or more. If not, shorten the battery cable or use thicker wire.
2. Meter along every line of the wiring list.
3. Cover the red power light on every camera board with a dot of black tape. It never goes out, and you do not want it near a lens.
4. Power **one** board over USB, on its own. It should print its number and "camera=ok".
5. Plug the boards into the hub one at a time. Board 6 writes what it finds to `boot.txt`.
6. Leave the USB cable out once the battery is connected. On board 6 the pins of the second USB socket (19 and 20) belong to the clock.
7. Once everything hangs together, put an empty file called `setlevel.txt` on the card, let the camera hang still and switch it on. It remembers this as "straight".
