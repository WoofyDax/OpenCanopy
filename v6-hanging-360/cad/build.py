"""OpenCanopy v6: exports the printed parts and checks the whole camera.   python build.py [--quick]   (needs cadquery 2.x, numpy, trimesh, embreex)
Writes ../stl, ../step, model_parts (for the renderings), dims.json and fit_report.txt.  The shapes themselves are in parts.py."""
import json, os, sys, time
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "wiring"))
from parts import *
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")

def tri(s, tol=.2, an=.35): V, F = s.val().tessellate(tol, an); V = np.array([(p.x, p.y, p.z) for p in V]); return V[np.array(F)]
class Rays:                                                        # fast ray tests against many bodies (trimesh with Intel Embree)
    def __init__(s, T):
        import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
        s.names = list(T); s.of = np.repeat(np.arange(len(T)), [len(t) for t in T.values()]); V = np.concatenate([t.reshape(-1, 3) for t in T.values()]); s.i = RayMeshIntersector(trimesh.Trimesh(V, np.arange(len(V)).reshape(-1, 3), process=False))
    def hit(s, O, D, tmax=None):                                   # index of the first body each ray touches, -1 = none (or farther than tmax)
        O = np.broadcast_to(np.asarray(O, float), D.shape); loc, r, f = s.i.intersects_location(O + D*.05, D, multiple_hits=False); out = np.full(len(D), -1)
        t = np.linalg.norm(loc - O[r], axis=1) if len(r) else np.zeros(0); ok = t < (1e9 if tmax is None else tmax[r]) - .1; out[r[ok]] = s.of[f[ok]]; return out
def lens_pos(k): f, y, z = lens_at(k); return pt(k, f + .55, y, z)
def lens_axes(k): R = M(k); r, u, f = -R[:, 1], R[:, 2], R[:, 0]; return np.stack([u, -r, f] if k in (1, 3) else [r, u, f])          # picture right, up, forward
def in_picture(v, k, diag=160.0):                                  # 4:3 picture, even fisheye; margin in degrees to the nearest edge
    q = v @ lens_axes(k).T; n = np.linalg.norm(v, axis=1); th = np.degrees(np.arccos(np.clip(q[:, 2]/n, -1, 1))); ph = np.arctan2(q[:, 1], q[:, 0]); return np.minimum(diag*.4 - abs(th*np.cos(ph)), diag*.3 - abs(th*np.sin(ph)))
def fib(n): i = np.arange(n) + .5; z = 1 - 2*i/n; a = math.pi*(1 + 5**.5)*i; s = np.sqrt(1 - z*z); return np.stack([s*np.cos(a), s*np.sin(a), z], -1)
def hit(a, b):
    p, q = a.val().BoundingBox(), b.val().BoundingBox()
    if p.xmax < q.xmin or q.xmax < p.xmin or p.ymax < q.ymin or q.ymax < p.ymin or p.zmax < q.zmin or q.zmax < p.zmin: return 0
    try: return a.intersect(b).val().Volume()
    except Exception: return 0

def main():
    quick = "--quick" in sys.argv; out = lambda k: os.path.join(ROOT, k); t0 = time.time(); tick = lambda n: print(f"   [{time.time() - t0:.0f} s] {n}", flush=True); rep = []; res = {"parts": {}, "ok": True}
    for k in ("stl", "step", "cad/model_parts"):
        os.makedirs(out(k), exist_ok=True)
        for f in os.listdir(out(k)):
            if f.endswith((".stl", ".step")): os.remove(os.path.join(out(k), f))
    def line(s, good=None):
        if good is not None: res["ok"] &= bool(good); s += "   PASS" if good else "   FAIL"
        rep.append(s); print(s, flush=True)
    line("OpenCanopy v6 geometric check (computer model only, nothing printed)\n")
    raw = {"1_bottom_cap": bottom_cap(), "2_door": door(), "3_board_rack": rack(), "4_camera_drum": drum(), "5_top_cap": top_cap(), "6_lens_plate_print_2": lens_plate()}
    zmin = lambda s: s.translate((0, 0, -s.val().BoundingBox().zmin)); ex = lambda s, p, a=.03, b=.12: cq.exporters.export(s, p, tolerance=a, angularTolerance=b); upside = ("5_top_cap",)
    for n, s in raw.items():
        f = zmin(s.rotate((0, 0, 0), (1, 0, 0), 180) if n in upside else s); ex(f, os.path.join(out("stl"), n + ".stl")); cq.exporters.export(f, os.path.join(out("step"), n + ".step")); v = s.val(); solids = len(s.solids().vals()); bb = f.val().BoundingBox(); vol = v.Volume()/1000
        res["parts"][n] = dict(vol=vol, bbox=[bb.xlen, bb.ylen, bb.zlen]); line(f"{n:22s} {vol:6.1f} cm3   {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f} mm   solids={solids}", v.isValid() and solids == 1 and max(bb.xlen, bb.ylen) <= 180 and bb.zlen <= 120.1)
    for n, s in coupons().items(): ex(s, os.path.join(out("stl"), n + ".stl"))
    ex(gasket_door(.6, 0), os.path.join(out("stl"), "template_door_gasket_cut_from_3mm_sponge.stl"))
    placed = {k: v for k, v in raw.items() if k[0] in "12345"}; cr = raw["6_lens_plate_print_2"].rotate((0, 0, 0), (1, 0, 0), 180).rotate((0, 0, 0), (0, 1, 0), 90)
    for k in (4, 5): placed[f"6_lens_plate_{k}"] = place(cr.translate((-cr.val().BoundingBox().xmin + H - 8.9, *SPOT[k][0])), k)
    parts = bought(); hang = {True: cords(True), False: cords(False)}; quarter = span(0, 300, 0, 300, -300, 600); shown = {"p_" + k: v for k, v in placed.items()}
    for n, s in {**shown, **parts, **hang[True]}.items(): ex(s, os.path.join(out("cad/model_parts"), n + ".stl"), .02, .06)
    for n, s in {**shown, **{k: v for k, v in parts.items() if k.startswith(("tube", "pane", "lamp_pane", "gasket", "pack", "foam"))}}.items():
        q = s.cut(quarter)
        if q.solids().vals(): ex(q, os.path.join(out("cad/model_parts"), "cut__" + n + ".stl"), .02, .06)
    tick("exported"); allp = {**placed, **parts, **{n: s for n, s in hang[True].items() if "up" not in n}}; N = list(allp); bad = []; both = lambda a, b, p: a.startswith(p) and b.startswith(p)
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            if a.startswith("gasket") or b.startswith("gasket") or a[-2:] == b[-2:] and (both(a, b, "node_") or both(a, b, "cam_") or both(a, b, "pir")) or both(a, b, "hub"): continue
            if both(a, b, ("node_wires", "scr_")): continue                                # the wires are drawn as a block that covers every hole; whether a used hole lies under a washer is tested below
            v = hit(allp[a], allp[b])
            if v > .5: q = allp[a].intersect(allp[b]).val().BoundingBox(); bad.append((a, b, round(v, 1), [round(z, 1) for z in (q.xmin, q.xmax, q.ymin, q.ymax, q.zmin, q.zmax)]))
    line(f"\nOverlapping pairs over 0.5 mm3 among {len(N)} bodies: {len(bad)}", not bad); [line("   overlap " + str(b)) for b in bad]; tick("overlaps done")

    # ---- the whole-sphere test: for every direction, is there at least one lens with a free line of sight?  The clear tube and the panes do not count as obstacles.
    skip = ("tube", "pane", "lamp_pane", "cam_glass", "foam", "node_", "hub", "scr_", "pack", "usb", "gasket", "cord"); base = {n: tri(s) for n, s in allp.items() if not n.startswith(skip)}; D = fib(20000 if quick else 200000); sph = {}; mid = np.array([0, 0, ZL])
    for mode, one in (("strung between two branches", False), ("hanging from one branch", True)):
        T = {**base, **{n: tri(s) for n, s in hang[one].items()}}; sph[mode] = {}; R0 = [Rays({n: t for n, t in T.items() if n != f"cam_body_{k}"}) for k in range(6)]
        for dist in (500, 1000, 2000, 5000, 30000):
            P = D*dist + mid; ok = np.zeros(len(P), int)
            for k in range(6): O = lens_pos(k); v = P - O; i = np.nonzero(in_picture(v, k) > 0)[0]; L = np.linalg.norm(v[i], axis=1); ok[i[R0[k].hit(O, v[i]/L[:, None], L) < 0]] += 1
            sph[mode][dist] = (100*(ok > 0).mean(), 100*(ok > 1).mean())
        line(f"Directions seen by at least one lens, {mode}: " + ", ".join(f"{a:.2f} % at {d/1000:g} m" for d, (a, _) in sph[mode].items()), min(a for d, (a, _) in sph[mode].items() if d >= 1000) > (99.0 if one else 99.9))
    line("   seen by two or more: " + ", ".join(f"{b:.0f} % at {d/1000:g} m" for d, (_, b) in sph["strung between two branches"].items())); res["sphere"] = {m: {str(d): v for d, v in q.items()} for m, q in sph.items()}
    for nm, key, half in (("lamp", "lamp_led_", 50), ("motion sensor", "pir_", 50)):
        b = tot = 0; who = {}
        for k in range(6 if nm == "lamp" else 10):
            if nm == "lamp": x, y, z = lamp_at(k); ax = M(k)[:, 0]; O = pt(k, x + LAMP["tall"] + .1, y, z)
            elif k < 8: a = math.radians(90*A8[k][0] + 22.5*A8[k][1]); ax = np.array([math.cos(a), math.sin(a), 0]); O = ax*(RC + 5.8) + np.array([0, 0, PIR_Z])
            else: ax = M(k - 4)[:, 0]; O = pt(k - 4, H + 4.6, *SPOT[k - 4][2])
            e1 = np.cross(ax, [.1, .2, .97] if abs(ax[2]) < .5 else [1, .1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); R = np.array([ax*math.cos(math.radians(h)) + (e1*math.cos(p) + e2*math.sin(p))*math.sin(math.radians(h)) for h in np.linspace(0, half, 7) for p in np.linspace(0, 2*math.pi, 24, endpoint=False)]); z_ = Rays({n: t for n, t in T.items() if n != key + str(k)}); h = z_.hit(O, R)
            for n in h[h >= 0]: who[z_.names[n]] = who.get(z_.names[n], 0) + 1
            b += int((h >= 0).sum()); tot += len(R)
        line(f"Rays inside every {nm} cone of +-{half} degrees that hit something: {b} of {tot} {who if who else ''}", b <= .02*tot)

    # ---- windows, light leaks, assembly
    edge = 5.0 + .8*math.tan(math.radians(80)) + PANE_T*math.tan(math.asin(math.sin(math.radians(80))/1.49)); line(f"Widest ray leaves a cap window {edge:.1f} mm from its centre; clear hole {HOLE:.1f} mm", edge < HOLE)
    ghost = math.degrees(math.atan2(ZLAMP - ZL, 2*RI - FRONT - LAMP_X - LAMP["tall"])); line(f"Mirror image of a lamp in the tube wall lies {ghost:.0f} degrees off the lens axis, outside the picture (64); the baffle between them is {BAF[1] - BAF[0]:.0f} mm tall", ghost > 64)
    inside = [n for n in allp if n.startswith(("3_", "4_", "node_", "hub", "lamp_", "cam_", "pack")) and allp[n].val().BoundingBox().zmin > SK0 and allp[n].val().BoundingBox().zmax < SK1 + 5]; far = {n: np.hypot(*tri(allp[n]).reshape(-1, 3)[:, :2].T).max() for n in inside}; w = max(far, key=far.get); line(f"Largest radius of anything inside the tube: {far[w]:.2f} mm ({w}); the tube is {RI:.1f} mm inside", far[w] < RI - .4); wide = max(np.hypot(*tri(allp[f"{q}_{k}"]).reshape(-1, 3)[:, :2].T).max() for q in ("lamp_pcb", "lamp_led") for k in range(4)); line(f"Side lamps, cup removed: the board and its bare LED reach {wide:.1f} mm from the axis, {RI - wide:.1f} mm short of the tube", wide < RI - .5)
    slide = max(hit(placed["4_camera_drum"].translate((0, 0, float(dz))), s) for dz in (8, 20, 35, 50, 65) for n, s in allp.items() if n.startswith(("3_", "scr_side")) or n.startswith("node_") and n[-1] in "0123"); line(f"The camera drum goes over the loaded rack from above: largest overlap on the way {slide:.2f} mm3", slide < .5)
    bk = max(hit(allp[n].translate((0, 0, -float(dz))), placed["1_bottom_cap"]) for n in ("pack_0", "pack_1") for dz in np.arange(10, 111, 20)); line(f"The power bank slides out downwards: largest overlap {bk:.2f} mm3", bk < .5)
    card = allp["node_card_5"]; way = [hit(card.translate((0, 0, -z)), placed["1_bottom_cap"]) for z in (2, 6, 10, 14)] + [hit(card.translate((0, -y, -14)), placed["1_bottom_cap"]) for y in (3, 6, 10)]; out_ = SIX[2] + BRD["ant"] - (card.val().BoundingBox().zmax - 14); line(f"The memory card comes out into the empty battery bay: largest overlap {max(way):.2f} mm3, clear of its slot by {out_:.1f} mm", max(way) < .5 and out_ > .2)
    # ---- can it be put together, in this order?   Every board is moved into its seat from where a hand holds it, and every screw is reached with a 6 mm wide screwdriver
    P1, P3, P5 = placed["1_bottom_cap"], placed["3_board_rack"], placed["5_top_cap"]; grp = lambda *q: [allp[n] for n in allp if n.startswith(q)]; node = lambda k: [allp[n] for n in allp if n.startswith("node_") and n.endswith(f"_{k}")]; hubs = grp("hub_"); swp = lambda what, d, into, far=30: max(hit(w.translate(tuple(q*z for q in d)), t) for w in what for t in into for z in (1.0, 2.5, 5, 9, 15, far))
    moves = {"board 6 (without its card) from the front into the bottom cap": swp([allp[n] for n in allp if n.startswith("node_") and n.endswith("_5") and "card" not in n], (0, 1, 0), [P1]), "hub board from the front": swp(hubs, (0, 1, 0), [P1, *node(5)]), "boards 1 and 3 from outside, 3 mm high, then down": max(max(swp([w.translate((0, 0, 3)) for w in node(k)], (q, 0, 0), [P3, P1]), max(hit(w.translate((0, 0, z)), P3) for w in node(k) for z in (1, 2, 3))) for k, q in ((0, 1), (2, -1))), "boards 2 and 4 lower edge first, then upright": max(hit(w.rotate((0, q*(YB + BRD["t"]), ZB24 + .3), (1, q*(YB + BRD["t"]), ZB24 + .3), -q*a_), P3) for k, q in ((1, 1), (3, -1)) for w in node(k) for a_ in (2, 5, 10, 18)), "board 5 from below into the top cap": swp(node(4), (0, 0, -1), [P5, *grp("cam_body_4", "lamp_pcb_4", "6_lens_plate_4", "pir_8")]), "rack from above onto the sleeve": swp([P3], (0, 0, 1), [P1, *hubs, *node(5)], 60)}
    line("Boards go into their places: " + ", ".join(f"{k} {v:.2f} mm3" for k, v in moves.items()), max(moves.values()) < .5); C = clamps(); reach = {}
    for n, (a, u, e, f, g_, L_) in C.items():
        nn, uu = cq.Vector(*a), cq.Vector(*u); tool = cq.Workplane(cq.Plane(origin=cq.Vector(*e) + uu*EDGE + nn*(f + 3.0), normal=nn)).circle(3.0).extrude(70); near = {"h": [P1, *hubs, *node(5)], "s": [P1, *node(5)] if n[:3] == "six" else [P3, *node(0), *node(1), *node(2), *node(3)], "f": [P5, *node(4)]}[n[0]]; reach[n] = max(hit(tool, w) for w in near)
    drv = [cq.Workplane("XY").workplane(offset=DECK[1] + 1.8).center(s*28.0, SLV["y1"] + 3.6).circle(3.0).extrude(90) for s in (1, -1)]; reach["rack"] = max(hit(q, P3) for q in drv); line(f"Screwdriver reaches all {len(C)} edge screws and the 2 rack screws, in the order of the assembly list: worst {max(reach.values()):.2f} mm3 {[k for k, v in reach.items() if v > .5] or ''}", max(reach.values()) < .5)
    import harness as HN; used = lambda k: [HN.hole(k, q) for q in [h for h, *_ in HN.W.NODE if not (k > 3 and h == "14")] + ([h for h, *_ in HN.W.NODE6] if k == 5 else [])]; under = []
    for n, (a, u, e, f, g_, L_) in C.items():
        J = HN.joints() if n[0] == "h" else used({"six": 5, "sid": int(n[4]) if n[:4] == "side" else 0, "fiv": 4}[n[:3]]); s = np.cross(u, a); half = (5.3 if n[0] == "s" else 2.2 if n[0] == "f" else 3.2)
        for j in J:
            d = np.array(j) - np.array(e); du, ds = d @ np.array(u), d @ s
            if (-2.4 - .9 < du < .9 and abs(ds) < half + .9) or np.hypot(du - EDGE, ds) < WASH + .9: under.append((n, round(du, 1), round(ds, 1)))
    line(f"Solder joints under a mount or a washer: {len(under)} {under[:4] or ''}", not under)
    d, b = placed["2_door"], placed["1_bottom_cap"]; tip = d.rotate((0, DOOR["y1"] + 2, 2.2), (1, DOOR["y1"] + 2, 2.2), 20); off = min(hit(tip.translate((0, -dy, -dz)), b) for dy in (2, 3, 4) for dz in (0, .5, 1, 2)); hold = hit(d.translate((0, 0, -2.5)), b)
    line(f"Door: overlap closed {hit(d, b):.2f} mm3; without the screw the tongue still holds its other side: {hold > 1}; swung down and pulled back it comes free: {off:.2f} mm3", hit(d, b) < .5 and hold > 1 and off < 1)
    g = gasket_door(.3, 0).val().Volume(); c2 = [hit(gasket_door(.3, DOOR["t"] + DOOR["g"] + .05), b)/g, hit(gasket_door(.3, DOOR["t"] - .35), d)/g]; line("Door seal faces unbroken all the way round: " + ", ".join(f"{100*c:.1f} %" for c in c2), min(c2) > .99)
    gr = lambda z: ring(GR[0] + .5, GR[1] - .5, z, z + .3); gv = gr(0).val().Volume(); c3 = [hit(gr(TUBE[0] - .85), b)/gv, hit(gr(TUBE[1] + .55), placed["5_top_cap"])/gv]; line("Floor of the tube grooves unbroken: " + ", ".join(f"{100*c:.1f} %" for c in c3), min(c3) > .995)

    inch = ring(47.625, 50.8, *TUBE); q = [hit(inch, s) for n, s in allp.items() if n != "tube" and not n.startswith("foam")]; line(f"The US tube, 4 in outside and 3.75 in inside, fits the same caps: largest overlap {max(q):.2f} mm3", max(q) < .5)
    vol = sum(res["parts"][n]["vol"]*(int(n.split("print_")[1]) if "print_" in n else 1) for n in raw)
    res["dims"] = dict(height=ZT, dia_tube=2*RO, dia_cap=2*RC, dia_hat=2*RH, dia_eyes=2*(EYE_R + EYE), tube_len=TUBE[1] - TUBE[0], lens_up=ZL, print_vol=vol, ZLO=0, ZHI=ZT); res["lens"] = [[round(float(v), 2) for v in lens_pos(k)] for k in range(6)]; res["axes"] = [lens_axes(k).round(4).tolist() for k in range(6)]; res["lens_z"] = ZL
    res["lamps"] = [[((pt(k, lamp_at(k)[0] + LAMP["tall"] + .1, *lamp_at(k)[1:]) - [0, 0, ZL])/1000).round(5).tolist(), M(k)[:, 0].round(4).tolist()] for k in range(6)]          # metres from the middle of the side lenses
    at = lambda k, p: np.array(put_board(cq.Workplane("XY").box(.1, .1, .1).translate(p), k).val().Center().toTuple()); res["board_matrix"] = [[(at(k, e) - at(k, (0, 0, 0))).round(5).tolist() for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))] + [at(k, (0, 0, 0)).round(3).tolist()] for k in range(6)]     # for the renderings
    line("\n" + "\n".join(f"{k:14s} {v:8.2f}" for k, v in res["dims"].items())); line("\nRESULT: " + ("ALL CHECKS PASS (model against published, photo-scaled and estimated part sizes)" if res["ok"] else "PROBLEMS FOUND"))
    open(os.path.join(HERE, "fit_report.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n"); json.dump(res, open(os.path.join(HERE, "dims.json"), "w"), indent=1)
if __name__ == "__main__": main()
