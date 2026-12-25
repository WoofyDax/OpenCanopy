"""Are the print files sound?   python printable.py   (needs trimesh, embreex; reads ../stl)
Closed surface, no loose bits, thinnest walls, what needs support, how much of the part stands on the bed.  As exported, with the bed at z = 0.  The coupons are cut out of bigger parts, which leaves a few thin edges without a purpose."""
import glob, os, sys, numpy as np, trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
H = os.path.dirname(os.path.abspath(__file__)); rep = ["OpenCanopy v6 print files (0.4 mm nozzle, 0.2 mm layers assumed)\n"]; bad = 0; R = np.random.default_rng(1)
for f in sorted(glob.glob(os.path.join(H, "..", "stl", "*.stl"))):
    n = os.path.basename(f)[:-4]; m = trimesh.load(f)
    if n.startswith("template"): continue
    m.merge_vertices(digits_vertex=4); P, k = trimesh.sample.sample_surface(m, 60000, seed=1); N = m.face_normals[k]; ray = RayMeshIntersector(m); loc, i, _ = ray.intersects_location(P - N*1e-3, -N, multiple_hits=False); t = np.full(len(P), 99.); t[i] = np.linalg.norm(loc - P[i], axis=1)
    thin = float((t < .8).mean()*100); down = N[:, 2]; over = (down < -np.sin(np.radians(50))) & (P[:, 2] > .3); hang = float(over.mean()*m.area/100); bed = float(m.area_faces[(m.triangles_center[:, 2] < .05) & (m.face_normals[:, 2] < -.99)].sum()/100); ok = m.is_watertight and m.is_winding_consistent and m.body_count == 1 and thin < (3 if n.startswith("coupon") else 1.5); bad += not ok
    rep.append(f"{n:32s} closed {str(m.is_watertight):5s} pieces {m.body_count}  walls under 0.8 mm {thin:4.1f} %  thinnest twentieth {np.percentile(t, 5):4.1f} mm  steep undersides {hang:5.1f} cm2  on the bed {bed:5.1f} cm2   {'PASS' if ok else 'LOOK'}"); print(rep[-1], flush=True)
open(os.path.join(H, "print_report.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n"); sys.exit(bad > 0)
