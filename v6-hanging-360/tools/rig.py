"""Shared camera model for the OpenCanopy panorama tools.
Each camera: focal length f (pixels per radian), image centre cx cy, two fisheye terms k1 k2, and a rotation (yaw, pitch, roll in degrees).
Pixel radius = f * (a + k1 a^3 + k2 a^5), a = angle from the lens axis.  Same family as OpenCV's fisheye model, but written on the angle itself.
The four side cameras look through the wall of the clear tube, close to it and off its centre.  The wall works as a weak lens that bends sideways only,
up to 3 degrees at the edge of the picture, so it is worked out here from the size of the tube (c['tube'] = inner radius, outer radius in metres, refractive index)."""
import json, numpy as np
R = np.pi / 180
NOMINAL = json.load(open(__file__.replace("rig.py", "rig_nominal.json")))
def basis(yaw, pitch, roll):
    y, p, q = yaw*R, pitch*R, roll*R; f = np.array([np.cos(p)*np.cos(y), np.cos(p)*np.sin(y), np.sin(p)]); r = np.array([np.sin(y), -np.cos(y), 0.0]); u = np.cross(r, f)
    c, s = np.cos(q), np.sin(q); return np.stack([c*r + s*u, -s*r + c*u, f])                    # rows: right, up, forward
def theta_of(radius_over_f, k1, k2):                                                            # undo the distortion by Newton steps
    a = np.minimum(radius_over_f, 1.7)
    for _ in range(6): a = a - (a + k1*a**3 + k2*a**5 - radius_over_f) / (1 + 3*k1*a**2 + 5*k2*a**4)
    return a
def refract(d, N, q):                                                                          # Snell's law; N points along the light, q = index before / index after
    k = (d*N).sum(-1, keepdims=True); return q*d + (np.sqrt(np.maximum(1 - q*q*(1 - k*k), 0)) - q*k)*N
def bend(d, pos, tube, origin=False):                                                           # direction seen by the lens inside the tube -> the same ray outside.  origin: also how far (m) that ray runs beside the lens
    ri, ro, n = tube; ox, oy = pos[0], pos[1]; oz = 0*d[..., 2]; q = d
    for r, k in ((ri, 1/n), (ro, n)):
        A = np.maximum(q[..., 0]**2 + q[..., 1]**2, 1e-9); B = ox*q[..., 0] + oy*q[..., 1]; t = (-B + np.sqrt(np.maximum(B*B - A*(ox*ox + oy*oy - r*r), 0)))/A; ox, oy, oz = ox + t*q[..., 0], oy + t*q[..., 1], oz + t*q[..., 2]; q = refract(q, np.stack([ox/r, oy/r, np.zeros_like(ox)], -1), k)
    if not origin: return q
    e = np.stack([ox - pos[0], oy - pos[1], oz], -1); return q, e - (e*q).sum(-1, keepdims=True)*q
def unbend(d, pos, tube):                                                                       # and back: a few corrections are enough for 0.001 degrees
    if d.ndim == 3 and d.shape[0]*d.shape[1] > 20000: return unbend_fast(d, pos, tube)
    q = d
    for _ in range(4): q = q + d - bend(q, pos, tube); q = q/np.linalg.norm(q, axis=-1, keepdims=True)
    return q
GRID, N = {}, 769                                                                               # for whole pictures: work the correction out on a grid once per camera and interpolate
def grid(d, pos, tube, what):
    import cv2; key = tuple(np.round(pos, 7)) + tuple(tube); a = np.array([pos[0], pos[1], 0.0]); a /= np.linalg.norm(a); t = np.array([-a[1], a[0], 0.0]); B = np.stack([a, t, [0, 0, 1.0]])
    if key not in GRID: g = np.linspace(-1.1, 1.1, N); u, v = np.meshgrid(g, g); r = u*u + v*v; e = (np.stack([(1 - r)/(1 + r), 2*u/(1 + r), 2*v/(1 + r)], -1)@B).reshape(-1, 3); q = unbend(e, pos, tube); GRID[key] = [f.reshape(N, N, 3).astype(np.float32) for f in (q - e, bend(q, pos, tube, True)[1])]
    q = d@B.T.astype(d.dtype); k = (N - 1)/2.2/np.maximum(1 + q[..., 0], .05); x, y = ((q[..., i]*k + (N - 1)/2).astype(np.float32) for i in (1, 2)); return cv2.remap(GRID[key][what], x, y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def unbend_fast(d, pos, tube): return d + grid(d, pos, tube, 0)
def beside(d, pos, tube):                                                                       # outside direction -> how far (m) that ray runs beside the lens
    return grid(d, pos, tube, 1) if d.ndim == 3 and d.shape[0]*d.shape[1] > 20000 else bend(unbend(d, pos, tube), pos, tube, True)[1]
def to_pixel(P, c):
    """World points (rig frame, metres or unit directions) to pixels.  c['pos'] = lens position in metres."""
    q = P - np.asarray(c.get("pos", (0, 0, 0)))
    if c.get("tube"): q = q - beside(q/np.linalg.norm(q, axis=-1, keepdims=True), c["pos"], c["tube"]); q = unbend(q/np.linalg.norm(q, axis=-1, keepdims=True), c["pos"], c["tube"])
    q = q @ basis(c["yaw"], c["pitch"], c["roll"]).T; x, y, z = q[..., 0], q[..., 1], q[..., 2]
    a = np.arctan2(np.hypot(x, y), z); ph = np.arctan2(y, x); rr = c["f"]*(a + c["k1"]*a**3 + c["k2"]*a**5); return c["cx"] + rr*np.cos(ph), c["cy"] - rr*np.sin(ph), a
def to_ray(u, v, c, origin=False):                                                              # pixels -> directions;  origin: also the point (rig frame, metres) each ray seems to start from
    x, y = u - c["cx"], c["cy"] - v; a = theta_of(np.hypot(x, y)/c["f"], c["k1"], c["k2"]); ph = np.arctan2(y, x)
    d = np.stack([np.sin(a)*np.cos(ph), np.sin(a)*np.sin(ph), np.cos(a)], -1) @ basis(c["yaw"], c["pitch"], c["roll"]); p = np.asarray(c.get("pos", (0, 0, 0)))
    if not c.get("tube"): return (d, np.broadcast_to(p, d.shape)) if origin else d
    if not origin: return bend(d, p, c["tube"])
    d, o = bend(d, p, c["tube"], True); return d, p + o
def level_matrix(up):
    """Rotation from level axes to the camera trap's own axes.  up = 'straight up' in the trap's axes, as written in log.csv (up_x, up_y, up_z)."""
    u = np.asarray(up, float); u = u/np.linalg.norm(u); c = u[2]
    if c < -.9999: return np.diag([1., -1., -1.])
    v = np.array([-u[1], u[0], 0.0]); K = np.array([[0, 0, v[1]], [0, 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K/(1 + c)
def load(path=None): return json.load(open(path)) if path else json.loads(json.dumps(NOMINAL))
def fit_to(rig, w, h):
    """The same rig for pictures of another size (OV2640: 1600 x 1200, OV5640: 2048 x 1536)."""
    if (w, h) == (rig["width"], rig["height"]): return rig
    assert abs(w/h - rig["width"]/rig["height"]) < .01, "these pictures have a different shape"; s = w/rig["width"]
    return dict(rig, width=w, height=h, cameras=[dict(c, f=c["f"]*s, cx=(c["cx"] + .5)*s - .5, cy=(c["cy"] + .5)*s - .5) for c in rig["cameras"]])

def nominal():                                                                                  # starting values straight from the CAD model
    import os; d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad", "dims.json"))); cams = []
    for k in range(6):
        up_or_down = {4: 90.0, 5: -90.0}.get(k, 0.0); f = np.array(d["axes"][k][2]); p = (np.array(d["lens"][k]) - [0, 0, d["lens_z"]] - 1.5*f)/1000
        cams.append(dict(name=f"C{k+1}", yaw=[0., 90., 180., 270., 90., 90.][k], pitch=up_or_down, roll=90.0 if k in (1, 3) else 0.0, f=916.73, cx=1024.0, cy=768.0, k1=0.0, k2=0.0, pos=p.round(5).tolist(), tube=[.047, .050, 1.49] if k < 4 else None))
    return dict(width=2048, height=1536, mount_height_m=1.2, note="Starting values from cad/dims.json and the seller's 160 degree figure. mount_height_m = ground to the side lenses. calibrate.py replaces the lens values with measured ones. Pictures are used exactly as the chip saw them; cameras 2 and 4 are turned on edge (roll 90). tube = inner radius, outer radius (m) and refractive index of the clear tube.", cameras=cams)
if __name__ == "__main__":                                                                        # python rig.py --from-cad  rewrites rig_nominal.json;  without it: self-check, the directions here agree with the CAD
    import os, sys
    if "--from-cad" in sys.argv: NOMINAL = nominal(); json.dump(NOMINAL, open(__file__.replace("rig.py", "rig_nominal.json"), "w"), indent=1)
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad", "dims.json"))); e = max(np.abs(basis(c["yaw"], c["pitch"], c["roll"]) - np.array(a)).max() for c, a in zip(NOMINAL["cameras"], d["axes"])); print("largest difference between rig and CAD directions:", round(float(e), 6)); assert e < 1e-3
    for u in ([0, 0, 1], [.2, -.1, .97], [0, 0, -1], [.6, .5, .3]): M = level_matrix(u); assert np.allclose(M @ [0, 0, 1], np.array(u)/np.linalg.norm(u), atol=1e-6) and np.allclose(M @ M.T, np.eye(3), atol=1e-9)
    U, V = np.meshgrid(np.linspace(8, 2040, 60), np.linspace(8, 1528, 45)); worst = back = 0
    for c in NOMINAL["cameras"][:4]:
        a, b = to_ray(U, V, dict(c, tube=None)), to_ray(U, V, c); worst = max(worst, np.degrees(np.arccos(np.clip((a*b).sum(-1), -1, 1))).max()); x, y, _ = to_pixel(b*2 + to_ray(U, V, c, True)[1], c); back = max(back, np.hypot(x - U, y - V).max()); big = np.repeat(np.repeat(b, 4, 0), 4, 1); x, y, _ = to_pixel(big*2 + np.repeat(np.repeat(to_ray(U, V, c, True)[1], 4, 0), 4, 1), c); back = max(back, np.hypot(x[::4, ::4] - U, y[::4, ::4] - V).max())
    print("the tube wall bends light by up to %.2f degrees; there and back again: %.4f pixels" % (worst, back)); assert back < .05
