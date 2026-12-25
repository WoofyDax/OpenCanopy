"""Widen routed track segments narrower than the board minimum (Freerouting sometimes necks traces down).
Usage (KiCad python): fix_widths.py board.kicad_pcb min_width_mm"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mw = pcbnew.FromMM(float(sys.argv[2]))
n = 0
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_TRACE_T and t.GetWidth() < mw:
        t.SetWidth(mw)
        n += 1
pcbnew.SaveBoard(sys.argv[1], b)
print("widened", n, "segments")
