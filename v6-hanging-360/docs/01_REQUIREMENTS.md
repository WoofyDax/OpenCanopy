# Requirements

[Back to version 6](../README.md)

Each line starts from what the field team asked for and turns it into something you can measure. The test cases are in [02_TEST_CASES.md](02_TEST_CASES.md).

| ID | Requirement | Limit | Why | Tests | Today |
|---|---|---|---|---|---|
| R-01 | Look in every direction, all at once | 100 % of the sphere around the camera, with no gap from 0.5 m outward | Field brief: develop a fully functional 360 degree camera trap. Version 5 still missed 14 % of all directions | TC‑01 TC‑12 TC‑13 | Shown in CAD: 100.0 % when strung between two branches, 99.7 % when hung from one |
| R-02 | Tolerate lenses that are narrower than sold | No gap when the lenses see only 145 degrees corner to corner instead of 160 and sit up to 4 degrees crooked | The seller does not say how the 160 degrees were measured, and nobody glues a lens in perfectly | TC‑01 TC‑07 TC‑12 | Shown for 40 randomly crooked cameras. At 135 degrees the worst one still sees 99.2 % |
| R-03 | HD pictures | Stills at least 1280 x 720; built for 1600 x 1200, or 2048 x 1536 with the dearer OV5640 camera. Optional 1280 x 720 clip | Field brief: imagery should be HD | TC‑07 | Drivers support both; not tried |
| R-04 | Join into one picture that lines up | After one calibration, seams within 0.5 degrees at 3 m, clear tube included | A biologist should see one scene, not six | TC‑04 TC‑13 | Shown on simulated cameras, bent light in the tube included |
| R-05 | Wake up when a warm animal moves, whatever side it comes from | Sensor every 45 degrees, one up, one down; person at 4 m or more, 30 cm warm target at 2 m or more | Field brief: trigger when an animal is present | TC‑09 TC‑28 | Sensor cones overlap by 55 degrees; range not measured |
| R-06 | Notice animals that motion sensors miss | At night, compare the view every 5 minutes and keep what changed | Lizards, frogs and small mammals hardly set off heat sensors [6, 7] | TC‑04 TC‑16 TC‑28 | Runs in the simulator |
| R-07 | Be quick enough | First photo within 1.2 s of the sensor output, target 0.6 s | Slow triggers miss animals [4] | TC‑14 | About 0.3 s in the simulator |
| R-08 | Freeze the whole scene | All views exposed within 0.3 s by day and 2.0 s at night | So that an animal is not counted twice as it walks round | TC‑14 | All together by day, 1.8 s at night in the simulator |
| R-09 | Only record subjects at a useful distance | Accept at least 80 % of targets from 1 to 4 m and reject at least 95 % beyond 6.5 m; limits set in a text file | Field brief: governing commands so the camera films only within focus range | TC‑04 TC‑16 | Simulation passes; real scenes not tried |
| R-10 | Not be fooled by its own swinging | Camera twisted by up to 10 degrees, tipped by 2 and moved by 3 cm since the last look: at least 95 % of empty scenes still rejected | It hangs from a tree, so wind turns it | TC‑04 TC‑32 | 100 % rejected in simulation, 5 % without the correction; not tried in real wind |
| R-11 | Work with no light at all | 30 cm target recognisable at 3 m in under 0.01 lux | Field brief: most Amazon animals are active at dusk, night and dawn | TC‑08 TC‑17 TC‑18 | Parts chosen for it; not proven |
| R-12 | Be safe for eyes | Under 4 W/sr in any direction at 0.2 m | IEC 62471 exempt limit as given by Vishay [12] | TC‑08 | Estimated 0.4 W/sr per lamp |
| R-13 | Save to one card and nothing else | One microSD card for all six cameras, radios never started, a plain folder per day | Field brief: manual card swap, no uploads or cloud | TC‑19 | Built into firmware |
| R-14 | Leave a record of every decision | One log line per trigger including rejected ones, with camera, distance, reason, tilt, sway and temperature | Lets a biologist measure what the camera ignored | TC‑03 TC‑16 TC‑28 | Runs in the simulator |
| R-15 | Keep correct time through battery changes | Within 60 s after 14 days | Activity patterns depend on the time stamp | TC‑27 | A true DS3231 drifts about 2.4 s in 14 days; cheap copies unknown |
| R-16 | Never fill the card in one visit interval | 8 h at the event limit uses less than half of a 32 GB card | Field brief: card refreshed every 8 h | TC‑19 TC‑21 | Calculated 1.3 GB worst case |
| R-17 | Run for the whole visit interval | At least 8 h on one charge at 25 events per hour, worst case, 22 C | Field brief: 8 h deployment window | TC‑20 TC‑21 | Calculated 10.2 h worst, 23.6 h typical |
| R-18 | Leave room to grow | Goal 12 h; stretch goal 24 h | Field brief: discuss 12 or 24 h once 8 h is met | TC‑21 | 28.3 h in the typical case at 10 events per hour |
| R-19 | Keep a common power bank switched on | No shut-off in 72 h with keep_awake_s = 15 | Cheap power banks turn themselves off when little current flows | TC‑15 | Written; must be tried on the exact bank |
| R-20 | Stay inside the battery's rating | Peak under 2.4 A at 5 V | Seller's limit for the bank | TC‑22 | Calculated 2.21 A |
| R-21 | Swap battery and card fast without opening the optics | Under 2 minutes, bare or gloved hands, no tools | Keeps rain and humid air away from lenses at every visit | TC‑26 | Shown in CAD |
| R-22 | Be small | Height at most 240 mm, widest point at most 140 mm | Backpack transport; quiet in a tree | TC‑01 | 224 mm and 133 mm in CAD |
| R-23 | Be light | At most 1.0 kg ready to run | Backpack transport; light enough for a thin branch | TC‑06 | Estimated 0.88 kg |
| R-24 | Survive rain | No water in the camera chamber after 30 min of spray from all sides; battery sleeve stays dry enough to work | Humidity caused most failures in a year-long rainforest study [5] | TC‑23 TC‑29 | Not tested. No IP rating is claimed |
| R-25 | Survive heat and humidity | 10 to 40 C air, up to 100 % humidity | Central Peruvian Amazon | TC‑24 TC‑29 | Calculated rise 1 C from its own heat, more in sun |
| R-26 | Hang in a tree | From one branch or strung between two; the four cords carry 5 kg without moving the caps | Animals of the canopy are missed on the ground [20] | TC‑25 | In CAD |
| R-27 | Be affordable | As close to $200 as parts on open sale allow, before shipping | The price has to work for researchers | - | $289 for the first, about $226 for later ones, at prices read on 2026-12-24 and 25; the hub board is an estimate |
| R-28 | Be buildable by a researcher | One circuit board, ordered finished from the published files; about 80 wires to solder; every print fits 180 x 180 x 120 mm; every board can be tested alone on a desk | Open-source goal | TC‑01 TC‑02 TC‑05 TC‑06 | Shown by CAD and wiring checks |
| R-29 | Keep going when something fails | One dead camera board never stops the others; restarts within 30 s | Usability and reliability come before fancy features | TC‑05 TC‑30 | Shown in the simulator, not on hardware |
| R-30 | Be easy | A first-time user can deploy it in 5 minutes from a one-page card | End users are biologists | TC‑26 | Field card drafted |
| R-31 | Waste few pictures | At most 20 % of accepted events empty in the field | Sorting empty photos costs researchers time | TC‑28 | Target |
| R-32 | Be open | CAD, wiring, code, tests and documents all editable under the MIT licence | Lets other field stations copy and fix it | TC‑02 TC‑05 | Done |

Numbers in square brackets are the references at the back of the [booklet](../booklet/OpenCanopy_v6_Booklet.pdf).
