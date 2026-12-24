"""Studio renderings of the CAD model.   blender -b --factory-startup -P studio.py -- still NAME [NAME ...]   |   film FIRST LAST STEP OUT_FOLDER
Reads model_parts/*.stl and dims.json.  Stills go to ../images.  The circuit boards are drawn here in more detail than the fit check needs."""
import bpy, json, math, os, random, sys
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index("--") + 1:]; MODE = A[0]; HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "model_parts"); OUT = os.path.join(HERE, "..", "images"); DIM = json.load(open(os.path.join(HERE, "dims.json"))); S = .001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; random.seed(4)
def principled(m): return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def mat(name, rgb, metal=0.0, rough=.45, bevel=.0004, grain=0.0, scale=2500, coat=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = principled(m); L = nt.links.new; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = 0
    bv = nt.nodes.new("ShaderNodeBevel"); bv.samples = 6; bv.inputs["Radius"].default_value = bevel
    if grain:
        tc = nt.nodes.new("ShaderNodeTexCoord"); no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 4; L(tc.outputs["Object"], no.inputs["Vector"]); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = grain; bp.inputs["Distance"].default_value = .00012; L(no.outputs["Fac"], bp.inputs["Height"]); L(bv.outputs["Normal"], bp.inputs["Normal"]); L(bp.outputs["Normal"], b.inputs["Normal"])
        n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 140; L(tc.outputs["Object"], n2.inputs["Vector"]); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = rough - .08; mr.inputs["To Max"].default_value = rough + .12; L(n2.outputs["Fac"], mr.inputs["Value"]); L(mr.outputs["Result"], b.inputs["Roughness"])
    else: L(bv.outputs["Normal"], b.inputs["Normal"])
    return m
def clear(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); mx = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); gl = nt.nodes.new("ShaderNodeBsdfGlossy"); lw = nt.nodes.new("ShaderNodeLayerWeight"); mr = nt.nodes.new("ShaderNodeMapRange"); tr.inputs["Color"].default_value = (.95, .985, .97, 1); gl.inputs["Roughness"].default_value = .02; lw.inputs["Blend"].default_value = .3; mr.inputs["To Min"].default_value = .045; mr.inputs["To Max"].default_value = .55
    L = nt.links.new; L(lw.outputs["Facing"], mr.inputs["Value"]); L(mr.outputs["Result"], mx.inputs["Fac"]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs["Surface"]); return m
def acrylic(name):                                                 # real refraction for the thick tube, but it casts no dark shadow
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; o = nt.nodes.new("ShaderNodeOutputMaterial"); mx = nt.nodes.new("ShaderNodeMixShader"); gl = nt.nodes.new("ShaderNodeBsdfGlass"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); lp = nt.nodes.new("ShaderNodeLightPath"); mt = nt.nodes.new("ShaderNodeMath"); mt.operation = "MAXIMUM"
    gl.inputs["IOR"].default_value = 1.49; gl.inputs["Roughness"].default_value = 0; gl.inputs["Color"].default_value = (.975, .99, .985, 1); L(lp.outputs["Is Shadow Ray"], mt.inputs[0]); L(lp.outputs["Is Diffuse Ray"], mt.inputs[1]); L(mt.outputs[0], mx.inputs["Fac"]); L(gl.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs["Surface"]); return m
M = dict(body=mat("body", (.036, .062, .034), 0, .50, .0010, .55), door=mat("door", (.030, .050, .028), 0, .48, .0010, .55), frame=mat("frame", (.55, .17, .03), 0, .5, .0006, .5), drum=mat("drum", (.013, .014, .014), 0, .55, .0006, .4), cord=mat("cord", (.055, .060, .030), 0, .8, .0002, .8, 1500), black=mat("black", (.010, .010, .011), 0, .35, .0003, .25, 4000), bezel=mat("bezel", (.012, .013, .013), 0, .5, .0004, .3),
         lens=mat("lens", (.012, .020, .12), .6, .03, .0003, 0, 0, 1.0), pcb=mat("pcb", (.008, .009, .012), 0, .34, .0002, .15, 5000, .4), can=mat("can", (.70, .70, .68), 1, .28, .0003, .1, 6000), gold=mat("gold", (.86, .62, .24), 1, .26, .0001), white=mat("white", (.80, .80, .76), 0, .4, .0002), dome=mat("dome", (.86, .86, .82), 0, .38, .0004, .1, 3000, .2), strip=mat("strip", (.42, .27, .11), 0, .6, .0003, .3, 1800), copper=mat("copper", (.78, .36, .16), 1, .34, .0001), rubber=mat("rubber", (.20, .035, .022), 0, .7, .0002), blue=mat("blue", (.02, .08, .30), 0, .35, .0002, 0, 0, .3), green=mat("green", (.010, .11, .05), 0, .35, .0002, 0, 0, .3), steel=mat("steel", (.62, .63, .65), 1, .3, .0003), pack=mat("pack", (.032, .036, .042), 0, .38, .0012, .3, 1800), lampb=mat("lampb", (.015, .05, .20), 0, .35, .0002, 0, 0, .3), chip=mat("chip", (.016, .016, .018), 0, .45, .0002), led=mat("led", (.55, .50, .42), 0, .12, .0002, 0, 0, 1, (1.0, .04, .015)), red=mat("red", (.55, .03, .02), 0, .5, .0002), yel=mat("yel", (.75, .48, .03), 0, .5, .0002), grn=mat("grn", (.03, .32, .08), 0, .5, .0002), blu=mat("blu", (.03, .10, .50), 0, .5, .0002), pur=mat("pur", (.22, .05, .38), 0, .5, .0002), glass=clear("glass"), tube=acrylic("tube"))
RULE = [("p_1", "body"), ("p_2", "door"), ("p_3", "frame"), ("p_4", "drum"), ("p_5", "body"), ("p_6", "bezel"), ("tube", "tube"), ("pane", "glass"), ("lamp_pane", "glass"), ("lamp_pcb", "lampb"), ("lamp_led", "led"), ("cam_body", "black"), ("cam_glass", "lens"), ("pirpins", "gold"), ("pir", "dome"), ("pack", "pack"), ("usb", "black"), ("sd_board", "blue"), ("sd_card", "black"), ("gasket", "rubber"), ("foam", "bezel"), ("screw", "steel"), ("cord", "cord"), ("hub_pcb", "strip"), ("clk_pcb", "strip")]
O = {}; HIDE = ("node_", "hub_plugs", "hub_parts", "clk_parts")
def add(name, me, m): o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.clear(); me.materials.append(M[m]); O[name] = o; return o
for f in sorted(os.listdir(SRC)):
    n = f[:-4]; b = n.replace("cut__", "")
    if not f.endswith(".stl") or b.startswith(HIDE): continue
    bpy.ops.wm.stl_import(filepath=os.path.join(SRC, f), global_scale=S); o = bpy.context.selected_objects[0]; o.name = n; o.data.materials.clear(); o.data.materials.append(M[next(m for k, m in RULE if b.startswith(k))]); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); O[n] = o
def prim(kind, name, m, size, loc, parent=None, rot=(0, 0, 0)):
    if kind == "box": bpy.ops.mesh.primitive_cube_add(size=1)
    else: bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=.5, depth=1)
    o = bpy.context.object; o.name = name; o.scale = Vector(size)*S; o.location = Vector(loc)*S; o.rotation_euler = rot; o.data.materials.append(M[m]); o.parent = parent; return o
def put(p, name): e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.matrix_world = p; O[name] = e; return e
def board(k):                                                      # an ESP32-S3 camera board after the seller's photo; local axes as in the CAD: y = towards the aerial, z = front
    X = DIM["board_matrix"][k]; R = Matrix([[X[c][r] for c in range(3)] for r in range(3)]).to_4x4(); R.translation = Vector(X[3])*S; e = put(R, f"board_{k}"); q = lambda kind, m, size, loc, rot=(0, 0, 0): prim(kind, f"bd{k}", m, size, loc, e, rot); y0 = 22.0
    q("box", "pcb", (28, 50.5, 1.6), (0, y0 - 25.25, .8)); q("box", "pcb", (18, 6.6, .8), (0, y0 + 3.2, 1.2)); q("box", "can", (15.8, 17.6, 3.1), (0, y0 - 9.4, 3.15)); q("box", "pcb", (18, 19.2, .8), (0, y0 - 9.5, 1.8))
    for i in range(20):
        for s in (-1, 1): q("cyl", "gold", (1.75, 1.75, 1.72), (s*12.7, y0 - 1.12 - 2.54*i, .8)); q("cyl", "black", (.95, .95, 1.76), (s*12.7, y0 - 1.12 - 2.54*i, .8))
    q("box", "white", (17, 4.6, 1.9), (0, y0 - 28.4, 2.5)); q("box", "black", (17.2, 1.7, 2.1), (0, y0 - 25.6, 2.6))
    for s in (-1, 1): q("box", "can", (8.9, 7.3, 3.2), (s*6.4, y0 - 47.4, 3.2)); q("box", "steel", (4.2, 3.4, 1.7), (s*9.0, y0 - 38.6, 2.4)); q("cyl", "black", (2.0, 2.0, .8), (s*9.0, y0 - 38.6, 3.5))
    for i in range(5): q("box", ("white", "yel", "grn", "white", "white")[i], (.9, 1.7, .8), (-4.6 + 2.0*i, y0 - 38.0, 2.0))
    q("box", "can", (12, 14.8, 1.8), (0, y0 - 7.8, -.9)); q("box", "chip", (6.5, 3.6, 1.7), (-7.0, y0 - 43.0, -.85)); q("box", "yel", (3.4, 5.6, 2.0), (1.5, y0 - 42.0, -1.0)); q("box", "chip", (4, 4, .9), (5.2, y0 - 41.0, -.45))
    for i in range(12): q("box", random.choice(("strip", "chip", "white")), (1.0, 1.7, .8), (random.uniform(-9, 9), y0 - random.uniform(29, 37), -.4))
    return e
for k in range(6): board(k)
def hub():                                                         # the stripboard, drawn lying down with its parts below, then stood up in front of the battery sleeve
    e = put(Matrix(((1, 0, 0, 0), (0, 0, -1, 69.6*S), (0, 1, 0, 70*S), (0, 0, 0, 1))), "hub_detail"); z = 58.6; w = lambda r, c: ((8.5 - r)*2.54, (c - 15.5)*2.54); q = lambda kind, m, size, loc, rot=(0, 0, 0): prim(kind, "hub", m, size, loc, e, rot)
    for r in range(18): q("box", "copper", (1.95, 80, .06), (w(r, 0)[0], 0, z + 1.63))
    for i, c in enumerate((8, 14, 20)):
        for bank in (0, 1):
            f = (lambda r: r) if not bank else (lambda r: 17 - r); x, y = w(f(2.5), c); q("box", "black", (15.2, 2.5, 14.5), (x, y, z - 8.6)); x, y = w(f(7), c + 5); q("box", "black", (7.6, 2.5, 14.5), (x, y, z - 8.6)); x, y = w(f(6), c + 3); d = 1 if not bank else -1; q("box", "chip", (10.2, 4.4, 9), (x, y, z - 9.5)); q("box", "steel", (10.2, 1.3, 15.5), (x, y + d*1.6, z - 12.4)); x, y = w(f(6), c + 1); q("cyl", "strip", (2.3, 2.3, 6), (x, y, z - 1.6), (0, math.pi/2, 0))
    q("cyl", "blue", (8, 8, 11.5), (w(4.3, 0)[0], w(0, 4.1)[1], z - 4.3), (0, math.pi/2, 0)); q("box", "green", (10, 16.5, 1.4), (w(8.5, 0)[0], w(0, 2.7)[1], z - 4)); q("cyl", "yel", (7, 2.4, 7), (w(0, 0)[0] - 1, w(0, 2)[1], z - 4)); return e
hub()
def clock():                                                       # second stripboard: drawn lying down with its parts on top, then stood up beside the hub
    e = put(Matrix(((0, 0, 1, 27*S), (1, 0, 0, 16.87*S), (0, 1, 0, 55.21*S), (0, 0, 0, 1))), "clk_detail"); z = 1.6; w = lambda r, c: ((r - 5)*2.54, (c - 11)*2.54); q = lambda kind, m, size, loc, rot=(0, 0, 0): prim(kind, "clk", m, size, loc, e, rot); x, y = w(2, 2)
    q("box", "blue", (14, 13.5, 1.3), (x, y, z + 7.6)); q("cyl", "steel", (11, 11, 1.4), (x, y, z + 6.2)); q("box", "black", (12.7, 2.5, 7), (x, y - 2.5, z + 3.5)); x, y = w(4.5, 18.6); q("box", "blue", (20.5, 15, 1.3), (x, y, z + 3.4)); q("box", "chip", (3, 5, 1), (x, y, z + 4.5)); x, y = w(3.5, 6); q("box", "black", (20.3, 2.5, 8.5), (x, y, z + 4.3)); return e
clock()
def wire(name, pts, m, r=.55): c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r*S; c.bevel_resolution = 3; s = c.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1); [(setattr(p, "co", Vector(q)*S), setattr(p, "handle_left_type", "AUTO"), setattr(p, "handle_right_type", "AUTO")) for p, q in zip(s.bezier_points, pts)]; o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); c.materials.append(M[m]); O[name] = o; return o
COL = ("red", "chip", "yel", "grn", "blu", "pur")
HX = lambda r: (8.5 - r)*2.54; HZ = lambda c: 70 + (c - 15.5)*2.54
for k, (bank, c) in {0: (0, 8), 1: (0, 14), 2: (0, 20), 3: (1, 8), 4: (1, 14), 5: (1, 20)}.items():      # rainbow ribbon from each camera board to its plug on the hub
    X = DIM["board_matrix"][k]; P = lambda x, y, z: [X[3][i] + X[0][i]*x + X[1][i]*y + X[2][i]*z for i in range(3)]
    for i in range(6):
        r = i if not bank else 17 - i; hx, hz = HX(r), HZ(c); a = P(-5 + 2.0*i, -24, -1.5); b = P(-5 + 2.0*i, -15, -6.5)
        if k == 5: pts = [P(12.7, -14 + 2.54*i, -1), P(13.5, -14 + 2.54*i, -5), (-24.5, 22, hz - 6 + i), (hx - 3, 32.5, hz - 1), (hx, 27, hz)]
        else: pts = [a, b, (hx*.42 + (3 if k == 0 else -3 if k == 2 else 0), 5.5 + 1.1*k + .4*i, 121 + 2*k), (hx*.8, 22 + k, 103), (hx, 33 + .4*k, hz + 7), (hx, 27, hz)]
        wire(f"rib_{k}_{i}", pts, COL[i], .62)
for i, m in enumerate(("red", "chip")): wire(f"lead_{i}", [(20 + 2*i, -16.5, 106), (20 + 2*i, -16, 118), (17 + 2*i, 0, 121), (13 + 2*i, 13, 112), (10 + 2*i, 19, 107), (10 + 2*i, 13, 103)], m, .8)
for k in range(4):                                                                                       # two wires of each lamp
    a = math.radians(90*k); ca, sa = math.cos(a), math.sin(a); W = lambda r, t, z: (r*ca - t*sa, r*sa + t*ca, z)
    for i, m in enumerate(("red", "chip")): wire(f"lampw_{k}_{i}", [W(39.6, -3 + 6*i, 171), W(37.2, -2 + 7*i, 166), W(37.6, 9 + 1.6*i, 150), W(36.8, 13 + 1.6*i, 128)], m, .6)
def ribbon(k):                                                     # flat cable of a camera
    X = DIM["board_matrix"][k]; ax = DIM["axes"][k]; L = Vector(DIM["lens"][k]) - Vector(ax[2])*10.6; up = Vector(ax[1]); f = Vector(ax[2]); P = lambda x, y, z: Vector([X[3][i] + X[0][i]*x + X[1][i]*y + X[2][i]*z for i in range(3)]); a = P(0, 22 - 25.5, 2.6); pts = [L - up*3, L - up*9 - f*.6, L - up*12 - f*2.6, a + up*10 + f*1.0, a]; c = bpy.data.curves.new("flex", "CURVE"); c.dimensions = "3D"; c.extrude = 3*S; c.bevel_depth = .08*S; s = c.splines.new("BEZIER"); s.bezier_points.add(4); [(setattr(p, "co", q*S), setattr(p, "handle_left_type", "AUTO"), setattr(p, "handle_right_type", "AUTO")) for p, q in zip(s.bezier_points, pts)]; o = bpy.data.objects.new(f"flex_{k}", c); sc.collection.objects.link(o); c.materials.append(M["gold"]); O[f"flex_{k}"] = o
for k in range(6): ribbon(k)
# ------------------------------------------------------------------ light, camera, renderer
cd = bpy.data.cameras.new("cam"); cd.lens = 70; cd.clip_end = 100; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; aim = lambda o, t: setattr(o, "rotation_euler", (Vector(t) - o.location).to_track_quat("-Z", "Y").to_euler()); LI = []
def area(loc, e, size, col): l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = loc; aim(o, (0, 0, .06)); LI.append((o, Vector(loc), e))
area((.55, -.55, .65), 11, .35, (1, .95, .84)); area((-.70, -.25, .28), 3.5, .55, (.75, .9, .78)); area((.05, .72, .52), 15, .28, (.80, 1.0, .72)); area((.45, -.75, .05), 2.0, .5, (1, .9, .7)); area((.25, -.30, -.60), 5.0, .5, (.95, 1, .9)); LOW = LI.pop()[0]
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); nt = w.node_tree; env = nt.nodes.new("ShaderNodeTexEnvironment"); hd = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "studiolights", "world"); env.image = bpy.data.images.load(os.path.join(hd, "forest.exr" if MODE == "film" else "studio.exr")); tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"]); nt.links.new(env.outputs["Color"], bg.inputs["Color"])
sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
for kind in ("HIP", "OPTIX", "CUDA", "ONEAPI", "METAL"):
    try: p.compute_device_type = kind; p.get_devices(); on = [d for d in p.devices if d.type == kind]
    except TypeError: continue
    if on: [setattr(d, "use", d.type == kind) for d in p.devices]; sc.cycles.device = "GPU"; break
sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 16; sc.cycles.max_bounces = 10; sc.cycles.sample_clamp_indirect = 8; sc.render.use_persistent_data = True; sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except TypeError: pass
led = principled(M["led"]).inputs["Emission Strength"]; GROUPS = {}; base = {n: o.location.copy() for n, o in O.items()}
st = lambda *p: [n for n in O if n.replace("cut__", "").startswith(p)]; eye = lambda k: st(f"pane_{k}", f"cam_body_{k}", f"cam_glass_{k}", f"p_6_lens_plate_{k}", f"lamp_pane_{k}", f"lamp_pcb_{k}", f"lamp_led_{k}")
TOP = st("p_5", *[f"pir_{i}" for i in range(9)], *[f"pirpins_{i}" for i in range(9)]) + eye(4) + ["board_4", "flex_4"]; DRUM = st("p_4", "foam") + sum((eye(k) for k in range(4)), []) + st("lampw_"); RACK = st("p_3") + [f"board_{k}" for k in range(4)]; LOOSE = ("flex_", "rib_", "lead_", "lampw_")
def move(names, v): [setattr(O[n], "location", base[n] + Vector(v)*S) for n in names if n in O]
def pose(k=0.0, door=0.0, slide=0.0):                              # k: 0 closed .. 1 taken apart;  door: 0 shut .. 1 off;  slide: power bank 0 in .. 1 out
    for n in O: O[n].location = base[n]
    move(TOP, (0, 0, 285*k)); move(st("tube"), (0, 0, 238*k)); move(DRUM, (0, 0, 128*k)); move(RACK, (0, 0, 42*k)); d = max(door, k); u = min(1, d*2.5); v = max(0, (d - .4)/.6)
    move(st("screw_door"), (0, -14*v, -30*u - 26*v)); move(st("p_2"), (0, -62*v, -16*u - 34*v)); move(st("gasket_door"), (0, 0, -9*k)); e = max(slide, k); move(st("pack", "usb"), (0, 0, -128*e)); move(st("sd_card"), (0, 0, -26*max(door, k)))
    for n in st(*LOOSE): O[n].hide_render = O[n].hide_render or k > .02
    for n in st("cord_"): O[n].hide_render = O[n].hide_render or k > .02
    for n in st("p_2"): O[n].rotation_euler = (math.radians(-38)*v, 0, 0) if k < .5 else (0, 0, 0)
def view(az, el, d, t, lens=70, fstop=5.6, light=None, night=0.0, bright=1.0, low=None):
    if low is None: low = max(0, min(1, (6 - el)/30))                                                     # the lower face only gets light when we look at it from below
    r = math.radians((az if light is None else light) + 48); LOW.location = Vector((.25*math.cos(r) + .30*math.sin(r), .25*math.sin(r) - .30*math.cos(r), -.60)); aim(LOW, (0, 0, .05)); LOW.data.energy = 6.0*low*(1 - .95*night)
    a, e = math.radians(az), math.radians(el); T = Vector(t)*S; cam.location = T + Vector((math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e)))*d; aim(cam, T); cd.lens = lens; cd.dof.use_dof = fstop > 0; cd.dof.aperture_fstop = max(fstop, .1); cd.dof.focus_distance = max(.05, d - .055)
    for o, loc, en in LI: r = math.radians((az if light is None else light) + 48); o.location = Vector((loc.x*math.cos(r) - loc.y*math.sin(r), loc.x*math.sin(r) + loc.y*math.cos(r), loc.z)) + Vector((0, 0, T.z - .06)); aim(o, T); o.data.energy = en*.42*bright*(1 - .95*night)
    bg.inputs["Strength"].default_value = (1.15 if MODE == "film" else .95)*bright*(1 - .975*night); mp.inputs["Rotation"].default_value[2] = -math.radians((az if light is None else light) + 48); led.default_value = 46*night
def hide(keys=(), cut=False):
    for n, o in O.items(): c = n.startswith("cut__"); b = n.replace("cut__", ""); o.hide_render = any(b.startswith(q) for q in keys) or (c != (cut and "cut__" + b in O))
def children():
    for n, o in O.items(): [setattr(q, "hide_render", o.hide_render) for q in o.children]
FAST = bool(os.environ.get("OC_FAST"))                                        # quick look: a third of the size, few samples
def shoot(path, res, samples):
    if FAST: res = tuple(r//2 for r in res); samples = 32; path = path.replace(".png", "_fast.png")
    sc.render.resolution_x, sc.render.resolution_y = res; sc.cycles.samples = samples; sc.render.film_transparent = True; sc.cycles.film_transparent_glass = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("DONE", os.path.basename(path), flush=True)
def sm(x): x = max(0., min(1., x)); return x*x*x*(x*(6*x - 15) + 10)
def track(f, K):
    if f <= K[0][0]: return K[0][1]
    for (a, u), (b, v) in zip(K, K[1:]):
        if f <= b: return u + (v - u)*sm((f - a)/(b - a))
    return K[-1][1]
if MODE == "still":
    SHELL = ("p_5", "tube", "p_4", "foam", "pir", "cam_", "lamp", "pane", "p_6_lens_plate_4", "board_4", "flex", "cord"); H = 118
    SHOTS = dict(cover=((), {}, dict(az=-22, el=7, d=1.02, t=(0, 0, 172)), (1500, 2300)), hero=((), {}, dict(az=-22, el=10, d=.70, t=(0, 0, 124)), (1500, 1700)), under=((), {}, dict(az=-28, el=-36, d=.66, t=(0, 0, 104), low=1), (1500, 1500)), top=((), {}, dict(az=-30, el=44, d=.68, t=(0, 0, 122)), (1500, 1500)),
                 exploded=((), dict(k=1), dict(az=-38, el=9, d=1.33, t=(0, 0, 190), fstop=0), (1100, 2400)), service=((), dict(door=1, slide=.62), dict(az=-66, el=-12, d=.84, t=(0, -14, 50), low=.7), (1400, 1800)), eye=((), {}, dict(az=-14, el=6, d=.44, t=(0, 0, 150), fstop=4), (1500, 1300)),
                 inside=(SHELL, {}, dict(az=62, el=16, d=.52, t=(0, 0, 88)), (1400, 1700)), section=(("cord_up",), {}, dict(az=45, el=10, d=.60, t=(0, 0, 108)), (1500, 1700)), night=((), {}, dict(az=-22, el=8, d=.70, t=(0, 0, 124), night=.93), (1500, 1700)))
    for n in [q for q in A[1:] if q.startswith("ortho_")]:                                               # true-scale views for the drawing: 200 x 270 mm around the middle of the camera
        side = n[6:]; hide(("cord_up",), side == "section"); pose(); children(); view(45 if side == "section" else 0, 89.99 if side == "top" else 0, 3, (0, 0, 108), fstop=0, light=-22); cd.type = "ORTHO"; cd.ortho_scale = .27; shoot(os.path.join(OUT, n + ".png"), (1500, 2025), 160); cd.type = "PERSP"
    for n in [q for q in A[1:] if not q.startswith("ortho_")]: k, P_, V, res = SHOTS[n]; hide(k, n == "section"); pose(**P_); children(); view(**V); shoot(os.path.join(OUT, n + ".png"), res, 200)
if MODE == "film":
    F0, F1, ST, FO = int(A[1]), int(A[2]), int(A[3]), A[4]; os.makedirs(FO, exist_ok=True)
    EX = [(0, 0), (62, 0), (92, 1), (99, 1), (117, 0), (179, 0)]; DO = [(0, 0), (116, 0), (126, 1), (131, 1), (141, 0), (179, 0)]; SL = [(0, 0), (120, 0), (129, .8), (134, 0), (179, 0)]
    AZ = [(0, -30), (26, 0), (44, 36), (60, 62), (92, 132), (106, 150), (122, 292), (134, 300), (150, 372), (179, 420)]; EL = [(0, 6), (22, 34), (42, -28), (60, 4), (92, 8), (106, 9), (122, -16), (134, -14), (150, 3), (179, 8)]; DI = [(0, .86), (24, .74), (44, .70), (62, .78), (92, 1.34), (100, 1.34), (120, .86), (134, .82), (148, .46), (162, .74), (179, .82)]; TZ = [(0, 130), (24, 124), (44, 104), (62, 118), (92, 190), (100, 190), (120, 64), (134, 70), (148, 178), (162, 126), (179, 124)]; NI = [(0, 0), (150, 0), (166, 1), (179, 1)]
    sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = .2, .8, 0, 1
    for f in range(F0, F1 + 1, ST):
        out = os.path.join(FO, f"f{f:03d}.png")
        if os.path.exists(out): continue
        k = track(f, EX); hide(); pose(k, 0 if k > .001 else track(f, DO), 0 if k > .001 else track(f, SL)); children(); view(track(f, AZ), track(f, EL), track(f, DI), (0, 0, track(f, TZ)), night=track(f, NI)); shoot(out, (2000, 2000), 80)
