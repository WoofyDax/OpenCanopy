"""A harder stitching test than test_stitch.py: a 3D forest made in Blender, seen by the CAD model of the camera with six crooked lenses.
Compares the joined picture with the true panorama.   python test_scene3d.py [path to blender]
Steps: render, bend the pictures the way bad lenses would, calibrate from the daylight sets, stitch by day and by night, measure."""
import glob, json, os, subprocess, sys, numpy as np, cv2
import calibrate as cal, stitch as st, test_stitch as ts
from rig import R, basis, load, to_ray
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, "test_output", "scene3d"); os.makedirs(O, exist_ok=True); FOV, S = 172*R, 2760; F = S/FOV
BL = sys.argv[1] if len(sys.argv) > 1 and "blender" in sys.argv[1].lower() else next(iter(sorted(glob.glob(r"C:\Program Files\Blender Foundation\*\blender.exe"))[::-1]), "blender")
rig = load(); truth = ts.crooked(rig, 11); lamps = json.load(open(os.path.join(H, "..", "cad", "dims.json")))["lamps"]
SPOTS = [((0, 0, 0), 0), ((.9, -.5, 0), 35), ((-.8, .7, 0), 200), ((.2, 1.0, 0), 110)]                       # where the camera stands for the four calibration sets, and how it is turned
def turned(az): c, s = np.cos(az*R), np.sin(az*R); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def jobs():
    J = []
    for i, (p, az) in enumerate(SPOTS):
        T = turned(az)
        for k, c in enumerate(truth["cameras"]): J.append(dict(name=f"day{i}_C{k+1}", kind="fisheye", pos=(T @ c["pos"] + p).tolist(), axes=[(T @ v).tolist() for v in basis(c["yaw"], c["pitch"], c["roll"])], fov=FOV, size=S, samples=48, body=[*p, az]))
    for k, c in enumerate(truth["cameras"]):
        b = dict(pos=list(c["pos"]), axes=[v.tolist() for v in basis(c["yaw"], c["pitch"], c["roll"])], fov=FOV, size=S); J.append(dict(b, name=f"night_C{k+1}", kind="fisheye", lamp=lamps[k], samples=96)); J.append(dict(b, name=f"own_C{k+1}", kind="own", samples=4, size=690))
    J.append(dict(name="truth_day", kind="pano", pos=[0, 0, 0], axes=[[0, -1, 0], [0, 0, 1], [1, 0, 0]], size=4096, samples=64)); return J
def lens(img, c, w=2048, h=1536):                                                                 # ideal picture -> what this bad lens would give
    u, v = np.meshgrid(np.arange(w) + 0., np.arange(h) + 0.); d = to_ray(u, v, dict(c, tube=None)) @ basis(c["yaw"], c["pitch"], c["roll"]).T; a = np.arccos(np.clip(d[..., 2], -1, 1)); n = np.maximum(np.hypot(d[..., 0], d[..., 1]), 1e-9); s = img.shape[0]/S
    return cv2.remap(img, ((S/2 + F*a*d[..., 0]/n - .5)*s).astype(np.float32), ((S/2 - F*a*d[..., 1]/n - .5)*s).astype(np.float32), cv2.INTER_LINEAR)
def shot(name, c, rng, night=False):
    im = cv2.imread(os.path.join(O, "raw", name + ".png")).astype(np.float32)
    if night: g = im @ np.array([.25, .45, .30], np.float32); im = np.repeat(g[..., None], 3, 2)
    im = lens(im, c); lit = im.mean(-1); m = np.percentile(lit, 97 if night else 60); im = im*min(3.0 if night else 2.2, (215 if night else 120)/max(m, 1)); return np.clip(im + rng.normal(0, 6 if night else 2.5, im.shape), 0, 255).astype(np.uint8)
def drift(a, b, valid, step=64, size=96):                                                        # how far is each patch of the joined picture from where it should be?  Degrees, after taking out one turn of the whole picture, which no calibration can know and nobody would see
    A, B = (cv2.GaussianBlur(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.2) for x in (a, b)); H_, W_ = A.shape; out = []; win = cv2.createHanningWindow((size, size), cv2.CV_32F)
    for y in range(H_//8, H_*7//8 - size, step):
        for x in range(0, W_ - size, step):
            p, q = A[y:y + size, x:x + size], B[y:y + size, x:x + size]
            if valid[y:y + size, x:x + size].min() <= 0 or q.std() < 9: continue
            (dx, dy), c = cv2.phaseCorrelate((p - p.mean())/(p.std() + 1e-3), (q - q.mean())/(q.std() + 1e-3), win); el = (.5 - (y + size/2)/H_)*180
            if c > .12: out.append((x + size/2, y + size/2, dx*np.cos(el*R)*360/W_, dy*360/W_, c))
    o = np.array(out); az, el = np.pi - o[:, 0]/W_*2*np.pi, (.5 - o[:, 1]/H_)*np.pi; v = np.stack([np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)], -1); right = np.stack([np.sin(az), -np.cos(az), 0*az], -1); down = np.stack([np.sin(el)*np.cos(az), np.sin(el)*np.sin(az), -np.cos(el)], -1)
    A_ = np.concatenate([np.cross(v, right), np.cross(v, down)]); y = np.concatenate([o[:, 2], o[:, 3]]); w = np.ones(len(y))
    for _ in range(20): t = np.linalg.lstsq(A_*w[:, None], y*w, rcond=None)[0]; r = y - A_ @ t; w = 1/np.sqrt(1 + (r/.3)**2)                          # small turn t moves direction v by t x v
    r = r.reshape(2, -1); return np.column_stack([o[:, 0], o[:, 1], np.hypot(r[0], r[1]), o[:, 4]]), float(np.linalg.norm(t))
if __name__ == "__main__":
    raw = os.path.join(O, "raw"); os.makedirs(raw, exist_ok=True); J = jobs(); json.dump(J, open(os.path.join(O, "jobs.json"), "w"))
    if any(not os.path.exists(os.path.join(raw, j["name"] + ".png")) for j in J): subprocess.run([BL, "-b", "--factory-startup", "-P", os.path.join(H, "scene3d", "forest.py"), "--", raw, os.path.join(O, "jobs.json")], check=True, stdout=open(os.path.join(O, "blender.log"), "w"))
    rng = np.random.default_rng(3); cams = truth["cameras"]; sets = [[shot(f"day{i}_C{k+1}", c, rng) for k, c in enumerate(cams)] for i in range(len(SPOTS))]
    if not os.path.exists(os.path.join(O, "rig.json")) or "--again" in sys.argv: got = cal.calibrate([[cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in s] for s in sets], rig); json.dump(got, open(os.path.join(O, "rig.json"), "w"), indent=1)
    got = json.load(open(os.path.join(O, "rig.json"))); b, a = ts.seam_error(rig, truth, 3), ts.seam_error(got, truth, 3); res = dict(before_p95=b[1], after_p95=a[1], after_rms=a[0], points=got["calibration"]["points"]); print("lenses against the truth, 95th percentile at 3 m: before %.2f, after %.2f degrees" % (b[1], a[1]), flush=True)
    ref = cv2.imread(os.path.join(raw, "truth_day.png")); own = [lens(cv2.imread(os.path.join(raw, f"own_C{k+1}.png")), c) for k, c in enumerate(cams)]
    night = [shot(f"night_C{k+1}", c, rng, True) for k, c in enumerate(cams)]; [cv2.imwrite(os.path.join(O, f"{n}_C{k+1}.jpg"), x, [1, 90]) for n, s in (("day", sets[0]), ("night", night)) for k, x in enumerate(s)]
    for tag, im, rg in (("day_uncalibrated", sets[0], rig), ("day", sets[0], got), ("night", night, got)):
        p, info = st.stitch(im, rg, 4096); st.save(os.path.join(O, tag + "_360.jpg"), p); res["seen_" + tag] = info["seen"]*100
        if tag.startswith("day"): d, whole = drift(p, ref, info["Wt"].max(0)); v = d[:, 2]; res["drift_" + tag] = dict(patches=len(v), whole_turn=whole, median=float(np.median(v)), p90=float(np.percentile(v, 90)), p95=float(np.percentile(v, 95)), under_half=float((v < .5).mean()*100)); print(tag, {k: round(q, 2) for k, q in res["drift_" + tag].items()}, flush=True); np.save(os.path.join(O, tag + "_drift.npy"), d)
        if tag == "day":                                                                         # do the camera's own caps and cords show up in the joined picture?
            m, _ = st.stitch([np.where(x > 90, 255, 1).astype(np.uint8) for x in own], rg, 4096, depth=2.0); e = np.sqrt(1 - st.dirs(4096, 2048)[..., 2]**2); res["own_parts_pct"] = float(((m.mean(-1) > 100)*e).sum()/e.sum()*100); cv2.imwrite(os.path.join(O, "own_parts.png"), cv2.resize(m, (1024, 512))); print("own caps and cords in the joined picture: %.2f %%" % res["own_parts_pct"], flush=True)
    json.dump(res, open(os.path.join(H, "test_output", "scene3d.json"), "w"), indent=1); print(json.dumps(res, indent=1))
