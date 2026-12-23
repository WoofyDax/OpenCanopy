# Turning five photos into one

[Back to version 5](../README.md)

You need Python with `pip install numpy scipy opencv-python`.

**Once per camera, after it is glued shut**

1. Stand it outdoors by day. Trees or buildings further than 30 m away should be in view.
2. Walk past it so it records. Move it to a second spot and do it again. Four photo sets are enough.
3. Copy the photos to a folder and run `python tools/calibrate.py FOLDER`. It takes a few minutes and writes `rig.json`. Keep that file with the camera.

**For every event**

`python tools/stitch.py FOLDER --rig rig.json`

Each event becomes one `_360.jpg` that phone and computer photo viewers open as a look-around picture. Black means no camera looks there.

## Why it needs calibrating

Cheap lenses are glued in by hand. A lens that sits a tenth of a millimetre off-centre points about 3 degrees wrong. The program finds the same spots in neighbouring pictures and works out where each lens really looks.

I tested it on 6 simulated cameras that were built crooked on purpose. Before calibration the pictures missed each other by 8.5 degrees at the seams. Afterwards the worst one missed by 0.16 degrees. **No real lens has been calibrated yet.**

## What it cannot fix

The lenses sit 60 mm apart, so something very close looks different from each one, like closing one eye and then the other. The program looks for the distance that makes both pictures agree at each seam, which hides most of it. An animal nearer than about 0.6 m right on a seam can still look doubled. The five original photos are always kept.
