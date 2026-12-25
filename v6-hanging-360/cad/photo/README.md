# Photo-like renderings

These scripts draw the finished camera with Blender. The printed parts, the tube and every position come straight from the CAD, so the pictures always match the files in [`stl/`](../../stl/).

They are **renderings, not photos**. The forest behind the camera is a real panorama.

1. `python fetch_assets.py ASSETS` downloads the part models and the forest light (about 130 MB)
2. `python convert_components.py ASSETS` turns the part models into meshes (needs cadquery)
3. `python ../../pcb/shapes.py ../../pcb/hub/opencanopy_v6_hub.kicad_pcb ASSETS/hub.json` (with KiCad's own python) copies the hub board out of KiCad, then `python board_art.py ASSETS/art` draws the printed faces of all circuit boards
4. `python ../build.py` exports the CAD shapes
5. `blender -b --factory-startup -P scene.py -- ASSETS still hero exploded` renders pictures. The names are in `shots.py`

Good to know:

- The small parts on the boards are KiCad's own 3D models, placed like on the sellers' photos. The hub board is the real one, track by track. On the bought boards the copper tracks are only drawn to look plausible.
- The lamps are shown the way they will be used, without their lens cup and light sensor.

Credits: part models by the [KiCad libraries](https://gitlab.com/kicad/libraries/kicad-packages3D) (CC BY-SA 4.0 with exception), forest panorama [Mossy Forest](https://polyhaven.com/a/mossy_forest) from Poly Haven (CC0).
