import sys, pcbnew, collections, math
b = pcbnew.LoadBoard(sys.argv[1]); W = collections.defaultdict(lambda: collections.defaultdict(float))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_TRACE_T: W[t.GetNetname()][round(t.GetWidth() / 1e6, 2)] += t.GetLength() / 1e6
for n in ("/VBUS_IN", "/+5V", "/+3V3_CAM", "/LAMP_A", "/LAMP_B", "/LAMP_C", "/GND", "/+3V3"): print(n, {k: round(v, 1) for k, v in sorted(W[n].items())})
