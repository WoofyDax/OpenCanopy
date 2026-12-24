# Turning six photos into one

[Back to version 6](../README.md)

You need Python with `pip install numpy scipy opencv-python`.

**Once per camera, after it is glued shut**

1. Hang it outdoors by day over flat, open ground, such as a lawn. Measure the height of the side cameras. Trees or buildings further than 30 m away should be in view.
2. Walk past it so it records. Hang it in a second spot and do it again. Four photo sets are enough.
3. Copy the photos to a folder and run `python tools/calibrate.py FOLDER 1.2`, with your height in metres at the end. It takes about ten minutes and writes `rig.json`. Keep that file with the camera.

**For every event**

`python tools/stitch.py FOLDER --rig rig.json`

Each event becomes one `_360.jpg` that phone and computer photo viewers open as a look-around picture. If `log.csv` is next to the photos, the picture is levelled with the tilt written there.

Add `--views` to also get eight ordinary flat pictures. Add `--tiles` to get 34 smaller pieces, enlarged twice, for wildlife software such as [MegaDetector](https://github.com/agentmorris/MegaDetector). It finds small animals much better that way.

## Why it needs calibrating

Cheap lenses are glued in by hand. A lens that sits a tenth of a millimetre off-centre points about 3 degrees wrong. The program finds the same spots in neighbouring pictures and works out where each lens really looks.

The side cameras also look through the wall of the clear tube, and a curved wall bends light like a weak lens: by almost nothing in the middle of the picture and by up to 4 degrees at its edge. That part does not have to be guessed. The program works it out from the size of the tube.

I tested it on 6 simulated cameras that were built crooked on purpose. Before calibration the pictures missed each other by 8.2 degrees at the seams. Afterwards the worst one missed by 0.23 degrees. A second test photographs a forest built in 3D through the real shape of the tube, with every light ray bent by Blender instead of by my own formula: the joined picture is within 0.1 degrees of the true one for half of it, and within 0.5 degrees for 95 % of it. **No real lens has been calibrated yet.**

## What it cannot fix

The lenses sit 65 to 158 mm apart, so something very close looks different from each one, like closing one eye and then the other. The program looks for the distance that makes both pictures agree at each seam, which hides most of it. An animal nearer than about 0.6 m right on a seam can still look doubled. The six original photos are always kept.
