# Requirements

[Back to version 4](../README.md)

Each line starts from what the field team asked for and turns it into something you can measure. The test cases are in [02_TEST_CASES.md](02_TEST_CASES.md).

| ID | Requirement | Limit | Why | Tests | Today |
|---|---|---|---|---|---|
| R-01 | Look in every direction at once | 360 degrees of azimuth with no gap from 0.3 m outward | Field brief: develop a fully functional 360 degree camera trap | TC‑01 TC‑12 TC‑13 | Shown by geometry |
| R-02 | See from the ground to above a standing person | Vertical field at least 55 degrees | Covers ground animals and low branches | TC‑01 TC‑12 | Maker figure 56.4 degrees |
| R-03 | HD pictures | Stills at least 1920 x 1080; built for 2048 x 1536. Optional 1280 x 720 clip | Field brief: imagery should be HD | TC‑07 | Maker figure |
| R-04 | Wake up when a warm animal moves, whatever side it comes from | 360 degree trigger ring; person at 5 m or more, 30 cm warm target at 3 m or more | Field brief: trigger when an animal is present | TC‑09 TC‑28 | Sensor cones overlap by 40 degrees; range not measured |
| R-05 | Be quick enough | First photo within 1.0 s of the sensor output, target 0.5 s | Slow triggers miss animals [3, 5] | TC‑14 | Estimated 0.18 to 0.7 s |
| R-06 | Freeze the whole scene | All six views exposed within 2.0 s | So that an animal is not counted twice as it walks round | TC‑14 | Estimated 0.5 to 1.6 s |
| R-07 | Only record subjects at a useful distance | Accept at least 80 % of targets from 1 to 4 m and reject at least 95 % of targets beyond 6.5 m; limits set in a text file | Field brief: governing commands so the camera films only within focus range | TC‑04 TC‑16 | Simulation passes; real scenes not tried |
| R-08 | Work with no light at all | 30 cm target recognisable at 3 m in under 0.01 lux | Field brief: most Amazon animals are active at dusk, night and dawn | TC‑08 TC‑17 TC‑18 | Parts chosen for it; not proven |
| R-09 | Be safe for eyes | Under 4 W/sr in any direction at 0.2 m | IEC 62471 exempt limit as given by Vishay [12] | TC‑08 | Estimated 0.5 W/sr per lamp |
| R-10 | Save to a card and nothing else | microSD only, radios never started, a plain folder per day | Field brief: manual card swap, no uploads or cloud | TC‑19 | Built into firmware |
| R-11 | Leave a record of every decision | One log line per trigger including rejected ones, with sector, distance, reason and temperature | Lets a biologist measure what the camera ignored | TC‑03 TC‑16 TC‑28 | Tested on PC |
| R-12 | Keep correct time through battery changes | Within 60 s after 14 days | Activity patterns depend on the time stamp | TC‑27 | DS3231 is rated 2 parts per million, about 2.4 s in 14 days |
| R-13 | Never fill the card in one visit interval | 8 h at the event limit uses less than half of a 64 GB card | Field brief: card refreshed every 8 h | TC‑19 TC‑21 | Calculated 3.7 GB worst case |
| R-14 | Run for the whole visit interval | At least 8 h on one charge at 10 events per hour, 22 C | Field brief: 8 h deployment window | TC‑20 TC‑21 | Calculated 9.7 h worst, 14.1 h typical |
| R-15 | Leave room to grow | Goal 12 h; stretch goal 24 h | Field brief: discuss 12 or 24 h once 8 h is met | TC‑15 TC‑21 | Typical case meets 12 h; 24 h needs long-run mode or a larger pack |
| R-16 | Swap battery and card fast without opening the optics | Under 2 minutes, bare or gloved hands, no tools | Keeps rain and humid air away from lenses at every visit | TC‑26 | Shown in CAD |
| R-17 | Stay inside the battery pack's rating | Peak under 3 A at 5 V | Maker limit of the pack | TC‑22 | Calculated 2.1 A |
| R-18 | Be small | Height at most 200 mm, widest point at most 155 mm | Backpack transport | TC‑01 | 186 mm and 151.8 mm in CAD |
| R-19 | Be light | At most 1.2 kg ready to run | Backpack transport | TC‑06 | Estimated 0.88 kg |
| R-20 | Survive rain | No water in the optics chamber after 30 min of spray from all sides; service bay stays dry enough to work | Humidity caused most failures in a year-long rainforest study [6] | TC‑23 TC‑29 | Not tested. No IP rating is claimed |
| R-21 | Survive heat and humidity | 10 to 40 C air, up to 100 % humidity, inside stays under 60 C | Central Peruvian Amazon; pack cuts out at 60 C | TC‑24 TC‑29 | Calculated rise 3 C from its own heat, more in sun |
| R-22 | Mount in the ways field teams use | 1/4-20 thread below, three 5 mm cord eyes | Stake, clamp or hanging cord | TC‑25 | In CAD |
| R-23 | Be buildable at a school | Every print fits 180 x 180 x 120 mm; no screws in the structure; hand solderable | Open-source goal | TC‑01 TC‑02 TC‑06 | Shown by CAD and board checks |
| R-24 | Keep going when something fails | One dead camera, a missing card or a crash never stops the rest; restarts within 30 s | Usability and reliability come before fancy features | TC‑05 TC‑30 | Written, not proven on hardware |
| R-25 | Be easy | A first-time user can deploy it in 5 minutes from a one-page card | End users are biologists | TC‑26 | Field card drafted |
| R-26 | Waste few pictures | At most 20 % of accepted events empty in the field | Sorting empty photos costs researchers time | TC‑28 | Target |
| R-27 | Be open | CAD, board, code, tests and documents all editable under the MIT licence | Lets other field stations copy and fix it | TC‑02 TC‑05 | Done |
| R-28 | Be affordable to copy | Parts under $550 for the first unit and under $450 for each later one, before shipping | Fits a student budget of $1,000 with test spares | - | Estimate, see budget |

Numbers in square brackets are the references at the back of the [booklet](../booklet/OpenCanopy_v4_Booklet.pdf).
