"""Writes the copper, bare pads, print and part places of the finished board as plain numbers, for the photo-like renderings (KiCad's own python).   python shapes.py board.kicad_pcb out.json"""
import json, os, sys
import pcbnew as K
b = K.LoadBoard(sys.argv[1]); mm = lambda v: round(K.ToMM(int(v)), 3); L = dict(F_Cu=K.F_Cu, B_Cu=K.B_Cu, F_Mask=K.F_Mask, B_Mask=K.B_Mask, F_Silk=K.F_SilkS, B_Silk=K.B_SilkS); out = {"layers": {}, "parts": [], "holes": []}
for n, l in L.items():
    p = K.SHAPE_POLY_SET(); b.ConvertBrdLayerToPolygonalContours(l, p); p.Fracture() if hasattr(p, "Fracture") else None; q = []
    for i in range(p.OutlineCount()): o = p.Outline(i); q.append([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())])
    out["layers"][n] = q
for f in b.GetFootprints():
    m = [(os.path.basename(x.m_Filename)[:-5], [round(v, 3) for v in (x.m_Offset.x, x.m_Offset.y, x.m_Offset.z)], [round(v, 1) for v in (x.m_Rotation.x, x.m_Rotation.y, x.m_Rotation.z)]) for x in f.Models()]; out["parts"].append(dict(ref=f.GetReference(), x=mm(f.GetPosition().x), y=mm(f.GetPosition().y), rot=f.GetOrientationDegrees(), models=m))
    out["holes"] += [(mm(p.GetPosition().x), mm(p.GetPosition().y), mm(p.GetDrillSizeX())) for p in f.Pads() if p.GetDrillSizeX()]
out["vias"] = [(mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetDrillValue())) for t in b.GetTracks() if t.Type() == K.PCB_VIA_T]
json.dump(out, open(sys.argv[2], "w")); print({k: len(v) for k, v in out["layers"].items()}, len(out["parts"]), "parts", len(out["holes"]), "holes", len(out["vias"]), "vias")
