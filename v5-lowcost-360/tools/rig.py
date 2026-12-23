"""Shared camera model for the OpenCanopy panorama tools.
Each camera: focal length f (pixels per radian), image centre cx cy, two fisheye terms k1 k2, and a rotation (yaw, pitch, roll in degrees).
Pixel radius = f * (a + k1 a^3 + k2 a^5), a = angle from the lens axis.  Same family as OpenCV's fisheye model, but written on the angle itself."""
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
def to_pixel(P, c):
    """World points (rig frame, metres or unit directions) to pixels.  c['pos'] = lens position in metres."""
    q = (P - np.asarray(c.get("pos", (0, 0, 0)))) @ basis(c["yaw"], c["pitch"], c["roll"]).T; x, y, z = q[..., 0], q[..., 1], q[..., 2]
    a = np.arctan2(np.hypot(x, y), z); ph = np.arctan2(y, x); rr = c["f"]*(a + c["k1"]*a**3 + c["k2"]*a**5); return c["cx"] + rr*np.cos(ph), c["cy"] - rr*np.sin(ph), a
def to_ray(u, v, c):
    x, y = u - c["cx"], c["cy"] - v; a = theta_of(np.hypot(x, y)/c["f"], c["k1"], c["k2"]); ph = np.arctan2(y, x)
    return np.stack([np.sin(a)*np.cos(ph), np.sin(a)*np.sin(ph), np.cos(a)], -1) @ basis(c["yaw"], c["pitch"], c["roll"])
def load(path=None): return json.load(open(path)) if path else json.loads(json.dumps(NOMINAL))
