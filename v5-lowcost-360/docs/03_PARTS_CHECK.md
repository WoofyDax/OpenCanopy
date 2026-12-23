# What was checked about each part

[Back to version 5](../README.md)

A part that fits on paper can still surprise you, so each risky one has a small test before you buy the rest.

| Part | What was checked | Price | Link |
|---|---|---|---|
| 5 x ESP32-S3 camera board N16R8 (8 MB memory, microSD slot, no camera) (CM16441) | pin order and layout from the seller photo; size scaled from that photo; seen for $4.87 to $9.15 elsewhere | $9.30 each, read on seller page 2026-12-23 | [page](https://esp32s.com/product/esp32-s3-wroom-n16r8-development-board-2-4g-wifi-bt-camera-module-ov2640-ov5640-16mb-flash-8mb-psram-esp32-s3-n16r8-cam/) |
| 5 x OV5640 5 MP camera, 160 degrees, 75 mm ribbon, 24 pins, NIGHT version (850 nm, no IR-cut filter) (CM34861 or AliExpress 3256812786151915) | seller drawing: 8.5 mm holder, 10 mm rim, 10 mm tall; no independent night test found | $8.90 each, top of the price range read on seller page 2026-12-23; ask for the 850 nm option | [page](https://esp32s.com/product/ov5640-camera-module-5mp-hd-dvp-24-pin-78mm-available-in-68-72-120-160-fov/) |
| 5 x 850 nm 3 W infrared lamp board with light sensor (Waveshare 10670) | 3 W, 850 nm, 100 degrees; current and size NOT published | $3.81 each, read on seller page 2026-12-17 (price at 4 or more) | [page](https://www.waveshare.com/infrared-led-board-b.htm) |
| 1 x AM312 mini motion sensor, pack of 10 (9 used, 8 in the 4-camera build) (AM312) | 2.7 to 12 V, 13 to 15 uA measured, about 100 degrees, 3 to 5 m | $9.50 each, seen in search results, not read | [page](https://www.walmart.com/ip/14515723402) |
| 1 x Two 5,000 mAh USB power banks, 91 x 61 x 13 mm, 5 V 2.4 A (one in use, one charging) (Miady HYD009 two-pack) | 18.5 Wh each; shut-off current NOT published | $17.99 each, list price in search results, seen discounted to $14.98 on 2026-11-26 | [page](https://www.amazon.com/Miady-5000mAh-Portable-Charger-Android/dp/B08T8TDS8S) |
| 1 x 3.3 V 2 A step-down board for the lamps, TPS62827 (Adafruit 4920) | 2 A steady, 3 A peak; pin order and size from the board file | $6.95 each, read on seller page 2026-12-23 | [page](https://www.adafruit.com/product/4920) |
| 1 x microSD reader board, 3 V (Adafruit 4682) | pin order and 25.4 x 22.8 mm outline | $3.50 each, read on seller page 2026-12-23 | [page](https://www.adafruit.com/product/4682) |
| 1 x DS3231 clock board, small 5-pin type (DS3231 mini) | pin order + D C NC -; cheap copies may drift | $5.98 each, seen in search results, not read | [page](https://www.ebay.com/itm/401093092939) |
| 1 x microSD card, 32 GB | - | $8.00 each, estimate; seen from $3.49 in store | [page](https://www.microcenter.com/product/658457/32GB_microSDHC_Card_Class_10_Flash_Memory_Card_with_Adapter) |
| 1 x Set of five node boards, 34 x 63 mm, 2 layers (five is the smallest order) | design rule check: 0 errors, 0 unconnected | $8.00 each, estimate | - |
| 1 x Parts for the node boards: pin headers, 5 x AO3400A, resistors, capacitors, fuse | - | $9.00 each, estimate | - |
| 1 x 10-wire flat ribbon with 5 press-on connectors (2x5 IDC, 2.54 mm) | - | $5.00 each, estimate | - |
| 1 x 40 female-female jumper wires, 20 cm, and a USB-A plug with bare leads | - | $6.00 each, estimate | - |
| 1 x Clear acrylic sheet 11 x 14 x 0.093 in (cut into 10 squares, enough for 4 cameras) (Optix MC-27) | 2.4 mm thick | $8.28 each, seen in search results, not read | [page](https://www.homedepot.com/p/202090111) |
| 1 x ASA filament, about 420 g | - | $8.00 each, estimate from $17.49 per kg | - |
| 1 x Closed-cell sponge rubber sheet 1/8 in, 12 x 12 in (both gaskets) | - | $10.00 each, estimate | - |
| 1 x Neutral-cure silicone, one tube | - | $7.00 each, estimate | - |
| 1 x 4 x M3 x 20 screws, 1/4-20 nut, drying packs, hot glue | - | $5.00 each, estimate | - |

## Still unknown, most important first

| What | Why it matters | Settled by |
|---|---|---|
| Does the "850 nm" OV5640 camera really see infrared? | everything at night depends on it. The seller says so; I found no independent test | TC-07 and TC-17, one camera |
| How wide is a "160 degree" lens really? | five cameras cover every direction only if it is at least 103 degrees wide | TC-07, one camera and a wall |
| Does your power bank stay on? | if it switches off, the camera is dead until somebody presses its button | TC-15, 72 hours on a shelf |
| Exact size of the camera board that arrives | makers differ by a millimetre or so; the circuit board has slotted holes for that | coupon 4 |
| Lamp current and size | sets the peak load and how the lamp is taped in | TC-08, one lamp |
| Outside shape of the motion sensor | hole in the wall | coupon 2 |
| Shipping and import duty | several parts come from China; neither is in the total | the order page |

## Buying the right camera

Listings mix two versions of the same module. **650 nm** is the normal one with an infrared-blocking filter and is blind at night. You want the one marked **850 nm** or **night vision**. Buyers have been sent the wrong one before, so test the first with a TV remote: point the remote at the lens and press a button. A bright dot in the picture means it sees infrared.
