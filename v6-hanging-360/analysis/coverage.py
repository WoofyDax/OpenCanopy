"""How much of the whole sphere does a ring of cameras see, how wide are the seams, and how sharp is it?
Lens model: equidistant fisheye (r = f * angle) for wide lenses, plain pinhole for the 75 degree v4 lens.  Diagonal field given by the seller, 4:3 chip."""
import numpy as np
R = np.pi / 180
def grid(step=1.0):
    az, el = np.meshgrid(np.arange(0, 360, step), np.arange(-90 + step / 2, 90, step)); return az, el, np.stack([np.cos(el*R)*np.cos(az*R), np.cos(el*R)*np.sin(az*R), np.sin(el*R)], -1)
def basis(yaw, pitch, roll=0):
    f = np.array([np.cos(pitch*R)*np.cos(yaw*R), np.cos(pitch*R)*np.sin(yaw*R), np.sin(pitch*R)]); r = np.array([np.sin(yaw*R), -np.cos(yaw*R), 0.0]); u = np.cross(r, f)
    c, s = np.cos(roll*R), np.sin(roll*R); return c*r + s*u, -s*r + c*u, f            # right, up, forward
def lens(diag, w, h, kind="fisheye"):
    d = np.hypot(w, h) / 2; return (d / (diag/2*R)) if kind == "fisheye" else d / np.tan(diag/2*R)     # focal length in pixels
def project(P, cam, f, kind="fisheye"):
    r, u, fw = cam; x, y, z = P@r, P@u, P@fw; n = np.linalg.norm(P, axis=-1); th = np.arccos(np.clip(z/n, -1, 1)); ph = np.arctan2(y, x)
    q = f*th if kind == "fisheye" else np.where(th < 89*R, f*np.tan(np.minimum(th, 89*R)), 1e9); return q*np.cos(ph), q*np.sin(ph), th
def sees(P, cam, f, w, h, kind="fisheye", circle=None):
    x, y, th = project(P, cam, f, kind); ok = (abs(x) <= w/2) & (abs(y) <= h/2); return ok if circle is None else ok & (th <= circle/2*R)
def report(name, cams, diag, w, h, kind="fisheye", circle=None, step=1.0, offs=None, dist=None):
    az, el, D = grid(step); f = lens(diag, w, h, kind); n = np.zeros(az.shape, int)
    for i, c in enumerate(cams):
        P = D if dist is None else D*dist - offs[i]; n += sees(P, basis(*c), f, w, h, kind, circle)
    W = np.cos(el*R); share = (W*(n > 0)).sum()/W.sum(); two = (W*(n > 1)).sum()/W.sum(); full = (n > 0).all(1); e = el[:, 0]; ring = e[full]; hz = np.argmin(abs(e)); 
    # widest unbroken band of elevation around the horizon with no azimuth gap
    lo = hi = hz
    if full[hz]:
        while lo > 0 and full[lo-1]: lo -= 1
        while hi < len(e)-1 and full[hi+1]: hi += 1
        band = (e[lo]-step/2, e[hi]+step/2)
    else: band = (0, 0)
    seam = (n[hz] > 1).sum()*step/max(1, sum(abs(c[1]) < 60 for c in cams)); pxdeg = f*R if kind == "fisheye" else f*R
    print(f"{name:44s} sphere {share*100:5.1f}%  no-gap band {band[0]:+4.0f}..{band[1]:+4.0f} deg  seam overlap {seam:4.1f} deg  {pxdeg:4.1f} px/deg  30cm@3m = {5.72*pxdeg:3.0f} px"); return share, band, seam, pxdeg
V6 = [(0, 0, 0), (90, 0, 90), (180, 0, 0), (270, 0, 90), (90, 90, 0), (90, -90, 0)]              # yaw, pitch, roll of the six cameras: two of the four side cameras are turned on edge
if __name__ == "__main__":
    S = lambda n, roll=0: [(360*i/n, 0, roll) for i in range(n)]
    report("v4: 6 x Mega 75x56 pinhole", S(6), 87.6, 2048, 1536, "pinhole"); report("v5: 4 around + 1 up", S(4) + [(0, 90, 0)], 160, 2048, 1536)
    for diag in (160, 150, 143, 135, 130, 125): report(f"v6: cube, two on edge, lens {diag}", V6, diag, 2048, 1536); report(f"    cube, none on edge, lens {diag}", S(4) + [(90, 90, 0), (90, -90, 0)], diag, 2048, 1536)
