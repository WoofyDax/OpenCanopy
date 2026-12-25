"""Join one event's six photos into a single 360 x 180 degree picture.
    python stitch.py FOLDER [--rig rig.json] [--width 4096] [--height 0.75] [--log log.csv] [--views] [--tiles]
Works in three steps: match brightness between cameras, find how far away the scene is at each seam, then blend.
If log.csv is next to the photos (or one folder up) the picture is levelled with the tilt written there.
--views also writes eight ordinary flat pictures (six around, one up, one down).
--tiles writes 34 smaller pieces, enlarged twice, for wildlife software such as MegaDetector: it finds small animals much better that way (analysis/ai_size_test.py).
Use --width 5760 with both, so that nothing is lost.
The JPEG carries 360 tags, so photo viewers open it as a panorama."""
import argparse, csv, glob, os, numpy as np, cv2
from rig import R, fit_to, level_matrix, load, to_pixel
TRY = (0.6, 0.8, 1.0, 1.4, 2.0, 3.0, 5.0, 12.0)
def dirs(W, H): az = (np.arange(W) + .5)/W*2*np.pi - np.pi; el = np.pi/2 - (np.arange(H) + .5)/H*np.pi; A, E = np.meshgrid(-az, el); return np.stack([np.cos(E)*np.cos(A), np.cos(E)*np.sin(A), np.sin(E)], -1).astype(np.float32)
def points(D, dist, rig):                                                                        # flat ground below the lenses, otherwise a wall at 'dist'; result in the trap's own axes, which lean with the stand
    down = np.maximum(-D[..., 2], 1e-6); return D*np.minimum(dist, rig["mount_height_m"]/down)[..., None] @ level_matrix(rig.get("up", (0, 0, 1))).T.astype(np.float32)
def sample(img, P, c, w, h, edge):
    x, y, a = to_pixel(P, c); m = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)); wt = np.clip(m/edge, 0, 1)*(a < 88*R); return cv2.remap(img, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR), wt.astype(np.float32), a
def around(a, s):                                                                                # blur that knows the left and right edges of the panorama touch
    k = int(3*s) + 1; b = np.concatenate([a[:, -k:], a, a[:, :k]], 1); return cv2.GaussianBlur(b, (0, 0), s)[:, k:-k]
def gains(L, W):
    n = len(L); A, b = [], []
    for i in range(n):
        for j in range(i):
            m = (W[i] > .3) & (W[j] > .3) & (L[i] > 6) & (L[j] > 6) & (L[i] < 245) & (L[j] < 245)
            if m.sum() > 200: r = np.zeros(n); r[i], r[j] = 1, -1; A.append(r); b.append(np.median(np.log(L[j][m]/L[i][m])))
    if not A: return np.ones(n)
    return np.exp(np.linalg.lstsq(np.vstack(A + [np.ones(n)*.1]), np.r_[b, 0], rcond=None)[0])
def depth_map(imgs, rig, W=720):                                                                  # which distance makes both pictures agree, per direction, inside the overlaps
    D = dirs(W, W//2); cams = rig["cameras"]; cost = []; seen = None
    for d in TRY:
        P = points(D, d, rig); S = [sample(i, P, c, rig["width"], rig["height"], 60) for i, c in zip(imgs, cams)]; L = np.stack([cv2.GaussianBlur(s[0].astype(np.float32) if s[0].ndim == 2 else cv2.cvtColor(s[0], cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1) for s in S]); w = np.stack([s[1] for s in S]) > .05
        L = L - np.stack([cv2.GaussianBlur(x, (0, 0), 12) for x in L]); n = w.sum(0); mu = (L*w).sum(0)/np.maximum(n, 1); v = ((L - mu)**2*w).sum(0)/np.maximum(n, 1); two = (n > 1).astype(np.float32); num = around((v*two).astype(np.float32), 9); den = around(two, 9); cost.append(num/np.maximum(den, 1e-3)); seen = den if seen is None else np.minimum(seen, den)
    cost = np.stack(cost); q = 1/np.array(TRY); k = cost.argmin(0); inv = q[k].astype(np.float32); conf = ((cost.mean(0) - cost.min(0))/(cost.mean(0) + 2))*np.clip(seen, 0, 1); conf = np.maximum(conf, 1e-4).astype(np.float32); a = around(inv*conf, 14)/around(conf, 14); return 1/np.clip(a, 1/12, 1/.6)
def stitch(imgs, rig, W=4096, depth="auto"):
    imgs = [i if i is not None else np.zeros((rig["height"], rig["width"], 3), np.uint8) for i in imgs]; D = dirs(W, W//2)
    dist = cv2.resize(depth_map(imgs, rig), (W, W//2), interpolation=cv2.INTER_LINEAR) if depth == "auto" else np.full(D.shape[:2], float(depth), np.float32)
    P = points(D, dist, rig); S = [sample(i, P, c, rig["width"], rig["height"], 90) for i, c in zip(imgs, rig["cameras"])]; Wt = np.stack([s[1]*(1 if i.any() else 0) for s, i in zip(S, imgs)]); g = gains([s[0].astype(np.float32).mean(-1) for s in S], Wt)
    score = np.stack([w*(1.6 - s[2]) for w, s in zip(Wt, S)]); best = score.argmax(0); hard = [(best == k).astype(np.float32)*(Wt[k] > 0) for k in range(len(S))]; levels = 5; num = den = None                     # each spot from the camera that looks at it most directly, joined with a multi-band blend
    pad = 2**levels*2; wrap = lambda a: cv2.copyMakeBorder(a, pad, pad, pad, pad, cv2.BORDER_WRAP); acc = [0]*(levels + 1); nrm = [0]*(levels + 1)
    for s, m, gk, w in zip(S, hard, g, Wt):
        I = wrap(np.where(w[..., None] > 0, s[0], 0).astype(np.float32)*gk); valid = wrap((w > 0).astype(np.float32)); M = wrap(m); fill = cv2.GaussianBlur(I, (0, 0), 25)/np.maximum(cv2.GaussianBlur(valid, (0, 0), 25), 1e-3)[..., None]; I = np.where(valid[..., None] > 0, I, fill)
        G = [I]; Mg = [M]
        for _ in range(levels): G.append(cv2.pyrDown(G[-1])); Mg.append(cv2.pyrDown(Mg[-1]))
        for k in range(levels + 1): lap = G[k] - cv2.pyrUp(G[k+1], dstsize=G[k].shape[1::-1]) if k < levels else G[k]; acc[k] = acc[k] + lap*Mg[k][..., None]; nrm[k] = nrm[k] + Mg[k]
    out = acc[-1]/np.maximum(nrm[-1], 1e-3)[..., None]
    for k in range(levels - 1, -1, -1): out = cv2.pyrUp(out, dstsize=acc[k].shape[1::-1]) + acc[k]/np.maximum(nrm[k], 1e-3)[..., None]
    out = np.clip(out[pad:-pad, pad:-pad], 0, 255); out[Wt.max(0) <= 0] = 0; return out.astype(np.uint8), dict(seen=float(((Wt.max(0) > 0)*np.sqrt(1 - D[..., 2]**2)).sum()/np.sqrt(1 - D[..., 2]**2).sum()), gains=[round(float(x), 3) for x in g], dist=dist, S=S, Wt=Wt)
def save(path, img):                                                                              # JPEG with the GPano tags that make viewers treat it as 360
    ok, b = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 92]); b = b.tobytes(); H, W = img.shape[:2]
    x = f'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about="" xmlns:GPano="http://ns.google.com/photos/1.0/panorama/" GPano:ProjectionType="equirectangular" GPano:UsePanoramaViewer="True" GPano:FullPanoWidthPixels="{W}" GPano:FullPanoHeightPixels="{H}" GPano:CroppedAreaImageWidthPixels="{W}" GPano:CroppedAreaImageHeightPixels="{H}" GPano:CroppedAreaLeftPixels="0" GPano:CroppedAreaTopPixels="0"/></rdf:RDF></x:xmpmeta>'
    seg = b"http://ns.adobe.com/xap/1.0/\0" + x.encode(); open(path, "wb").write(b[:2] + b"\xff\xe1" + (len(seg) + 2).to_bytes(2, "big") + seg + b[2:])
def flat(pano, az, el, fov=75, size=0):                                                          # an ordinary picture cut out of the panorama, about as sharp as the panorama itself
    size = size or int(pano.shape[1]/np.pi*np.tan(fov/2*R)); f = size/2/np.tan(fov/2*R); g = np.arange(size) - size/2 + .5; X, Y = np.meshgrid(g, g); a, e = az*R, el*R; F = np.array([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)]); r = np.array([np.sin(a), -np.cos(a), 0]); D = X[..., None]*r - Y[..., None]*np.cross(r, F) + f*F
    D /= np.linalg.norm(D, axis=-1, keepdims=True); H, W = pano.shape[:2]; u = ((-np.arctan2(D[..., 1], D[..., 0]) + np.pi)/(2*np.pi)*W - .5) % W; v = (np.pi/2 - np.arcsin(D[..., 2]))/np.pi*H - .5; return cv2.remap(np.concatenate([pano, pano[:, :2]], 1), u.astype(np.float32), np.clip(v, 0, H - 1).astype(np.float32), cv2.INTER_LINEAR)
def leaning(path):                                                                                  # date_time -> (up_x, up_y, up_z)
    if not path or not os.path.exists(path): return {}
    return {(r["date"].replace("-", ""), r["time"].replace(":", "")): tuple(float(r[k]) for k in ("up_x", "up_y", "up_z")) for r in csv.DictReader(open(path)) if r.get("up_z")}
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("folder"); ap.add_argument("--rig"); ap.add_argument("--width", type=int, default=4096); ap.add_argument("--height", type=float, help="ground to the side windows, metres"); ap.add_argument("--log"); ap.add_argument("--views", action="store_true"); ap.add_argument("--tiles", action="store_true"); a = ap.parse_args()
    rig = load(a.rig or next((p for p in (os.path.join(a.folder, "rig.json"), os.path.join(a.folder, "..", "rig.json")) if os.path.exists(p)), None)); ev = {}
    up = leaning(a.log or next((p for p in (os.path.join(a.folder, "log.csv"), os.path.join(a.folder, "..", "log.csv")) if os.path.exists(p)), None))
    for p in sorted(glob.glob(os.path.join(a.folder, "**", "*_C[1-9].jpg"), recursive=True)): ev.setdefault(p[:-7], {})[int(p[-5]) - 1] = p
    if a.height: rig["mount_height_m"] = a.height
    for key, e in ev.items():
        when = (os.path.basename(os.path.dirname(key)), os.path.basename(key)[:6]); rig["up"] = up.get(when, up.get((when[0], when[1]), (0, 0, 1)))
        imgs = [cv2.imread(e[i], cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION) if i in e else None for i in range(len(rig["cameras"]))]; h, w = next(i for i in imgs if i is not None).shape[:2]; pano, info = stitch(imgs, fit_to(rig, w, h), a.width); save(key + "_360.jpg", pano); print(f"{key}_360.jpg  {len(e)} cameras, {info['seen']*100:.1f}% of the sphere")
        if a.views:
            for n, az, el in [(f"view{i*60:03d}", i*60, -5) for i in range(6)] + [("viewup", 0, 89.9), ("viewdown", 0, -89.9)]: cv2.imwrite(f"{key}_{n}.jpg", flat(pano, az, el), [cv2.IMWRITE_JPEG_QUALITY, 92])
        if a.tiles:
            for el, n in ((0, 10), (35, 8), (-35, 8), (70, 4), (-70, 4)):
                for i in range(n): cv2.imwrite(f"{key}_tile{el:+03d}_{i*360//n:03d}.jpg", flat(pano, i*360/n, el, 44, 1280), [cv2.IMWRITE_JPEG_QUALITY, 90])
