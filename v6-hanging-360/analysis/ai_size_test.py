"""How long must an animal be in the picture before the usual wildlife AI finds it?   python ai_size_test.py WORK_FOLDER
Real photos: Caltech Camera Traps, https://lila.science/datasets/caltech-camera-traps (Beery et al. 2018, CDLA-Permissive licence), one boxed animal per photo, one photo per sequence.
Each photo is shrunk until the animal has the wanted length, grain like our night photos is added, and MegaDetector v5a looks at it:
once as it is, and once cut into smaller pieces that are enlarged 2 or 3 times first.  Nothing here was taken with OpenCanopy.
Needs: pip install megadetector pillow numpy"""
import json, os, random, sys, time, urllib.request
import numpy as np
from PIL import Image
W = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 60; SIZES = [18, 27, 39, 55, 69, 92, 137]; ZOOM = [1, 2, 3]; H = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(W, "img"); os.makedirs(IMG, exist_ok=True); B = "https://storage.googleapis.com/public-datasets-lila/"
def get(url, p):
    if not os.path.exists(p): urllib.request.urlretrieve(url, p + ".part"); os.replace(p + ".part", p)
    return p
d = json.load(open(get(B + "caltechcameratraps/labels/caltech_bboxes_20200316.json", os.path.join(W, "boxes.json")))); cats = {c["id"]: c["name"] for c in d["categories"]}; im = {i["id"]: i for i in d["images"]}; an = {}
for a in d["annotations"]: an.setdefault(a["image_id"], []).append(a)
skip = {"empty", "car", "vehicle", "person", "human", "insect"}; pick = {}; rng = random.Random(4); ids = sorted(an); rng.shuffle(ids); per = {}
for i in ids:
    a = an[i]; m = im.get(i)
    if len(a) != 1 or "bbox" not in a[0] or m is None or cats[a[0]["category_id"]] in skip: continue
    x, y, w, h = a[0]["bbox"]; L = max(w, h); s = m.get("seq_id", i); c = cats[a[0]["category_id"]]; loc = str(m.get("location"))
    if not 160 <= L <= .55*m["width"] or x < 5 or y < 5 or x + w > m["width"] - 5 or y + h > m["height"] - 5 or s in pick or per.get(c, 0) >= N//8 or per.get(loc, 0) >= 4: continue
    pick[s] = (m, a[0]["bbox"], c); per[c] = per.get(c, 0) + 1; per[loc] = per.get(loc, 0) + 1
    if len(pick) >= N: break
print(len(pick), "photos:", {k: v for k, v in per.items() if not k.isdigit()}, flush=True)
from megadetector.detection.run_detector import load_detector
det = load_detector("MDV5A"); hit = {(z, s): [] for z in ZOOM for s in SIZES if z == 1 or s < 137}; night = []; t0 = time.time(); r = np.random.default_rng(1)
for n, (m, b, c) in enumerate(pick.values()):
    try: p = Image.open(get(B + "caltech-unzipped/cct_images/" + m["file_name"], os.path.join(IMG, os.path.basename(m["file_name"])))).convert("RGB")
    except Exception as e: print("skipped", m["file_name"], e); continue
    k = p.width/m["width"]; x, y, w, h = (q*k for q in b); a = np.asarray(p.resize((160, 120)), float); night.append(bool(np.abs(a[..., 0] - a[..., 2]).mean() < 4))
    for S in SIZES:
        f = S/max(w, h); q = p.resize((max(1, round(p.width*f)), max(1, round(p.height*f))), Image.LANCZOS) if f < 1 else p; f = min(f, 1); C = 1280; cx, cy = (x + w/2)*f, (y + h/2)*f; ox, oy = int(np.clip(C/2 - cx, C - q.width, 0) if q.width > C else (C - q.width)//2), int(np.clip(C/2 - cy, C - q.height, 0) if q.height > C else (C - q.height)//2)
        A = np.full((C, C, 3), 114., np.float32); t = Image.new("RGB", (C, C), (114, 114, 114)); t.paste(q, (ox, oy)); g = r.normal(0, 9, (C, C, 1)); A = np.clip(np.asarray(t, np.float32) + g, 0, 255).astype(np.uint8)
        for Z in ZOOM:
            if (Z, S) not in hit: continue
            K = C//Z; px, py = (int(np.clip(v - K*u, 0, C - K)) for v, u in ((cx + ox, .5 + .2*np.cos(n)), (cy + oy, .5 + .2*np.sin(n)))); P = Image.fromarray(A[py:py + K, px:px + K]); P = P.resize((C, C), Image.BICUBIC) if Z > 1 else P          # the animal is not exactly in the middle of the piece
            o = det.generate_detections_one_image(P, "x", detection_threshold=.1)["detections"] or []; gx0, gy0, gx1, gy1 = ((v - q)*C/K for v, q in ((x*f + ox, px), (y*f + oy, py), ((x + w)*f + ox, px), ((y + h)*f + oy, py))); best = 0
            for z in o:
                if z["category"] != "1": continue
                u0, v0 = z["bbox"][0]*C, z["bbox"][1]*C; u1, v1 = u0 + z["bbox"][2]*C, v0 + z["bbox"][3]*C; I = max(0, min(u1, gx1) - max(u0, gx0))*max(0, min(v1, gy1) - max(v0, gy0)); U = (u1 - u0)*(v1 - v0) + (gx1 - gx0)*(gy1 - gy0) - I
                if I/max(U, 1e-6) > .25: best = max(best, z["conf"])
            hit[Z, S].append(best >= .2)
    if n % 5 == 4: print(n + 1, "photos", f"{time.time() - t0:.0f} s", {f"{z}x{s}": round(100*np.mean(v)) for (z, s), v in hit.items()}, flush=True)
out = dict(model="MegaDetector v5a, confidence 0.2", photos=len(night), night_photos=int(sum(night)), species=len([k for k in per if not k.isdigit()]), grain_sd=9, rows=[dict(zoom=z, px=s, found=int(sum(v)), of=len(v), found_pct=round(100*float(np.mean(v)), 1)) for (z, s), v in hit.items()]); json.dump(out, open(os.path.join(H, "ai_size_test.json"), "w"), indent=1); print(json.dumps(out))
