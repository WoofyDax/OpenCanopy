# blender --background --python render.py            (reads model_parts/*.stl, writes ../images/*.png)
import bpy, os, sys, math, mathutils
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "model_parts"); OUT = os.path.join(HERE, "..", "images"); os.makedirs(OUT, exist_ok=True)
def mat(name, rgb, rough=0.5, metal=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Alpha"].default_value = alpha
    if trans: b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = 1.49
    return m
COL = [("p_1", (.055,.085,.07), .6, 0), ("p_7", (.055,.085,.07), .6, 0), ("p_6", (.055,.085,.07), .6, 0), ("p_2", (.75,.36,.08), .5, 0), ("p_", (.17,.20,.19), .6, 0), ("cam_pcb", (.02,.16,.09), .4, 0), ("cam_body", (.012,.012,.014), .45, 0), ("cam_glass", (.03,.07,.22), .05, 0),
       ("ir_pcb", (.03,.05,.30), .4, 0), ("ir_led", (.55,.03,.04), .2, 0), ("pir_pcb", (.02,.16,.09), .4, 0), ("pir_dome", (.92,.92,.88), .45, 0), ("pcb_carrier", (.02,.13,.08), .4, 0), ("dk_board", (.015,.015,.02), .4, 0), ("dk_module", (.72,.73,.75), .3, .9), ("dk_usb", (.75,.76,.78), .25, .9), ("dk_sock", (.01,.01,.01), .5, 0),
       ("reg", (.015,.02,.03), .4, 0), ("cap_", (.05,.14,.45), .3, 0), ("plugs", (.02,.02,.02), .5, 0), ("clock", (.015,.02,.03), .4, 0), ("pack", (.10,.11,.12), .35, 0), ("usb", (.02,.02,.02), .4, 0), ("sd_board", (.015,.02,.03), .4, 0), ("sd_card", (.05,.05,.06), .3, 0), ("oring", (.008,.008,.008), .6, 0), ("gasket", (.45,.10,.06), .7, 0)]
bpy.ops.wm.read_factory_settings(use_empty=True); O = {}
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".stl"): continue
    n = f[:-4]; bpy.ops.wm.stl_import(filepath=os.path.join(SRC, f)); o = bpy.context.selected_objects[0]; o.name = n; O[n] = o
    if n in ("tube", "cut__tube"): m = mat("tube", (.88,.95,1.0), .02, 0, .16, .9)
    else: q = n.replace("cut__", ""); c = next((c for c in COL if q.startswith(c[0])), ("x", (.4,.4,.4), .5, 0)); m = mat(n, *c[1:])
    o.data.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(25))
bpy.ops.mesh.primitive_plane_add(size=6000, location=(0,0,-44.2)); G = bpy.context.object; G.data.materials.append(mat("ground", (.93,.93,.92), .9))
for loc, e, s in (((420,-420,560), 9e4, 420), ((-460,-120,320), 3.2e4, 420), ((-60,420,420), 2.6e4, 420)):
    bpy.ops.object.light_add(type="AREA", location=loc); L = bpy.context.object; L.data.energy = e; L.data.size = s; L.rotation_euler = (mathutils.Vector((0,0,60)) - L.location).to_track_quat("-Z","Y").to_euler()
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.95,.96,.97,1)
sc = bpy.context.scene; sc.view_settings.view_transform = "Standard"; sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 90; cam.data.clip_end = 6000
bpy.ops.mesh.primitive_cube_add(size=1, location=(150,-150,100)); CUT = bpy.context.object; CUT.scale = (300,300,900); CUT.hide_render = True
low = [f"cam_{p}_{k}" for p in ("pcb","body","glass") for k in (0,2,4)] + [f"ir_{p}_{k}" for p in ("pcb","led") for k in (1,3,5)] + ["p_3"]
upp = [f"cam_{p}_{k}" for p in ("pcb","body","glass") for k in (1,3,5)] + [f"ir_{p}_{k}" for p in ("pcb","led") for k in (0,2,4)] + ["p_4"]
elec = ["pcb_carrier","dk_","reg","cap_","plugs"]; top = ["p_6","pir_","oring_1"]; bay = ["p_7","pack","usb"]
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
 hero=dict(cz=48, scale=235, az=-28, el=13), no_tube=dict(hide=("tube",), dz=[(top, 42)], cz=66, scale=275, az=-28, el=14),
 exploded=dict(hide=("tube",), dz=[(bay, -95), (["gasket"], -55), (["sd_"], -22), (elec, 52), (low, 92), (upp, 138), (["p_5","clock"], 176), (top, 212)], cz=112, scale=560, az=-28, el=12, res=(1200,2000), ground=False),
 section=dict(cz=48, scale=235, az=-45, el=12, sec=True, hide=()), lower_tier=dict(hide=("tube","p_5","clock","p_4",*top,*[u for u in upp]), cz=30, scale=190, az=-90, el=80, res=(1500,1500)),
 electronics=dict(hide=("tube","p_5","clock",*top,*upp,*low), cz=22, scale=250, az=-60, el=44, res=(1500,1500)), service_bay=dict(hide=("tube",), dz=[(bay, -70), (["gasket"], -58)], cz=20, scale=330, az=-60, el=-14, res=(1400,1700), ground=False),
 sector=dict(hide=("tube",), cz=92, scale=150, az=12, el=8, res=(1200,1600)))
for n, k in S.items():
    if not want or n in want: shot(n, **k)
# straight-on views for the dimension drawing (orthographic, 0.25 mm per pixel)
if not want or "ortho" in want:
    cam.data.type = "ORTHO"
    for n, a, e, cz, w, h, sec in (("ortho_front", -90, 0, 49, 200, 220, False), ("ortho_section", -90, 0, 49, 200, 220, True), ("ortho_top", -90, 89.99, 49, 200, 200, False)):
        cam.data.ortho_scale = max(w, h); G.location.z = -300
        for k, o in O.items():
            cutv = k.startswith("cut__"); o.location.z = 0; o.hide_render = cutv != (sec and "cut__" + k.replace("cut__", "") in O)
        sc.render.resolution_x, sc.render.resolution_y = w * 6, h * 6; a, e = math.radians(a), math.radians(e); T = mathutils.Vector((0, 0, cz)); d = 1500
        cam.location = T + mathutils.Vector((d*math.cos(e)*math.cos(a), d*math.cos(e)*math.sin(a), d*math.sin(e))); cam.rotation_euler = (T - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.film_transparent = True; G.hide_render = True; sc.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True); print("DONE", n, flush=True)
if "cover" in want:
    cam.data.type = "PERSP"; sc.render.film_transparent = True; shot("cover", cz=48, scale=235, az=-28, el=13, ground=False)
