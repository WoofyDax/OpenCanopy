"""A 3D rainforest clearing with animals, photographed by the six cameras of the real CAD model, which hangs from a branch (its own caps and cords included).
The four side cameras look through the real tube: Blender bends every ray at both faces of the wall.
    blender -b --factory-startup -P forest.py -- OUT_FOLDER JOBS.json
JOBS.json (written by test_scene3d.py): list of {name, kind: fisheye | pano | own, pos, axes (right, up, forward), fov, lamp, spot, samples, size}."""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Matrix, Vector, noise
a = sys.argv[sys.argv.index("--") + 1:]; OUT, JOBS = a[0], json.load(open(a[1])); HERE = os.path.dirname(os.path.abspath(__file__)); CAD = os.path.join(HERE, "..", "..", "cad", "model_parts"); H = 1.2; LZ = json.load(open(os.path.join(CAD, "..", "dims.json")))["lens_z"]/1000
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rng = random.Random(21)
def mat(name, c1, c2, scale, rough=.7, bump=0, stretch=1, trans=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links.new; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 1/stretch); no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 8
    cr = nt.nodes.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].position = .35; e[1].position = .68; e[0].color = (*c1, 1); e[1].color = (*c2, 1); L(tc.outputs["Object"], mp.inputs["Vector"]); L(mp.outputs[0], no.inputs["Vector"]); L(no.outputs["Fac"], cr.inputs["Fac"]); L(cr.outputs[0], b.inputs["Base Color"])
    if bump: bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .02; L(no.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    if trans: tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = trans; o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); L(cr.outputs[0], tl.inputs["Color"]); L(b.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs["Surface"])
    return m
bark = mat("bark", (.05, .04, .03), (.24, .21, .16), 6, .85, .8, 7); moss = mat("moss", (.04, .08, .03), (.18, .24, .08), 9, .95, .6, 2); soil = mat("soil", (.05, .035, .022), (.24, .16, .085), 11, .95, .8); leaves = [mat("l1", (.03, .11, .02), (.13, .33, .06), 7, .4, .1, trans=.3), mat("l2", (.02, .08, .03), (.09, .24, .08), 7, .45, .1, trans=.25), mat("l3", (.08, .17, .03), (.30, .42, .09), 7, .4, .1, trans=.35)]
dry = mat("dry", (.12, .07, .03), (.38, .25, .11), 9, .8, .2); fur = [mat("f1", (.16, .10, .06), (.46, .31, .19), 34, .9, .4), mat("f2", (.10, .08, .07), (.30, .26, .22), 40, .9, .4), mat("f3", (.30, .20, .08), (.62, .45, .20), 18, .85, .3)]; dark = mat("dark", (.01, .01, .01), (.03, .03, .03), 5, .3)
def obj(name, bm, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); [setattr(p, "use_smooth", True) for p in me.polygons]; o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
flat = lambda x, y: min(1, max(0, (math.hypot(x, y) - 1.4)/3))
def gz(x, y): return -H + flat(x, y)*(.30*noise.noise(Vector((x*.18, y*.18, 0))) + .07*noise.noise(Vector((x*.9, y*.9, 3)))) + .008*noise.noise(Vector((x*7, y*7, 1)))
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=420, y_segments=420, size=55)
for v in bm.verts: s = v.co.length/55; v.co *= .12 + .88*s; v.co.z = gz(v.co.x, v.co.y)
obj("ground", bm, soil)
def tube(bm, pts, radii, sides=14, flute=0, ph=0):
    R = [[bm.verts.new(p + Vector((math.cos(t)*q, math.sin(t)*q, 0))) for k in range(sides) for t in [k/sides*math.tau] for q in [r*(1 + flute*math.exp(-(p.z + H)*1.6)*max(0, math.cos(t*5 + ph))**3 + .06*noise.noise(Vector((math.cos(t)*2, math.sin(t)*2, p.z + ph))))]] for p, r in zip(pts, radii)]
    for A, B in zip(R, R[1:]): [bm.faces.new((A[k], A[(k + 1) % sides], B[(k + 1) % sides], B[k])) for k in range(sides)]
bt, bk, bv, trees = bmesh.new(), bmesh.new(), bmesh.new(), []
for _ in range(2600):
    d = 2.6 + 44*rng.random()**1.15; q = rng.uniform(0, math.tau); x, y = d*math.cos(q), d*math.sin(q); r = rng.uniform(.04, .13) if rng.random() < .7 or d < 4 else rng.uniform(.22, .6)
    if any((x - u)**2 + (y - v)**2 < (r + w + .8)**2 for u, v, w in trees): continue
    trees.append((x, y, r)); ph = rng.uniform(0, 9); z0 = gz(x, y) - .2; ln = Vector((rng.uniform(-.06, .06), rng.uniform(-.06, .06), 1)); pts = [Vector((x + .1*noise.noise(Vector((ph, h*.3, 0))), y + .1*noise.noise(Vector((0, h*.3, ph))), z0)) + ln*h for h in [i*.45 for i in range(36)]]
    tube(bk if rng.random() < .35 else bt, pts, [r*(1 - .012*i) for i in range(36)], 24 if r > .2 else 10, 1.4 if r > .2 else .2, ph)
    if len(trees) > 300: break
for _ in range(60):
    d, q = rng.uniform(2, 16), rng.uniform(0, math.tau); x, y = d*math.cos(q), d*math.sin(q); s, u = rng.uniform(0, 1.2), rng.uniform(-1.3, 1.3); z1 = rng.uniform(0, 2); tube(bv, [Vector((x + u*t + s*math.sin(t*math.pi)*.6, y + .2*math.sin(t*7), 12*(1 - t) + z1*t)) for t in [i/40 for i in range(41)]], [rng.uniform(.01, .03)]*41, 7)
obj("trees", bt, bark); obj("mossy", bk, moss); obj("vines", bv, bark)
def blade(bm, L, w0, curl, fold, M, seg=8):
    rows = [[bm.verts.new(M @ Vector((s*w, t*L, -curl*L*t*t + fold*abs(s)*w))) for s in (-1, 0, 1)] for t in [i/seg for i in range(seg + 1)] for w in [w0*(math.sin(math.pi*t**.75)**.9)*(1 - .15*t) + 1e-4]]
    for A, B in zip(rows, rows[1:]): bm.faces.new((A[0], A[1], B[1], B[0])); bm.faces.new((A[1], A[2], B[2], B[1]))
def frond(bm, L, curl, M):
    for i in range(20):
        t = .08 + .9*i/20; ll = L*.30*math.sin(math.pi*t)**.6 + .01
        for s in (-1, 1): blade(bm, ll, ll*.12, rng.uniform(.15, .4), .35, M @ Matrix.Translation((0, t*L, -curl*L*t*t)) @ Matrix.Rotation(math.atan2(-2*curl*t, 1), 4, "X") @ Matrix.Rotation(-s*math.radians(62 - 25*t), 4, "Z"), 3)
    blade(bm, L*.98, L*.007, curl, 0, M, 10)
lb = [bmesh.new() for _ in range(4)]
for _ in range(900):
    d = 1.5 + 17*rng.random()**1.2; q = rng.uniform(0, math.tau); x, y = d*math.cos(q), d*math.sin(q); z = gz(x, y); b_ = lb[rng.randrange(3)]; fern = rng.random() < .6; n = rng.randint(5, 9) if fern else rng.randint(3, 6); size = rng.uniform(.35, .9)*(1 if fern else .7)*min(1, .35 + d/6); hh = 0 if fern else rng.uniform(.1, .9)
    for j in range(n): M = Matrix.Translation((x, y, z + hh)) @ Matrix.Rotation(j/n*math.tau + rng.uniform(-.3, .3), 4, "Z") @ Matrix.Rotation(rng.uniform(.35, 1.1), 4, "X"); frond(b_, size, rng.uniform(.25, .55), M) if fern else blade(b_, size, size*rng.uniform(.22, .38), rng.uniform(.3, .6), .25, M)
for _ in range(9000):
    d = 7*rng.random()**.62; q = rng.uniform(0, math.tau); x, y = d*math.cos(q), d*math.sin(q); blade(lb[3], rng.uniform(.03, .13), rng.uniform(.01, .035), .1, .3, Matrix.Translation((x, y, gz(x, y) + .01)) @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z") @ Matrix.Rotation(rng.uniform(-.25, .25), 4, "X"), 3)
for _ in range(7000):
    d = 26*rng.random()**.6; q = rng.uniform(0, math.tau); x, y, z = d*math.cos(q), d*math.sin(q), rng.uniform(4.5, 12)
    if noise.noise(Vector((x*.22, y*.22, 7))) > .12: continue
    s = rng.uniform(.4, 1.3); blade(lb[rng.randrange(3)], s, s*.36, .25, .2, Matrix.Translation((x, y, z)) @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z") @ Matrix.Rotation(rng.uniform(-.8, .8), 4, "X"), 4)
for b_, m in zip(lb, leaves + [dry]): obj(m.name, b_, m)
def animal(d, az, turn, L, m, kind="pig", lift=0):                                                     # metaball body on four legs, about L long
    x, y = d*math.cos(math.radians(az)), d*math.sin(math.radians(az)); mb = bpy.data.metaballs.new("a"); mb.resolution = L*.018; mb.render_resolution = L*.014; mb.threshold = .35; o = bpy.data.objects.new("a", mb); sc.collection.objects.link(o)
    E = {"pig": [((0, 0, .34), (.27, .13, .15)), ((.17, 0, .37), (.17, .12, .14)), ((-.18, 0, .35), (.15, .125, .14)), ((.34, 0, .37), (.13, .085, .095)), ((.46, 0, .32), (.09, .05, .055)), ((.31, .06, .48), (.03, .015, .05)), ((.31, -.06, .48), (.03, .015, .05))],
         "cat": [((0, 0, .36), (.27, .085, .10)), ((.20, 0, .37), (.13, .09, .10)), ((-.20, 0, .37), (.13, .085, .105)), ((.36, 0, .46), (.085, .07, .07)), ((.44, 0, .44), (.045, .04, .04)), ((.34, .045, .54), (.02, .012, .035)), ((.34, -.045, .54), (.02, .012, .035)), ((-.36, 0, .36), (.09, .025, .025)), ((-.47, 0, .30), (.09, .022, .03)), ((-.56, 0, .25), (.07, .02, .02))],
         "bird": [((0, 0, .16), (.20, .10, .11)), ((.17, 0, .28), (.08, .065, .07)), ((.26, 0, .27), (.05, .02, .02)), ((-.26, 0, .12), (.18, .05, .025))], "mouse": [((0, 0, .12), (.22, .11, .11)), ((.22, 0, .11), (.10, .06, .06)), ((.17, .06, .20), (.03, .02, .04)), ((.17, -.06, .20), (.03, .02, .04)), ((-.32, 0, .05), (.14, .012, .012)), ((-.5, .03, .04), (.12, .01, .01))]}[kind]
    for co, s in E: e = mb.elements.new(type="ELLIPSOID"); e.co = Vector(co)*L; e.size_x, e.size_y, e.size_z = (q*L for q in s); e.radius = L*1.0 if False else 1; e.radius = 1.6
    if kind in ("pig", "cat"):
        for sx in (.20, -.22):
            for sy in (.065, -.065):
                for z in (.24, .16, .08, .03): e = mb.elements.new(type="ELLIPSOID"); e.co = Vector((sx + (.02 if z < .1 else 0), sy, z))*L; e.size_x = e.size_y = .035*L; e.size_z = .06*L; e.radius = 1.6
    o.location = (x, y, gz(x, y) + lift); o.rotation_euler = (0, 0, math.radians(turn)); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); q = bpy.data.objects.new(kind, me); q.location = (x, y, gz(x, y) + lift); q.rotation_euler = (0, 0, math.radians(turn)); me.materials.clear(); me.materials.append(m); [setattr(p, "use_smooth", True) for p in me.polygons]; sc.collection.objects.link(q); return q
animal(2.3, 22, 120, .85, fur[1]); animal(2.9, 5, 100, .70, fur[1]); animal(1.7, 135, 30, .80, fur[2], "cat"); animal(.36, 250, 60, .13, fur[0], "mouse"); animal(4.2, 285, 200, .55, fur[0]); tube(bmb := bmesh.new(), [Vector((-1.6 + 3.4*t, 1.35 + .25*math.sin(t*5), 1.55 + .3*t)) for t in [i/20 for i in range(21)]], [.028]*21, 9); obj("branch", bmb, bark); b0 = animal(.95, 62, 150, .32, fur[2], "bird"); b0.location = (.15, 1.55, 1.70)
# ---- the camera trap itself
own = []
for f in sorted(os.listdir(CAD)):
    if f.endswith(".stl") and f.startswith(("p_1", "p_2", "p_4", "p_5", "cord_", "pir_", "screw_")) and not f.startswith("cut"): bpy.ops.wm.stl_import(filepath=os.path.join(CAD, f), global_scale=.001); o = bpy.context.selected_objects[0]; o.data.materials.clear(); o.data.materials.append(dark); own.append(o)
# the tube wall is built from exact circles here: the flat facets of an STL file would each bend the light a little differently.  Only the two round faces: a shared edge with the rims would tilt the smoothed surface
bw = bmesh.new(); N_ = 2880; z0, z1 = .0105 - LZ, .1975 - LZ; RG = [[bw.verts.new((r*math.cos(i/N_*math.tau), r*math.sin(i/N_*math.tau), z)) for i in range(N_)] for r, z in ((.050, z0), (.050, z1), (.047, z1), (.047, z0))]
for A_, B_ in ((RG[0], RG[1]), (RG[2], RG[3])): [bw.faces.new((A_[i], A_[(i + 1) % N_], B_[(i + 1) % N_], B_[i])) for i in range(N_)]
bw.normal_update(); me = bpy.data.meshes.new("wall"); bw.to_mesh(me); bw.free(); wall = bpy.data.objects.new("wall", me); sc.collection.objects.link(wall); [setattr(q, "use_smooth", abs(q.normal.z) < .5) for q in me.polygons]
gm = bpy.data.materials.new("acrylic"); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear(); gl = nt.nodes.new("ShaderNodeBsdfRefraction"); gl.inputs["IOR"].default_value = 1.49; gl.inputs["Roughness"].default_value = 0; nt.links.new(gl.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); me.materials.append(gm); wall.visible_shadow = wall.visible_diffuse = False
size = {o.name: o.scale.copy() for o in own}; sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3.2; sun.data.angle = .06; sun.rotation_euler = (math.radians(32), math.radians(16), 0); sc.collection.objects.link(sun); w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs["Color"].default_value = (.70, .82, .95, 1)
lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "AREA")); lamp.data.shape = "DISK"; lamp.data.size = .008; lamp.data.energy = 4.2; sc.collection.objects.link(lamp)
sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
for kind in ("HIP", "OPTIX", "CUDA", "ONEAPI", "METAL"):
    try: p.compute_device_type = kind; p.get_devices(); on = [d for d in p.devices if d.type == kind]
    except TypeError: continue
    if on: [setattr(d, "use", d.type == kind) for d in p.devices]; sc.cycles.device = "GPU"; print("rendering on", kind); break
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.transmission_bounces = 6; sc.cycles.sample_clamp_indirect = 4; sc.render.use_persistent_data = True; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"; cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type = "PANO"; cd.clip_start = .0005
pano = cd if hasattr(cd, "panorama_type") else cd.cycles; white = bpy.data.materials.new("white"); white.use_nodes = True; nt = white.node_tree; nt.nodes.clear(); em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); rest = [o for o in sc.objects if o.type == "MESH" and o not in own and o.name != "wall"]
for j in JOBS:
    out = os.path.join(OUT, j["name"] + ".png")
    if os.path.exists(out): continue
    R = Matrix([[j["axes"][c][r] for c in range(3)] for r in range(3)]); M = Matrix((( R[0][0], R[0][1], -R[0][2]), (R[1][0], R[1][1], -R[1][2]), (R[2][0], R[2][1], -R[2][2]))).to_4x4(); M.translation = Vector(j["pos"]); cam.matrix_world = M                       # Blender cameras look along their own -z
    k = j["kind"]; night = bool(j.get("lamp")); own_only = k == "own"; bg.inputs["Strength"].default_value = 0 if night or own_only else 1.1; sun.hide_render = night or own_only; lamp.hide_render = not night
    if night: q = Vector(j["lamp"][1]); lamp.location = Vector(j["lamp"][0]); lamp.rotation_euler = q.to_track_quat("-Z", "Y").to_euler()
    for o in own: o.hide_render = k == "pano"; o.data.materials[0] = white if own_only else dark
    for o in rest: o.hide_render = own_only
    wall.hide_render = k == "pano" or own_only; bx, by, bz, az = j.get("body", (0, 0, 0, 0)); wall.matrix_world = Matrix.Translation((bx, by, bz)) @ Matrix.Rotation(math.radians(az), 4, "Z")      # the whole trap stands where the picture is taken
    for o in own: o.matrix_basis = Matrix.Translation((bx, by, bz)) @ Matrix.Rotation(math.radians(az), 4, "Z") @ Matrix.Translation((0, 0, -LZ)) @ Matrix.Diagonal((*size[o.name], 1))
    s = j["size"]; sc.cycles.samples = 4 if own_only else j["samples"]
    if k == "pano": pano.panorama_type = "EQUIRECTANGULAR"; sc.render.resolution_x, sc.render.resolution_y = s, s//2
    else: pano.panorama_type = "FISHEYE_EQUIDISTANT"; pano.fisheye_fov = j["fov"]; sc.render.resolution_x = sc.render.resolution_y = s
    sc.cycles.use_denoising = not own_only; sc.render.filepath = out; bpy.ops.render.render(write_still=True); print("DONE", j["name"], flush=True)
