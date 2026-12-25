# Field card

Print this page and keep it in the case.

**Hang it up**

1. Empty card, then the full power bank, in from below. If the bank has a button, press it. Close the door, tighten the thumb screw.
2. Throw a line over a branch and pull the camera up. Use dull, dark cord: the lamp on top lights it up at night. Best is a line between **two** branches or trunks: it twists less, and nothing at all is hidden from view.
3. Lens height 1 to 1.5 m for ground animals. No leaf or twig within half a metre.
4. Tie a thin line from one lower eye to something fixed. It stops most of the twisting.
5. Measure from the ground to the middle of the side cameras. That number goes in `config.txt` as `lens_height_m`.
6. Wipe the tube, the top window and the bottom window.
7. Look into the lower part of the tube from between cameras 2 and 3 (the numbers are on the lower cap): **six green blinks** means ready. From the other sides the light is hidden.

| Light at start-up | Meaning |
|---|---|
| green, 6 times | everything works |
| red | no card. Put one in: it starts by itself within 20 seconds |
| blue | clock is not set |
| amber | two or more cameras missing. The others still record |

**Every 8 hours**

1. Lower the camera on its line, or reach up from below. Dry your hands.
2. Thumb screw, door, power bank out. The card is behind the window in the front wall of the bay: pull it straight down. New card, printed side towards the battery bay, then the charged power bank. Close the door.
3. Pull it back up. Wait for green.
4. Never take the caps off. The lenses stay sealed.

**High in the canopy?** Set `canopy=1`. There is no ground in reach to measure distance from, so movement alone decides.

**Lizards and frogs?** They hardly set off motion sensors. Leave `check_min=5` on, or lower it to 2 for one night.

**Setting the clock** (once): put a file called `settime.txt` on the card with one line like `2027-05-14 18:30:00`, and switch on at that moment.

**Limits**

| | |
|---|---|
| Battery | 12 to 55 h at 10 events an hour (calculated) |
| Best distance | 0.7 to 4 m; at night plan for 3 m straight ahead of a camera, 2 m between two |
| Not seen | nothing, except a thin line behind the cords |
| Wind | corrected for up to about 10 degrees of twist. In a 3 degree lean (about 5 m/s, 18 km/h) use the second line |
| Air | 10 to 40 C. Charge the power bank in the shade |
| Rain | not tested yet. Treat it as splash-shy |
