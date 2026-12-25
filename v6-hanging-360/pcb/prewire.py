"""KiCad python: the tracks that carry the lamp and camera current, laid by hand before the autorouter does the signals.   prewire.py board.kicad_pcb [again]
'again' puts back whatever the autorouter's session file left out."""
import sys, pcbnew
from pcbnew import FromMM as mm, VECTOR2I
p = sys.argv[1]; b = pcbnew.LoadBoard(p); nets = b.GetNetsByName(); pad = {}
for f in b.GetFootprints():
    for q in f.Pads(): pad[f.GetReference() + "." + q.GetNumber()] = (q.GetPosition().x/1e6, q.GetPosition().y/1e6)
have = {(t.Type(), t.GetLayer(), t.GetStart().x//2000, t.GetStart().y//2000, t.GetEnd().x//2000, t.GetEnd().y//2000) for t in b.GetTracks()}; n = 0
P = lambda q: pad[q] if isinstance(q, str) else q
def add(t):
    global n; k = (t.Type(), t.GetLayer(), t.GetStart().x//2000, t.GetStart().y//2000, t.GetEnd().x//2000, t.GetEnd().y//2000)
    if k not in have: t.SetLocked(True); b.Add(t); have.add(k); n += 1
def way(net, w, *pts, layer=pcbnew.F_Cu):
    pts = [P(q) for q in pts]
    for a, e in zip(pts, pts[1:]):
        if a == e: continue
        t = pcbnew.PCB_TRACK(b); t.SetStart(VECTOR2I(mm(a[0]), mm(a[1]))); t.SetEnd(VECTOR2I(mm(e[0]), mm(e[1]))); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(nets["/" + net]); add(t)
def via(net, *pts, d=.8, h=.4):
    for x, y in map(P, pts): v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(mm(x), mm(y))); v.SetDrill(mm(h)); v.SetWidth(mm(d)); v.SetNet(nets["/" + net]); add(v)
X = lambda q, dx=0, dy=0: (round(pad[q][0] + dx, 3), round(pad[q][1] + dy, 3)); B = pcbnew.B_Cu; V = "+5V"; L = "+3V3_LAMP"
# 5 V: from the fuse to the left edge, up that edge, across the top, down the right edge; the two edges on both sides of the board
S = 68.55; T = 6.2; way(V, 2.2, (1.5, S), (18.7, S)); way(V, 2.4, "F1.2", (X("F1.2")[0], S)); way(V, 1.8, "D1.1", (X("D1.1")[0], S))
for q in (pcbnew.F_Cu, B): way(V, 1.7, (1.27, S), "P6.1", "P5.1", "P4.1", (1.27, T), layer=q); way(V, 1.7, (44.45, T), "P1.1", "P2.1", "P3.1", layer=q)
way(V, 2.6, (1.7, T), (44.0, T)); via(V, (1.6, T), (3.0, T), (44.1, T), (42.7, T), (1.6, S), (3.0, S), (4.4, S), (1.27, 62.0), (1.27, 65.2), (1.27, 14.0), (44.45, 14.0))
way("+5V_IN", 2.2, "J1.1", (11.2, X("F1.1")[1]), "F1.1"); [way(V, 1.5, q + ".1", (X(q + ".1")[0], T)) for q in ("C1", "C2")]; way(V, 1.2, "C3.1", (X("C3.1")[0], T)); way(V, 1.2, "C4.1", (X("C4.1")[0], T))
way(V, .8, "U1.4", (X("U1.4")[0], T)); way(V, 1.0, "C3.1", X("U1.4", .1, -.1)); y = 11.2; way(V, .3, "U1.1", (X("U1.1")[0], y), (X("U1.4")[0], y), "U1.4")
# converter: switch node short, output down the middle to the three lamp plugs
way("SW", .6, "U1.3", X("U1.3", 0, .9)); way("SW", 1.2, X("U1.3", .1, 1.4), "L1.1"); way(L, 1.6, "L1.2", (24.0, 18.8), (21.84, 20.9)); way(L, 1.4, "C6.1", X("L1.2", .5)); way(L, 1.4, "C5.1", (21.84, 18.6), (21.84, 20.9)); way(L, 2.4, (21.84, 20.9), (21.84, 62.23))
for h in ("L41", "L52", "L63"): way(L, 1.6, h + ".3", h + ".4")
way("FB", .25, "U1.5", "R10.1"); way("FB", .25, "R10.1", (X("R10.1")[0], X("R9.2")[1]), "R9.2"); way(L, .25, "R9.1", (X("R9.1")[0], 15.3), (X("C5.1")[0], 15.3), "C5.1"); way(L, .3, "R7.1", (21.84, X("R7.1")[1])); way(L, .3, "R8.1", (21.84, X("R8.1")[1]))
way("GND", .5, "U1.2", X("U1.2", 0, 1.2), (21.9, 14.05)); via("GND", (21.9, 14.05), d=.7, h=.35)
for q, d in (("C1.2", (1.7, 0)), ("C1.2", (-1.7, 0)), ("C2.2", (1.7, 0)), ("C2.2", (-1.7, 0)), ("C3.2", (0, 1.5)), ("C3.2", (.95, 1.3)), ("C4.2", (1.5, .5)), ("C4.2", (1.5, -.5)), ("C5.2", (-1.5, .4)), ("C5.2", (-1.5, -.5)), ("C6.2", (1.5, .4)), ("C6.2", (1.5, -.5)), ("D1.2", (-1.0, 2.0)), ("D1.2", (1.0, 2.0))): e = X(q, *d); way("GND", .7, q, e); via("GND", e)
# lamps: drain to the plug, source straight into the ground plane
for i, h in enumerate(("L41", "L52", "L63")):
    for k, pin, s in ((i + 1, h + ".6", 1), (i + 4, h + ".1", -1)):
        way(f"LAMP{k}-", 1.0, f"Q{k}.3", (X(pin)[0], X(f"Q{k}.3")[1] + abs(X(pin)[0] - X(f"Q{k}.3")[0])), pin); a = X(f"Q{k}.2", 1.35*s, 0); way("GND", .8, f"Q{k}.2", a); via("GND", a); a = X(f"Q{k}.2", .5*s, -1.15*s if s > 0 else 1.15); way("GND", .7, f"Q{k}.2", a); via("GND", a)
pcbnew.SaveBoard(p, b); print("power tracks laid:", n)
