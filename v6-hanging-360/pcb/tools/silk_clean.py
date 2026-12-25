"""Move reference designators of small passives / test points / holes from silkscreen to the Fab layer (they clutter silk and
collide at 0402 size).  Usage (KiCad python): silk_clean.py board.kicad_pcb"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
n = 0
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref[:1] in ("R", "C", "L", "D", "H") or ref.startswith("TP"):
        t = fp.Reference()
        t.SetLayer(pcbnew.B_Fab if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_Fab)
        n += 1
pcbnew.SaveBoard(sys.argv[1], b)
print("moved", n, "reference texts to Fab")
