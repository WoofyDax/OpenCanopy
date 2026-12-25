"""KiCad python: fill the ground areas and add ground vias wherever both sides are clear.   stitch.py board.kicad_pcb"""
import math, sys, pcbnew
from pcbnew import FromMM as mm, VECTOR2I
p = sys.argv[1]; b = pcbnew.LoadBoard(p); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); zs = [z for z in b.Zones() if z.GetNetname().endswith("GND")]; F = [z for z in zs if z.IsOnLayer(pcbnew.F_Cu)][0]; B = [z for z in zs if z.IsOnLayer(pcbnew.B_Cu)][0]
pf, pb = F.GetFilledPolysList(pcbnew.F_Cu), B.GetFilledPolysList(pcbnew.B_Cu); done = [(t.GetPosition().x/1e6, t.GetPosition().y/1e6) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]; n = 0; W, H = 45.72, 81.28
ok = lambda poly, x, y, r: poly.Contains(VECTOR2I(mm(x), mm(y))) and all(poly.Contains(VECTOR2I(mm(x + r*math.cos(i*math.pi/6)), mm(y + r*math.sin(i*math.pi/6)))) for i in range(12))
pads = [(q.GetPosition().x/1e6, q.GetPosition().y/1e6, max(q.GetSize().x, q.GetSize().y)/2e6) for f in b.GetFootprints() for q in f.Pads()]
y = 1.5
while y < H - 1:
    x = 1.5
    while x < W - 1:
        if ok(pf, x, y, .42) and ok(pb, x, y, .42) and all(math.hypot(x - a, y - c) > r + .7 for a, c, r in pads) and all(math.hypot(x - a, y - c) > 3.0 for a, c in done):
            v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(mm(x), mm(y))); v.SetDrill(mm(.35)); v.SetWidth(mm(.7)); v.SetNetCode(F.GetNetCode()); b.Add(v); done.append((x, y)); n += 1
        x += .5
    y += .5
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(p, b); print("ground vias added:", n)
