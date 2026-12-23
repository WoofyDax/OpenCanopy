"""One-time calibration.  Stand the finished camera outdoors by day and let it take 4 or more photo sets in at least two spots, with plenty of detail all round.
At least one spot needs things far away (trees or buildings beyond 30 m): with only near things in view a slightly wrong lens and a slightly wrong distance look the same.  Then:
    python calibrate.py FOLDER            -> writes rig.json next to the photos
It finds the same spots in neighbouring pictures and works out how each lens really points and bends.  No chessboard needed.
Photo names must end in _C1 ... _C5 (the camera writes them that way)."""
import glob, json, os, sys, numpy as np, cv2
from scipy.optimize import least_squares
from rig import R, basis, load, to_pixel, to_ray
KEYS = ("yaw", "pitch", "roll", "f", "cx", "cy", "k1", "k2"); SCALE = np.array([1, 1, 1, 15, 10, 10, .02, .01]); PRIOR = np.array([4, 4, 4, 60, 40, 40, .06, .03])      # step sizes; expected spread from the maker's figures
def pairs(rig):                                                                                 # neighbours: lens axes less than 100 degrees apart
    ax = [basis(c["yaw"], c["pitch"], c["roll"])[2] for c in rig["cameras"]]; return [(i, j) for i in range(len(ax)) for j in range(i) if ax[i] @ ax[j] > np.cos(100*R)]
def seam_view(img, c, mid, up, size=900, half=30):                                             # flat view straight at the seam, so both cameras look alike there
    f = size/2/np.tan(half*R); r = np.cross(mid, up); r /= np.linalg.norm(r); u = np.cross(r, mid); g = np.arange(size) - size/2 + .5; X, Y = np.meshgrid(g, g); D = X[..., None]*r - Y[..., None]*u + f*mid
    x, y, a = to_pixel(D + np.asarray(c["pos"]), c); return cv2.remap(img, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR, borderValue=0), x, y
def matches(ia, ib, ca, cb, sift):                                                               # three flat views along each seam: middle, upper and lower part
    fa, fb = (basis(c["yaw"], c["pitch"], c["roll"])[2] for c in (ca, cb)); m0 = fa + fb; m0 /= np.linalg.norm(m0); up0 = np.cross(fa, fb); up0 /= np.linalg.norm(up0); out = [np.empty((0, 4))]
    for tilt in (-32, 0, 32):
        c, s = np.cos(tilt*R), np.sin(tilt*R); out.append(match_view(ia, ib, ca, cb, sift, c*m0 + s*up0, c*up0 - s*m0))
    return np.vstack(out)
def match_view(ia, ib, ca, cb, sift, mid, up):
    va, xa, ya = seam_view(ia, ca, mid, up); vb, xb, yb = seam_view(ib, cb, mid, up); ka, da = sift.detectAndCompute(va, (va > 0).astype(np.uint8)); kb, db = sift.detectAndCompute(vb, (vb > 0).astype(np.uint8))
    if da is None or db is None or len(ka) < 8 or len(kb) < 8: return np.empty((0, 4))
    good = [m for m, n in (q for q in cv2.BFMatcher().knnMatch(da, db, k=2) if len(q) == 2) if m.distance < .75*n.distance]
    if len(good) < 8: return np.empty((0, 4))
    p = np.float32([ka[m.queryIdx].pt for m in good]); q = np.float32([kb[m.trainIdx].pt for m in good]); shift = np.median(q - p, 0); near = np.linalg.norm(q - p - shift, axis=1) < 110; p, q = p[near], q[near]
    if len(p) < 8: return np.empty((0, 4))
    _, ok = cv2.findHomography(p, q, cv2.RANSAC, 14.0); ok = ok.ravel().astype(bool) if ok is not None else np.ones(len(p), bool); p, q = p[ok], q[ok]
    s = lambda M, t: cv2.remap(M.astype(np.float32), t[:, 0], t[:, 1], cv2.INTER_LINEAR).ravel(); m = np.stack([s(xa, p), s(ya, p), s(xb, q), s(yb, q)], 1); h, w = ia.shape[:2]
    return m[(m[:, [0, 2]] > 4).all(1) & (m[:, [0, 2]] < w - 5).all(1) & (m[:, [1, 3]] > 4).all(1) & (m[:, [1, 3]] < h - 5).all(1)]
def gap(ma, ca, cb):                                                                            # angle between the two sight lines after allowing for the best distance (0.5 m to infinity)
    ra = to_ray(ma[:, 0], ma[:, 1], ca); rb = to_ray(ma[:, 2], ma[:, 3], cb); b = np.subtract(ca["pos"], cb["pos"]); bp = b - (ra @ b)[:, None]*ra; w = np.clip(-((ra - rb)*bp).sum(1)/np.maximum((bp*bp).sum(1), 1e-9), 0, 2.0)
    v = ra + w[:, None]*b; v /= np.linalg.norm(v, axis=1)[:, None]; return v - rb
def spread(m, per=4, step=40):                                                                   # keep up to 4 points in every 40 pixel square, so the picture edges count as much as the middle
    c = (m[:, 0]//step).astype(int)*1000 + (m[:, 1]//step).astype(int); o = np.random.default_rng(0).permutation(len(m)); c = c[o]; s = np.argsort(c, kind="stable"); r = np.arange(len(s)); first = np.r_[0, np.flatnonzero(np.diff(c[s])) + 1]; rank = r - np.repeat(first, np.diff(np.r_[first, len(s)])); return m[o[s[rank < per]]]
def solve(rig, data, log=print):
    cams = rig["cameras"]; n = len(cams); base = np.array([[c[k] for k in KEYS] for c in cams]); fm = np.mean([c["f"] for c in cams])
    def put(x): return [dict(c, **{k: float(v) for k, v in zip(KEYS, base[i] + x.reshape(n, 8)[i]*SCALE)}) for i, c in enumerate(cams)]
    wt = lambda m: fm*np.sqrt(300/max(300, len(m)))
    def res(x): q = put(x); return np.concatenate([gap(m, q[a], q[b]).ravel()*wt(m) for (a, b), m in data.items()] + [(x.reshape(n, 8)*SCALE/PRIOR).ravel()*1.5])
    def jac(x):                                                                                 # each pair of pictures only depends on its own two cameras, which saves most of the work
        q = put(x); rows = []; h = 1e-4
        for (a, b), m in data.items():
            J = np.zeros((3*len(m), n*8)); r0 = gap(m, q[a], q[b])
            for i, c in ((a, 0), (b, 1)):
                for k in range(8): x2 = x.copy(); x2[i*8 + k] += h; p = put(x2); J[:, i*8 + k] = ((gap(m, p[a], q[b]) if c == 0 else gap(m, q[a], p[b])) - r0).ravel()*wt(m)/h
            rows.append(J)
        return np.vstack(rows + [np.diag((np.ones((n, 8))*SCALE/PRIOR).ravel()*1.5)])
    x = np.zeros(n*8)
    for soft, cut in ((60, 60), (8, 15), (1.5, 5), (1, 3)):                                      # start forgiving, then tighten and throw out wrong matches
        x = least_squares(res, x, jac=jac, loss="soft_l1", f_scale=soft, x_scale="jac", max_nfev=40).x; q = put(x); data = {k: m[np.linalg.norm(gap(m, q[k[0]], q[k[1]]), axis=1)*fm < cut] for k, m in data.items()}; data = {k: m for k, m in data.items() if len(m) > 15}
    e = np.concatenate([np.linalg.norm(gap(m, q[a], q[b]), axis=1) for (a, b), m in data.items()]); out = dict(rig, cameras=q, calibration=dict(points=int(len(e)), rms_px=float(np.sqrt((e**2).mean())*fm), rms_deg=float(np.sqrt((e**2).mean())/R))); return out, data
def calibrate(sets, rig, log=print):
    sift = cv2.SIFT_create(2500, contrastThreshold=.015); out = rig
    for rnd in range(2):                                                                        # second round searches again with the improved model
        data = {}
        for s in sets:
            for a, b in pairs(rig):
                if s[a] is None or s[b] is None: continue
                m = matches(s[a], s[b], out["cameras"][a], out["cameras"][b], sift); data[(a, b)] = np.vstack([data.get((a, b), np.empty((0, 4))), m])
        data = {k: spread(v) for k, v in data.items() if len(v) > 15}
        if not data: raise SystemExit("No matching detail found between neighbouring pictures. Use a place with more texture and more light.")
        out, kept = solve(dict(rig), data); log(f"round {rnd+1}: {out['calibration']['points']} shared points, error {out['calibration']['rms_px']:.2f} px")
    missing = [k for k in pairs(rig) if k not in kept]
    if missing: log("Not enough shared detail for camera pairs", [(a+1, b+1) for a, b in missing])
    return out
def read_sets(folder, n):                                                                       # calibrate the right way up
    ev = {}
    for p in sorted(glob.glob(os.path.join(folder, "**", "*_C[1-9].jpg"), recursive=True)): ev.setdefault(p[:-7], {})[int(p[-5]) - 1] = p
    return [[cv2.imread(e[i], 0) if i in e else None for i in range(n)] for e in ev.values() if len(e) > 1]
if __name__ == "__main__":
    folder = sys.argv[1]; rig = load(); sets = read_sets(folder, len(rig["cameras"])); print(len(sets), "photo sets"); out = calibrate(sets[:12], rig); json.dump(out, open(os.path.join(folder, "rig.json"), "w"), indent=1); print("saved", os.path.join(folder, "rig.json"))
