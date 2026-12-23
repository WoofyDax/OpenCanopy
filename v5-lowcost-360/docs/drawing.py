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
Z0 = 262; zt, zb = Z0 + d["height_head"], Z0 + d["Z_BOT"]; A = 165; view("ortho_front", A, Z0, 200, 220, 36)
vd(50, zb, zt, f"{d['height_total']:.0f}", A - 74); vd(68, zb, zb + d["lens_up"], f"{d['lens_up']:.0f}", A - 5); vd(84, zb, zb + d["pir_up"], f"{d['pir_up']:.0f}", A - 5)
hd(A - d["width_eave"] / 2, A + d["width_eave"] / 2, zt + 14, f"{d['width_eave']:.0f} hat, square", zt); hd(A - d["dia_base"] / 2, A + d["dia_base"] / 2, zb - 13, f"Ø {d['dia_base']:.1f} base", zb + 4); hd(A - d["dia_eyes"] / 2, A + d["dia_eyes"] / 2, zb - 27, f"Ø {d['dia_eyes']:.1f} over the cord eyes", zb + 24)
vd(268, Z0, zt, f"head {d['height_head']:.0f}", A + 52); ax.text(A, zb - 43, "FRONT", ha="center", color=OR, fontsize=10, weight="bold")
B = 425; view("ortho_section", B, Z0, 200, 220, 36); ax.text(B, zb - 43, "SECTION, one quarter removed", ha="center", color=OR, fontsize=10, weight="bold")
note(B + 5, Z0 + 113, 535, Z0 + 140, "Camera 5 and its lamp,\nlooking straight up"); note(B + 42, Z0 + 74, 535, Z0 + 114, "Infrared lamp behind its\nown pane, one per camera"); note(B + 47, Z0 + 76, 535, Z0 + 90, "9 motion sensors, own lens\nthrough the wall, silicone sealed"); note(B + 44, Z0 + 40, 535, Z0 + 66, "Pane 40.4 x 40.4 x 2.4 acrylic,\nglued flush over each camera"); note(B + 38, Z0 + 36, 535, Z0 + 44, "Camera in a printed cradle"); note(B + 23, Z0 + 26, 535, Z0 + 27, "Five camera boards on a tower")
note(B + 46, Z0 + 1, 535, Z0 + 9, "Sponge gasket, 4 hidden screws"); note(B + 60, Z0 - 13, 535, Z0 - 8, "Sponge gasket, twist latch 26°"); note(B + 6, Z0 - 8, 535, Z0 - 24, "microSD card on the ceiling\nof the service bay"); note(B + 30, Z0 - 30, 535, Z0 - 43, "Power bank up to 92 x 82 x 27")
C = 118; view("ortho_top", C, 100, 200 * .72, 200 * .72, 0); ax.text(C, 20, "TOP (0.72 scale)", ha="center", color=OR, fontsize=10, weight="bold")
rows = [("", "min", "nominal", "max")] + [("Height, bottom to top", "-", f"{d['height_total']:.0f} mm", "180 mm limit"), ("Head, square", "-", "92 x 92 mm", "102 mm at the hat"), ("Widest point (cord eyes)", "-", f"{d['dia_eyes']:.1f} mm", "155 mm limit"), ("Lens to pane", "0.3 mm", "0.8 mm", "1.3 mm"), ("Sponge squeeze", "25 %", "40 %", "50 %"), ("Loaded tower through the rim", "-", "74.2 mm", "78.0 mm opening"), ("Mass, ready to run", "-", f"{r['mass']['total']/1000:.2f} kg est.", "1.0 kg limit"), ("Plastic printed", "-", f"{d['print_vol']:.0f} cm³", "-")]
x = [228, 366, 416, 478]; [ax.text(x[j], 152 - 13.5 * i, c, va="center", weight="bold" if i == 0 else "normal", color=INK if i else MU) for i, q in enumerate(rows) for j, c in enumerate(q)]; [ax.plot([226, 550], [145.5 - 13.5 * i] * 2, color="#cfd8d2", lw=.6) for i in range(len(rows))]
ax.add_patch(plt.Rectangle((556, 14), 90, 74, fill=False, ec=INK, lw=.8)); [ax.text(561, 80 - 11.5 * i, m, va="center", fontsize=7.4, weight="bold" if i == 0 else "normal") for i, m in enumerate(("OpenCanopy v5", "General arrangement", "Dax Lennox", "Draft 1, 2026-12-23", "mm, not to scale", "Not yet built"))]
fig.savefig(os.path.join(IMG, "drawing_general_arrangement.png"), dpi=230); fig.savefig(os.path.join(H, "drawing_general_arrangement.pdf")); print("drawing ok")
