"""KiCad python: compares every part with the footprint of the assembly house and writes the two order lists.   fab.py hub/opencanopy_v6_hub.kicad_pcb
lib/lcsc_pads.json holds pin names and pad positions of the ordered part numbers, taken from the public EasyEDA / LCSC library on 2026-12-25.
For each part it finds the turn that puts pad 1 on pad 1, pad 2 on pad 2 and so on, so the turn in the CPL file is worked out and not typed in."""
import csv, json, math, os, sys, pcbnew
p = sys.argv[1]; D = os.path.dirname(os.path.abspath(p)); N = os.path.basename(p)[:-10]; b = pcbnew.LoadBoard(p); L = json.load(open(os.path.join(D, "..", "lib", "lcsc_pads.json"), encoding="utf-8")); J = json.load(open(os.path.join(D, "parts.json"))); X = {q["ref"]: q for q in J["parts"]}; bad = []; cpl = []; bom = {}
for f in sorted(b.GetFootprints(), key=lambda f: (f.GetReference()[0], int(f.GetReference()[1:]))):
    r = f.GetReference(); c = J["lcsc"][r]; e = L[c]["pads"]; k = {q.GetNumber(): (q.GetPosition().x/1e6, q.GetPosition().y/1e6) for q in f.Pads() if q.GetNumber()}
    if set(e) != set(k): bad.append(f"{r}: pads {sorted(e)} at the assembly house, {sorted(k)} here"); continue
    n = len(k); mk = [sum(v[i] for v in k.values())/n for i in (0, 1)]; me = [sum(v[i] for v in e.values())/n for i in (0, 1)]; best = None
    for a in (0, 90, 180, 270):
        s, t = math.sin(math.radians(a)), math.cos(math.radians(a)); q = {i: ((v[0] - me[0])*t + (v[1] - me[1])*s + mk[0], -(v[0] - me[0])*s + (v[1] - me[1])*t + mk[1]) for i, v in e.items()}; d = max(math.dist(q[i], k[i]) for i in k)
        if best is None or d < best[0]: best = (d, a, (mk[0] - me[0]*t - me[1]*s, mk[1] + me[0]*s - me[1]*t))
    lim = .16 if n > 5 else .35                                     # small parts have slightly longer pads in one library than in the other
    if best[0] > lim: bad.append(f"{r}: pads differ by {best[0]:.2f} mm")
    want = {i: X[r]["nets"].get(i) for i in k}; have = {q.GetNumber(): q.GetNetname().lstrip("/") for q in f.Pads() if q.GetNumber()}
    if any((w or "") != h and not (w is None and h.startswith("unconnected")) for i, w in want.items() for h in [have[i]]): bad.append(f"{r}: nets on the board differ from the parts list")
    x, y = best[2]; cpl.append((r, f"{x:.3f}mm", f"{-y:.3f}mm", "Top", best[1])); q = bom.setdefault(c, dict(v=X[r]["value"], m=X[r]["mpn"], fp=X[r]["fp"].split(":")[1], refs=[])); q["refs"].append(r)
names = {"U1": {"1": "EN", "2": "GND", "3": "SW", "4": "VIN", "5": "FB"}, "U3": {"1": "VDDIO", "2": "BYP", "4": "SCL", "5": "GND", "6": "SDA", "7": "SA0", "9": "INT2", "10": "GND", "11": "INT1", "12": "GND", "14": "VDD"}, "Q1": {"1": "G", "2": "S", "3": "D"}, "D1": {"1": "K", "2": "A"}}
for r, q in names.items():
    for i, m in q.items():
        if L[J["lcsc"][r]]["pins"].get(i) != m: bad.append(f"{r} pin {i}: {L[J['lcsc'][r]]['pins'].get(i)} at the assembly house, {m} here")
with open(os.path.join(D, "CPL_" + N + ".csv"), "w", newline="") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]); w.writerows(cpl)
with open(os.path.join(D, "BOM_" + N + ".csv"), "w", newline="") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Maker's part or value", "Quantity"]); [w.writerow([L[c]["title"].split("_")[0], ",".join(q["refs"]), q["fp"], c, q["m"], len(q["refs"])]) for c, q in bom.items()]
print(f"{len(cpl)} parts of {len(bom)} kinds compared with the assembly library: pads, pin names and nets " + ("agree" if not bad else "DIFFER")); [print("  ", q) for q in bad]
if len(sys.argv) > 2:                                               # copper shapes for copper.py
    out = {}
    for lay, nm in ((pcbnew.F_Cu, "F"), (pcbnew.B_Cu, "B")):
        for net in ("+5V", "GND", "+3V3_LAMP"):
            s = pcbnew.SHAPE_POLY_SET()
            for t in b.GetTracks():
                if t.GetNetname() == "/" + net and t.IsOnLayer(lay): t.TransformShapeToPolygon(s, lay, 0, 5000, pcbnew.ERROR_INSIDE)
            for f in b.GetFootprints():
                for q in f.Pads():
                    if q.GetNetname() == "/" + net and q.IsOnLayer(lay): q.TransformShapeToPolygon(s, lay, 0, 5000, pcbnew.ERROR_INSIDE)
            for z in b.Zones():
                if z.GetNetname() == "/" + net and z.IsOnLayer(lay): s.Append(z.GetFilledPolysList(lay))
            s.Simplify(); out[nm + net] = [[[(s.Outline(i).CPoint(j).x/1e6, s.Outline(i).CPoint(j).y/1e6) for j in range(s.Outline(i).PointCount())]] + [[(s.Hole(i, h).CPoint(j).x/1e6, s.Hole(i, h).CPoint(j).y/1e6) for j in range(s.Hole(i, h).PointCount())] for h in range(s.HoleCount(i))] for i in range(s.OutlineCount())]
    out["vias"] = [(t.GetNetname()[1:], t.GetPosition().x/1e6, t.GetPosition().y/1e6, t.GetDrillValue()/1e6) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T] + [(q.GetNetname()[1:], q.GetPosition().x/1e6, q.GetPosition().y/1e6, q.GetDrillSize().x/1e6) for f in b.GetFootprints() for q in f.Pads() if q.GetDrillSize().x]
    out["pads"] = {f.GetReference() + "." + q.GetNumber(): (q.GetPosition().x/1e6, q.GetPosition().y/1e6) for f in b.GetFootprints() for q in f.Pads()}; json.dump(out, open(sys.argv[2], "w"))
sys.exit(bool(bad))
