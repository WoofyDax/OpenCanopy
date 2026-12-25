"""How much voltage is lost in the copper of the hub board?   python copper.py copper.json   (numpy, scipy, opencv; copper.json comes from fab.py)
Both copper sides are cut into squares of 0.15 mm, joined by the plated holes, and the currents are solved like a resistor network.  1 oz copper at 50 C."""
import json, sys, numpy as np, cv2, scipy.sparse as sp, scipy.sparse.linalg as sl
C = json.load(open(sys.argv[1])); W, H, A = 45.72, 81.28, .15; nx, ny = int(W/A) + 2, int(H/A) + 2; RS = 1.72e-8*(1 + .0039*30)/35e-6; P = C["pads"]
def sheet(k):
    m = np.zeros((ny, nx), np.uint8)
    for poly in C.get(k, []): cv2.fillPoly(m, [np.round(np.array(r)/A*256).astype(np.int32) for r in poly], 1, shift=8)
    return m > 0
def solve(net, src, loads):                                        # current goes in at the pad src and out at the pads in loads (A)
    ms = [sheet("F" + net), sheet("B" + net)]; idx = np.full((2, ny, nx), -1); n = 0
    for l in (0, 1): c = ms[l].sum(); idx[l][ms[l]] = np.arange(n, n + c); n += c
    I, J, G = [], [], []
    for l in (0, 1):
        for a, b in ((idx[l][:, :-1], idx[l][:, 1:]), (idx[l][:-1], idx[l][1:])): q = (a >= 0) & (b >= 0); I.append(a[q]); J.append(b[q]); G.append(np.full(q.sum(), 1/RS))
    vi, vj, vg = [], [], []
    for nm, x, y, d in C["vias"]:
        if nm != net: continue
        g = np.pi*d*1e-3*20e-6/(1.92e-8*1.6e-3); pts = [(x/A + dx, y/A + dy) for dx, dy in ((d/A*.7, 0), (-d/A*.7, 0), (0, d/A*.7), (0, -d/A*.7))]      # 20 um of plating
        for px, py in pts:
            i, j = (idx[l][min(ny - 1, max(0, round(py))), min(nx - 1, max(0, round(px)))] for l in (0, 1))
            if i >= 0 and j >= 0: vi.append(i); vj.append(j); vg.append(g/4)
    I, J, G = np.concatenate(I + [vi]).astype(int), np.concatenate(J + [vj]).astype(int), np.concatenate(G + [vg]); L = sp.coo_matrix((np.r_[-G, -G, G, G], (np.r_[I, J, I, J], np.r_[J, I, I, J])), (n, n)).tocsr()
    def cells(p, r=.6): x, y = P[p]; yy, xx = np.mgrid[:ny, :nx]; q = (np.hypot(xx*A - x, yy*A - y) < r) & ms[0]; return idx[0][q]
    b = np.zeros(n); s = cells(src); b[s] += sum(loads.values())/len(s)
    for p, i in loads.items(): c = cells(p); b[c] -= i/len(c)
    lab = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(I)), (I, J)), (n, n)), False)[1]; keep = lab == lab[s[0]]; assert all(keep[cells(p)].all() for p in loads); k = np.nonzero(keep)[0]; M = L[k][:, k].tolil(); M[0, 0] += 1; v = np.zeros(n); v[k] = sl.spsolve(M.tocsc(), b[k]); v0 = v[s].mean(); return {p: 1000*(v0 - v[cells(p)].mean()) for p in loads}
each = {f"P{n}.1": .108 for n in range(1, 7)}; buck = 1.56                # worst moment: six camera boards at work and two lamps through the converter
for name, two in (("lamps 3 and 6, the farthest", (3, 6)), ("lamps 1 and 4", (1, 4))):
    v = solve("+5V", "F1.2", {**each, "U1.4": buck}); g = solve("GND", "J1.2", {**{f"P{n}.2": .108 for n in range(1, 7)}, "U1.2": .56, **{f"Q{n}.2": .5 for n in two}})
    pin = {1: "L41.4", 2: "L52.4", 3: "L63.4", 4: "L41.3", 5: "L52.3", 6: "L63.3"}; l = solve("+3V3_LAMP", "L1.2", {pin[n]: 1.0 for n in two})
    print(f"{name}: 5 V side loses {max(v.values()):.0f} mV to the farthest plug, ground {max(abs(q) for q in g.values()):.0f} mV, 3.3 V to the lamp plugs {max(l.values()):.0f} mV"); print("   board 5 V:", {k: round(q) for k, q in v.items()}, " ground:", {k: round(q) for k, q in g.items()})
