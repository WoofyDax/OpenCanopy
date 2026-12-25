"""Proof that calibration and stitching work, on a made-up scene where the truth is known.
A simulated camera is built badly on purpose (lenses crooked, off centre, wrong focal length, 0.7 mm out of place), it photographs a clearing with trees, and the tools have to recover it."""
import json, multiprocessing, sys, os, numpy as np, cv2, calibrate as cal, stitch as st
from rig import fit_to, R, load, to_pixel, to_ray, basis
rng = np.random.default_rng(5); NZ = rng.random((8, 256, 256)).astype(np.float32)
def noise(u, v, k, s): u, v = u*s, v*s; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a*a*(3 - 2*a), b*b*(3 - 2*b); T = NZ[k]; g = lambda p, q: T[p & 255, q & 255]; return (g(i, j)*(1-a) + g(i+1, j)*a)*(1-b) + (g(i, j+1)*(1-a) + g(i+1, j+1)*a)*b
def tex(u, v, k): return sum(noise(u, v, (k + n) % 8, s)*w for n, (s, w) in enumerate(((1.7, .28), (5, .26), (15, .24), (41, .22))))
class Scene:
    """ground plane, a ring of trunks at 1 to 5 m, a hedge wall at 'far' metres and a leafy canopy"""
    def __init__(s, seed, h=1.2, far=8, trunks=14, animals=()): r = np.random.default_rng(seed); s.h, s.far, s.top = h, far, 3.2 if far < 20 else 12.0; a = r.uniform(0, 2*np.pi, trunks); d = r.uniform(1.2, 5, trunks); s.t = np.stack([d*np.cos(a), d*np.sin(a), r.uniform(.05, .22, trunks)], 1); s.k = seed; s.animals = animals                                                         # animals: (distance, direction, length, height, lift above the ground)
    def shade(s, O, D, night=False):
        shp = D.shape[:-1]; D = (D/np.linalg.norm(D, axis=-1, keepdims=True)).reshape(-1, 3).astype(np.float32); O = np.broadcast_to(np.asarray(O, np.float32).reshape(-1, 3), D.shape); best = np.full(len(D), 90.0, np.float32); col = np.full((len(D), 3), 200.0, np.float32)
        def put(t, paint):                                                                      # paint only the pixels this surface wins
            m = np.nonzero((t > .05) & (t < best))[0]
            if len(m): best[m] = t[m]; col[m] = paint(O[m] + D[m]*t[m][:, None])
        with np.errstate(all="ignore"):
            put(-(O[:, 2] + s.h)/D[:, 2], lambda P: 40 + 170*tex(P[:, 0], P[:, 1], s.k)[:, None]*np.array([.55, .8, .75]))
            A = D[:, 0]**2 + D[:, 1]**2
            def tube(x, y, r, wall):
                ox, oy = O[:, 0] - x, O[:, 1] - y; B = ox*D[:, 0] + oy*D[:, 1]; q = B*B - A*(ox*ox + oy*oy - r*r); t = (-B + np.sqrt(q))/A if wall else (-B - np.sqrt(q))/A
                put(t, lambda P: (30 + 190*tex(np.arctan2(P[:, 1] - y, P[:, 0] - x)*(8 if wall else 3*r) + x, P[:, 2]*(8/r if wall else 1), s.k + 2)[:, None])*(np.array([.5, .85, .6]) if wall else np.array([.45, .6, .85])))
            for x, y, r in s.t: tube(x, y, r, False)
            for d, a, ln, ht, lift in s.animals:                                                   # an egg-shaped body
                c = np.array([d*np.cos(a*R), d*np.sin(a*R), -s.h + lift + ht/2]); e = np.array([-np.sin(a*R), np.cos(a*R), 0]); f = np.array([np.cos(a*R), np.sin(a*R), 0]); M = np.stack([e/(ln/2), f/(ln/5), [0, 0, 2/ht]]).astype(np.float32); o, v = (O - c.astype(np.float32)) @ M.T, D @ M.T; A2, B2 = (v*v).sum(1), (v*o).sum(1); put((-B2 - np.sqrt(B2*B2 - A2*((o*o).sum(1) - 1)))/A2, lambda P: (70 + 150*tex(P[:, 0]*6 + P[:, 1]*6, P[:, 2]*9, s.k + 3)[:, None])*np.array([.55, .72, .95]))
            put((s.top - O[:, 2])/D[:, 2], lambda P: np.clip(420*(tex(P[:, 0]*.7, P[:, 1]*.7, s.k + 1)[:, None] - .22), 0, 255)*np.array([.85, 1, .8])); tube(0, 0, s.far, True)
        if night: col = col.mean(-1, keepdims=True)*np.minimum(1.3, 6/(best[:, None]**2 + .8))*np.ones(3)
        return col.reshape(*shp, 3), best.reshape(shp)
def photo(scene, c, w, h, night=False, gain=1.0, noise_sd=2.0):
    u, v = np.meshgrid(np.arange(w) + 0., np.arange(h) + 0.); D, O = to_ray(u, v, c, True); img, dist = scene.shade(O, D, night); sd = 7.0 if night else noise_sd; return np.clip(img*gain + rng.normal(0, sd, img.shape), 0, 255).astype(np.uint8), dist
def crooked(rig, seed):
    r = np.random.default_rng(seed); t = json.loads(json.dumps(rig))
    for c in t["cameras"]: c["yaw"] += r.normal(0, 1.5); c["pitch"] += r.normal(0, 1.5); c["roll"] += r.normal(0, 1.5); c["f"] *= 1 + r.normal(0, .03); c["cx"] += r.normal(0, 18); c["cy"] += r.normal(0, 18); c["k1"] += r.normal(-.02, .015); c["pos"] = (np.array(c["pos"]) + r.normal(0, .0007, 3)).tolist()
    return t
def seam_error(rig, truth, d):                                                                   # a point at distance d seen by two cameras: how far apart does the stitch put it?
    D = st.dirs(720, 360); P = D*d; e = []
    X = [to_pixel(P, c) for c in truth["cameras"]]; w, h = rig["width"], rig["height"]; ok = [(x > 40) & (x < w - 40) & (y > 40) & (y < h - 40) & (a < 85*R) for x, y, a in X]
    G = [to_ray(x, y, c, True) for (x, y, a), c in zip(X, rig["cameras"])]; ray = []
    for g, p in G: b = (g*p).sum(-1); s = -b + np.sqrt(b*b - (p*p).sum(-1) + d*d); q = p + g*s[..., None]; ray.append(q/np.linalg.norm(q, axis=-1, keepdims=True))
    for i in range(len(ray)):
        for j in range(i): m = ok[i] & ok[j]; e.append(np.degrees(np.arccos(np.clip((ray[i][m]*ray[j][m]).sum(-1), -1, 1))))
    e = np.concatenate(e); return float(np.sqrt((e**2).mean())), float(np.percentile(e, 95))
def one_unit(seed):                                                                              # build one crooked camera, photograph four scenes, calibrate, compare with the truth
    global rng; rng = np.random.default_rng(100 + seed); rig = fit_to(load(), 1600, 1200); w, h = rig["width"], rig["height"]; truth = crooked(rig, seed); sets = [[cv2.cvtColor(photo(Scene(seed*10 + k, h=1.2 + .05*np.cos(seed*7 + k*2), far=(45, 45, 8, 8)[k]), c, w, h)[0], cv2.COLOR_BGR2GRAY) for c in truth["cameras"]] for k in range(4)]
    got = cal.calibrate(sets, rig, log=lambda *a: None); b, a_ = seam_error(rig, truth, 3), seam_error(got, truth, 3); r = dict(seed=seed, before_rms=b[0], before_p95=b[1], after_rms=a_[0], after_p95=a_[1], points=got["calibration"]["points"], fit_px=got["calibration"]["rms_px"]); print({k: round(v, 3) for k, v in r.items()}, flush=True); return dict(r, got=got, truth=truth)
if __name__ == "__main__":
    out = next((a for a in sys.argv[1:] if not a.startswith("-")), os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_output")); os.makedirs(out, exist_ok=True); rig = fit_to(load(), 1600, 1200); w, h = rig["width"], rig["height"]; res = []
    if "--picture-only" not in sys.argv:
        with multiprocessing.Pool(3) as pool: res = pool.map(one_unit, range(1, 4 if "--quick" in sys.argv else 7), chunksize=1)
        for r in res: got, truth = r.pop("got"), r.pop("truth"); [json.dump(got, open(out + "/rig.json", "w"), indent=1), json.dump(truth, open(out + "/truth.json", "w"), indent=1)] if r["seed"] == 1 else None
    if not res: res = json.load(open(out + "/calibration_test.json"))
    json.dump(res, open(out + "/calibration_test.json", "w"), indent=1); worst = max(r["after_p95"] for r in res); print("seam misfit before calibration, 95th percentile: %.2f deg; after, worst build: %.2f deg" % (np.mean([r["before_p95"] for r in res]), worst)); assert worst < .5, "calibration not good enough"
    truth, got = json.load(open(out + "/truth.json")), json.load(open(out + "/rig.json")); sc = Scene(77)
    for name, night in (("day", False), ("night", True)):
        im = [photo(sc, c, w, h, night, gain=g)[0] for c, g in zip(truth["cameras"], (1, .85, 1.15, .95, 1.05, .9))]
        for i, x in enumerate(im): cv2.imwrite(f"{out}/{name}_C{i+1}.jpg", x)
        for tag, rg in (("uncalibrated", rig), ("calibrated", got)): p, info = st.stitch(im, rg, 4096); st.save(f"{out}/{name}_{tag}_360.jpg", p)
        ref, _ = sc.shade(np.zeros(3), st.dirs(2048, 1024), night); cv2.imwrite(f"{out}/{name}_truth.jpg", np.clip(ref, 0, 255).astype(np.uint8)); print(name, "sphere covered %.1f%%" % (info["seen"]*100), "gains", info["gains"])
