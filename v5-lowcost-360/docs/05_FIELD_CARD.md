# Field card

Print this page and keep it in the case.

**Set up**

1. Full power bank and empty card in the bottom bay. Twist it on until it stops.
2. Stake, clamp or hang it. No tree trunk, leaf or rope in front of any window.
3. Make it level. One degree of tilt moves the distance estimate by about 9 % at 3 m.
4. Measure from the ground to the middle of the side windows. That number goes in `config.txt` as `lens_height_m`.
5. Wipe all ten windows.
6. Look into the front window from above: **five green blinks** means ready.

| Light at start-up | Meaning |
|---|---|
| green, 5 times | everything works |
| red | no card |
| blue | clock is not set |
| amber | two or more cameras missing. The others still record |

**Every 8 hours**

1. Dry your hands.
2. Twist the bay off. Swap the card. Swap the power bank and charge the empty one.
3. Twist it back on. Wait for green.
4. Never open the top. The lenses stay sealed.

**Hanging in a tree?** Turn it upside down, hang it by the three cord eyes and set `upside_down=1`. The fifth camera now looks straight down.

**Lizards and frogs?** They hardly set off motion sensors. Leave `check_min=5` on, or lower it to 2 for one night.

**Setting the clock** (once): put a file called `settime.txt` on the card with one line like `2027-05-14 18:30:00`, and switch on at that moment.

**Limits**

| | |
|---|---|
| Battery | 12 to 63 h at 10 events an hour (calculated) |
| Best distance | 0.7 to 4 m; at night plan for 3 m straight ahead of a window, 2 m between two windows |
| Not seen | a cone straight below, where the mount is |
| Air | 10 to 40 C. Charge the power bank in the shade |
| Rain | not tested yet. Treat it as splash-shy |
