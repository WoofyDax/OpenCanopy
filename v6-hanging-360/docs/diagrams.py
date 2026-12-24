"""Draws the block, coverage, view, range, timing and firmware diagrams as SVG into ../images.   python diagrams.py"""
import json, math, os
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images")
T_ = json.load(open(os.path.join(IMG, "..", "analysis", "results.json")))["timing"]
INK, GR, SG, PALE, OR, BL, RD, MU, LINE = "#24302a", "#2f6b4f", "#dfe9e2", "#f4f7f4", "#c96f1e", "#33589a", "#b5382a", "#6d7a72", "#aebbb2"
F = 'font-family="Bahnschrift, Arial, sans-serif"'
class S:
    def __init__(s, w, h): s.w, s.h, s.o = w, h, []
    def box(s, x, y, w, h, title="", lines=(), fill="#fff", stroke=INK, tc=INK, r=5, ts=15, ls=12, sw=1.4, align="middle"):
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
        n = len(lines); th = (ts if title else 0) + n * (ls + 3.5); yy = y + (h - th) / 2 + (ts * .82 if title else 0); cx = x + w / 2 if align == "middle" else x + 12
        if title: s.t(cx, yy, title, ts, tc, align, 600); yy += ts * .2
        for l in lines: yy += ls + 3.5; s.t(cx, yy, l, ls, tc if tc != INK else MU, align)
    def t(s, x, y, m, z=12, c=INK, a="start", wt=400, rot=0): s.o.append(f'<text x="{x:.1f}" y="{y:.1f}" {F} font-size="{z}" fill="{c}" text-anchor="{a}" font-weight="{wt}"' + (f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else "") + f'>{m}</text>')
    def p(s, pts, c=INK, w=2, arrow=True, dash="", both=False): s.o.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" stroke="{c}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else "") + (f' marker-end="url(#a{c[1:]})"' if arrow else "") + (f' marker-start="url(#a{c[1:]})"' if both else "") + "/>")
    def raw(s, m): s.o.append(m)
    def save(s, n):
        mk = "".join(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse"><path d="M0,0.8 L9,5 L0,9.2 z" fill="{c}"/></marker>' for c in (INK, GR, OR, BL, RD, MU))
        open(os.path.join(IMG, n + ".svg"), "w", encoding="utf-8").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" width="{s.w}" height="{s.h}"><defs>{mk}</defs><rect width="{s.w}" height="{s.h}" fill="#ffffff"/>' + "\n".join(s.o) + "</svg>")

# ------------------------------------------------------------------ 1. block diagram
d = S(1120, 800)
d.box(14, 44, 232, 690, fill="#fbf6ef", stroke=OR, sw=1.2, r=8); d.t(28, 68, "BATTERY SLEEVE", 13, OR, wt=600); d.t(28, 85, "opened from below at every visit", 12, MU)
d.box(264, 44, 842, 690, fill=PALE, stroke=GR, sw=1.2, r=8); d.t(280, 68, "SEALED CLEAR TUBE", 13, GR, wt=600); d.t(280, 85, "stays closed in the field", 12, MU)
d.box(34, 150, 192, 104, "Power bank", ["5,000 mAh, 18.5 Wh", "5 V, 2.4 A", "a second one charges"])
d.box(34, 560, 192, 92, "microSD card", ["32 GB, config.txt", "photos, clips, log"])
d.box(300, 118, 190, 330, "", fill="#ffffff", stroke=OR, sw=2, r=8); d.t(395, 146, "HUB BOARD", 17, OR, "middle", 600); d.t(395, 164, "plain stripboard", 12.5, MU, "middle")
for k, (t, l) in enumerate((("Fuse", ["2.5 A, resets itself"]), ("Lamp supply", ["3.3 V, 2 A converter"]), ("Six lamp switches", ["one per camera"]), ("Shared wires", ["wake, talk A, talk B"]))): d.box(314, 180 + 65*k, 162, 54, t, l, ts=14, ls=11.5)
d.box(300, 480, 190, 214, "", fill="#ffffff", stroke=GR, sw=1.6, r=8); d.t(395, 506, "CLOCK BOARD", 16, GR, "middle", 600); d.t(395, 523, "plain stripboard", 12.5, MU, "middle"); d.box(314, 536, 162, 44, "Clock", ["DS3231, coin cell"], ts=14, ls=11.5); d.box(314, 588, 162, 44, "Tilt sensor", ["ADXL345"], ts=14, ls=11.5); d.box(314, 640, 162, 40, "Card wires", ts=14)
for i, (n, q, m) in enumerate((("BOARD 1", "front", 2), ("BOARD 2", "left, on edge", 2), ("BOARD 3", "back", 2), ("BOARD 4", "right, on edge", 2), ("BOARD 5", "straight up", 1), ("BOARD 6", "straight down, leads", 1))):
    x, y = 590 + (i % 3)*172, 118 + (i // 3)*300; lead = i == 5; d.box(x, y, 156, 276, "", fill="#ffffff", stroke=GR, sw=2.4 if lead else 1.3, r=8); d.t(x + 78, y + 25, n, 15, GR, "middle", 600); d.t(x + 78, y + 42, q, 12.5, MU, "middle")
    d.box(x + 11, y + 54, 134, 46, "ESP32-S3", fill=GR, stroke=GR, tc="#ffffff", ts=14); d.box(x + 11, y + 108, 134, 46, "Camera", ["OV5640, 160\u00b0"], ts=14, ls=11.5); d.box(x + 11, y + 162, 134, 44, f"{m} motion sensor" + ("s" if m > 1 else ""), ts=13); d.box(x + 11, y + 214, 134, 46, "Infrared lamp", ["850 nm, 3 W"], ts=14, ls=11.5)
d.p([(226, 202), (300, 202)], OR, 3); d.t(256, 193, "5 V", 12, OR, "middle", 600)
d.p([(490, 250), (548, 250)], GR, 3, False); d.p([(548, 250), (590, 250)], GR, 3); d.p([(548, 250), (548, 540), (590, 540)], GR, 3); d.p([(490, 290), (566, 290), (566, 340), (590, 340)], OR, 3); d.p([(566, 340), (566, 640), (590, 640)], OR, 3)
d.p([(746, 250), (762, 250)], GR, 3, False); d.p([(918, 250), (934, 250)], GR, 3, False); d.p([(746, 540), (762, 540)], GR, 3, False); d.p([(918, 540), (934, 540)], GR, 3, False); d.p([(746, 340), (762, 340)], OR, 3, False); d.p([(918, 340), (934, 340)], OR, 3, False); d.p([(746, 640), (762, 640)], OR, 3, False); d.p([(918, 640), (934, 640)], OR, 3, False)
d.p([(1012, 694), (1012, 716), (395, 716), (395, 694)], GR, 3, both=True); d.p([(300, 660), (276, 660), (276, 606), (226, 606)], GR, 3, both=True); d.t(251, 597, "card", 12, GR, "middle", 600)
for i, (c, m) in enumerate(((OR, "power and lamps"), (GR, "wake wire, commands and pictures"))): d.p([(284 + i*170, 762), (324 + i*170, 762)], c, 3); d.t(332 + i*170, 766, m, 13)
d.t(284, 790, "All six boards run the same program. Each one is told its number once, over the USB cable.", 13, MU)
d.save("block_diagram")

# ------------------------------------------------------------------ 2. coverage from above and from the side
d = S(1000, 500); cx, cy = 232, 262
def wedge(cx, cy, az, half, r, col, op, ro=24):
    a0 = math.radians(az); x0, y0 = cx + ro * math.cos(a0), cy - ro * math.sin(a0); pts = [(x0, y0)] + [(x0 + r * math.cos(math.radians(az + q)), y0 - r * math.sin(math.radians(az + q))) for q in range(-int(half), int(half) + 1, 2)]
    d.raw(f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{col}" fill-opacity="{op}" stroke="{col}" stroke-width="1"/>')
for k in range(4): wedge(cx, cy, 90 * k, 64 if k % 2 == 0 else 48, 178, GR if k % 2 == 0 else BL, .20)
d.raw(f'<circle cx="{cx}" cy="{cy}" r="27" fill="#fff" stroke="{INK}" stroke-width="1.4"/>')
for k in range(4): a = math.radians(90 * k); d.t(cx + 128 * math.cos(a), cy - 128 * math.sin(a) + 7, str(k + 1), 20, GR if k % 2 == 0 else BL, "middle", 600); a = math.radians(90 * k + 45); d.t(cx + 208 * math.cos(a), cy - 208 * math.sin(a) + 5, "22\u00b0", 13, MU, "middle")
d.t(cx, 34, "From above", 16, INK, "middle", 600); d.t(cx, 486, "128\u00b0 and 96\u00b0 in turn, 22\u00b0 shared at every seam", 13, MU, "middle")
sx, gy = 700, 432; ly = 236; d.raw(f'<rect x="478" y="{gy}" width="510" height="30" fill="{SG}"/>'); d.p([(478, gy), (988, gy)], INK, 1.5, False)
wedge(sx, ly, 0, 48, 210, GR, .20, 12); wedge(sx, ly, 180, 48, 210, GR, .20, 12); wedge(sx, ly - 14, 90, 64, 168, OR, .20, 12); wedge(sx, ly + 14, 270, 64, 178, OR, .20, 12)
d.raw(f'<path d="M{sx} 40V{ly-26}" stroke="{MU}" stroke-width="2"/><path d="M{sx-120} 52C{sx-50} 36 {sx+60} 46 {sx+130} 34" stroke="#7a6248" stroke-width="9" fill="none" stroke-linecap="round"/><rect x="{sx-13}" y="{ly-24}" width="26" height="48" rx="3" fill="#fff" stroke="{INK}" stroke-width="1.4"/><rect x="{sx-15}" y="{ly-27}" width="30" height="7" rx="2" fill="{GR}"/><rect x="{sx-15}" y="{ly+20}" width="30" height="7" rx="2" fill="{GR}"/>')
d.t(sx, 24, "From the side", 16, INK, "middle", 600); d.t(sx + 14, 122, "camera 5", 14, OR, "start", 600); d.t(sx + 14, 372, "camera 6", 14, OR, "start", 600); d.t(sx + 146, ly + 5, "camera 1", 14, GR, "middle", 600); d.t(sx - 146, ly + 5, "camera 3", 14, GR, "middle", 600)
d.t(sx, 486, "nothing is left out: 100 % of all directions", 13, MU, "middle")
d.save("coverage")

# ------------------------------------------------------------------ 3. how distance is judged
d = S(980, 330); gy = 268; d.raw(f'<rect x="0" y="{gy}" width="980" height="62" fill="{SG}"/>'); d.p([(0, gy), (980, gy)], INK, 1.5, False)
d.raw(f'<path d="M87 74V112" stroke="{MU}" stroke-width="2.5"/><path d="M8 80C50 66 110 76 170 62" stroke="#7a6248" stroke-width="10" fill="none" stroke-linecap="round"/><rect x="72" y="112" width="30" height="60" fill="#fff" stroke="{GR}" stroke-width="2"/><rect x="68" y="108" width="38" height="11" rx="2" fill="{GR}"/><rect x="68" y="166" width="38" height="11" rx="2" fill="{GR}"/>'); lx, ly = 104, 142
d.p([(lx, ly), (900, ly)], MU, 1.2, False, "5 5"); d.t(906, ly + 4, "horizon", 12.5, MU)
ax_ = 640; d.raw(f'<g fill="{OR}"><ellipse cx="{ax_+42}" cy="{gy-58}" rx="50" ry="21"/><circle cx="{ax_-12}" cy="{gy-76}" r="13"/><rect x="{ax_+2}" y="{gy-50}" width="8" height="50"/><rect x="{ax_+16}" y="{gy-50}" width="8" height="50"/><rect x="{ax_+66}" y="{gy-50}" width="8" height="50"/><rect x="{ax_+80}" y="{gy-50}" width="8" height="50"/></g>')
d.p([(lx, ly), (ax_ + 6, gy)], RD, 2.2, False); d.raw(f'<path d="M {lx+150} {ly} A 150 150 0 0 1 {lx+150*math.cos(math.atan2(gy-ly, ax_+6-lx)):.1f} {ly+150*math.sin(math.atan2(gy-ly, ax_+6-lx)):.1f}" fill="none" stroke="{RD}" stroke-width="1.8"/>'); d.t(lx + 160, ly + 26, "angle θ, read from the lowest changed pixels", 13.5, RD)
d.p([(40, ly), (40, gy)], INK, 1.5, True, both=True); d.t(30, (ly + gy) / 2 + 5, "h", 18, INK, "end", 600); d.p([(lx, gy + 24), (ax_ + 6, gy + 24)], INK, 1.5, True, both=True); d.t(370, gy + 45, "distance = h / tan θ", 16, INK, "middle", 600)
for x, m in ((262, "0.5 m: too near"), (884, "5 m: too far")): d.p([(x, gy - 24), (x, gy + 8)], GR, 2.4, False); d.t(x, gy - 32, m, 12.5, GR, "middle", 600)
d.t(490, 34, "The governor keeps the event only when the feet land between the two green marks", 15, INK, "middle", 600); d.t(490, 56, "Both limits are lines in config.txt", 13, MU, "middle")
d.save("range_method")

# ------------------------------------------------------------------ 4. firmware flow
d = S(1000, 800)
def B(x, y, w, h, t, l=(), **k): d.box(x, y, w, h, t, l, **k)
B(40, 30, 220, 92, "Power on", ["each board reads its number;", "board 6: card, clock, tilt, roll call"]); B(330, 30, 240, 92, "Learn the empty scene", ["one photo per camera;", "is it day or night?"]); B(660, 30, 300, 92, "Sleep", ["all six boards nap, image sensors off", "short pulse every 15 s for the power bank"], fill=GR, stroke=GR, tc="#ffffff", ls=11.5)
d.p([(260, 76), (330, 76)]); d.p([(570, 76), (660, 76)])
B(660, 176, 300, 76, "Something warm moves", ["its board pulls the shared wake wire low"]); d.p([(810, 122), (810, 176)]); B(330, 176, 240, 76, "Every 5 minutes", ["look again without a trigger"]); d.p([(700, 122), (700, 146), (450, 146), (450, 176)], BL)
B(660, 306, 300, 92, "Expose", ["day: all six together", "night: one by one, each with its lamp;", "the camera that triggered goes first"]); d.p([(810, 252), (810, 306)]); d.p([(450, 252), (450, 282), (720, 282), (720, 306)], BL)
B(330, 306, 240, 92, "Every board judges", ["undo wind and twist, then:", "what moved, how far away?"], fill="#fbf6ef", stroke=OR); d.p([(660, 352), (570, 352)])
B(330, 452, 240, 82, "Board 6 decides", ["one good verdict is enough"], fill="#fbf6ef", stroke=OR); d.p([(450, 398), (450, 452)])
B(40, 452, 220, 82, "Rejected", ["keep one photo marked R,", "log the reason"]); d.p([(330, 493), (260, 493)], RD); d.t(295, 483, "no", 14, RD, "middle", 600)
B(330, 588, 240, 82, "Record", ["two more sets, optional clip"], fill=GR, stroke=GR, tc="#ffffff"); d.p([(450, 534), (450, 588)], GR); d.t(465, 566, "yes", 14, GR, wt=600)
B(660, 588, 300, 82, "Collect", ["board 6 pulls every photo over one wire;", "damaged pieces are asked for again"], ls=11.5); d.p([(570, 629), (660, 629)], GR)
B(660, 716, 300, 58, "One log line, all asleep again"); d.p([(810, 670), (810, 716)]); d.p([(150, 534), (150, 745), (660, 745)]); d.p([(960, 745), (988, 745), (988, 76), (960, 76)])
B(40, 160, 240, 200, "", ["A board that does not answer", "is skipped; the others go on.", "", "Every wait has a time limit.", "A hang restarts the board", "after 30 s.", "", "No card: red light."], stroke=LINE, ls=13, align="start")
d.save("firmware_flow")

# ------------------------------------------------------------------ 5. one night event on a time line, from the simulator
d = S(1000, 380); x0, w = 170, 800; T = 20.0; X = lambda t: x0 + w * t / T; t1 = [.30 + .235 * i for i in range(6)]; t2 = [2.75 + .235 * i for i in range(12)]
rows = [("Motion sensor", [(0, 2.3, BL)]), ("Lamps, one by one", [(t, t + .2, OR) for t in t1 + t2]), ("Shutters", [(t + .06, t + .2, RD) for t in t1 + t2]), ("Judging", [(1.75, 2.55, MU)]), ("Wire to card", [(5.75 + .72 * i, 6.35 + .72 * i, GR) for i in range(15)]), ("Asleep again", [(17.0, 20, LINE)])]
for i, (n, b) in enumerate(rows):
    y = 46 + i * 44; d.t(x0 - 14, y + 17, n, 14, INK, "end", 600); d.raw(f'<rect x="{x0}" y="{y}" width="{w}" height="24" fill="{PALE}"/>'); [d.raw(f'<rect x="{X(a):.1f}" y="{y}" width="{max(2.2, X(b_)-X(a)):.1f}" height="24" rx="2" fill="{c}"/>') for a, b_, c in b]
for t in range(0, 21, 2): d.p([(X(t), 308), (X(t), 316)], MU, 1.2, False); d.t(X(t), 332, f"{t} s", 12.5, MU, "middle")
for a, b_, m in ((0, 2.65, "set 1"), (2.7, 5.6, "sets 2, 3"), (5.7, 16.9, "18 photos go to the card, one at a time")): d.p([(X(a) + 2, 350), (X(b_) - 2, 350)], INK, 1.4, True, both=True); d.t((X(a) + X(b_)) / 2, 369, m, 13, INK, "middle")
d.t(x0, 26, "All six directions are photographed within 1.8 s; by day, all together. Simulated times, to be checked by test TC-14.", 13.5, MU)
d.save("event_timing")

# ------------------------------------------------------------------ 6. what the wind does, and how it is undone
d = S(980, 300)
for i, (t, l1, l2, tw, ghost) in enumerate((("1. The empty scene", "remembered every five minutes", "", 0, 0), ("2. The wind turns the camera", "everything seems to move", "", 34, 1), ("3. Turned back, then compared", "only the animal is left over", "", 34, 2))):
    x = 14 + i*324; d.t(x + 152, 26, t, 15, INK, "middle", 600); d.raw(f'<clipPath id="c{i}"><rect x="{x}" y="42" width="304" height="200" rx="6"/></clipPath><rect x="{x}" y="42" width="304" height="200" rx="6" fill="{PALE}" stroke="{LINE}"/><g clip-path="url(#c{i})">')
    d.raw(f'<rect x="{x}" y="176" width="304" height="70" fill="{SG}"/>'); tree = lambda u, q, c, o: d.raw(f'<rect x="{x + u}" y="42" width="{q}" height="{140 + q}" fill="{c}" fill-opacity="{o}"/>')
    for u, q in ((30, 20), (104, 12), (186, 26), (262, 14)):
        if ghost == 1: tree(u, q, OR, .30)
        tree(u + (tw if ghost == 1 else 0), q, MU if ghost != 2 else "#cfd8d2", .85)
    if ghost: d.raw(f'<g fill="{RD if ghost == 2 else INK}"><ellipse cx="{x+150}" cy="190" rx="27" ry="12"/><circle cx="{x+121}" cy="180" r="8"/><rect x="{x+130}" y="196" width="5" height="22"/><rect x="{x+140}" y="196" width="5" height="22"/><rect x="{x+160}" y="196" width="5" height="22"/><rect x="{x+168}" y="196" width="5" height="22"/></g>')
    d.raw("</g>"); d.t(x + 152, 266, l1, 13.5, MU, "middle")
d.save("sway")
print("diagrams written")
