"""How long does every wire have to be?   python harness.py   (needs numpy; reads ../cad/dims.json, writes harness.csv and harness.txt)
Each wire is laid along the way it really has to take: out of its hole, through the opening in the rack, round to the front of the plugs.
Added on top: 8 % for not lying straight, 15 mm to work with, and for everything that joins the top cap enough to hold the cap beside the tube while plugging in."""
import csv, json, math, os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "cad")]; import stripboard as W
D = json.load(open(os.path.join(H, "..", "cad", "dims.json"))); X = [np.array(m, float) for m in D["board_matrix"]]; UP = D["lens_z"] - 146
LEFT = "3V3 RST 4 5 6 7 15 16 17 18 8 3 46 9 10 11 12 13 14 5V".split(); RIGHT = "43 44 1 2 42 41 40 39 38 37 36 35 0 45 48 47 21 20 19 GND".split()      # printed next to the holes, aerial end first (seller's pinout picture)
def hole(k, name): s, n = (-1, LEFT.index(name)) if name in LEFT else (1, RIGHT.index(name)); return X[k][3] + X[k][0]*s*12.7 + X[k][1]*(22 - 1.12 - 2.54*n)
FH = lambda r, c: np.array([(r - 8.5)*2.54, 11.0, 71.5 - (c - 15.5)*2.54]); FC = lambda r, c: np.array([28.6, 16.87 + (r - 5)*2.54, 59.21 + (c - 11)*2.54]); hub, clk = W.hub(), W.clock(); pin = {(b.name, p["ref"], q[0]): F(q[2], q[3]) for b, F in ((hub, FH), (clk, FC)) for p in b.parts for q in p["pins"]}
L = lambda *p: float(sum(np.linalg.norm(np.array(b, float) - np.array(a, float)) for a, b in zip(p, p[1:]))); rows = []; CAP = 90                                        # mm the top cap is lifted aside while its wires are plugged in
def add(group, what, n, path, lift=0, cap=0): d = L(*path)*1.08 + 15 + lift; rows.append((group, what, n, round(d), cap))
front = lambda e: (e + [0, 27, 0], e + [0, 17.6, 0])                                          # round to the front, into the socket housing (14 mm long, standing on the pin)
gate = lambda k: np.array([(12, 7, -12, -7)[k] if k < 4 else 0, 8 if k < 4 else 9, 121. + UP - 6])      # opening in the rack floor, in front of the battery sleeve
sens = lambda i: (lambda a: np.array([41*math.cos(a), 41*math.sin(a), D["lens_z"] + 60.5]))(math.radians(90*(i//2) + 22.5*(1 if i % 2 == 0 else -1)))
JOINT = np.array([0, 24, 196.])                                                                # where the wires of the top cap end in sockets: the tube is on by then, so nobody can reach the hub any more
for k in range(6):
    n = k + 1; names = [q[0] for q in next(p for p in hub.parts if p["ref"] == f"P{n}")["pins"]]
    for nm in names:
        a = hole(k, nm); e = pin["hub", f"P{n}", nm]; b = a - X[k][2]*5
        if k == 4: add("board 5", f"{nm} to its joint", 1, (a, b, JOINT)); add("extension to the top cap", f"P5 {nm}", 1, (JOINT, gate(4), *front(e)), CAP); continue
        add(f"board {n}", f"{nm} to hub", 1, (a, b, gate(k), *front(e)) if k < 4 else (a, b, (-24, 24, e[2]), *front(e)))
    if k < 4:
        for j, sig in enumerate(("1", "14")):
            for nm in ("3V3", sig, "GND"): add(f"board {n}", f"{nm} to motion sensor {'AB'[j]}", 1, (hole(k, nm), hole(k, nm) - X[k][2]*5, sens(2*k + j)), CAP)
    else:
        z = np.array([0, 31, D["dims"]["height"] - 13]) if k == 4 else np.array([38, 7, 13.])
        for nm in ("3V3", "1", "GND"): add(f"board {n}", f"{nm} to its motion sensor", 1, (hole(k, nm), hole(k, nm) - X[k][2]*5, z) if k == 4 else (hole(k, nm), hole(k, nm) - X[k][2]*4, (-20, 20, 22), (0, 34, 20), (30, 26, 16), z))
    ref = f"L{n}"; p = np.array(D["lamps"][k][0])*1000 + [0, 0, D["lens_z"]]; f = np.array(D["lamps"][k][1])
    for pn in ("-", "+"):
        e = pin["hub", ref, pn]; a = p - f*7
        if k == 4: add("lamp 5", f"{pn} to its joint", 1, (a, JOINT)); add("extension to the top cap", f"L5 {pn}", 1, (JOINT, gate(4), *front(e)), CAP); continue
        add(f"lamp {n}", pn, 1, (a, a - f*4 - [0, 0, 8], [*(f[:2]*33), 128 + UP], [*(np.array([math.cos(math.radians(90*k + 45)), math.sin(math.radians(90*k + 45))])*36), 121 + UP], *( [(0, 40, 105)] if k in (2, 3) else []), *front(e)) if k < 4 else (a, (0, 36, 20), *front(e)))
for p in next(q for q in clk.parts if q["ref"] == "P7")["pins"]:
    if p[1]: a = hole(5, p[0]); e = pin["clock", "P7", p[0]]; add("board 6", f"{p[0]} to clock board", 1, (a, a - X[5][2]*4, (-20, 22, 24), (4, 38, 24), (30, 32, 30), e + [17.6, 0, 0]))
for p in next(q for q in clk.parts if q["ref"] == "J2")["pins"]: e = pin["clock", "J2", p[0]]; add("card reader", p[0], 1, (e, (34, 8, 45), (30, 4, 38), (16, 2, 33)))
for i, p in enumerate(("+", "-")): e = pin["hub", "J1", p]; add("battery lead", p, 1, ((-17, -24, 13), (-29.5, -22, 14), (-29.5, -18, 92), (-20.5, -7, 104), (-20.5, 3, 106), (e[0], 6, 114), (e[0], 13, 115), e), 0)
if __name__ == "__main__":
    with open(os.path.join(H, "harness.csv"), "w", newline="", encoding="utf-8") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(["Group", "Wire", "Length mm"]); [w.writerow([g, t, d]) for g, t, n, d, _ in rows]
    G, out = {}, []
    for g, t, n, d, _ in rows: G.setdefault(g + (" to sensors" if "sensor" in t else " to clock" if "clock" in t else " to hub" if "hub" in t else ""), []).append(d)
    for g, q in G.items(): out.append(f"{g:26s} {len(q):2d} wires  {min(q):3d} to {max(q):3d} mm")
    ff = sorted((d for g, t, n, d, _ in rows if g not in ("battery lead", "card reader", "extension to the top cap")), reverse=True); mf = [d for g, *_, d, c in rows if g.startswith("ext")]; long_ = [d for d in ff if d > 200]; short = [d for d in ff if d <= 200]
    # one 40 cm socket-to-socket wire gives two ends: cut in the middle (200 + 200), or 280 + 120 for a long one and a short one
    ends = len(long_); small = sum(d <= 120 for d in short); wires = ends + max(0, len(short) - min(ends, small) + 1)//2; fit = max(ff) <= 280 and wires <= 80 and max(mf) <= 300
    out += [f"{len(ff)} wires end in a socket; longest {max(ff)} mm, {len(long_)} longer than 200 mm", f"cut from 40 cm socket-socket wires: {wires} of the 80 in two ribbons", f"{len(mf)} wires of 30 cm with a socket and a pin run from the hub to the top cap; longest needed {max(mf)} mm"]
    rib = []
    for k in range(6):
        up, fw = np.array(D["axes"][k][1]), np.array(D["axes"][k][2]); Ls = np.array(D["lens"][k]) - fw*.55; a = X[k][3] + X[k][1]*(22 - 25.2) + X[k][2]*2.75; rib.append(L(Ls - fw*9.9 - up*3.8, Ls - fw*10.2 - up*8, Ls - fw*12.6 - up*12, a + X[k][1]*11 + X[k][2]*1.5, a + X[k][1]*3, a))
    fit &= max(rib) < 65; out.append(f"camera ribbons: longest way from lens to connector {max(rib):.0f} mm, the ribbon has {75 - 4.25:.0f} mm"); out.append("every wire on the list is long enough   " + ("PASS" if fit else "FAIL")); open(os.path.join(H, "harness.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n"); print("\n".join(out)); sys.exit(not fit)
