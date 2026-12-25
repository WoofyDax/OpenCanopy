"""What if the parts that arrive are not exactly as drawn?   python tolerance.py   (a few minutes; needs the output of build.py)
1. Fits: 200,000 cameras are built on paper with every size drawn at random between its limits; counts how often each joint still goes together.
2. View: 40 cameras with lenses that sit crooked, shifted and turned, and see less than promised; what share of all directions is still covered?
Limits: [M] stated by the maker or seller, [P] measured from a photo, [E] estimate for a home printer or cheap acrylic."""
import json, os, sys
from build import *
R = np.random.default_rng(6); n = 200000; U = lambda a, b: R.uniform(a, b, n); print_ = lambda: R.normal(0, .10, n).clip(-.3, .3)      # a printed size is off by up to 0.3 mm [E]
rep = []; bad = 0
def fit(what, gap, need=0.0, limit=99.0):
    global bad; p = 100*(gap > need).mean(); ok = p >= limit; bad += not ok; rep.append(f"{what:70s} worst {gap.min():5.2f}  usual {np.median(gap):5.2f} mm   goes together in {p:6.2f} %   {'PASS' if ok else 'LOOK'}"); print(rep[-1], flush=True)
print("1. fits, 200,000 random units")
for name, od, idd in (("metric tube 100 x 94", U(99.4, 100.6), U(93.4, 94.6)), ("US tube 4 x 3.75 in", U(101.2, 102.0), U(94.9, 95.7))):      # +-0.6 mm [E], extruded acrylic
    fit(f"{name}: outside of the tube in the groove", GR[1] + print_() - od/2); fit(f"{name}: inside of the tube over the groove's inner wall", idd/2 - GR[0] - print_()); fit(f"{name}: baffle passes through the tube", idd/2 - 46.2 - print_()); fit(f"{name}: lens front clear of the tube", idd/2 - np.hypot(FRONT + U(-.5, .5), 5.2))
fit("camera barrel in its slot", CAM["slot"] + print_() - (CAM["waist"] + U(-.3, .3))); fit("camera rim cannot fall through its slot", (10 + U(-.3, .6)) - CAM["slot"] - print_())
fit("lamp board 27.7 x 19.5 in its pocket, across", 2*(LAMP["r"] + .5) + print_() - (19.5 + U(-.4, .9))); fit("lamp board in its pocket, along", LAMP["r"] + LAMP["horn"] + 1 + print_() - (27.7 + U(-.4, .6)))
fit("bare LED of a side lamp clear of the metric tube", U(93.4, 94.6)/2 - (LAMP_X + LAMP["tall"] + U(-.6, .6)))
fit("motion sensor in its hole", PIR_D + print_() - (12.0 + U(-.3, .4))); fit("camera board between the clips", 28.7 + print_() - (BRD["w"] + U(-.3, .5)))
for name, w, h, t in (("Walmart onn", 63.0, 96.0, 14.0), ("Miady", 61.0, 91.4, 13.0)): fit(f"{name} power bank, width", 2*SLV["x"] + print_() - (w + U(-.5, .8))); fit(f"{name} power bank with a {PLUG:.0f} mm plug, height", SLV["z1"] - SLV["z0"] + print_() - (h + U(-.5, .8) + PLUG)); fit(f"{name} power bank, thickness", SLV["y1"] - SLV["y0"] + print_() - (t + U(-.5, .8)))
fit("pane in its recess", PANE + .6 + print_() - (PANE + U(-.4, .4))); fit("lens behind its pane in a cap", CAM["front"] - .3 - PANE_T - U(-.15, .15) - U(-.4, .4), .1); fit("aerial of board 6 in front of the card recess", SIX[1] + .8 - (CARD[2] + .8) + print_()/2 + U(-.15, .15))
print("\n2. view, 40 crooked cameras"); parts = bought(); allp = {"b": bottom_cap(), "r": rack(), "d": drum(), "t": top_cap(), **parts, **cords(False)}; skip = ("tube", "pane", "lamp_pane", "cam_glass", "foam", "node_", "hub", "pack", "usb", "gasket", "cord"); base = {k: tri(s) for k, s in allp.items() if not k.startswith(skip)}; base.update({k: tri(s) for k, s in cords(False).items()})
D = fib(30000); mid = np.array([0, 0, ZL]); rays = [Rays({a: t for a, t in base.items() if a != f"cam_body_{k}"}) for k in range(6)]
def turn(v, w): a = np.linalg.norm(w); k = w/max(a, 1e-9); return v*math.cos(a) + np.cross(k, v)*math.sin(a) + np.outer(v @ k, k)*(1 - math.cos(a))
def seen(diag, tilt, dist=2000):
    ok = np.zeros(len(D), bool); P = D*dist + mid
    for k in range(6): O = lens_pos(k) + R.normal(0, .3, 3).clip(-.6, .6); v = P - O; i = np.nonzero(in_picture(turn(v, np.radians(R.normal(0, tilt/2, 3).clip(-tilt, tilt))), k, diag) > 0)[0]; i = i[~ok[i]]; L = np.linalg.norm(v[i], axis=1); ok[i[rays[k].hit(O, v[i]/L[:, None], L) < 0]] = True
    return 100*ok.mean()
out = {}
for diag, tilt, lim in ((160, 0, 99.9), (155, 3, 99.9), (145, 4, 99.9), (135, 4, None), (130, 5, None)):
    q = [seen(diag, tilt) for _ in range(1 if not tilt else 40)]; ok = lim is None or min(q) >= lim; bad += not ok; out[f"{diag}"] = dict(tilt=tilt, worst=round(min(q), 2), mean=round(float(np.mean(q)), 2)); rep.append(f"lenses see {diag} degrees corner to corner and sit up to {tilt} degrees crooked: {np.mean(q):6.2f} % of all directions seen, worst unit {min(q):6.2f} %   {'for information' if lim is None else 'PASS' if ok else 'LOOK'}"); print(rep[-1], flush=True)
open(os.path.join(HERE, "tolerance_report.txt"), "w", encoding="utf-8").write("OpenCanopy v6: what if parts are not exactly as drawn (computer model only)\n\n" + "\n".join(rep) + "\n"); json.dump(out, open(os.path.join(HERE, "tolerance.json"), "w"), indent=1); print("\nRESULT:", "all inside the limits" if not bad else f"{bad} to look at"); sys.exit(bad > 0)
