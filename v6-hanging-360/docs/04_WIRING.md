# Wiring

[Back to version 6](../README.md)

![Block diagram](../images/block_diagram.svg)

**One board does all the joining, and it comes finished from a factory.** The clock module and the battery lead go straight onto it, and every camera board and lamp gets a plug on it. What is left to solder is 81 wires, each into a hole with its number printed next to it, or onto a lamp.

## Wires on every camera board

The pin number is printed next to each hole. Each wire has a socket at one end, for the plug, and a bare end to solder. Up to 18 cm: cut the wires of the 40 cm socket-to-socket ribbon in half. Longer than that: take the 30 cm pin-to-socket ribbon and cut the pin off. Set eight wires of that second ribbon aside first, because they are used uncut.

| Hole | Connection | Goes to |
|---|---|---|
| 5V | +5V | hub plug P1, pin 5V |
| GND | GND | hub plug P1, pin GND, and the GND pin of both motion sensors |
| 21 | TRIG | hub plug P1, pin 21 |
| 42 | BUS_A | hub plug P1, pin 42 |
| 41 | BUS_B | hub plug P1, pin 41 |
| 47 | GATE | hub plug P1, pin 47 |
| 3V3 | +3V3 | + pin of both motion sensors |
| 1 | MOTION_A | signal pin of the first motion sensor |
| 14 | MOTION_B | signal pin of the second motion sensor (boards 1 to 4) |

Boards 5 and 6 have one motion sensor each, so they use no wire on pin 14.

Board 6 leads the others and gets three more wires, for the clock and the tilt sensor:

| Hole | Connection | Goes to |
|---|---|---|
| 3V3 | +3V3 | hub plug P7, pin 3V3 |
| 19 | SDA | hub plug P7, pin 19 |
| 20 | SCL | hub plug P7, pin 20 |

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
| Lamp 1 | 2 | 164 to 167 |
| Board 2 to hub | 6 | 112 to 145 |
| Board 2 to sensors | 6 | 173 to 210 |
| Lamp 2 | 2 | 177 to 179 |
| Board 3 to hub | 6 | 117 to 156 |
| Board 3 to sensors | 6 | 156 to 211 |
| Lamp 3 | 2 | 244 |
| Board 4 to hub | 6 | 112 to 140 |
| Board 4 to sensors | 6 | 173 to 210 |
| Lamp 4 | 2 | 211 to 212 |
| Board 5 | 6 | 35 to 60 |
| Extension to the top cap | 8 | 257 to 266 |
| Board 5 to sensors | 3 | 40 to 80 |
| Lamp 5 | 2 | 52 |
| Board 6 to hub | 9 | 89 to 121 |
| Board 6 to sensors | 3 | 128 to 163 |
| Lamp 6 | 2 | 86 to 87 |
| Battery lead | 2 | 124 |


**The top cap needs its own joints.** It goes on after the tube, and by then nobody can reach the hub any more. So board 5 and lamp 5 get short wires that end in sockets, and eight pin-to-socket wires (30 cm, uncut) run from their places on the hub up through the tube. They are plugged together at the top, just before the cap goes on. The same goes for the 24 wires from boards 1 to 4 to the ring of motion sensors.

## Hub board (46 x 81 mm)

<img src="../images/hub_board.jpg" width="340" alt="Hub board, drawn from its production files">

It arrives with every part on it. [How to order it](../pcb/README.md) takes about ten minutes. Then you only plug things in:

| Place on the board | What goes there |
|---|---|
| BOARD 1 to BOARD 6 | six wires from that camera board. The number under each pin is the number of the hole the wire is soldered to |
| BOARD 6, lower right (3V3, 19, 20) | the three extra wires of board 6. The three pins beside them, marked empty, stay empty |
| LAMP 1 to LAMP 6 | the two wires of that lamp, on - and +. Swapped, the lamp should simply stay dark |
| CLOCK | the clock module, pushed on so that it covers the printed box, its battery towards the board |
| 5 V IN | the two bare ends of the battery lead: **red to +, black to -**. Swapped, a diode and the fuse are there to protect the rest, but do not test that |

Look twice at the six board plugs. Pushed on the wrong way round, one of them would put 5 V on a pin that cannot take it.

In the tube the board stands upright with its parts to the front and the **5 V input at the bottom left**. Three M3 screws with washers hold it at the edges.

The battery lead comes up through a hole in the battery bay. Tie a knot in it inside the bay, so that a pull on the plug never reaches the screws of the terminal.

**The memory card** sits in the slot that board 6 already has. It looks down into the battery bay through a small window, so no card reader and no card wires are needed. When everything works, close the bay off from the tube: a thin bead of silicone all round the window before board 6 goes on, none in the slot, and silicone in the hole of the battery lead. Push the card in once from below while the silicone is soft, to see that the way is free.

Every connection is listed in [connections.csv](../wiring/connections.csv). The plugs are defined once, in `wiring/hub.py`; the circuit board, the wire lengths and the comparison with the firmware all read them from there.

## Give each board its number

Flash the same program on all six (`pio run -t upload`, socket marked USB-UART). Open the serial monitor and type the number, 1 to 6. The board remembers it.

## Before the first power-on

1. Meter between 5 V and GND on the hub: no short.
1. With everything plugged in and one lamp lit, the hub must still get 4.2 V or more. If not, shorten the battery cable or use thicker wire.
2. Meter along every line of the wiring list.
3. Cover the red power light on every camera board with a dot of black tape. It never goes out, and you do not want it near a lens.
4. Power **one** board over USB, on its own. It should print its number and "camera=ok".
5. Plug the boards into the hub one at a time. Board 6 writes what it finds to `boot.txt`.
6. Leave the USB cable out once the battery is connected. On board 6 the pins of the second USB socket (19 and 20) belong to the clock and the tilt sensor.
7. Once everything hangs together, put an empty file called `setlevel.txt` on the card, let the camera hang still and switch it on. It remembers this as "straight".
