# Field card

Print this page and keep it in the case.

**Set up**

1. Fresh battery and empty card in the bottom bay. Twist it on until it stops.
2. Stake, clamp or hang it. No tree trunk, leaf or rope in front of any lens.
3. Make it level. One degree of tilt moves the distance estimate by about 9 % at 3 m.
4. Measure from the ground to the bottom of the camera. That number goes in `config.txt` as `mount_height_m`.
5. Look at the light: **five green blinks** means ready.

| Light at start-up | Meaning |
|---|---|
| green, 5 times | everything works |
| red | no card |
| blue | clock is not set |
| amber | a camera is missing. The others still record |

**Every 8 hours**

1. Dry your hands. Keep the camera upright.
2. Twist the bay off. Swap the card. Swap the battery.
3. Twist it back on. Wait for green.
4. Never open the top. The lenses stay sealed.

**Setting the clock** (once): put a file called `settime.txt` on the card with one line like `2027-05-14 18:30:00`, and switch on at that moment.

**Limits**

| | |
|---|---|
| Battery | 10 to 16 h at 10 events an hour (calculated) |
| Best distance | 1 to 4 m; at night plan for 3 m |
| Air | 10 to 40 C. Charge the pack in the shade, below 45 C |
| Rain | not tested yet. Treat it as splash-shy |
