# blender --background --python render.py            (reads model_parts/*.stl, writes ../images/*.png)
import bpy, os, sys, math, mathutils
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "model_parts"); OUT = os.path.join(HERE, "..", "images"); os.makedirs(OUT, exist_ok=True)
def mat(name, rgb, rough=0.5, metal=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Alpha"].default_value = alpha
    if trans: b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = 1.49
    return m
COL = [("p_1", (.055,.085,.07), .6, 0), ("p_4", (.055,.085,.07), .6, 0), ("p_5", (.055,.085,.07), .6, 0), ("p_2", (.75,.36,.08), .5, 0), ("p_3", (.012,.012,.014), .6, 0), ("p_", (.17,.20,.19), .6, 0), ("cam_body", (.012,.012,.014), .45, 0), ("cam_glass", (.02,.06,.24), .05, 0),
       ("lamp_pcb", (.03,.05,.30), .4, 0), ("lamp_led", (.55,.03,.04), .2, 0), ("pir_", (.92,.92,.88), .45, 0), ("node_carrier", (.02,.16,.09), .4, 0), ("node_pcb", (.015,.015,.02), .4, 0), ("node_can", (.72,.73,.75), .3, .9), ("node_usb", (.75,.76,.78), .25, .9), ("node_fpc", (.85,.82,.72), .4, 0), ("node_pins", (.02,.02,.02), .5, 0), ("node_plugs", (.02,.02,.02), .5, 0), ("node_ribbon", (.35,.36,.38), .5, 0), ("node_cap", (.05,.14,.45), .3, 0),
       ("clock", (.03,.08,.35), .4, 0), ("reg", (.015,.02,.03), .4, 0), ("pack", (.10,.11,.12), .35, 0), ("usb", (.02,.02,.02), .4, 0), ("sd_board", (.015,.02,.03), .4, 0), ("sd_card", (.05,.05,.06), .3, 0), ("gasket", (.45,.10,.06), .7, 0)]
bpy.ops.wm.read_factory_settings(use_empty=True); O = {}
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".stl"): continue
    n = f[:-4]; bpy.ops.wm.stl_import(filepath=os.path.join(SRC, f)); o = bpy.context.selected_objects[0]; o.name = n; O[n] = o
    if "pane" in n: m = mat("pane", (.80,.90,1.0), .02, 0, .22, .9)
    else: q = n.replace("cut__", ""); c = next((c for c in COL if q.startswith(c[0])), ("x", (.4,.4,.4), .5, 0)); m = mat(n, *c[1:])
    o.data.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(25))
bpy.ops.mesh.primitive_plane_add(size=6000, location=(0,0,-46.6)); G = bpy.context.object; G.data.materials.append(mat("ground", (.93,.93,.92), .9))
for loc, e, s in (((420,-420,560), 9e4, 420), ((-460,-120,320), 3.2e4, 420), ((-60,420,420), 2.6e4, 420)):
    bpy.ops.object.light_add(type="AREA", location=loc); L = bpy.context.object; L.data.energy = e; L.data.size = s; L.rotation_euler = (mathutils.Vector((0,0,60)) - L.location).to_track_quat("-Z","Y").to_euler()
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.95,.96,.97,1)
sc = bpy.context.scene; sc.view_settings.view_transform = "Standard"; sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 90; cam.data.clip_end = 6000
bpy.ops.mesh.primitive_cube_add(size=1, location=(150,-150,100)); CUT = bpy.context.object; CUT.scale = (300,300,900); CUT.hide_render = True
side = lambda p: [f"{p}{k}" for k in range(4)]
head = ["p_1", "pane_", "lamp_", "pir_", "cam_", "p_3"]; elec = ["p_2", "clock", "reg"] + [f"node_{n}_{k}" for n in ("carrier","pins","pcb","can","fpc","usb","plugs","ribbon","cap") for k in range(4)]; five = [f"node_{n}_4" for n in ("carrier","pins","pcb","can","fpc","usb","plugs","ribbon","cap")]; bay = ["p_5", "pack", "usb_plug"]
def shot(name, hide=(), dz=None, cz=60, scale=230, az=-35, el=14, sec=False, res=(1400,1600), ground=True, cxy=(0,0)):
    sc.render.resolution_x, sc.render.resolution_y = res; G.hide_render = not ground
    for n, o in O.items():
        cutv = n.startswith("cut__"); o.hide_render = any(n.replace("cut__", "").startswith(h) for h in hide) or (cutv != (sec and "cut__" + n.replace("cut__", "") in O)); o.location.z = 0
        for keys, d in (dz or []):
            if any(n.startswith(k) for k in keys): o.location.z = d
    d = scale * 2.6; a, e = math.radians(az), math.radians(el); T = mathutils.Vector((*cxy, cz)); cam.location = T + mathutils.Vector((d*math.cos(e)*math.cos(a), d*math.cos(e)*math.sin(a), d*math.sin(e)))
    cam.rotation_euler = (T - cam.location).to_track_quat("-Z","Y").to_euler(); sc.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True); print("DONE", name, flush=True)
want = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
S = dict(
 hero=dict(cz=36, scale=255, az=-32, el=16), top=dict(cz=70, scale=200, az=-60, el=52, res=(1500,1500)),
 exploded=dict(dz=[(bay, -95), (["gasket_bay"], -52), (["sd_"], -20), (["p_4"], 0), (["gasket_head"], 28), (elec, 60), (five, 128), (head, 205)], cz=120, scale=560, az=-32, el=12, res=(1200,2000), ground=False),
 section=dict(cz=36, scale=255, az=-45, el=12, sec=True), electronics=dict(hide=("p_1","p_3","pane","lamp_","pir_","cam_","gasket_head",*five), cz=22, scale=250, az=-58, el=26, res=(1500,1500)),
 inside=dict(hide=("p_1","pane","lamp_pane","gasket_head"), cz=46, scale=230, az=-32, el=18), service_bay=dict(dz=[(bay, -70), (["gasket_bay"], -45)], cz=10, scale=340, az=-60, el=-14, res=(1400,1700), ground=False), eye=dict(cz=50, scale=125, az=-8, el=6, res=(1300,1500)))
for n, k in S.items():
    if not want or n in want: shot(n, **k)
# straight-on views for the dimension drawing (orthographic, 0.25 mm per pixel)
if not want or "ortho" in want:
    cam.data.type = "ORTHO"
    for n, a, e, cz, w, h, sec in (("ortho_front", -90, 0, 36, 200, 220, False), ("ortho_section", -90, 0, 36, 200, 220, True), ("ortho_top", -90, 89.99, 36, 200, 200, False)):
        cam.data.ortho_scale = max(w, h); G.location.z = -300
        for k, o in O.items():
            cutv = k.startswith("cut__"); o.location.z = 0; o.hide_render = cutv != (sec and "cut__" + k.replace("cut__", "") in O)
        sc.render.resolution_x, sc.render.resolution_y = w * 6, h * 6; a, e = math.radians(a), math.radians(e); T = mathutils.Vector((0, 0, cz)); d = 1500
        cam.location = T + mathutils.Vector((d*math.cos(e)*math.cos(a), d*math.cos(e)*math.sin(a), d*math.sin(e))); cam.rotation_euler = (T - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.film_transparent = True; G.hide_render = True; sc.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True); print("DONE", n, flush=True)
if "cover" in want:
    cam.data.type = "PERSP"; sc.render.film_transparent = True; shot("cover", cz=36, scale=255, az=-32, el=16, ground=False)
