"""General arrangement drawing with dimensions, over true-scale orthographic renders.   python drawing.py"""
import json, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.image import imread
H = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(H, "..", "images"); d = json.load(open(os.path.join(H, "..", "cad", "dims.json")))["dims"]; r = json.load(open(os.path.join(H, "..", "analysis", "results.json")))
plt.rcParams.update({"font.family": "Bahnschrift", "font.size": 8.5}); INK, OR, MU = "#24302a", "#c96f1e", "#6d7a72"
fig = plt.figure(figsize=(11, 8.5)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 660); ax.set_ylim(0, 510); ax.axis("off"); ax.set_aspect("equal")
ax.add_patch(plt.Rectangle((8, 8), 644, 494, fill=False, ec=INK, lw=1.2))
def view(n, cx, z0y, w, h, cz):                           # model z = 0 lands on y = z0y
    ax.imshow(imread(os.path.join(IMG, n + ".png")), extent=(cx - w / 2, cx + w / 2, z0y + cz - h / 2, z0y + cz + h / 2), interpolation="lanczos", zorder=1)
def hd(x1, x2, y, m, ext=None, c=INK):
    ax.annotate("", (x1, y), (x2, y), arrowprops=dict(arrowstyle="<|-|>", lw=.8, color=c, shrinkA=0, shrinkB=0, mutation_scale=7)); ax.text((x1 + x2) / 2, y + 2, m, ha="center", va="bottom", color=c)
    if ext is not None: [ax.plot([x, x], [ext, y + (2 if y > ext else -2)], color=c, lw=.5) for x in (x1, x2)]
def vd(x, y1, y2, m, ext=None, c=INK):
    ax.annotate("", (x, y1), (x, y2), arrowprops=dict(arrowstyle="<|-|>", lw=.8, color=c, shrinkA=0, shrinkB=0, mutation_scale=7)); ax.text(x - 2, (y1 + y2) / 2, m, ha="right", va="center", rotation=90, color=c)
    if ext is not None: [ax.plot([ext, x - 2], [y, y], color=c, lw=.5) for y in (y1, y2)]
def note(x, y, tx, ty, m, ha="left"): ax.annotate(m, (x, y), (tx, ty), ha=ha, va="center", color=INK, fontsize=8.2, arrowprops=dict(arrowstyle="-", lw=.6, color=MU, shrinkA=1, shrinkB=0)); ax.plot([x], [y], "o", ms=2.2, color=INK, zorder=5)
Z0 = 270; zt, zb = Z0 + d["Z_TOP"], Z0 + d["Z_BOT"]; A = 165; view("ortho_front", A, Z0, 200, 220, 49)
vd(50, zb, zt, f"{d['height_total']:.0f}", A - 74); vd(68, zb, Z0 + d["lens_A"] + d["Z_BOT"], f"{d['lens_A']:.0f}", A - 40); vd(84, zb, Z0 + d["lens_B"] + d["Z_BOT"], f"{d['lens_B']:.0f}", A - 40)
hd(A - d["dia_roof"] / 2, A + d["dia_roof"] / 2, zt + 14, f"Ø {d['dia_roof']:.0f}", zt); hd(A - d["dia_base"] / 2, A + d["dia_base"] / 2, zb - 15, f"Ø {d['dia_base']:.1f} body", zb + 4); hd(A - d["dia_eyes"] / 2, A + d["dia_eyes"] / 2, zb - 29, f"Ø {d['dia_eyes']:.1f} over the cord eyes", zb + 24)
vd(268, Z0 - 1.4, Z0 + d["tube_len"] - 1.4, f"tube {d['tube_len']:.1f}", A + 46); ax.text(A, zb - 46, "FRONT", ha="center", color=OR, fontsize=10, weight="bold")
B = 425; view("ortho_section", B, Z0, 200, 220, 49); ax.text(B, zb - 46, "SECTION, one quarter removed", ha="center", color=OR, fontsize=10, weight="bold")
note(B + 47, Z0 + 140, 535, Z0 + 150, "Rain hat with drip groove"); note(B + 43, Z0 + 127, 535, Z0 + 130, "6 motion sensors, own lens\nthrough the wall, silicone sealed"); note(B + 45, Z0 + 109, 535, Z0 + 107, "O-ring 82 x 3, squeezed 27 %"); note(B + 36, Z0 + 86, 535, Z0 + 88, "Upper tier: cameras 1, 3, 5\nand lamps 0, 2, 4"); note(B + 37, Z0 + 50, 535, Z0 + 63, "Lower tier: cameras 0, 2, 4\nand lamps 1, 3, 5"); note(B + 3, Z0 + 33, 535, Z0 + 41, "Post, 2 off, printed lying flat")
note(B + 30, Z0 + 10, 535, Z0 + 18, "Carrier board and ESP32-S3"); note(B + 58, Z0 - 11, 535, Z0 - 3, "Sponge gasket, twist latch 26°"); note(B + 26, Z0 - 27, 535, Z0 - 42, "Battery pack 80 x 82 x 24"); note(B + 6, Z0 - 8, 535, Z0 - 22, "microSD card on the ceiling\nof the service bay")
C = 118; view("ortho_top", C, 104, 200 * .72, 200 * .72, 0); ax.text(C, 22, "TOP (0.72 scale)", ha="center", color=OR, fontsize=10, weight="bold")
rows = [("", "min", "nominal", "max")] + [("Height, bottom to top", "-", f"{d['height_total']:.0f} mm", "200 mm limit"), ("Widest point (cord eyes)", "-", f"{d['dia_eyes']:.1f} mm", "155 mm limit"), ("Tube bore", "81.5 mm", "82.55 mm", "83.6 mm"), ("Anything inside the tube, radius", "-", "39.97 mm", f"{d['RB']:.2f} mm limit"), ("O-ring squeeze", "17 %", "26.7 %", "35 %"), ("Lens to tube wall", "1.4 mm", "1.9 mm", "2.4 mm"), ("Mass, ready to run", "-", f"{r['mass']['total']/1000:.2f} kg est.", "1.2 kg limit"), ("Plastic printed", "-", f"{d['print_vol']:.0f} cm³", "-")]
x = [228, 362, 412, 474]; [ax.text(x[j], 158 - 13.5 * i, c, va="center", weight="bold" if i == 0 else "normal", color=INK if i else MU) for i, q in enumerate(rows) for j, c in enumerate(q)]; [ax.plot([226, 548], [151.5 - 13.5 * i] * 2, color="#cfd8d2", lw=.6) for i in range(len(rows))]
ax.add_patch(plt.Rectangle((556, 14), 90, 74, fill=False, ec=INK, lw=.8)); [ax.text(561, 80 - 11.5 * i, m, va="center", fontsize=7.4, weight="bold" if i == 0 else "normal") for i, m in enumerate(("OpenCanopy v4", "General arrangement", "Dax Lennox", "Draft 1, 2026-12-22", "mm, not to scale", "Not yet built"))]
fig.savefig(os.path.join(IMG, "drawing_general_arrangement.png"), dpi=230); fig.savefig(os.path.join(H, "drawing_general_arrangement.pdf")); print("drawing ok")
