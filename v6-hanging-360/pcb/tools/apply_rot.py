"""Apply footprint rotations (rotations.json: {ref: degrees}) with pcbnew so pad orientations follow the footprint.
Usage (KiCad python): apply_rot.py board.kicad_pcb rotations.json"""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
rots = json.load(open(sys.argv[2]))
n = 0
for fp in b.GetFootprints():
    r = rots.get(fp.GetReference())
    if r:
        fp.SetOrientationDegrees(float(r))
        n += 1
pcbnew.SaveBoard(sys.argv[1], b)
print("rotated", n, "footprints")
