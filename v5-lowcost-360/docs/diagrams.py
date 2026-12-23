"""Draws the block, coverage, view, range, timing and firmware diagrams as SVG into ../images.   python diagrams.py"""
import math, os
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images")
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
d = S(1120, 812)
d.box(14, 44, 232, 690, fill="#fbf6ef", stroke=OR, sw=1.2, r=8); d.t(28, 68, "SERVICE BAY", 13, OR, wt=600); d.t(28, 85, "opened at every visit", 12, MU)
d.box(264, 44, 842, 690, fill=PALE, stroke=GR, sw=1.2, r=8); d.t(280, 68, "SEALED CAMERA CHAMBER", 13, GR, wt=600); d.t(280, 85, "stays closed in the field", 12, MU)
d.box(34, 128, 192, 104, "Power bank", ["5,000 mAh, 18.5 Wh", "5 V, 2.4 A", "a second one charges"])
d.box(34, 500, 192, 92, "microSD card", ["32 GB, config.txt", "photos, clips, log"])
d.box(292, 128, 214, 566, "", fill="#ffffff", stroke=GR, sw=2, r=8); d.t(399, 158, "BOARD 1", 18, GR, "middle", 600); d.t(399, 177, "leads the other four", 12.5, MU, "middle")
d.box(308, 194, 182, 78, "ESP32-S3", ["calls the order of exposure", "decides, writes the card"], fill=GR, stroke=GR, tc="#ffffff", ls=11)
d.box(308, 286, 182, 62, "Camera 1", ["OV5640, 160°, faces front"]); d.box(308, 362, 182, 46, "2 motion sensors", ls=11, ts=14); d.box(308, 422, 182, 46, "Lamp switch + lamp", ts=14)
d.box(308, 496, 182, 52, "Clock", ["DS3231, coin cell"]); d.box(308, 562, 182, 52, "Lamp supply", ["3.3 V, 2 A buck"]); d.box(308, 628, 182, 48, "Fuse", ["2.6 A hold"], ts=14)
for i, (n, q) in enumerate((("BOARD 2", "faces left"), ("BOARD 3", "faces back"), ("BOARD 4", "faces right"), ("BOARD 5", "faces straight up"))):
    x, y = 648 + (i % 2) * 228, 128 + (i // 2) * 290; d.box(x, y, 208, 262, "", fill="#ffffff", stroke=GR, sw=1.4, r=8); d.t(x + 104, y + 26, n, 15, GR, "middle", 600); d.t(x + 104, y + 43, q, 12.5, MU, "middle")
    d.box(x + 14, y + 54, 180, 44, "ESP32-S3", ts=14, fill=GR, stroke=GR, tc="#ffffff"); d.box(x + 14, y + 106, 180, 44, f"Camera {i+2}", ts=14); d.box(x + 14, y + 158, 180, 40, "2 motion sensors" if i < 3 else "1 motion sensor", ts=13); d.box(x + 14, y + 206, 180, 40, "Lamp switch + lamp", ts=13)
d.raw(f'<rect x="556" y="128" width="42" height="552" rx="4" fill="#e8ecea" stroke="{MU}" stroke-width="1.2"/>'); [d.raw(f'<line x1="{560+4.2*i}" y1="128" x2="{560+4.2*i}" y2="680" stroke="#b9c3bd" stroke-width="1"/>') for i in range(1, 9)]; d.t(582, 404, "one 10-wire ribbon: power, wake wire, two talk wires", 13.5, INK, "middle", 600, -90)
d.p([(506, 232), (556, 232)], GR, 3, both=True); [d.p([(598, y), (648, y)], GR, 3, both=True) for y in (232, 540)]; [d.p([(598, y), (876 if False else 648, y)], OR, 3) for y in (330, 630)]; d.p([(856, 330), (876, 330)], OR, 3, False); d.p([(856, 630), (876, 630)], OR, 3, False); d.p([(856, 232), (876, 232)], GR, 3, False); d.p([(856, 540), (876, 540)], GR, 3, False)
d.p([(226, 180), (276, 180), (276, 652), (308, 652)], OR, 3); d.t(251, 171, "5 V", 12, OR, "middle", 600); d.p([(490, 652), (556, 652)], OR, 3); d.p([(490, 588), (556, 588)], OR, 3); d.t(523, 579, "3.3 V", 11.5, OR, "middle", 600)
d.p([(308, 246), (288, 246), (288, 546), (226, 546)], GR, 3); d.t(251, 537, "SD", 12, GR, "middle", 600)
for i, (c, m, w) in enumerate(((OR, "power", 3), (GR, "pictures and commands", 3))): d.p([(284 + i * 170, 768), (324 + i * 170, 768)], c, w); d.t(332 + i * 170, 772, m, 13)
d.t(284, 799, "The five boards and their programs are identical. Solder jumpers tell each one its number.", 13, MU)
d.save("block_diagram")

# ------------------------------------------------------------------ 2. coverage from above and from the side
d = S(1000, 500); cx, cy = 232, 262
def wedge(cx, cy, az, half, r, col, op, ro=24):
    a0 = math.radians(az); x0, y0 = cx + ro * math.cos(a0), cy - ro * math.sin(a0); pts = [(x0, y0)] + [(x0 + r * math.cos(math.radians(az + q)), y0 - r * math.sin(math.radians(az + q))) for q in range(-int(half), int(half) + 1, 2)]
    d.raw(f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{col}" fill-opacity="{op}" stroke="{col}" stroke-width="1"/>')
for k in range(4): wedge(cx, cy, 90 * k, 64, 178, GR if k % 2 == 0 else BL, .20)
d.raw(f'<rect x="{cx-24}" y="{cy-24}" width="48" height="48" rx="7" fill="#fff" stroke="{INK}" stroke-width="1.4"/>')
for k in range(4): a = math.radians(90 * k); d.t(cx + 128 * math.cos(a), cy - 128 * math.sin(a) + 7, str(k + 1), 20, GR if k % 2 == 0 else BL, "middle", 600); a = math.radians(90 * k + 45); d.t(cx + 208 * math.cos(a), cy - 208 * math.sin(a) + 5, "38°", 13, MU, "middle")
d.t(cx, 34, "From above", 16, INK, "middle", 600); d.t(cx, 486, "128° each, 90° apart, 38° shared at every seam", 13, MU, "middle")
sx, gy = 690, 384; d.raw(f'<rect x="478" y="{gy}" width="510" height="60" fill="{SG}"/>'); d.p([(478, gy), (988, gy)], INK, 1.5, False); ly = gy - 78
wedge(sx, ly, 0, 48, 262, GR, .20, 14); wedge(sx, ly, 180, 48, 200, GR, .20, 14)
up = [(sx, ly - 32)] + [(sx + 238 * math.cos(math.radians(q)), ly - 32 - 238 * math.sin(math.radians(q))) for q in range(42, 139, 3)]; d.raw(f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in up)}" fill="{OR}" fill-opacity=".20" stroke="{OR}"/>')
d.raw(f'<rect x="{sx-14}" y="{ly-32}" width="28" height="42" rx="3" fill="#fff" stroke="{INK}" stroke-width="1.4"/><rect x="{sx-20}" y="{ly+10}" width="40" height="14" rx="3" fill="#fff" stroke="{INK}" stroke-width="1.4"/><rect x="{sx-3}" y="{ly+24}" width="6" height="{gy-ly-24}" fill="{MU}"/>')
d.t(sx, 34, "From the side", 16, INK, "middle", 600); d.t(sx, 116, "camera 5", 14, OR, "middle", 600); d.t(sx + 160, ly + 4, "camera 1", 14, GR, "middle", 600); d.t(sx - 128, ly + 4, "camera 3", 14, GR, "middle", 600)
d.p([(sx + 14, ly - 9), (sx + 14 + 262 * math.cos(math.radians(28.2)), ly - 9 + 262 * math.sin(math.radians(28.2)))], RD, 1.4, False, "5 4"); d.p([(sx + 14, ly - 9), (sx + 14 + 262 * math.cos(math.radians(28.2)), ly - 9 - 262 * math.sin(math.radians(28.2)))], RD, 1.4, False, "5 4"); d.t(988, 62, "dashed red: the", 12.5, RD, "end"); d.t(988, 78, "whole height that", 12.5, RD, "end"); d.t(988, 94, "version 4 saw", 12.5, RD, "end")
d.t(sx, 486, "48° up and down on the sides, and everything overhead", 13, MU, "middle")
d.save("coverage")

# ------------------------------------------------------------------ 3. how distance is judged
d = S(980, 330); gy = 268; d.raw(f'<rect x="0" y="{gy}" width="980" height="62" fill="{SG}"/>'); d.p([(0, gy), (980, gy)], INK, 1.5, False)
d.raw(f'<rect x="70" y="120" width="34" height="58" rx="4" fill="{GR}"/><rect x="82" y="178" width="10" height="{gy-178}" fill="{MU}"/>'); lx, ly = 104, 142
d.p([(lx, ly), (900, ly)], MU, 1.2, False, "5 5"); d.t(906, ly + 4, "horizon", 12.5, MU)
ax_ = 640; d.raw(f'<g fill="{OR}"><ellipse cx="{ax_+42}" cy="{gy-58}" rx="50" ry="21"/><circle cx="{ax_-12}" cy="{gy-76}" r="13"/><rect x="{ax_+2}" y="{gy-50}" width="8" height="50"/><rect x="{ax_+16}" y="{gy-50}" width="8" height="50"/><rect x="{ax_+66}" y="{gy-50}" width="8" height="50"/><rect x="{ax_+80}" y="{gy-50}" width="8" height="50"/></g>')
d.p([(lx, ly), (ax_ + 6, gy)], RD, 2.2, False); d.raw(f'<path d="M {lx+150} {ly} A 150 150 0 0 1 {lx+150*math.cos(math.atan2(gy-ly, ax_+6-lx)):.1f} {ly+150*math.sin(math.atan2(gy-ly, ax_+6-lx)):.1f}" fill="none" stroke="{RD}" stroke-width="1.8"/>'); d.t(lx + 160, ly + 26, "angle θ, read from the lowest changed pixel row", 13.5, RD)
d.p([(40, ly), (40, gy)], INK, 1.5, True, both=True); d.t(30, (ly + gy) / 2 + 5, "h", 18, INK, "end", 600); d.p([(lx, gy + 24), (ax_ + 6, gy + 24)], INK, 1.5, True, both=True); d.t(370, gy + 45, "distance = h / tan θ", 16, INK, "middle", 600)
for x, m in ((262, "0.5 m: too near"), (884, "5 m: too far")): d.p([(x, gy - 24), (x, gy + 8)], GR, 2.4, False); d.t(x, gy - 32, m, 12.5, GR, "middle", 600)
d.t(490, 34, "The governor keeps the event only when the feet land between the two green marks", 15, INK, "middle", 600); d.t(490, 56, "Both limits are lines in config.txt", 13, MU, "middle")
d.save("range_method")

# ------------------------------------------------------------------ 4. firmware flow
d = S(1000, 800)
def B(x, y, w, h, t, l=(), **k): d.box(x, y, w, h, t, l, **k)
B(40, 30, 220, 92, "Power on", ["each board reads its number;", "board 1: card, clock, roll call"]); B(330, 30, 240, 92, "Learn the empty scene", ["one photo per camera;", "is it day or night?"]); B(660, 30, 300, 92, "Sleep", ["all five boards nap, image sensors off", "short pulse every 15 s for the power bank"], fill=GR, stroke=GR, tc="#ffffff", ls=11.5)
d.p([(260, 76), (330, 76)]); d.p([(570, 76), (660, 76)])
B(660, 176, 300, 76, "Something warm moves", ["its board pulls the shared wake wire low"]); d.p([(810, 122), (810, 176)]); B(330, 176, 240, 76, "Every 5 minutes", ["look again without a trigger"]); d.p([(700, 122), (700, 146), (450, 146), (450, 176)], BL)
B(660, 306, 300, 92, "Expose", ["day: all five together", "night: one by one, each with its lamp;", "the camera that triggered goes first"]); d.p([(810, 252), (810, 306)]); d.p([(450, 252), (450, 282), (720, 282), (720, 306)], BL)
B(330, 306, 240, 92, "Every board judges", ["what moved, how big,", "how far away"], fill="#fbf6ef", stroke=OR); d.p([(660, 352), (570, 352)])
B(330, 452, 240, 82, "Board 1 decides", ["one good verdict is enough"], fill="#fbf6ef", stroke=OR); d.p([(450, 398), (450, 452)])
B(40, 452, 220, 82, "Rejected", ["keep one photo marked R,", "log the reason"]); d.p([(330, 493), (260, 493)], RD); d.t(295, 483, "no", 14, RD, "middle", 600)
B(330, 588, 240, 82, "Record", ["two more sets, optional clip"], fill=GR, stroke=GR, tc="#ffffff"); d.p([(450, 534), (450, 588)], GR); d.t(465, 566, "yes", 14, GR, wt=600)
B(660, 588, 300, 82, "Collect", ["board 1 pulls every photo over the ribbon;", "damaged pieces are asked for again"], ls=11.5); d.p([(570, 629), (660, 629)], GR)
B(660, 716, 300, 58, "One log line, all asleep again"); d.p([(810, 670), (810, 716)]); d.p([(150, 534), (150, 745), (660, 745)]); d.p([(960, 745), (988, 745), (988, 76), (960, 76)])
B(40, 160, 240, 200, "", ["A board that does not answer", "is skipped; the others go on.", "", "Every wait has a time limit.", "A hang restarts the board", "after 30 s.", "", "No card: red light."], stroke=LINE, ls=13, align="start")
d.save("firmware_flow")

# ------------------------------------------------------------------ 5. one night event on a time line (typical estimate)
d = S(1000, 380); x0, w = 170, 800; T = 20.0; X = lambda t: x0 + w * t / T; t1 = [.35 + .3 * i for i in range(5)]; t2 = [2.55 + .3 * i for i in range(10)]
rows = [("Motion sensor", [(0, 2.3, BL)]), ("Lamps, one by one", [(t, t + .25, OR) for t in t1 + t2]), ("Shutters", [(t + .08, t + .25, RD) for t in t1 + t2]), ("Judging", [(1.9, 2.4, MU)]), ("Ribbon to card", [(5.8 + .92 * i, 6.6 + .92 * i, GR) for i in range(12)] + [(16.9, 17.8, GR)]), ("Asleep again", [(18.2, 20, G2 if False else LINE)])]
for i, (n, b) in enumerate(rows):
    y = 46 + i * 44; d.t(x0 - 14, y + 17, n, 14, INK, "end", 600); d.raw(f'<rect x="{x0}" y="{y}" width="{w}" height="24" fill="{PALE}"/>'); [d.raw(f'<rect x="{X(a):.1f}" y="{y}" width="{max(2.2, X(b_)-X(a)):.1f}" height="24" rx="2" fill="{c}"/>') for a, b_, c in b]
for t in range(0, 21, 2): d.p([(X(t), 308), (X(t), 316)], MU, 1.2, False); d.t(X(t), 332, f"{t} s", 12.5, MU, "middle")
for a, b_, m in ((0, 2.45, "set 1"), (2.5, 5.6, "sets 2, 3"), (5.75, 17.9, "15 photos cross the ribbon, one at a time")): d.p([(X(a) + 2, 350), (X(b_) - 2, 350)], INK, 1.4, True, both=True); d.t((X(a) + X(b_)) / 2, 369, m, 13, INK, "middle")
d.t(x0, 26, "All five directions are on film 1.9 s after the animal moves. By day it takes 0.7 s. Times are estimates until test TC-14.", 13.5, MU)
d.save("event_timing")
print("diagrams written")
