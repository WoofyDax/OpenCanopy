"""OpenCanopy v6 wiring: two pieces of stripboard instead of a custom circuit board.

    python stripboard.py

Holds the intended connections and where every part sits, then checks one against the other the way a meter would:
it follows the copper strips, cuts, wires and solder joints and compares the result with the intended list.
Writes the build drawings (images/stripboard_*.svg), wiring/connections.csv and wiring/check.txt.

Holes are (row, column).  Strips run along the columns; rows are 2.54 mm apart.  All drawings are seen from the parts side
unless they say 'copper side'."""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(HERE, "..", "images"); os.makedirs(IMG, exist_ok=True)

class Board:
    def __init__(s, name, title, rows, cols): s.name, s.title, s.rows, s.cols = name, title, rows, cols; s.pins = {}; s.want = {}; s.cuts = []; s.wires = []; s.parts = []
    def part(s, ref, label, pins, kind="plug", body=None):        # pins: [(pin name, net or None, row, col)]
        for p, net, r, c in pins:
            assert 0 <= r < s.rows and 0 <= c < s.cols, (ref, p, r, c); assert (r, c) not in s.pins, f"two things in hole {r},{c}: {s.pins[(r, c)]} and {ref}.{p}"
            s.pins[(r, c)] = (ref, p); s.want[(ref, p)] = net
        s.parts.append(dict(ref=ref, label=label, pins=pins, kind=kind, body=body))
    def wire(s, a, b, colour="#444"):
        for q in (a, b): assert q not in s.pins, f"wire end in a used hole {q}: {s.pins[q]}"; s.pins[q] = ("wire", f"{a}-{b}")
        s.wires.append((a, b, colour))
    def cut(s, *q): s.cuts += q
    def check(s):
        for q in s.cuts: assert q not in s.pins, f"{s.name}: cut {q} sits on {s.pins[q]}"
        par = {}
        def find(x):
            par.setdefault(x, x)
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        join = lambda a, b: par.__setitem__(find(a), find(b)); C = set(s.cuts)
        for r in range(s.rows):
            for c in range(s.cols - 1):
                if (r, c) not in C and (r, c + 1) not in C: join((r, c), (r, c + 1))
        for a, b, _ in s.wires: join(a, b)
        got, problems = {}, []
        for (r, c), (ref, p) in s.pins.items():
            if ref != "wire": got.setdefault(find((r, c)), []).append((ref, p))
        for g in got.values():
            nets = {s.want[q] for q in g if s.want[q]}
            if len(nets) > 1: problems.append(f"SHORT {sorted(nets)}: " + ", ".join(f"{a}.{b}" for a, b in g if s.want[(a, b)]))
            for q in g:
                if s.want[q] is None and len(g) > 1: problems.append(f"{q[0]}.{q[1]} should touch nothing but shares copper with {[f'{a}.{b}' for a, b in g if (a, b) != q]}")
        where = {}
        for root, g in got.items():
            for q in g:
                if s.want[q]: where.setdefault(s.want[q], set()).add(root)
        for n, roots in where.items():
            if len(roots) > 1: problems.append(f"OPEN {n}: in {len(roots)} separate pieces")
        joints = len(s.pins); return problems, dict(nets=len(where), joints=joints, cuts=len(s.cuts), wires=len(s.wires), parts=len(s.parts))

# ------------------------------------------------------------------ hub: power, lamps and the wires that all six boards share
def hub():
    b = Board("hub", "Hub board: 18 strips x 32 holes (46 x 81 mm)", 18, 32)
    for k in range(6):
        c = 8 + 6*(k % 3); f = (lambda r: r) if k < 3 else (lambda r: 17 - r); n = k + 1
        b.part(f"P{n}", f"BOARD {n}", [(p, net, f(i), c) for i, (p, net) in enumerate([("5V", "5V"), ("GND", "GND"), ("21", "TRIG"), ("42", "BUS_A"), ("41", "BUS_B"), ("47", f"GATE{n}")])], "plug")
        b.part(f"R{n}", "10k", [("1", f"GATE{n}", f(5), c + 1), ("2", "GND", f(7), c + 1)], "res"); b.part(f"Q{n}", "IRLZ44N", [("G", f"GATE{n}", f(5), c + 3), ("D", f"LAMP{n}-", f(6), c + 3), ("S", "GND", f(7), c + 3)], "fet")
        b.part(f"L{n}", f"LAMP {n}", [("-", f"LAMP{n}-", f(6), c + 5), ("empty", "GND", f(7), c + 5), ("+", "3V3_LAMP", f(8), c + 5)], "plug")
        if k % 3 < 2: b.cut((f(5), c + 4), (f(6), c + 6))
    b.wire((0, 26), (17, 26), "#d2452d"); b.wire((1, 27), (16, 27), "#333"); b.wire((2, 28), (15, 28), "#d9a21b"); b.wire((3, 29), (14, 29), "#2f6b4f"); b.wire((4, 30), (13, 30), "#3b6fb6"); b.wire((8, 9), (9, 9), "#c96f1e"); b.wire((1, 31), (7, 31), "#333")
    b.part("J1", "5 V IN", [("+", "5V_IN", 0, 0), ("-", "GND", 1, 0)], "lead"); b.part("F1", "2.5 A fuse", [("1", "5V_IN", 0, 1), ("2", "5V", 0, 3)], "fuse"); b.cut((0, 2)); b.part("C1", "470 uF", [("+", "5V", 0, 4), ("-", "GND", 1, 4)], "cap", (2, 6.6, 2.6, 5.6))
    b.cut((7, 7), (8, 7)); b.part("U1", "3.3 V converter", [("EN", "5V", 7, 5), ("VIN", "5V", 8, 5), ("3V3", "3V3_LAMP", 9, 5), ("GND", "GND", 10, 5)], "module", (6.6, 10.4, -.4, 5.6)); b.wire((0, 6), (7, 6), "#d2452d"); b.wire((7, 0), (8, 0), "#d2452d"); b.wire((1, 2), (10, 2), "#333")
    b.part("R7", "10k", [("1", "3V3_LAMP", 9, 31), ("2", "TRIG", 15, 31)], "res"); b.part("R8", "10k", [("1", "3V3_LAMP", 9, 7), ("2", "BUS_B", 13, 7)], "res")
    return b
# ------------------------------------------------------------------ clock board: clock, tilt sensor and card wires, next to board 6
def clock():
    b = Board("clock", "Clock board: 11 strips x 23 holes (28 x 58 mm)", 11, 23); N = ["3V3", "SDA", "SCL", None, "GND", "SD_CLK", "SD_D0", "SD_CMD"]
    b.part("U2", "DS3231 clock", [(p, n, i, 1) for i, (p, n) in enumerate((("+", "3V3"), ("D", "SDA"), ("C", "SCL"), ("NC", None), ("-", "GND")))], "module", (-.4, 4.6, -.6, 4.6)); b.cut((3, 2))
    b.part("P7", "BOARD 6, second plug", [(p, n, i, 6) for i, (p, n) in enumerate(zip(("3V3", "19", "20", "empty", "GND", "39", "40", "38"), N))], "plug")
    b.part("J2", "CARD READER", [("3V", "3V3", 0, 9), ("GND", "GND", 4, 9), ("CLK", "SD_CLK", 5, 9), ("SO", "SD_D0", 6, 9), ("SI", "SD_CMD", 7, 9), ("CS", "SD_D3", 8, 9)], "lead")
    b.part("R9", "10k", [("1", "3V3", 0, 10), ("2", "SD_D3", 8, 10)], "res"); b.part("R10", "10k", [("1", "3V3", 0, 11), ("2", "SD_CMD", 7, 11)], "res"); b.part("R11", "10k", [("1", "3V3", 0, 12), ("2", "SD_D0", 6, 12)], "res")
    b.cut(*[(r, 14) for r in range(1, 9)]); b.part("U3", "ADXL345 tilt sensor", [(p, n, i + 1, 21) for i, (p, n) in enumerate((("GND", "GND"), ("VCC", "3V3"), ("CS", "3V3"), ("INT1", None), ("INT2", None), ("SDO", "GND"), ("SDA", "SDA"), ("SCL", "SCL")))], "module", (.4, 8.6, 15.6, 21.6))
    b.wire((4, 13), (1, 15), "#333"); b.wire((0, 16), (2, 16), "#d2452d"); b.wire((2, 17), (3, 17), "#d2452d"); b.wire((1, 18), (6, 18), "#333"); b.wire((1, 13), (7, 15), "#d9a21b"); b.wire((2, 13), (8, 15), "#3b6fb6")
    return b
# ------------------------------------------------------------------ wires soldered straight to the camera boards (the number is printed next to the hole)
NODE = [("5V", "5V", "hub plug pin 1"), ("GND", "GND", "hub plug pin 2, and the GND pin of both motion sensors"), ("21", "TRIG", "hub plug pin 3"), ("42", "BUS_A", "hub plug pin 4"), ("41", "BUS_B", "hub plug pin 5"), ("47", "GATEn", "hub plug pin 6"),
        ("3V3", "3V3", "+ pin of both motion sensors"), ("1", "MOTION_A", "signal pin of the first motion sensor"), ("14", "MOTION_B", "signal pin of the second motion sensor (boards 1 to 4)")]
NODE6 = [("3V3", "3V3", "clock board plug pin 1"), ("19", "SDA", "clock board plug pin 2"), ("20", "SCL", "clock board plug pin 3"), ("GND", "GND", "clock board plug pin 5"), ("39", "SD_CLK", "clock board plug pin 6"), ("40", "SD_D0", "clock board plug pin 7"), ("38", "SD_CMD", "clock board plug pin 8")]

def svg(b, path, copper=False):
    P = 26; X = lambda c: 60 + (b.cols - 1 - c if copper else c)*P; Y = lambda r: 60 + r*P; W, H = 60*2 + (b.cols - 1)*P, 60*2 + (b.rows - 1)*P - 10; o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Bahnschrift,Arial,sans-serif">', f'<rect width="{W}" height="{H}" fill="#fff"/>', f'<rect x="{X(0 if not copper else b.cols - 1) - 14}" y="{Y(0) - 14}" width="{(b.cols - 1)*P + 28}" height="{(b.rows - 1)*P + 28}" rx="3" fill="#efe2c4" stroke="#b79f6a"/>']
    o += [f'<rect x="{min(X(0), X(b.cols - 1)) - 9}" y="{Y(r) - 7}" width="{(b.cols - 1)*P + 18}" height="14" rx="3" fill="{"#d9976a" if copper else "#e6cfa3"}"/>' for r in range(b.rows)]
    o += [f'<circle cx="{X(c)}" cy="{Y(r)}" r="2.4" fill="#8a7648"/>' for r in range(b.rows) for c in range(b.cols)]; T = lambda x, y, t, s=11, a="middle", w=400, f="#24302a", rot=0: f'<text x="{x}" y="{y}" font-size="{s}" text-anchor="{a}" font-weight="{w}" fill="{f}"' + (f' transform="rotate({rot} {x} {y})"' if rot else "") + f">{t}</text>"
    for r in range(b.rows): o.append(T(60 - 22, Y(r) + 4, r + 1, 9, "end", 400, "#8a948e"))
    for c in range(0, b.cols): o.append(T(X(c), 60 - 20, c + 1, 9, "middle", 400, "#8a948e")) if c % 2 == 0 else None
    if copper:
        for r, c in b.cuts: o.append(f'<circle cx="{X(c)}" cy="{Y(r)}" r="8.5" fill="#fff" stroke="#b5382a" stroke-width="2"/><path d="M{X(c)-4} {Y(r)-4}l8 8m0-8l-8 8" stroke="#b5382a" stroke-width="2"/>')
        for (r, c) in b.pins: o.append(f'<circle cx="{X(c)}" cy="{Y(r)}" r="5" fill="#b9bfc4" stroke="#6d7a72"/>')
        o.append(T(W/2, H - 14, f"Copper side (mirror image). Cut the strip at the {len(b.cuts)} red crosses, solder at the {len(b.pins)} grey dots.", 13))
    else:
        COL = {"plug": "#24302a", "res": "#cbb58c", "fet": "#3c4540", "lead": "#d2452d", "fuse": "#e0b52a", "cap": "#3b5fa0", "module": "#2f6b4f"}
        for p in b.parts:
            ys, xs = [q[2] for q in p["pins"]], [q[3] for q in p["pins"]]; k = p["kind"]
            if p["body"]: r0, r1, c0, c1 = p["body"]; o.append(f'<rect x="{X(c0)}" y="{Y(r0)}" width="{(c1 - c0)*P}" height="{(r1 - r0)*P}" rx="4" fill="{COL[k]}" fill-opacity=".16" stroke="{COL[k]}" stroke-width="1.6"/>')
            if k == "plug": o.append(f'<rect x="{X(xs[0]) - 8}" y="{Y(min(ys)) - 9}" width="16" height="{(max(ys) - min(ys))*P + 18}" rx="3" fill="{COL[k]}"/>')
            if k == "fet":                                         # legs G D S from left to right when the printed face looks at you: with G on top the metal tab is on the right
                d = 1 if ys[0] < ys[2] else -1; x0 = X(xs[0]) - 20; o.append(f'<rect x="{x0}" y="{Y(min(ys)) - 20}" width="40" height="{(max(ys) - min(ys))*P + 40}" rx="2" fill="{COL[k]}" fill-opacity=".85"/><rect x="{x0 + (33 if d > 0 else 0)}" y="{Y(min(ys)) - 20}" width="7" height="{(max(ys) - min(ys))*P + 40}" fill="#aab2ad"/>')
            if k in ("res", "fuse"): o.append(f'<path d="M{X(xs[0])} {Y(ys[0])}L{X(xs[1])} {Y(ys[1])}" stroke="#777" stroke-width="2"/>' + (f'<rect x="{X(xs[0]) - 5}" y="{(Y(ys[0]) + Y(ys[1]))/2 - 13}" width="10" height="26" rx="4" fill="{COL[k]}" stroke="#8c7443"/>' if k == "res" else f'<ellipse cx="{(X(xs[0]) + X(xs[1]))/2}" cy="{Y(ys[0])}" rx="17" ry="7" fill="{COL[k]}" stroke="#a37f12"/>'))
        for a, q, col in b.wires: o.append(f'<path d="M{X(a[1])} {Y(a[0])}L{X(q[1])} {Y(q[0])}" stroke="{col}" stroke-width="4" stroke-linecap="round"/><circle cx="{X(a[1])}" cy="{Y(a[0])}" r="4" fill="{col}"/><circle cx="{X(q[1])}" cy="{Y(q[0])}" r="4" fill="{col}"/>')
        for p in b.parts:
            ys, xs = [q[2] for q in p["pins"]], [q[3] for q in p["pins"]]; k = p["kind"]
            for i, (n, net, r, c) in enumerate(p["pins"]):
                o.append(f'<circle cx="{X(c)}" cy="{Y(r)}" r="4.2" fill="{"#ffd86b" if n != "empty" else "#6d7a72"}" stroke="#24302a" stroke-width=".8"/>')
                if k == "plug" and n != "empty": o.append(T(X(c) + 10, Y(r) + 3.5, n, 8.5, "start", 600))
                if k in ("module", "lead", "fet"): o.append(T(X(c) + 8, Y(r) + 3.5, n, 8.5, "start", 600, "#fff" if k == "fet" else "#24302a"))
            m = (min(ys) + max(ys))/2; big = {"plug": -11, "fet": -10, "res": -9}.get(k)
            if big: o.append(T(X(xs[0]) + big, Y(m) + (0 if k != "fet" else 0), p["ref"] if k in ("fet", "res") else p["label"], 9.5 if k == "plug" else 9, "middle", 600, "#fff" if k == "fet" else "#24302a", -90))
            elif p["body"]: r0, r1, c0, c1 = p["body"]; o.append(T(X((c0 + c1)/2) - (6 if k == "module" else 0), Y((r0 + r1)/2) + 4, p["label"], 9.5, "middle", 600, "#24302a", -90 if (r1 - r0)*1.0 > (c1 - c0)*1.05 else 0))
            elif k == "fuse": o.append(T((X(xs[0]) + X(xs[1]))/2, Y(ys[0]) + 20, p["label"], 9.5, "middle", 600))
            else: o.append(T(X(min(xs)), Y(max(ys)) + 21, p["label"], 9.5, "middle" if min(xs) > 1 else "start", 600))
        o.append(T(W/2, H - 14, b.title + ". Parts side. Numbers along the edges count holes.", 13))
    open(path, "w", encoding="utf-8").write("\n".join(o) + "</svg>")

def break_it(make):                                                # is the check itself any good?  leave out every cut and every wire, one at a time: each time it must complain
    missed = []
    for i in range(len(make().cuts)): b = make(); q = b.cuts.pop(i); missed += [f"cut {q}"] if not b.check()[0] else []
    for i in range(len(make().wires)): b = make(); q = b.wires.pop(i); missed += [f"wire {q[:2]}"] if not b.check()[0] else []
    return len(make().cuts) + len(make().wires), missed
def firmware_pins():                                               # the same names the firmware uses, checked by code/test/check_pins.py
    return {"TRIG": 21, "BUS_A": 42, "BUS_B": 41, "GATE": 47, "MOTION_A": 1, "MOTION_B": 14, "SDA": 19, "SCL": 20, "SD_CLK": 39, "SD_D0": 40, "SD_CMD": 38}
if __name__ == "__main__":
    rep, bad = [], 0
    for b in (hub(), clock()):
        problems, s = b.check(); bad += len(problems); rep.append(f"{b.title}\n   {s['parts']} parts, {s['joints']} solder joints, {s['cuts']} strip cuts, {s['wires']} wire links, {s['nets']} connections\n   " + ("every connection present, no shorts   PASS" if not problems else "\n   ".join(problems) + "   FAIL")); svg(b, os.path.join(IMG, f"stripboard_{b.name}.svg")); svg(b, os.path.join(IMG, f"stripboard_{b.name}_copper.svg"), True)
    for make in (hub, clock): n, missed = break_it(make); bad += len(missed); rep.append(f"{make().name}: {n - len(missed)} of {n} deliberate mistakes (one cut or wire left out) were caught   " + ("PASS" if not missed else f"FAIL {missed}"))
    p = firmware_pins(); hubnet = {q[0]: q[1] for q in hub().parts[0]["pins"]}; ok = all(str(p[a]) in hubnet and hubnet[str(p[a])] == a for a in ("TRIG", "BUS_A", "BUS_B")) and hubnet[str(p["GATE"])] == "GATE1"; bad += not ok; rep.append("Plug numbers agree with the firmware pin names   " + ("PASS" if ok else "FAIL"))
    with open(os.path.join(HERE, "connections.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["From", "Pin or hole", "Connection", "To"])
        for n in range(1, 7):
            for h, net, to in NODE:
                if n > 4 and h == "14": continue
                w.writerow([f"Camera board {n}", h, net.replace("n", str(n)), to.replace("both motion sensors", "its motion sensors" if n < 5 else "its motion sensor")])
        for h, net, to in NODE6: w.writerow(["Camera board 6", h, net, to])
        for b in (hub(), clock()):
            for q in b.parts:
                for pin, net, r, c in q["pins"]: w.writerow([f"{b.name} board, {q['ref']} ({q['label']})", pin, net or "not connected", f"strip {r + 1}, hole {c + 1}"])
    open(os.path.join(HERE, "check.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n"); print("\n".join(rep)); sys.exit(bad > 0)
