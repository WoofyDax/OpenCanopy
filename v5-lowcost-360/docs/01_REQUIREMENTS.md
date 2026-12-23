# Requirements

[Back to version 5](../README.md)

Each line starts from what the field team asked for and turns it into something you can measure. The test cases are in [02_TEST_CASES.md](02_TEST_CASES.md).

| ID | Requirement | Limit | Why | Tests | Today |
|---|---|---|---|---|---|
| R-01 | Look in every direction round the camera | 360 degrees of azimuth with no gap from 0.3 m outward | Field brief: develop a fully functional 360 degree camera trap | TC‑01 TC‑12 TC‑13 | Shown by geometry; needs a lens at least 103 degrees wide |
| R-02 | See up and down, not just around | No gap from 40 degrees below level to straight up | Version 4 saw only 26 degrees up and down; animals climb, fly and pass close by | TC‑01 TC‑12 | 44 degrees below to straight up, if the seller's 160 degrees is right |
| R-03 | HD pictures | Stills at least 1920 x 1080; built for 2048 x 1536. Optional 1280 x 720 clip | Field brief: imagery should be HD | TC‑07 | Driver supports it; not tried |
| R-04 | Join into one picture that lines up | After one calibration, seams within 0.5 degrees at 3 m | A biologist should see one scene, not five | TC‑04 TC‑13 | Shown on simulated cameras |
| R-05 | Wake up when a warm animal moves, whatever side it comes from | Sensor every 45 degrees; person at 4 m or more, 30 cm warm target at 2 m or more | Field brief: trigger when an animal is present | TC‑09 TC‑28 | Sensor cones overlap by 55 degrees; range not measured |
| R-06 | Notice animals that motion sensors miss | At night, compare the view every 5 minutes and keep what changed | Lizards, frogs and small mammals hardly set off heat sensors [6, 7] | TC‑04 TC‑16 TC‑28 | Written; logic tested on a computer |
| R-07 | Be quick enough | First photo within 1.2 s of the sensor output, target 0.6 s | Slow triggers miss animals [4] | TC‑14 | Estimated 0.35 to 1.2 s |
| R-08 | Freeze the whole scene | All views exposed within 0.3 s by day and 2.0 s at night | So that an animal is not counted twice as it walks round | TC‑14 | Estimated 0.11 s by day, 1.5 s at night |
| R-09 | Only record subjects at a useful distance | Accept at least 80 % of targets from 1 to 4 m and reject at least 95 % beyond 6.5 m; limits set in a text file | Field brief: governing commands so the camera films only within focus range | TC‑04 TC‑16 | Simulation passes; real scenes not tried |
| R-10 | Work with no light at all | 30 cm target recognisable at 3 m in under 0.01 lux | Field brief: most Amazon animals are active at dusk, night and dawn | TC‑08 TC‑17 TC‑18 | Parts chosen for it; not proven |
| R-11 | Be safe for eyes | Under 4 W/sr in any direction at 0.2 m | IEC 62471 exempt limit as given by Vishay [12] | TC‑08 | Estimated 0.5 W/sr per lamp |
| R-12 | Save to one card and nothing else | One microSD card for all five cameras, radios never started, a plain folder per day | Field brief: manual card swap, no uploads or cloud | TC‑19 | Built into firmware |
| R-13 | Leave a record of every decision | One log line per trigger including rejected ones, with camera, distance, reason and temperature | Lets a biologist measure what the camera ignored | TC‑03 TC‑16 TC‑28 | Tested on PC |
| R-14 | Keep correct time through battery changes | Within 60 s after 14 days | Activity patterns depend on the time stamp | TC‑27 | A true DS3231 drifts about 2.4 s in 14 days; cheap copies unknown |
| R-15 | Never fill the card in one visit interval | 8 h at the event limit uses less than half of a 32 GB card | Field brief: card refreshed every 8 h | TC‑19 TC‑21 | Calculated 1.8 GB worst case |
| R-16 | Run for the whole visit interval | At least 8 h on one charge at 25 events per hour, worst case, 22 C | Field brief: 8 h deployment window | TC‑20 TC‑21 | Calculated 8.5 h worst, 20.6 h typical |
| R-17 | Leave room to grow | Goal 12 h; stretch goal 24 h | Field brief: discuss 12 or 24 h once 8 h is met | TC‑21 | 24 h met in the typical case at 10 events per hour |
| R-18 | Keep a common power bank switched on | No shut-off in 72 h with keep_awake_s = 15 | Cheap power banks turn themselves off when little current flows | TC‑15 | Written; must be tried on the exact bank |
| R-19 | Stay inside the battery's rating | Peak under 2.4 A at 5 V | Seller's limit for the bank | TC‑22 | Calculated 2.0 A |
| R-20 | Swap battery and card fast without opening the optics | Under 2 minutes, bare or gloved hands, no tools | Keeps rain and humid air away from lenses at every visit | TC‑26 | Shown in CAD |
| R-21 | Be small | Height at most 180 mm, widest point at most 155 mm | Backpack transport | TC‑01 | 164 mm and 151.8 mm in CAD |
| R-22 | Be light | At most 1.0 kg ready to run | Backpack transport | TC‑06 | Estimated 0.81 kg |
| R-23 | Survive rain | No water in the camera chamber after 30 min of spray from all sides; service bay stays dry enough to work | Humidity caused most failures in a year-long rainforest study [5] | TC‑23 TC‑29 | Not tested. No IP rating is claimed |
| R-24 | Survive heat and humidity | 10 to 40 C air, up to 100 % humidity | Central Peruvian Amazon | TC‑24 TC‑29 | Calculated rise 1 C from its own heat, more in sun |
| R-25 | Mount in the ways field teams use | 1/4-20 thread below, three 5 mm cord eyes, upright or upside down | Stake, clamp or hanging cord. Upside down, the fifth camera looks straight down | TC‑25 | In CAD |
| R-26 | Be affordable | Parts under $250 for the first unit and close to $200 for each later one, before shipping | The price has to work for researchers | - | $228, then about $201. Four-camera build $206, then about $179 |
| R-27 | Be buildable by a researcher | Every print fits 180 x 180 x 120 mm; no fine soldering; every board can be tested alone on a desk | Open-source goal | TC‑01 TC‑02 TC‑05 TC‑06 | Shown by CAD and board checks |
| R-28 | Keep going when something fails | One dead camera board never stops the others; restarts within 30 s | Usability and reliability come before fancy features | TC‑05 TC‑30 | Written, not proven on hardware |
| R-29 | Be easy | A first-time user can deploy it in 5 minutes from a one-page card | End users are biologists | TC‑26 | Field card drafted |
| R-30 | Waste few pictures | At most 20 % of accepted events empty in the field | Sorting empty photos costs researchers time | TC‑28 | Target |
| R-31 | Be open | CAD, board, code, tests and documents all editable under the MIT licence | Lets other field stations copy and fix it | TC‑02 TC‑05 | Done |

Numbers in square brackets are the references at the back of the [booklet](../booklet/OpenCanopy_v5_Booklet.pdf).
