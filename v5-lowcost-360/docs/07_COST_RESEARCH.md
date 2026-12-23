# Cost research

[Back to version 5](../README.md)

How the price went from $485 to $228 without dropping a feature, what I looked at, and what I ruled out. All prices are from December 2026, in US dollars, before shipping, duty and tax.

**Read** means I saw it on the seller's page. **Seen** means it came from a search result and may be old.

## Where version 4's money went

| | Version 4 | Version 5 | What changed |
|---|---|---|---|
| Cameras and controller | $195 | $91 | five boards with their own processor instead of six bare cameras |
| Clear housing, print, seals | $132 | $38 | ten flat panes from one $8 sheet instead of a 6 ft tube for $90 |
| Battery and regulator | $56 | $25 | ordinary power bank |
| Lamps and motion sensors | $55 | $29 | five lamps instead of six, and a ten-pack of small sensors |
| Card, clock, circuit board | $47 | $45 | about the same |
| **Total** | **$485** | **$228** | |

## Cameras

| Option | Price | Verdict |
|---|---|---|
| Generic ESP32-S3-CAM board + OV5640 160° "850 nm" | $9.30 (read) + $6.30 to $8.90 (read) | **Chosen.** 5 MP, cheapest, any 24-pin camera fits |
| [Waveshare ESP32-S3-CAM](https://www.waveshare.com/esp32-s3-cam-ov5640.htm) + same camera | $15.97 at four or more (read) + camera | Better documented, but the free pins need an adapter |
| [DFRobot DFR1154](https://www.dfrobot.com/product-2899.html) | $18.90 (read) | Out. The page now lists a 2 MP sensor without JPEG, and only two pins are brought out |
| Arducam Mega NoIR (version 4) | $29.99 each, plus a controller | The safe fallback: its maker states there is no infrared filter |
| ESP32-P4 board + OV5647 night camera | $12.31 + $9.25 (read) | Real 1080p video, but the camera is discontinued, noisy in the dark, and 1080p loses a quarter of the width |
| Luckfox, Milk-V | $8 to $13 + $4 to $9 | No camera with a written infrared statement |

**The catch.** Sellers say "850 nm" or "night vision". I found nobody who tested one of these OV5640 modules under infrared light, and one buyer who was sent the daylight version. Buy one first.

## Power

| Option | Price | Verdict |
|---|---|---|
| Two 5,000 mAh banks (91 × 61 × 13 mm) | $17.99 for both (seen, $14.98 on sale) | **Chosen.** One works while the other charges |
| [Voltaic V25](https://voltaicsystems.com/v25/) | $45.00 (read) | The no-worry choice. Its maker says it has no low-current cut-off. Fits the same bay |
| [Anker 313, 10,000 mAh](https://www.anker.com/products/a1229) | $25.99 (read) | Too long for the bay |
| Four D cells and a holder | about $8 | Cannot switch itself off, but not rechargeable |

Ordinary banks switch off below roughly 60 to 150 mA. All five boards wake for 0.4 s every 15 s to prevent that. People have measured similar tricks working on other banks, but this one is untested.

## Windows

| Option | Price | Verdict |
|---|---|---|
| Acrylic sheet 11 × 14 × 0.093 in, cut into squares | $8.28 (seen) | **Chosen.** Enough for four cameras |
| Laser-cut discs, 2.5 in | $2.48 each (read) | Good if you don't want to cut. The pockets would need changing |
| 3.5 in tube (version 4) | $90.23 (read) | Only sold as a 6 ft length |

## Motion sensors, light, card

- **AM312, ten for about $9.50** (seen). 13 to 15 microamps measured. Good for cat-sized animals at 2 to 4 m, unreliable for mice.
- **Waveshare 10670 lamp, $3.81 at four or more** (read). I found nothing ready-made that was cheaper. 940 nm would hide the faint red glow but gives the camera about half the signal.
- **One card, not five.** Cards cost more than they used to, and swapping five at each visit would mean opening the camera chamber.

## What a biologist could buy instead

| | Price | Good at | Not good at |
|---|---|---|---|
| [Insta360 X3](https://store.insta360.com/) | $229.99 (read) | picture quality, full sphere, waterproof | no night vision advertised, no motion trigger found, 81 min |
| Stealth Cam Revolver 360 | $149.99 (seen) | months of battery, proven outdoors | turns one lens, so one direction at a time; about 34 s between photos |
| Three wide budget trail cameras | $138 to $222 with batteries (seen) | months of battery | each fires alone, clocks drift, no joined picture |
| [Reconyx HyperFire 4K](https://www.reconyx.com/product/hyperfire-4k-professional-camera) | $449.99 (read) | reliability, 22 months of battery | sees 41° |

If you only need to know **whether** an animal came by, buy three trail cameras. This design is for seeing the whole scene at one moment.

I also can't call it the first. [Panatrap](https://www.dinalab.net/2019/09/27/panatrap/) made open 360° camera traps in 2019, by day. [Santos and Teixeira](https://doi.org/10.5753/latinoware.2025.16603) joined four ESP32 cameras into a 180° view in 2025.

## Getting closer to $200

- Leave out the camera that looks up: **$206**, then about $179 each.
- Build several: about **$201** each after the first.
- Buy the boards and cameras from the cheapest listings seen that day ($4.87 and $7.12): another $20 or more. Test one before trusting a listing.
