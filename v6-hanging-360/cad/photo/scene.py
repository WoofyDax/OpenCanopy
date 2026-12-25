"""Photo-like renderings of the CAD model, hanging in a real forest light.
    blender -b --factory-startup -P scene.py -- ASSETS still NAME [NAME ...]     |     ... -- ASSETS film wide|tall FIRST LAST STEP OUT_FOLDER
ASSETS holds comp/ (KiCad part models), art/ (board_art.py) and hdri/; see fetch_assets.py.  Shapes come from ../model_parts and ../dims.json, so the picture always matches the CAD."""
import bpy, json, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "wiring")]
import mats as MT, shapes as SH
from shapes import *
import stripboard
A = sys.argv[sys.argv.index("--") + 1:]; AST, MODE = A[0], A[1]; SRC = os.path.join(HERE, "..", "model_parts"); OUT = os.path.join(HERE, "..", "..", "images"); DIM = json.load(open(os.path.join(HERE, "..", "dims.json"))); ART = os.path.join(AST, "art"); SH.COMP = os.path.join(AST, "comp"); FAST = float(os.environ.get("OC_FAST", 1))
UP = DIM["lens_z"] - 146.                                          # how much taller than the first drawing
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; R = random.Random(11); h = MT.rgb
# ------------------------------------------------------------------ materials
M = MATS
M.update(body=MT.printed("body", h("#38502f"), .54), door=MT.printed("door", h("#354b2d"), .52), frame=MT.printed("frame", h("#d9701c"), .48, amp=.18), drum=MT.printed("drum", h("#0e0e0e"), .64, amp=.30, spec=.25), bezel=MT.printed("bezel", h("#1a1b1b"), .58),
    tube=MT.acrylic("tube"), glass=MT.acrylic("pane", dust=.03), steel=MT.metal("steel", (.60, .60, .60), .26), usbsteel=MT.metal("usbsteel", (.72, .72, .71), .20, .03), cansteel=MT.metal("cansteel", (.62, .60, .55), .32, .08), tin=MT.metal("tin", (.74, .74, .72), .30, .12), solder=MT.metal("solder", (.70, .70, .69), .22, .10), gold=MT.metal("gold", (.88, .62, .27), .28), copper=MT.metal("copper", (.80, .38, .20), .30),
    epoxy=MT.plastic("epoxy", h("#17181a"), .46, .25), maskblack=MT.plastic("maskblack", h("#0f1012"), .34, .05, coat=.3), blackgloss=MT.plastic("blackgloss", h("#121314"), .28), dupont=MT.plastic("dupont", h("#161718"), .38, .20, bevel=.00012), black=MT.plastic("black", h("#151617"), .42, .2, bevel=.0003), ivory=MT.plastic("ivory", h("#d9d2bd"), .42), white=MT.plastic("white", h("#dedcd4"), .38), mark=MT.plastic("mark", h("#5a5a58"), .6), ceramic=MT.plastic("ceramic", h("#a58868"), .38),
    resistor=MT.plastic("resistor", h("#cbb083"), .36), brown=MT.plastic("brown", h("#5a2c14"), .4), bandblack=MT.plastic("bandblack", h("#101010"), .4), orange=MT.plastic("orange", h("#cf5a14"), .4), sleeve=MT.plastic("sleeve", h("#16202c"), .30, .06), tantal=MT.plastic("tantal", h("#d39a34"), .40), tantband=MT.plastic("tantband", h("#96612a"), .42), red=MT.plastic("red", h("#8c1f16"), .4), fuse=MT.plastic("fuse", h("#d8a21d"), .34, .08), fr4=MT.plastic("fr4", h("#6d6a48"), .62, .2), paper=MT.stripboard("paper"),
    foam=MT.plastic("foam", h("#191a1a"), .92, .9, scale=1500.), rubber=MT.plastic("rubber", h("#7e8583"), .62, .5, scale=1800.), ledgreen=MT.plastic("ledgreen", h("#2f6b3a"), .4), ledclear=MT.glass("ledclear", 1.45, (1, .97, .85), .15), silicone=MT.glass("silicone", 1.42, (1, 1, 1), .02), bead=MT.plastic("bead", h("#c9cbc4"), .30, .05, Subsurface_Weight=.6, Subsurface_Radius=(1, 1, 1), Subsurface_Scale=.002), water=MT.glass("water", 1.33),
    lensblack=MT.plastic("lensblack", h("#101111"), .40, .16, bevel=.00008), lensfront=MT.glass("lensfront", 1.52, film=235.), lensmid=MT.glass("lensmid", 1.60, film=330.), lensback=MT.glass("lensback", 1.60, (1, .86, .92), film=420.), hdpe=MT.hdpe("hdpe"), led=MT.lamp("led", (1., .035, .012)), pack=MT.plastic("pack", h("#232427"), .50, .35, bevel=.0014, scale=2600.), cordA=MT.cloth("cordA", h("#4b5231"), clip="below"), cordB=MT.cloth("cordB", h("#16170f"), clip="below"))
for n, c in dict(w_red="#a3170f", w_black="#111213", w_yellow="#d9a90f", w_green="#177a35", w_blue="#164fa5", w_purple="#5c2b86", w_white="#d5d5d0", w_orange="#d1600f").items(): M[n] = MT.wire(n, h(c))
for n in ("esp_front", "esp_back", "can", "lamp_front", "lamp_back", "rtc", "tilt", "sd", "buck", "bank", "flex"): M[n] = MT.art(n, ART, coat={"bank": 0., "can": 0., "flex": .5}.get(n, .35))
# ------------------------------------------------------------------ printed parts, tube and the other plain shapes straight from the CAD
O, GRP = {}, {}
RULE = [("scr_side", "steel", "rack"), ("scr_five", "steel", "top"), ("scr_", "steel", "base"), ("p_1", "body", "base"), ("p_2", "door", "door"), ("p_3", "frame", "rack"), ("p_4", "drum", "drum"), ("p_5", "body", "top"), ("p_6_lens_plate_4", "bezel", "top"), ("p_6", "bezel", "base"), ("tube", "tube", "tube"), ("pane_4", "glass", "top"), ("pane_5", "glass", "base"), ("lamp_pane_4", "glass", "top"), ("lamp_pane_5", "glass", "base"), ("pack", "pack", "pack"), ("usb", "black", "pack"), ("sd_card", "black", "card"), ("gasket", "rubber", "gasket"), ("foam", "foam", "drum")]
def reg(o, g, name=None): O[name or o.name] = o; GRP.setdefault(g, []).append(name or o.name); return o
for f in sorted(os.listdir(SRC)):
    n = f[:-4]; b = n.replace("cut__", ""); r = next((q for q in RULE if b.startswith(q[0])), None)
    if not f.endswith(".stl") or r is None or b.startswith("pir"): continue
    bpy.ops.wm.stl_import(filepath=os.path.join(SRC, f), global_scale=S); o = bpy.context.selected_objects[0]; o.name = n; o.data.materials.clear(); o.data.materials.append(M[r[1]]); bpy.context.view_layer.objects.active = o; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(24)); reg(o, r[2], n)
# ------------------------------------------------------------------ boards, cameras, lamps, sensors
def many(name, meshes, T, g): e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); q = Matrix(T.tolist()); q.translation *= S; e.matrix_world = q; reg(e, g); [obj(f"{name}_{i}", me, e) for i, me in enumerate(meshes)]; return e
esp = esp_board(); cam_me = camera_module(); lampm = lamp_module(); dome = pir_dome(); SIDE = lambda k: "drum" if k < 4 else "top" if k == 4 else "base"
BM = [np.array(DIM["board_matrix"][k], float) for k in range(6)]
for k in range(6):
    X = BM[k]; c = X[3] + X[1]*-3.25; many(f"board_{k}", esp, frame(c, X[0], X[1], X[2]), "rack" if k < 4 else SIDE(k)); ax = np.array(DIM["axes"][k], float); L = np.array(DIM["lens"][k]) - ax[2]*.55; many(f"cam_{k}", [cam_me], frame(L, *ax), SIDE(k))
    ps, nn = np.array(DIM["lamps"][k][0])*1000 + [0, 0, DIM["lens_z"]], np.array(DIM["lamps"][k][1], float); hx = np.cross((0, 0, 1), nn) if k < 4 else np.array([-1., 0, 0]); e = many(f"lamp_{k}", lampm, frame(ps - nn*5.7, hx, np.cross(nn, hx), nn), SIDE(k)); e.children[0].location = Vector((4.0*S, 0, -1.6*S))
    a = X[3] + X[1]*(22 - 25.2) + X[2]*2.75; up, fw = ax[1], ax[2]; pts = [L - fw*9.9 - up*3.8, L - fw*10.2 - up*8, L - fw*12.6 - up*12, a + X[1]*11 + X[2]*1.5, a + X[1]*3.0 + X[2]*.15, a]; P = smooth_path(pts, .8); q = np.linspace(0, 1, len(P))[:, None]; side = ax[0]*(1 - q) + X[0]*q*(1 if ax[0]@X[0] >= 0 else -1); dl = np.linalg.norm(P - P[-1], axis=1); w = np.where(dl < 4.5, 12.2, 6.)
    reg(obj(f"flex_{k}", strip(P, side, w, .16, "flex", f"flex_{k}")), "loose" if k < 4 else SIDE(k))
pcbs = lambda n, w_, h_, holes, m, sd="fr4": pcb(n, w_, h_, 1.6, m, m, holes, sd)
for i in range(8): a = math.radians(90*(i//2) + 22.5*(1 if i % 2 == 0 else -1)); d = np.array([math.cos(a), math.sin(a), 0]); reg(obj(f"pir_{i}", dome, T=frame(d*56.2 + [0, 0, 206.5 + UP], np.cross((0, 0, 1), d), (0, 0, 1), d)), "top")
reg(obj("pir_8", dome, T=frame((0, 31, 217.5 + UP), (1, 0, 0), (0, 1, 0), (0, 0, 1))), "top"); reg(obj("pir_9", dome, T=frame((38, 7, 0), (1, 0, 0), (0, -1, 0), (0, 0, -1))), "base")
# ------------------------------------------------------------------ the two pieces of stripboard with their real parts
def stripplate(name, rows, cols):                                  # every hole is a real hole
    g = Geo(); a = np.linspace(0, 2*math.pi, 16, endpoint=False) + math.pi/16; c = np.stack([np.cos(a), np.sin(a)], 1); sq = c/np.max(abs(c), 1)[:, None]*1.27; ho = c*.5
    V = np.vstack([q for z in (0, -1.6) for q in (np.c_[sq, np.full(16, z)], np.c_[ho, np.full(16, z)])]); j = np.arange(16); k = (j + 1) % 16
    F = np.vstack([np.stack(q, 1) for q in ([j, k, 16 + k], [j, 16 + k, 16 + j], [32 + j, 48 + k, 32 + k], [32 + j, 48 + j, 48 + k], [16 + j, 16 + k, 48 + k], [16 + j, 48 + k, 48 + j])])
    pos = [((r - (rows - 1)/2)*2.54, (q - (cols - 1)/2)*2.54, 0) for r in range(rows) for q in range(cols)]; g.add(np.vstack([V + p for p in pos]), np.vstack([F + i*len(V) for i in range(len(pos))]), "paper"); w, l = rows*1.27, cols*1.27
    for x0, y0, x1, y1 in ((-w, -l, w, -l), (w, -l, w, l), (w, l, -w, l), (-w, l, -w, -l)): g.add([(x0, y0, 0), (x1, y1, 0), (x1, y1, -1.6), (x0, y0, -1.6)], [(0, 2, 1), (0, 3, 2)], "paper")
    for r in range(rows): [g.box(((r - (rows - 1)/2)*2.54 + v*.86, 0, -1.63), (.30, 2*l, .05), "copper", 0) for v in (-1, 1)]
    return g
def axial(g, p0, p1, standing=False):                              # carbon film resistor, 10k: brown black orange gold
    p0, p1 = np.array([*p0, 0.]), np.array([*p1, 0.]); d = (p1 - p0)/np.linalg.norm(p1 - p0); prof = [(1e-4, -3.15), (.7, -3.15), (1.05, -2.95), (1.2, -2.6), (1.2, -2.0), (1.02, -1.65), (1.02, 1.65), (1.2, 2.0), (1.2, 2.6), (1.05, 2.95), (.7, 3.15), (1e-4, 3.15)]
    if standing: c, z = p0 + [0, 0, 4.4], np.array([0, 0, 1.]); g.tube([p0 - [0, 0, 1.5], p0 + [0, 0, 1.4]], .27, "tin"); g.tube([c + z*3.1, c + z*4.4, c + z*5.0 + d*.9, (p1 + c)/2*[1, 1, 0] + [0, 0, 9.3], p1 + [0, 0, 8.2] - d*.2, p1 + [0, 0, 5], p1 - [0, 0, 1.5]], .27, "tin")
    else:
        c, z = (p0 + p1)/2 + [0, 0, 1.35], d
        for s in (-1, 1): q = p1 if s > 0 else p0; g.tube([c + z*s*3.1, c + z*s*(np.linalg.norm(p1 - p0)/2 - 1.2), q + [0, 0, 1.0] - d*s*.25, q - [0, 0, 1.5]], .27, "tin")
    x = np.cross(z, d if standing else (0, 0, 1.)); x /= np.linalg.norm(x); T = frame(c, x, np.cross(z, x), z); g.lathe(prof, "resistor", T, 32)
    for q, m, rr in ((-2.3, "brown", 1.215), (-1.0, "bandblack", 1.035), (0, "orange", 1.035), (2.3, "gold", 1.215)): g.lathe([(rr, q - .28), (rr, q + .28)], m, T, 32)
PLUGS = {}
def housing(g, x, y, z0, name): g.box((x, y, z0 + 1.25), (2.5, 2.5, 2.5), "epoxy", .25); g.box((x, y, z0 + 2.6 + 7), (2.48, 2.48, 14.0), "dupont", .16); g.box((x + 1.225, y, z0 + 12.6), (.06, 1.0, 2.6), "epoxy", 0); PLUGS[name] = (x, y, z0 + 16.4)
def link(g, a, b, col): a, b = np.array(a), np.array(b); d = b - a; g.tube([(*a, -1.5), (*a, .5), (*(a + d*.08), 1.05), (*(a + d*.5 + [R.uniform(-.4, .4), R.uniform(-.3, .3)]), 1.1), (*(b - d*.08), 1.05), (*b, .5), (*b, -1.5)], .52, col, n=8)
LINK = {"#d2452d": "w_red", "#333": "w_black", "#d9a21b": "w_yellow", "#2f6b4f": "w_green", "#3b6fb6": "w_blue", "#c96f1e": "w_orange", "#444": "w_black"}
def module(p, q, g, ex):                                           # a small bought board on its pin strip
    [g.box((*xy, 1.25), (2.5, 2.5, 2.5), "epoxy", .25) for xy in q]; mx, my = np.mean(q, 0); e = Geo()
    if p["ref"] == "U1":
        T = frame((mx, my - 6.9, 2.5), (-1, 0, 0), (0, -1, 0), (0, 0, 1)); ex.append((pcbs("buck", 10.2, 16.5, [(-3.81 + 2.54*i, -6.9, .5) for i in range(4)] + [(-2.9, 6.1, 1.25)], "buck"), T)); e.box((1.2, -1.2, 2.7), (4.2, 4.2, 2.1), "steel", .35); e.box((-2.3, -1.6, 2.0), (2, 2, .8), "epoxy", .05); [e.solder(-3.81 + 2.54*i, -6.9, 1.6) for i in range(4)]
        for n_, x, y, r in (("c0805", 3.4, 3.2, 90), ("c0805", 1.0, 3.2, 90), ("c0603", -1.4, 2.6, 90), ("r0603", 3.6, 6.0, 0), ("led0603", -.2, 6.4, 0), ("r0402", -3.6, .8, 0), ("r0402", -3.6, 2.2, 0)): e.comp(n_, (x, y, 1.6), r)
    if p["ref"] == "U2":
        T = frame((mx, my + 5.3, 9.0), (1, 0, 0), (0, 1, 0), (0, 0, 1)); [g.box((*xy, 5.6), (2.5, 2.5, 6.4), "epoxy", .2) for xy in q]; ex.append((pcbs("rtc", 14, 13.5, [(-5.08 + 2.54*i, -5.3, .5) for i in range(5)], "rtc"), T)); e.comp("so16w", (0, 1.0, 1.6), 90); e.cyl((0, 1.6, -2.4), 5.0, 2.2, "steel", 2, 48, .3); [e.solder(-5.08 + 2.54*i, -5.3, 1.6) for i in range(5)]
    if p["ref"] == "U3":
        T = frame((mx, my - 6.0, 2.5), (1, 0, 0), (0, 1, 0), (0, 0, 1)); ex.append((pcbs("tilt", 20.5, 15, [(-8.89 + 2.54*i, 6.0, .5) for i in range(8)] + [(v*8.2, -5.4, 1.5) for v in (-1, 1)], "tilt"), T)); e.comp("lga14", (0, -1.45, 1.6), 90); [e.solder(-8.89 + 2.54*i, 6.0, 1.6) for i in range(8)]
        for n_, x, y in (("c0603", -5.2, -3.0), ("c0603", 5.2, -3.0), ("sot23", 5.4, .2), ("r0603", -5.2, 0), ("r0603", -5.2, 1.6)): e.comp(n_, (x, y, 1.6), 0)
    ex.append((e.make(p["ref"]), T))
def populate(b, tag):
    g = stripplate(tag, b.rows, b.cols); w = lambda r, c: ((r - (b.rows - 1)/2)*2.54, (c - (b.cols - 1)/2)*2.54); ex = []; [g.solder(*w(*q), -1.62, 1.0, .85, up=-1) for q in b.pins]; [link(g, w(*a), w(*z), LINK.get(col, "w_black")) for a, z, col in b.wires]
    for p in b.parts:
        q = [w(r, c) for _, _, r, c in p["pins"]]; k = p["kind"]
        if k == "plug": [housing(g, *xy, 0, f"{tag}.{p['ref']}.{i}") for i, xy in enumerate(q)]
        elif k == "res": axial(g, q[0], q[-1], abs(q[0][0] - q[-1][0]) + abs(q[0][1] - q[-1][1]) < 6)
        elif k == "fet": g.comp("to220", (*q[0], 4.2), 0 if q[2][0] > q[0][0] else 180, over={0: "epoxy", 1: "steel"})
        elif k == "lead":
            for i, xy in enumerate(q): g.solder(*xy, .02, .9, .9); PLUGS[f"{tag}.{p['ref']}.{i}"] = (*xy, .8)
        elif k == "fuse": m = (np.array(q[0]) + q[1])/2; g.cyl((m[0] - 1.1, m[1], 5.2), 3.5, 2.2, "fuse", 0, 40, .7); [g.tube([(m[0], y, 3), (m[0], y, -1.5)], .3, "tin") for _, y in q]
        elif k == "cap":
            x0 = w(2.05, 0)[0]; y0 = q[0][1]; g.cyl((x0, y0, 4.15), 4.0, 11.2, "sleeve", 0, 56, .5); g.cyl((x0 + 11.1, y0, 4.15), 3.5, .14, "tin", 0, 40); co, si = math.cos(-.72), math.sin(-.72); g.box((x0 + 5.6, y0 + 2.62, 4.15 + 3.0), (10.4, 1.5, .06), "mark", 0, np.array([[1, 0, 0], [0, co, -si], [0, si, co]]))
            for xy, dy in zip(q, (1.7, -1.7)): g.tube([(x0 + .5, y0 + dy, 4.15), (xy[0] + .4, y0 + dy*.6, 3.6), (*xy, 1.6), (*xy, -1.5)], .3, "tin")
        elif k == "module": module(p, q, g, ex)
    return g.make(tag), ex
FH = frame((0, 11.0, 71.5), (1, 0, 0), (0, 0, -1), (0, 1, 0)); FC = frame((28.6, 16.87, 59.21), (0, 1, 0), (0, 0, 1), (1, 0, 0)); at = lambda F_, p: F_[:3, :3]@np.array(p, float) + F_[:3, 3]
for tag, bd, F_ in (("hub", stripboard.hub(), FH), ("clk", stripboard.clock(), FC)): me, ex = populate(bd, tag); reg(obj(tag, me, T=F_), "base"); [reg(obj(f"{tag}_x{i}", m, T=F_@T), "base") for i, (m, T) in enumerate(ex)]
SDF = frame((16.8, 1.0, 22.1), (-1, 0, 0), (0, 0, -1), (0, -1, 0)); g = Geo(); g.comp("msd", (0, 4.4, 1.6), 180, over={0: "cansteel", 1: "epoxy", 2: "gold"}); [g.solder(-8.89 + 2.54*i, -11, 1.6) for i in range(8)]
reg(obj("sd_pcb", pcbs("sd", 22.8, 25.4, [(-8.89 + 2.54*i, -11, .5) for i in range(8)] + [(v*8.9, 10.2, 1.25) for v in (-1, 1)], "sd"), T=SDF), "base"); reg(obj("sd_parts", g.make("sd_parts"), T=SDF), "base")
# ------------------------------------------------------------------ wires
W6 = ("w_red", "w_black", "w_yellow", "w_green", "w_blue", "w_purple"); HOLE = [(-1, 19), (1, 19), (1, 16), (1, 4), (1, 5), (1, 15)]; loose = Geo(); basew = Geo(); lampw = Geo(); jit = lambda p, a=.5: [p[0] + R.uniform(-a, a), p[1] + R.uniform(-a, a), p[2] + R.uniform(-a, a)]
for k in range(6):
    X = BM[k]; P_ = lambda x, y, z: X[3] + X[0]*x + X[1]*y + X[2]*z
    for i in range(6):
        e = at(FH, PLUGS[f"hub.P{k + 1}.{i}"]); s, n_ = HOLE[i]; ho = (s*12.7, 22 - 1.12 - 2.54*n_); a = P_(*ho, .4); b = P_(*ho, -3.0); hx, hz = e[0], e[2]
        if k == 5: pts = [a, b, P_(ho[0]*.8 + 5, ho[1]*.6, -5.5 - .4*i), jit((-25.5, 22, hz - 6 + i)), jit((hx - 3, 35, hz - 2)), (hx, 33.0, hz - .2), (hx, 28.4, hz), e]
        else: pts = [a, b, P_(ho[0]*.55, ho[1]*.5 - 6, -7.5), jit((hx*.42 + (3 if k == 0 else -3 if k == 2 else 0), 5.5 + 1.1*k + .4*i, 121 + UP + 2*k), .4), jit((hx*.80, 23 + k*.9, 104 + UP/2), .6), jit((hx*.98, 34.0 + .5*k, hz + 9), .5), (hx, 32.6, hz + 2.2), (hx, 28.6, hz), e]
        loose.tube(pts, .64, W6[i], n=12)
    l0, l2 = at(FH, PLUGS[f"hub.L{k + 1}.0"]), at(FH, PLUGS[f"hub.L{k + 1}.2"]); an = math.radians(90*k); ca, sa = math.cos(an), math.sin(an); Q = lambda r_, t, z: np.array((r_*ca - t*sa, r_*sa + t*ca, z))
    for i, (m, e) in enumerate((("w_black", l0), ("w_red", l2))):
        sg = 2*i - 1
        if k < 4: start = [Q(37.8, 15.6, 173.6 + UP + sg*7.6), Q(36.6, 13, 173.6 + UP + sg*5), Q(33.5, 10, 166 + UP), Q(33, 9 + i*1.8, 150 + UP), Q(31.5, 11 + i*1.8, 128 + UP), jit((e[0]*.75, 18 + i, 116 + UP), .8)]; dz = 9
        elif k == 4: start = [(-1.5, 6 - 12*i, 200 + UP), jit((e[0]*.5 + 6, 12, 150 + UP)), jit((e[0]*.9, 26, 112 + UP))]; dz = 7
        else: start = [(-1.0, 24 + 7*i, 13), jit((-8 + i*2, 34, 18), .4)]; dz = -7
        (lampw if k < 4 else loose).tube([*start, jit((e[0]*1.03, 35.8, e[2] + dz), .5), (e[0], 33, e[2] + dz*.25), (e[0], 28.6, e[2]), e], .62, m, n=12)
for i, m in enumerate(("w_red", "w_black")): e = at(FH, PLUGS[f"hub.J1.{i}"]); loose.tube([(-21.4 + 1.8*i, -4, 104), (-21.4 + 1.8*i, 1, 104.2), (e[0] - .6, 6, 109), (e[0], 9.5, 114.6), (e[0], 13.6, 114.4), (e[0], 13.4, e[2] + 1), (e[0], 11.2, e[2])], .85, m)
C8 = ("w_red", "w_orange", "w_yellow", "w_green", "w_black", "w_blue", "w_purple", "w_white"); H6 = [(-1, 0), (1, 18), (1, 17), None, (1, 19), (1, 7), (1, 6), (1, 8)]
for i in range(8):
    if H6[i] is None: continue
    s, n_ = H6[i]; X = BM[5]; a = X[3] + X[0]*s*12.7 + X[1]*(22 - 1.12 - 2.54*n_); e = at(FC, PLUGS[f"clk.P7.{i}"]); loose.tube([a + X[2]*.4, a - X[2]*3, jit((-20, 20 + i*.5, 22 + 1.2*i), .3), jit((2, 38.2 - .3*i, 21 + 1.1*i), .3), jit((28, 33 - .4*i, 27 + 1.2*i), .3), (e[0] + 3.4, e[1] + 1.4, e[2] - 1.2), (e[0] + 1.6, e[1], e[2]), e], .62, C8[i], n=12)
for i in range(6): e = at(FC, PLUGS[f"clk.J2.{i}"]); basew.tube([e, e + [2.4, 0, 0], jit((34.5, 9 - i*.6, 46 - i), .3), jit((31.5, 4.6, 39), .3), (25.5 - 2.54*i, 3.4, 35.6), (25.69 - 2.54*i, 1.6, 33.1)], .6, C8[i], n=12)
reg(obj("wires", loose.make("wires")), "loose"); reg(obj("lampwires", lampw.make("lampwires")), "loose"); reg(obj("sdwires", basew.make("sdwires")), "base")
# ------------------------------------------------------------------ screws, seal beads, printing on the power banks
g = Geo(); I3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
for s in (1, -1): F_ = frame((s*28.0, -.3, 0), *I3); z = 115.8 + UP; g.lathe(crease([(1.45, z), (1.45, z + 2.6), (1.7, z + 3.0), (2.75, z + 3.0), (2.9, z + 2.8), (2.9, z), (1e-4, z)]), "steel", F_, 40); g.lathe([(1.45, z + 1.2), (1e-4, z + 1.2)], "epoxy", F_, 6)
reg(obj("rack_screws", g.make("rack_screws")), "rack"); g = Geo(); SCW = (0, -39.6); n = 144; a = np.linspace(0, 2*math.pi, n, endpoint=False); kn = 6.0 + .22*np.sign(np.sin(a*36))*abs(np.sin(a*36))**.4
V = np.vstack([np.stack([np.cos(a)*(kn if 0 < i < 3 else 6.0)*f, np.sin(a)*(kn if 0 < i < 3 else 6.0)*f, np.full(n, z)], 1) for i, (f, z) in enumerate([(.90, -7.5), (1., -7.2), (1., -4.6), (.92, -4.3)])] + [[[0, 0, -7.5], [0, 0, -4.3]]]); F = []
for i in range(3):
    for j in range(n): q = (j + 1) % n; F += [(i*n + j, i*n + n + q, i*n + q), (i*n + j, i*n + n + j, i*n + n + q)]
F += [(4*n, j, (j + 1) % n) for j in range(n)] + [(4*n + 1, 3*n + (j + 1) % n, 3*n + j) for j in range(n)]; g.add(V + [*SCW, 0], np.array(F)[:, ::-1], "steel"); g.cyl((*SCW, -4.4), 3.2, 4.3, "steel", 2, 48, .3); g.cyl((*SCW, -.2), 1.5, 15, "steel", 2, 28); me = g.make("thumbscrew"); sharp(me, 32); reg(obj("thumbscrew", me), "screw")
for z, sg, gr in ((21.0, 1, "base"), (187.0 + UP, -1, "top")):
    g = Geo(); m = 220; a = np.linspace(0, 2*math.pi, m, endpoint=False); wv = .55 + .10*np.sin(a*7 + z) + .08*np.sin(a*17 + 2) + .05*np.sin(a*31); V, F = [], []
    for u in np.linspace(0, math.pi/2, 8): rr = 50.02 + 1.5*wv*(1 - math.sin(u)); zz = z + sg*(1.7*wv*(1 - math.cos(u))) - sg*.05; V.append(np.stack([rr*np.cos(a), rr*np.sin(a), zz], 1))
    for i in range(7):
        for j in range(m): q = (j + 1) % m; F += [(i*m + j, i*m + q, i*m + m + q), (i*m + j, i*m + m + q, i*m + m + j)]
    g.add(np.vstack(V), np.array(F) if sg > 0 else np.array(F)[:, ::-1], "bead"); reg(obj(f"bead_{gr}", g.make(f"bead_{gr}")), gr)
zp = 110.6 + UP - .6 - 96 + 48; ym = -17.15; bk = card("bank", 62, 95, "bank"); reg(obj("label_0", bk, T=frame((0, ym - 13.03, zp), (1, 0, 0), (0, 0, 1), (0, -1, 0))), "pack"); reg(obj("label_1", bk, T=frame((0, ym + 12.93, zp), (-1, 0, 0), (0, 0, 1), (0, 1, 0))), "pack"); g = Geo()
for y in (ym - 6.6, ym + 6.5): z = zp - 48; g.box((-17, y, z - .02), (13.2, 5.6, .3), "steel", .1); g.box((-17, y, z - .12), (12.2, 4.6, .3), "epoxy", .05); g.box((3, y, z - .02), (9.2, 3.4, .3), "steel", .14); g.box((3, y, z - .12), (8.4, 2.6, .3), "epoxy", .1); [g.cyl((14 + 3*i, y, z - .08), .55, .2, "white", 2, 20) for i in range(4)]
reg(obj("ports", g.make("ports")), "pack"); g = Geo(); [g.tube([(-20 - 2.2*i, ym - 6.7, 18.0), (-27.2 - 1.2*i, ym - 6.7, 14.5), (-29.5, ym - 5 + 2*i, 24), (-29.9, ym - 3 + 2*i, 60)], .85, m) for i, m in enumerate(("w_red", "w_black"))]; reg(obj("packlead", g.make("packlead")), "loose")
# ------------------------------------------------------------------ cords, knots, and rain left on the camera
ZK = 217.5 + UP + 250.
for i, a in enumerate((45, 135, 225, 315)):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); x, y = 61*c, 61*s; kn = overhand((x, y, -4.4)); path = [(x + 1.4*c, y + 1.4*s, -13), (x + .8, y, -9.4), *kn[1:-1:2], (x, y, -1.2), (x, y, 6), (x + .15, y, 60), (x - .1, y + .1, 130), (x, y, 205 + UP), (x - .3*c, y - .3*s, 217 + UP), (x*.965, y*.965, 226 + UP), (x*.55, y*.55, ZK - 100), (x*.10, y*.10, ZK - 12), (c*1.3, s*1.3, ZK), (c*1.2, s*1.2, ZK + 24)]
    reg(obj(f"cord_{i}", braid(path, 1.18).make(f"cord_{i}")), "cord")
co = [(3.5*math.cos(t), 3.5*math.sin(t), ZK - 7 + t*.36) for t in np.linspace(0, 2*math.pi*7, 100)]; reg(obj("knot", braid(co, 1.1).make("knot")), "cord"); reg(obj("rope", braid([(0, 0, ZK + 12), (0, 0, ZK + 60), (1, 0, ZK + 300), (0, 2, ZK + 900)], 2.3, pitch=16., step=1.2).make("rope")), "cord")
def drops(name, n, where, grp):                                    # water beads: flattened, slightly irregular caps lying on a surface
    g = Geo()
    for _ in range(n):
        p, nn = where(); r_ = min(1.7, .22 + R.expovariate(1/.38)); u = np.cross(nn, (.3, .5, .81)); u /= np.linalg.norm(u); hh = R.uniform(.42, .60)*r_; V, F = lathe_mesh([(r_*math.cos(t)**.9 + 1e-4, hh*math.sin(t)) for t in np.linspace(0, math.pi/2, 7)], 18); V[:, 0] *= R.uniform(.85, 1.2); g.add(V, F, "water", frame(p, u, np.cross(nn, u), nn))
    reg(obj(name, g.make(name)), grp)
def on_tube(): a, z = R.uniform(0, 2*math.pi), 22 + (164 + UP)*R.random()**1.2; d = np.array([math.cos(a), math.sin(a), 0]); return d*50.01 + [0, 0, z], d
def on_top():
    while True:
        a, r_ = R.uniform(0, 2*math.pi), 57*math.sqrt(R.random()); x, y = r_*math.cos(a), r_*math.sin(a)
        if (-31.5 < x < .5 and abs(y) < 16) or (3 < x < 32.5 and abs(y) < 15) or math.hypot(x, y - 31) < 8: continue
        return np.array([x, y, 217.5 + UP]), np.array([0, 0, 1.])
def on_side(): a = R.uniform(0, 2*math.pi); d = np.array([math.cos(a), math.sin(a), 0]); return d*59.0 + [0, 0, R.uniform(213, 215.6) + UP], d
drops("rain_tube", 230, on_tube, "tube"); drops("rain_top", 420, on_top, "top"); drops("rain_side", 90, on_side, "top")
# ------------------------------------------------------------------ light, camera, renderer
cd = bpy.data.cameras.new("cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 20.25; cd.lens = 85; cd.clip_start = .02; cd.clip_end = 100; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; aim = lambda o, t: setattr(o, "rotation_euler", (Vector(t) - o.location).to_track_quat("-Z", "Y").to_euler())
def area(e, size, col): l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.visible_camera = False; return o
STRIP = area(1, .16, (1, .98, .93)); STRIP.data.shape = "RECTANGLE"; STRIP.data.size_y = 1.1
def soften(l):                                                     # fades towards its edges, so its reflection in the tube has no hard outline
    l.use_nodes = True; t = l.node_tree; em = next(q for q in t.nodes if q.type == "EMISSION"); g = t.nodes.new("ShaderNodeNewGeometry"); sp = t.nodes.new("ShaderNodeSeparateXYZ"); t.links.new(g.outputs["Parametric"], sp.inputs[0]); out = None
    for i, pw in ((0, 2.2), (1, 1.4)):
        a = t.nodes.new("ShaderNodeMath"); a.operation = "MULTIPLY"; a.inputs[1].default_value = math.pi; t.links.new(sp.outputs[i], a.inputs[0]); b = t.nodes.new("ShaderNodeMath"); b.operation = "SINE"; t.links.new(a.outputs[0], b.inputs[0]); c_ = t.nodes.new("ShaderNodeMath"); c_.operation = "POWER"; c_.inputs[1].default_value = pw; t.links.new(b.outputs[0], c_.inputs[0])
        if out is None: out = c_.outputs[0]
        else: m_ = t.nodes.new("ShaderNodeMath"); m_.operation = "MULTIPLY"; t.links.new(out, m_.inputs[0]); t.links.new(c_.outputs[0], m_.inputs[1]); out = m_.outputs[0]
    t.links.new(out, em.inputs["Strength"])
soften(STRIP.data)
KEY_L, RIM, LOWL, MOON = area(1, 1.3, (1, .95, .86)), area(1, .5, (.86, 1, .90)), area(1, .6, (.92, 1, .93)), area(1, .7, (.50, .66, 1.))
[soften(q.data) for q in (KEY_L, RIM, LOWL, MOON)]
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = next(q for q in nt.nodes if q.type == "BACKGROUND"); env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(AST, "hdri", os.environ.get("OC_HDRI", "mossy_forest_8k.hdr"))); tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1.
# background motion: every ray looks a little earlier or later along the camera's own turn, so a turning forest smears like in a real pan while the camera stays sharp
wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); big = nt.nodes.new("ShaderNodeVectorMath"); big.operation = "SCALE"; big.inputs["Scale"].default_value = 7919.; SHAKE = nt.nodes.new("ShaderNodeMath"); SHAKE.operation = "MULTIPLY_ADD"; SHAKE.inputs[1].default_value = 0.; SHAKE.inputs[2].default_value = 0.; vr = nt.nodes.new("ShaderNodeVectorRotate"); vr.rotation_type = "AXIS_ANGLE"; vb = nt.nodes.new("ShaderNodeVectorRotate"); vb.rotation_type = "AXIS_ANGLE"; vb.inputs["Angle"].default_value = 0.
for a, b in ((tc.outputs["Generated"], big.inputs[0]), (big.outputs[0], wn.inputs[0]), (wn.outputs["Value"], SHAKE.inputs[0]), (SHAKE.outputs[0], vr.inputs["Angle"]), (tc.outputs["Generated"], vb.inputs["Vector"]), (vb.outputs[0], vr.inputs["Vector"])): nt.links.new(a, b)
def backdrop(true, shown): ax, an = (shown @ true.inverted()).to_axis_angle(); vb.inputs["Axis"].default_value = ax if abs(an) > 1e-6 else (0, 0, 1); vb.inputs["Angle"].default_value = an      # the forest may turn less than the camera does
def pan(before, after, share=.6):                                  # camera orientation half a picture earlier and later
    q = after @ before.inverted(); ax, an = q.to_axis_angle(); an = (an + math.pi) % (2*math.pi) - math.pi; vr.inputs["Axis"].default_value = ax if abs(an) > 1e-6 else (0, 0, 1); SHAKE.inputs[1].default_value = an*share; SHAKE.inputs[2].default_value = -an*share/2
def look(az, el): a, e = math.radians(az), math.radians(el); return (-Vector((math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e)))).to_track_quat("-Z", "Y")
for a, b in ((vr.outputs[0], mp.inputs[0]), (mp.outputs[0], env.inputs[0]), (env.outputs[0], tint.inputs[6]), (tint.outputs[2], bg.inputs[0])): nt.links.new(a, b)
sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences
for kind in ("HIP", "OPTIX", "CUDA", "ONEAPI", "METAL"):
    try: pr.compute_device_type = kind; pr.get_devices(); on = [d for d in pr.devices if d.type == kind]
    except TypeError: continue
    if on: [setattr(d, "use", d.type == kind) for d in pr.devices]; sc.cycles.device = "GPU"; break
print("DEVICE", sc.cycles.device, pr.compute_device_type, [d.name for d in pr.devices if d.use], flush=True)
if os.environ.get("OC_GPU") and sc.cycles.device != "GPU": sys.exit(3)
c = sc.cycles; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True; c.denoising_prefilter = "ACCURATE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.max_bounces = 14; c.transmission_bounces = 12; c.glossy_bounces = 6; c.diffuse_bounces = 3; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False; sc.render.use_persistent_data = True; sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = os.environ.get("OC_LOOK", "AgX - Medium High Contrast")
except TypeError as e: print(e)
base = {n: o.location.copy() for n, o in O.items()}; LED = next(q for q in M["led"].node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
CLIP = {w: [q.outputs[0] for m in M.values() for q in m.node_tree.nodes if q.type == "VALUE" and q.label == w] for w in ("above", "below")}
def setclip(which, z): [setattr(q, "default_value", z*S) for q in CLIP[which]]
def move(g, v): [setattr(O[n], "location", base[n] + Vector(v)*S) for n in GRP.get(g, [])]
def pose(k=0., door=0., slide=0., cords=0., wires=0.):             # k: 0 closed .. 1 taken apart; door: 0 shut .. 1 off; slide: power bank; cords: 0 in place .. 1 drawn out upwards; wires: 1 = gone
    for n, o in O.items(): o.location = base[n]
    move("top", (0, 0, 285*k)); move("tube", (0, 0, 238*k)); move("drum", (0, 0, 128*k)); move("rack", (0, 0, 42*k)); d = max(door, k); u = min(1, d*2.5); v = max(0, (d - .4)/.6)
    move("screw", (0, -14*v, -30*u - 26*v) if k <= 0 else (0, 0, -164*k)); move("door", (0, -62*v, -16*u - 34*v) if k <= 0 else (0, 0, -140*k)); move("gasket", (0, 0, -9*k)); e = max(slide, k); move("pack", (0, 0, -128*e)); move("card", (0, 0, -26*max(door, k)))
    for n in GRP["door"]: O[n].rotation_euler = (math.radians(-38)*v, 0, 0) if k < .5 else (0, 0, 0)
    setclip("below", -99 + 900*cords if cords > 0 else -9999); setclip("above", 9999 if wires <= 0 else 180 - 180*wires)
    for n in GRP["loose"]: O[n].hide_render = O[n].hide_render or wires >= 1 or (n.startswith("flex") and wires > .02) or (n == "packlead" and e > .01)
    for n in GRP["cord"]: O[n].hide_render = O[n].hide_render or cords >= 1
EV, ROT = float(os.environ.get("OC_EV", .35)), float(os.environ.get("OC_ROT", 0))
def view(az, el, V, t, fstop=5.6, night=0., px=0., py=0., lens=85, key=1.):              # V = height of the picture at the camera's middle, in metres; px, py: where the target sits, as a share of the picture (0 = middle)
    a, e = math.radians(az), math.radians(el); T = Vector(t)*S; d = V*lens/20.25; D = Vector((math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e))); cam.location = T + D*d; aim(cam, T); cd.lens = lens; cd.dof.use_dof = fstop > 0; cd.dof.aperture_fstop = max(fstop, .1); cd.dof.focus_distance = d - .046; asp = sc.render.resolution_x/sc.render.resolution_y; cd.shift_x, cd.shift_y = -px*asp, -py
    side = Vector((-math.sin(a), math.cos(a), 0)); up = Vector((0, 0, 1)); n1 = 1 - .97*night
    for o, off, en in ((KEY_L, D*.75 - side*.85 + up*.75, 58*key*n1), (STRIP, D*.42 - side*1.0 + up*.10, .95*key*n1*(1 - .5*min(1, abs(el)/30))), (RIM, -D*.75 + side*.62 + up*.55, 58*key*n1), (LOWL, D*.5 + side*.25 - up*.95, 21*key*n1*max(0, min(1, (8 - el)/30))), (MOON, -D*.55 - side*.75 + up*.65, 52*night)): o.location = T + off; aim(o, T); o.data.energy = en; o.hide_render = en < 1e-4
    bg.inputs["Strength"].default_value = .85*(1 - .70*night); tint.inputs[7].default_value = (1 - .66*night, 1 - .40*night, 1, 1); mp.inputs["Rotation"].default_value[2] = math.radians(ROT); LED.default_value = 700*night; sc.view_settings.exposure = EV + .35*night
def hide(keys=(), cut=False):
    for n, o in O.items(): c_ = n.startswith("cut__"); b = n.replace("cut__", ""); o.hide_render = any(b.startswith(q) for q in keys) or (c_ != (cut and "cut__" + b in O))
def children(): [setattr(q, "hide_render", o.hide_render) for o in O.values() for q in o.children]
def shoot(path, res, samples, clear=False):
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = round(100*FAST); sc.cycles.samples = samples; sc.render.film_transparent = clear; sc.cycles.film_transparent_glass = clear; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA" if clear else "RGB"; sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("DONE", os.path.basename(path), flush=True)
exec(open(os.path.join(HERE, "shots.py"), encoding="utf-8").read())
