"""KiCad python: add GND stitching vias wherever both ground pours are clear, then refill.  usage: stitch.py board.kicad_pcb"""
import sys, pcbnew
from pcbnew import FromMM as mm, VECTOR2I
p = sys.argv[1]; b = pcbnew.LoadBoard(p); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
zs = [z for z in b.Zones() if z.GetNetname().endswith("GND") and not z.GetIsRuleArea()]
F = [z for z in zs if z.IsOnLayer(pcbnew.F_Cu)][0]; B = [z for z in zs if z.IsOnLayer(pcbnew.B_Cu)][0]; code = F.GetNetCode()
pf, pb = F.GetFilledPolysList(pcbnew.F_Cu), B.GetFilledPolysList(pcbnew.B_Cu); n = 0; done = []
import math
def ok(poly, x, y, r):
    return all(poly.Contains(VECTOR2I(mm(x + r * math.cos(a)), mm(y + r * math.sin(a)))) for a in [i * math.pi / 6 for i in range(12)]) and poly.Contains(VECTOR2I(mm(x), mm(y)))
pads = [(q.GetPosition().x / 1e6, q.GetPosition().y / 1e6, max(q.GetSize().x, q.GetSize().y) / 2e6) for f in b.GetFootprints() for q in f.Pads()]
olds = [(t.GetPosition().x / 1e6, t.GetPosition().y / 1e6) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
y = 2.0
while y < 61:
    x = 2.0
    while x < 32:
        if ok(pf, x, y, 0.42) and ok(pb, x, y, 0.42) and all(math.hypot(x - a, y - c) > r + 0.75 for a, c, r in pads) and all(math.hypot(x - a, y - c) > 2.2 for a, c in done) and all(math.hypot(x - a, y - c) > 1.1 for a, c in olds):
            v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(mm(x), mm(y))); v.SetDrill(mm(0.4)); v.SetWidth(mm(0.8)); v.SetNetCode(code); b.Add(v); done.append((x, y)); n += 1
        x += 0.5
    y += 0.5
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(p, b); print("stitching vias:", n)
