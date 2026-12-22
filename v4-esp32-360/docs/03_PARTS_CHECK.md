# What was checked about each part

[Back to version 4](../README.md)

Checked against the maker's or seller's own pages and files. A part that fits on paper can still surprise you, so each risky one has a small test before you buy the rest.

| Part | What was checked | Price | Link |
|---|---|---|---|
| 6 x Arducam Mega 3MP SPI camera, M12 lens, NoIR (B0435) | maker page: no IR-cut filter, 75 x 56.4 deg, focus 0.6 m to infinity, 8 MHz SPI, 185-585 mW, pin order; size 33 x 33 x 17 mm from Pi Hut | $29.99 each, list price of the standard version; NoIR price and stock not readable | [page](https://docs.arducam.com/Arduino-SPI-camera/MEGA-SPI/MEGA-SPI-Camera/) |
| 1 x ESP32-S3-DevKitC-1 v1.1, N8R8 (ESP32-S3-DEVKITC-1-N8R8) | maker drawing: 25.40 mm wide, 62.74 mm long plus antenna, both pin rows | $15.00 each, estimate from search results | [page](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html) |
| 1 x 3.3 V 2 A buck converter with enable, TPS62827 (Adafruit 4920) | 2 A steady, 3 A peak, 3.4-5.5 V in, enable low = off; pin order and 10.16 x 16.51 mm outline from the board file | $6.95 each, read on seller page 2026-12-22 | [page](https://www.adafruit.com/product/4920) |
| 1 x microSD breakout, 3 V, SDIO capable (Adafruit 4682) | pin order and 25.40 x 22.86 mm outline from the board file | $3.50 each, read on seller page 2026-12-18 | [page](https://www.adafruit.com/product/4682) |
| 1 x Clock, DS3231, coin cell holder (Adafruit 5188) | pin order and 25.40 x 17.78 mm outline from the board file | $13.95 each, read on seller page 2026-12-22 | [page](https://www.adafruit.com/product/5188) |
| 1 x Coin cell CR1220 (CR1220) | - | $0.95 each, estimate | [page](https://www.adafruit.com/product/380) |
| 1 x Carrier circuit board, 73 mm round, 2 layers | design rule check: 0 errors and 0 unconnected | $8.00 each, estimate; boards are sold in fives | - |
| 1 x Headers, 3 x AO3400A, 1812 fuse, 2 x 470 uF, resistors and capacitors | - | $9.00 each, estimate | - |
| 6 x 850 nm 3 W infrared lamp board, light sensor on board (Waveshare 10670) | 3 W, 850 nm, 100 deg, made to run from a camera board's 3.3 V screw holes; current and size are NOT published | $4.49 each, read on seller page 2026-12-22 (less in quantity) | [page](https://www.waveshare.com/infrared-led-board-b.htm) |
| 6 x Digital PIR sensor, cable included (DFRobot SEN0171) | 3.3-5 V, 15 uA, 7 m, 100 deg, 30 x 22 mm | $4.60 each, read on seller page 2026-12-17 | [page](https://www.dfrobot.com/product-1140.html) |
| 1 x Always-on USB battery pack, 24 Wh (Voltaic V25) | 80 x 82 x 24 mm, 3 A, no low-current cut-off, works -15 to 60 C out and 0 to 45 C charging | $45.00 each, read on maker page 2026-12-22 | [page](https://voltaicsystems.com/v25/) |
| 1 x USB-A right-angle plug with bare leads, 20 AWG | - | $4.00 each, estimate | - |
| 1 x Clear acrylic tube 3.50 x 3.25 in, one 6 ft length (one camera uses 110 mm) (mp-00063189) | only sold as 72 in; enough for 16 cameras | $90.23 each, read on seller page 2026-12-18 | [page](https://www.onlinemetals.com/en/buy/3-1-2-inch-od-x-3-1-4-inch-id-x-1-8-inch-wall-acrylic-round-tube-clear/pid/mp-00063189) |
| 1 x ASA filament, about 330 g | - | $11.00 each, estimate | - |
| 2 x O-ring 82 x 3 mm, EPDM or silicone 50A | - | $2.50 each, estimate | - |
| 1 x Silicone sponge sheet 1.5-2 mm, neutral-cure silicone, epoxy, foam tape, desiccant | - | $18.00 each, estimate | - |
| 1 x 1/4-20 nut, 26 AWG and 20 AWG wire, heat shrink | - | $8.00 each, estimate | - |
| 1 x microSD card 64 GB, high endurance | - | $12.00 each, estimate | - |

## Still unknown

| What | Why it matters | Settled by |
|---|---|---|
| Lamp board current and size | sets the peak load and the bracket | TC-08, one lamp |
| Where the cable leaves the camera board, and lens holder size | pocket and cable window | coupon 1, one camera |
| Exact shape of the motion sensor lens | hole in the cap | coupon 2, one sensor |
| NoIR camera price and stock | $180 of the budget | the order page |
| How well any of this sees at 3 m in real darkness | the whole point | TC-17 |
| Which edge of the battery pack has the sockets | the bay leaves 17 mm for a right-angle plug on one side | hold the pack against the printed bay |
