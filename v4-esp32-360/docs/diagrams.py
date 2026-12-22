"""Draws the block, coverage, range, timing and firmware diagrams as SVG into ../images.   python diagrams.py"""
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
d = S(1120, 760)
d.box(14, 44, 236, 640, fill="#fbf6ef", stroke=OR, sw=1.2, r=8); d.t(28, 68, "SERVICE BAY", 13, OR, wt=600); d.t(28, 85, "opened at every visit", 12, MU)
d.box(268, 44, 838, 640, fill=PALE, stroke=GR, sw=1.2, r=8); d.t(284, 68, "SEALED OPTICS CHAMBER", 13, GR, wt=600); d.t(284, 85, "stays closed in the field", 12, MU)
d.box(34, 128, 196, 104, "Battery pack", ["Voltaic V25, 24 Wh", "5 V, 3 A, always on"])
d.box(34, 470, 196, 104, "microSD card", ["64 GB, config.txt", "photos, clips, log"])
d.box(300, 140, 132, 80, "Fuse + 470 uF", ["2.6 A hold"]); d.box(300, 292, 132, 76, "Camera supply", ["3.3 V, 2 A buck"])
d.box(490, 246, 196, 330, "ESP32-S3", ["DevKitC-1, N8R8", "", "trigger logic", "range governor", "two camera buses", "card writer", "watchdog", "", "Wi-Fi and Bluetooth", "never started"], fill=GR, stroke=GR, tc="#ffffff", ts=20)
d.box(300, 590, 132, 70, "Clock", ["DS3231, coin cell"])
d.box(784, 92, 300, 112, "6 motion sensors", ["SEN0171 PIR, 100 degree cone, 7 m", "one every 60 degrees, in the cap"])
d.box(784, 238, 300, 104, "Lower tier cameras 0, 2, 4", ["Arducam Mega NoIR, 2048 x 1536", "looking 0, 120, 240 degrees"])
d.box(784, 372, 300, 104, "Upper tier cameras 1, 3, 5", ["same camera", "looking 60, 180, 300 degrees"])
d.box(784, 548, 300, 104, "6 infrared lamps, 850 nm", ["3 W each, lit in opposite pairs", "own light sensor keeps them off by day"])
d.box(606, 604, 118, 62, "3 lamp switches", ["AO3400A"], ts=13)
# power
d.p([(230, 180), (300, 180)], OR, 3); d.t(283, 171, "5 V", 12, OR, "middle", 600)
d.p([(432, 180), (588, 180), (588, 246)], OR, 3); d.p([(366, 220), (366, 292)], OR, 3)
d.p([(432, 330), (462, 330), (462, 222), (744, 222), (744, 270), (784, 270)], OR, 3); d.p([(744, 270), (744, 404), (784, 404)], OR, 3); d.p([(744, 404), (744, 584), (784, 584)], OR, 3)
d.t(700, 214, "3.3 V, switched", 12, OR, "middle", 600)
# control
d.p([(490, 352), (432, 352)], BL, 2); d.t(461, 368, "on / off", 11.5, BL, "middle")
d.p([(784, 148), (640, 148), (640, 246)], BL, 2); d.t(712, 140, "6 wake lines", 12, BL, "middle"); d.p([(640, 576), (640, 604)], BL, 2); d.p([(724, 634), (784, 634)], BL, 2)
d.p([(490, 610), (432, 610)], BL, 2, both=True, arrow=True) if False else d.p([(530, 576), (530, 625), (432, 625)], BL, 2, both=True); d.t(484, 617, "I2C", 12, BL, "middle")
# data
d.p([(784, 308), (686, 308)], GR, 3); d.t(735, 324, "", 12); d.t(716, 300, "SPI A", 12, GR, "middle", 600); d.p([(784, 442), (686, 442)], GR, 3); d.t(716, 434, "SPI B", 12, GR, "middle", 600)
d.p([(490, 522), (230, 522)], GR, 3); d.t(360, 513, "SDMMC, 20 MHz", 12, GR, "middle", 600)
d.t(258, 552, "potted", 11.5, MU, "middle"); d.t(258, 566, "wires", 11.5, MU, "middle")
for i, (c, m, w) in enumerate(((OR, "power", 3), (GR, "picture data", 3), (BL, "control and sensing", 2))): d.p([(284 + i * 170, 720), (324 + i * 170, 720)], c, w); d.t(332 + i * 170, 724, m, 13)
d.save("block_diagram")

# ------------------------------------------------------------------ 2. coverage from above
d = S(760, 560); cx, cy, sc = 270, 285, 205.0
def wedge(az, half, r, col, op, ro=.0394 * 205 * 4.2):
    a0 = math.radians(az); x0, y0 = cx + ro * math.cos(a0), cy - ro * math.sin(a0); pts = [(x0, y0)] + [(x0 + r * math.cos(math.radians(az + q)), y0 - r * math.sin(math.radians(az + q))) for q in range(-int(half), int(half) + 1, 3)] + [(x0 + r * math.cos(math.radians(az + half)), y0 - r * math.sin(math.radians(az + half)))]
    d.raw(f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{col}" fill-opacity="{op}" stroke="{col}" stroke-width="1"/>')
for k in range(6): wedge(60 * k, 37.5, 200, GR if k % 2 == 0 else BL, .20)
d.raw(f'<circle cx="{cx}" cy="{cy}" r="34" fill="#fff" stroke="{INK}" stroke-width="1.4"/>'); d.t(cx, cy + 5, "camera", 12, INK, "middle")
for k in range(6):
    a = math.radians(60 * k); d.t(cx + 150 * math.cos(a), cy - 150 * math.sin(a) + 7, str(k), 20, GR if k % 2 == 0 else BL, "middle", 600); a = math.radians(60 * k + 30); d.t(cx + 250 * math.cos(a), cy - 250 * math.sin(a) + 5, "15°", 13, MU, "middle")
for i, (c, m, q) in enumerate(((GR, "Lower tier: cameras 0, 2, 4", "0, 120 and 240 degrees"), (BL, "Upper tier: cameras 1, 3, 5", "60, 180 and 300 degrees"))): d.raw(f'<rect x="530" y="{92 + 62 * i}" width="18" height="18" fill="{c}" fill-opacity=".35" stroke="{c}"/>'); d.t(558, 106 + 62 * i, m, 14, INK, wt=600); d.t(558, 124 + 62 * i, q, 13, MU)
for i, (m, q) in enumerate((("75°", "each camera's view"), ("60°", "between cameras"), ("15°", "shared at every seam"), ("0.18 m", "where the seams close, from"), )): d.t(530, 262 + 56 * i, m, 24, OR, wt=600); d.t(530, 280 + 56 * i, q, 13, MU)
d.t(530, 465, "the centre (0.28 m if every", 13, MU); d.t(530, 482, "camera is 3 degrees narrow)", 13, MU)
d.save("coverage")

# ------------------------------------------------------------------ 3. how distance is judged
d = S(980, 330); gy = 268; d.raw(f'<rect x="0" y="{gy}" width="980" height="62" fill="{SG}"/>'); d.p([(0, gy), (980, gy)], INK, 1.5, False)
d.raw(f'<rect x="70" y="120" width="34" height="58" rx="4" fill="{GR}"/><rect x="82" y="178" width="10" height="{gy-178}" fill="{MU}"/>'); lx, ly = 104, 142
d.p([(lx, ly), (900, ly)], MU, 1.2, False, "5 5"); d.t(906, ly + 4, "horizon", 12.5, MU)
ax_ = 640; d.raw(f'<g fill="{OR}"><ellipse cx="{ax_+42}" cy="{gy-58}" rx="50" ry="21"/><circle cx="{ax_-12}" cy="{gy-76}" r="13"/><rect x="{ax_+2}" y="{gy-50}" width="8" height="50"/><rect x="{ax_+16}" y="{gy-50}" width="8" height="50"/><rect x="{ax_+66}" y="{gy-50}" width="8" height="50"/><rect x="{ax_+80}" y="{gy-50}" width="8" height="50"/></g>')
d.p([(lx, ly), (ax_ + 6, gy)], RD, 2.2, False); d.raw(f'<path d="M {lx+150} {ly} A 150 150 0 0 1 {lx+150*math.cos(math.atan2(gy-ly, ax_+6-lx)):.1f} {ly+150*math.sin(math.atan2(gy-ly, ax_+6-lx)):.1f}" fill="none" stroke="{RD}" stroke-width="1.8"/>'); d.t(lx + 160, ly + 26, "angle θ, read from the lowest changed pixel row", 13.5, RD)
d.p([(40, ly), (40, gy)], INK, 1.5, True, both=True); d.t(30, (ly + gy) / 2 + 5, "h", 18, INK, "end", 600); d.p([(lx, gy + 24), (ax_ + 6, gy + 24)], INK, 1.5, True, both=True); d.t(370, gy + 45, "distance = h / tan θ", 16, INK, "middle", 600)
for x, m in ((262, "0.6 m: too near"), (884, "5 m: too far")): d.p([(x, gy - 24), (x, gy + 8)], GR, 2.4, False); d.t(x, gy - 32, m, 12.5, GR, "middle", 600)
d.t(490, 34, "The governor keeps the event only when the feet land between the two green marks", 15, INK, "middle", 600); d.t(490, 56, "Both limits are lines in config.txt", 13, MU, "middle")
d.save("range_method")

# ------------------------------------------------------------------ 4. firmware flow
d = S(1000, 700)
def B(x, y, w, h, t, l=(), **k): d.box(x, y, w, h, t, l, **k)
B(40, 30, 210, 88, "Power on", ["card, config, clock,", "six cameras, status light"]); B(330, 30, 230, 88, "Learn background", ["one frame per camera,", "again every 10 min"]); B(660, 30, 300, 88, "Wait", ["chip naps, cameras warm", "or all off in long-run mode"], fill=GR, stroke=GR, tc="#ffffff")
d.p([(250, 74), (330, 74)]); d.p([(560, 74), (660, 74)])
B(660, 178, 300, 76, "A motion sensor fires", ["pick the sector, check hours and limits"]); d.p([(810, 118), (810, 178)])
B(660, 314, 300, 88, "Expose all six", ["triggering pair first, then the other", "two pairs, lamps on per pair only"]); d.p([(810, 254), (810, 314)])
B(330, 314, 250, 88, "Range governor", ["what moved, how big, how far,", "how sharp"], fill="#fbf6ef", stroke=OR); d.p([(660, 358), (580, 358)])
B(40, 314, 210, 88, "Rejected", ["keep one frame marked R,", "log the reason"]); d.p([(330, 358), (250, 358)], RD); d.t(290, 348, "no", 14, RD, "middle", 600)
B(330, 470, 250, 88, "Record", ["read out both buses at once,", "3 sweeps, optional clip"], fill=GR, stroke=GR, tc="#ffffff"); d.p([(455, 402), (455, 470)], GR); d.t(470, 442, "yes", 14, GR, wt=600)
B(330, 610, 250, 62, "Write one log line"); d.p([(455, 558), (455, 610)]); d.p([(145, 402), (145, 641), (330, 641)]); d.p([(580, 641), (985, 641), (985, 74), (960, 74)])
d.t(784, 632, "back to waiting", 13, MU, "middle")
B(40, 150, 520, 92, "", ["A camera that does not answer is skipped. A missing card shows red.", "Any wait has a time limit; a hang restarts the chip after 30 s."], stroke=LINE, ls=13.5, align="start")
d.save("firmware_flow")

# ------------------------------------------------------------------ 5. one event on a time line (typical estimate)
d = S(1000, 330); x0, w = 170, 800; T = 9.0; X = lambda t: x0 + w * t / T
rows = [("Motion sensor", [(0, 2.3, BL)]), ("Lamps", [(.1, .32, OR), (.38, .60, OR), (.66, .88, OR), (3.9, 4.12, OR), (4.18, 4.4, OR), (4.46, 4.68, OR), (6.5, 6.72, OR), (6.78, 7.0, OR), (7.06, 7.28, OR)]), ("Shutters", [(.16, .32, RD), (.44, .60, RD), (.72, .88, RD), (3.96, 4.12, RD), (4.24, 4.4, RD), (4.52, 4.68, RD), (6.56, 6.72, RD), (6.84, 7.0, RD), (7.12, 7.28, RD)]), ("Governor", [(.9, 1.75, MU)]), ("Read-out to card", [(1.75, 3.85, GR), (4.7, 6.45, GR), (7.3, 9.0, GR)])]
for i, (n, b) in enumerate(rows):
    y = 46 + i * 44; d.t(x0 - 14, y + 17, n, 14, INK, "end", 600); d.raw(f'<rect x="{x0}" y="{y}" width="{w}" height="24" fill="{PALE}"/>'); [d.raw(f'<rect x="{X(a):.1f}" y="{y}" width="{max(2.5, X(b_)-X(a)):.1f}" height="24" rx="2" fill="{c}"/>') for a, b_, c in b]
for t in range(10): d.p([(X(t), 262), (X(t), 270)], MU, 1.2, False); d.t(X(t), 286, f"{t} s", 12.5, MU, "middle")
for a, b_, m in ((0, 3.85, "sweep 1: decide, then save"), (3.9, 6.45, "sweep 2"), (6.5, 9.0, "sweep 3")): d.p([(X(a) + 2, 306), (X(b_) - 2, 306)], INK, 1.4, True, both=True); d.t((X(a) + X(b_)) / 2, 324, m, 13, INK, "middle")
d.t(x0, 26, "All six directions are exposed in the first 0.9 s. Times are design estimates until test TC-14.", 13.5, MU)
d.save("event_timing")
print("diagrams written")
