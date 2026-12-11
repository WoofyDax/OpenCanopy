# Version 1: PIR bracket + Ricoh Theta

[← back to the main page](../README.md)

The only printed part is a little hexagon spool (`Component4`) that holds three PIR sensors pointing 120° apart. The Ricoh Theta and the Raspberry Pi are **not** mounted to it. Put them wherever makes sense.

## Parts

| Qty | Part |
|---|---|
| 1 | printed `Component4` ([STL](cad/Component4.stl) / [STEP](cad/Component4.step)) |
| 3 | HC-SR501 PIR sensor (the mounting holes in the bracket are 28 mm apart, which suits this board; hold one up to your print to check) |
| 6 | M2 × 6 self-tapping screws |
| 1 | Raspberry Pi with wifi |
| 1 | Ricoh Theta |
| ~11 | female-female jumper wires |
| 1 | M3 screw, if you want to hang or mount the bracket by the middle hole |
| 1 | [PIR breakout PCB](pcb/) (optional, you can wire straight to the Pi) |

## 1. Print it

Stand it on one hexagon face, like in the picture. The top hexagon overhangs a lot, so **turn supports on**. PLA is fine indoors. The part is about 44 × 38 × 38 mm.

<img src="images/step1_print.png" width="500">

## 2. Screw on the sensors

One sensor per face, dome facing out, one screw top and one bottom. Don't overtighten, the holes are small (1.7 mm) and the screw cuts its own thread.

<img src="images/step2_add_pirs.png" width="600">

## 3. Done

<img src="images/step3_assembled.png" width="500">

From the top you can see the three directions:

<img src="images/top.png" width="400">

## 4. Wiring

| Sensor pin | Goes to Pi header pin |
|---|---|
| VCC (all three) | 2 (5 V) |
| GND (all three) | 6 (GND) |
| OUT, sensor 1 | 11 (GPIO17) |
| OUT, sensor 2 | 13 (GPIO27) |
| OUT, sensor 3 | 15 (GPIO22) |

**Check the labels under your sensor's white dome before powering it.** Pin order is usually VCC, OUT, GND, but clones differ. The HC-SR501 output is 3.3 V, which is what the Pi expects.

Each sensor has two little knobs. Turn the time delay to minimum, and start with sensitivity in the middle.

## 5. Code

[`code/pir_theta.py`](code/pir_theta.py) waits for motion, then tells the Theta over wifi to record 20 seconds (or take a photo).

```bash
sudo apt install python3-gpiozero
# connect the Pi's wifi to the Theta's own network first
python3 pir_theta.py
```

Photo mode: `OC_MODE=photo python3 pir_theta.py`. Clip length: `OC_SECONDS=30`.

Run the tests on any computer with `python3 test_pir_theta.py`. **It has not been tried on a real Theta**, and older Theta models may need a different API version.

## Things to watch out for

- PIRs need about a minute to settle after power-on (the code waits for this).
- The three sensors' detection cones overlap, so one animal can set off two of them. The code ignores extra triggers while it is recording.
- If the Pi is on the Theta's wifi it is not on your home wifi, so set up the code before switching networks.
