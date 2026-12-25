"""One-time calibration.  Hang the finished camera outdoors by day over fairly flat ground and let it take 4 or more photo sets in at least two spots, with plenty of detail all round.
At least one spot needs things far away (trees or buildings beyond 30 m): with only near things in view a slightly wrong lens and a slightly wrong distance look the same.  Then:
    python calibrate.py FOLDER [height of the side cameras above the ground, metres, default 1.2] [--us-tube]            -> writes rig.json next to the photos
--us-tube: the clear tube is the US size, 4 in outside and 3.75 in inside, instead of 100 x 94 mm.
It finds the same spots in neighbouring pictures and works out how each lens really points and bends.  No chessboard needed.
Photo names must end in _C1 ... _C6 (the camera writes them that way)."""
import glob, json, os, sys, numpy as np, cv2
from scipy.optimize import least_squares
from rig import R, basis, fit_to, load, to_pixel, to_ray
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
def gap(ma, ca, cb, S):                                                                          # angle between the two sight lines after allowing for the best distance (0.5 m to infinity)
    """Columns 0 to 2: the mismatch.  Column 3: a pull towards the likely distance.  Without it a crooked lens could hide behind wrong distances, because the lenses above and below sit up to 16 cm apart.
    S has one line per photo set: height above the ground, 1 / height of what is overhead (0 = sky), and which way is up.  Below the horizon a point most likely lies on the ground, high up it most likely hangs overhead."""
    ra, oa = to_ray(ma[:, 0], ma[:, 1], ca, True); rb, ob = to_ray(ma[:, 2], ma[:, 3], cb, True); b = oa - ob; bb = (b*b).sum(1); along = (ra*b).sum(1); bp = b - along[:, None]*ra; k = S[ma[:, 4].astype(int)]; e = (ra*k[:, 2:5]).sum(1); z = k[:, 2:5] @ np.asarray(ca["pos"]); likely = np.where(e < -.15, -e/(k[:, 0] + z), np.where(e > .15, e*k[:, 1]/(1 - k[:, 1]*z), 0)); pull = np.where(abs(e) > .3, .6, .15); g = pull*pull*bb
    q = np.linalg.norm(bp, axis=1) + 1e-9; y, x_ = (rb*bp).sum(1)/q, (rb*ra).sum(1); w0 = np.clip(y/np.maximum(x_*q - y*along, 1e-6), -.5, 3); t = q/((1 + w0*along)**2 + (w0*q)**2)                          # w0 = 1 / distance at which the two lines of sight meet;  t = how fast the angle changes with it
    w = np.clip((t*t*w0 + g*likely)/(t*t + g), 0, 2.0); v = ra + w[:, None]*b; v /= np.linalg.norm(v, axis=1)[:, None]; return np.column_stack([v - rb, pull*np.sqrt(bb)*(w - likely)])
def miss(m, ca, cb, S): return np.linalg.norm(gap(m, ca, cb, S)[:, :3], axis=1)
def spread(m, per=4, step=40):                                                                   # keep up to 4 points in every 40 pixel square, so the picture edges count as much as the middle
    c = (m[:, 0]//step).astype(int)*1000 + (m[:, 1]//step).astype(int); o = np.random.default_rng(0).permutation(len(m)); c = c[o]; s = np.argsort(c, kind="stable"); r = np.arange(len(s)); first = np.r_[0, np.flatnonzero(np.diff(c[s])) + 1]; rank = r - np.repeat(first, np.diff(np.r_[first, len(s)])); return m[o[s[rank < per]]]
def solve(rig, data, ups, log=print):                                                           # unknown: eight numbers for each lens, and for each photo set the height above the ground and what is overhead
    cams = rig["cameras"]; n = len(cams); ns = len(ups); base = np.array([[c[k] for k in KEYS] for c in cams]); fm = np.mean([c["f"] for c in cams]); weak = np.r_[(np.ones((n, 8))*SCALE/PRIOR).ravel()*1.5, np.tile([15.0, 1.0], ns)]
    def put(x): return [dict(c, **{k: float(v) for k, v in zip(KEYS, base[i] + x[:n*8].reshape(n, 8)[i]*SCALE)}) for i, c in enumerate(cams)]
    def spots(x): q = x[n*8:].reshape(ns, 2); return np.column_stack([rig["mount_height_m"]*(1 + .02*q[:, 0]), .1*np.maximum(q[:, 1], 0), ups])
    wt = lambda m: fm*np.sqrt(300/max(300, len(m)))
    def res(x): q, S = put(x), spots(x); return np.concatenate([gap(m, q[a], q[b], S).ravel()*wt(m) for (a, b), m in data.items()] + [x*weak])
    def jac(x):                                                                                 # each pair of pictures only depends on its own two cameras, which saves most of the work
        q, S = put(x), spots(x); rows = []; dx = 1e-4; Q = [[None]*8 for _ in range(n)]; Z = []
        for i in range(n*8 + ns*2):
            x2 = x.copy(); x2[i] += dx
            if i < n*8: Q[i//8][i % 8] = put(x2)[i//8]
            else: Z.append(spots(x2))
        for (a, b), m in data.items():
            J = np.zeros((4*len(m), len(x))); r0 = gap(m, q[a], q[b], S); d = lambda r: (r - r0).ravel()*wt(m)/dx
            for k in range(8): J[:, a*8 + k] = d(gap(m, Q[a][k], q[b], S)); J[:, b*8 + k] = d(gap(m, q[a], Q[b][k], S))
            for k, z in enumerate(Z): J[:, n*8 + k] = d(gap(m, q[a], q[b], z)) if (m[:, 4] == k//2).any() else 0
            rows.append(J)
        return np.vstack(rows + [np.diag(weak)])
    x = np.r_[np.zeros(n*8), np.tile([0, .5], ns)]
    for soft, cut in ((60, 60), (8, 15), (1.5, 5), (1, 3)):                                      # start forgiving, then tighten and throw out wrong matches
        x = least_squares(res, x, jac=jac, loss="soft_l1", f_scale=soft, x_scale="jac", max_nfev=40).x; q, S = put(x), spots(x); data = {k: m[miss(m, q[k[0]], q[k[1]], S)*fm < cut] for k, m in data.items()}; data = {k: m for k, m in data.items() if len(m) > 15}
    e = np.concatenate([miss(m, q[a], q[b], S) for (a, b), m in data.items()]); out = dict(rig, cameras=q, calibration=dict(points=int(len(e)), rms_px=float(np.sqrt((e**2).mean())*fm), rms_deg=float(np.sqrt((e**2).mean())/R), heights_m=[round(float(v), 3) for v in S[:, 0]])); return out, data
def find(sets, rig, out, sift):                                                                  # shared details: x, y in one picture, x, y in the other, number of the photo set
    data = {}
    for n, s in enumerate(sets):
        for a, b in pairs(rig):
            if s[a] is None or s[b] is None: continue
            m = matches(s[a], s[b], out["cameras"][a], out["cameras"][b], sift); data[(a, b)] = np.vstack([data.get((a, b), np.empty((0, 5))), np.column_stack([m, np.full(len(m), n)])])
    return {k: spread(v) for k, v in data.items() if len(v) > 15}
def calibrate(sets, rig, log=print, ups=None):
    ups = np.array(ups if ups is not None else [(0, 0, 1)]*len(sets), float)
    sift = cv2.SIFT_create(2500, contrastThreshold=.015); out = rig
    for rnd in range(2):                                                                        # second round searches again with the improved model
        data = find(sets, rig, out, sift)
        if not data: raise SystemExit("No matching detail found between neighbouring pictures. Use a place with more texture and more light.")
        out, kept = solve(dict(rig), data, ups); log(f"round {rnd+1}: {out['calibration']['points']} shared points, error {out['calibration']['rms_px']:.2f} px")
    missing = [k for k in pairs(rig) if k not in kept]
    if missing: log("Not enough shared detail for camera pairs", [(a+1, b+1) for a, b in missing])
    return out
def read_sets(folder, n):                                                                       # pictures as the chip saw them: the turn tag is ignored here.  Also which way was up, if log.csv is there
    from stitch import leaning; ev = {}; log = {}
    for p in glob.glob(os.path.join(folder, "**", "log.csv"), recursive=True): log.update(leaning(p))
    for p in sorted(glob.glob(os.path.join(folder, "**", "*_C[1-9].jpg"), recursive=True)): ev.setdefault(p[:-7], {})[int(p[-5]) - 1] = p
    ev = {k: e for k, e in ev.items() if len(e) > 1}; return [[cv2.imread(e[i], cv2.IMREAD_GRAYSCALE | cv2.IMREAD_IGNORE_ORIENTATION) if i in e else None for i in range(n)] for e in ev.values()], [log.get((os.path.basename(os.path.dirname(k)), os.path.basename(k)[:6]), (0, 0, 1)) for k in ev]
if __name__ == "__main__":
    us = "--us-tube" in sys.argv; sys.argv = [a for a in sys.argv if a != "--us-tube"]; folder = sys.argv[1]; rig = load(); [c.update(tube=[.047625, .0508, 1.49]) for c in rig["cameras"] if us and c.get("tube")]; rig["mount_height_m"] = float(sys.argv[2]) if len(sys.argv) > 2 else rig["mount_height_m"]; sets, ups = read_sets(folder, len(rig["cameras"])); print(len(sets), "photo sets"); h, w = next(i for s in sets for i in s if i is not None).shape[:2]; out = calibrate(sets[:12], fit_to(rig, w, h), ups=ups[:12]); json.dump(out, open(os.path.join(folder, "rig.json"), "w"), indent=1); print("saved", os.path.join(folder, "rig.json"))
