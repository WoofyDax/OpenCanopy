"""Detailed geometry for the photo-like renderings.  Everything in millimetres here; objects are created in metres."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Matrix, Vector
S = .001; R = random.Random(5); MATS = {}; COMP = None                                # MATS: name -> material, filled by scene.py
def frame(o, x, y, z): m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, o; return m
def rotz(a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
FLIP = np.diag([1., -1., -1.])                                                       # for parts on the back of a board
_box = {}
def box_mesh(size, bev, seg=2):
    k = (tuple(round(v, 3) for v in size), bev, seg)
    if k not in _box:
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1.); bmesh.ops.scale(b, vec=size, verts=b.verts)
        if bev: bmesh.ops.bevel(b, geom=b.edges[:], offset=bev, segments=seg, affect="EDGES", profile=.5)
        bmesh.ops.triangulate(b, faces=b.faces[:]); b.verts.index_update(); _box[k] = (np.array([v.co[:] for v in b.verts]), np.array([[v.index for v in f.verts] for f in b.faces])); b.free()
    return _box[k]
def lathe_mesh(prof, n=64):                                                          # prof: [(r, z), ...]; doubled points make a crease
    a = np.linspace(0, 2*math.pi, n, endpoint=False); P = np.array(prof, float); V = np.stack([np.outer(P[:, 0], np.cos(a)), np.outer(P[:, 0], np.sin(a)), np.repeat(P[:, 1:2], n, 1)], -1).reshape(-1, 3); F = []
    for i in range(len(P) - 1):
        if np.allclose(P[i], P[i + 1]): continue
        for j in range(n): q = (j + 1) % n; a_, b, c, d = i*n + j, i*n + q, (i + 1)*n + q, (i + 1)*n + j; F += [(a_, b, c), (a_, c, d)]
    F = np.array(F); A = V[F]; ar = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1); return V, F[ar > 1e-9]
def crease(p):                                                                       # turn every corner of a profile into a sharp edge
    o = [p[0]]
    for q in p[1:-1]: o += [q, q]
    return o + [p[-1]]
def smooth_path(pts, step=.8):                                                       # Catmull-Rom through the points, evenly spaced
    P = np.array(pts, float); P = np.vstack([2*P[0] - P[1], P, 2*P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]; t = [0]
        for a, b in ((p0, p1), (p1, p2), (p2, p3)): t.append(t[-1] + max(1e-6, np.linalg.norm(b - a)**.5))
        u = np.linspace(t[1], t[2], 24, endpoint=False)[:, None]; A1 = (t[1] - u)/(t[1] - t[0])*p0 + (u - t[0])/(t[1] - t[0])*p1; A2 = (t[2] - u)/(t[2] - t[1])*p1 + (u - t[1])/(t[2] - t[1])*p2; A3 = (t[3] - u)/(t[3] - t[2])*p2 + (u - t[2])/(t[3] - t[2])*p3
        B1 = (t[2] - u)/(t[2] - t[0])*A1 + (u - t[0])/(t[2] - t[0])*A2; B2 = (t[3] - u)/(t[3] - t[1])*A2 + (u - t[1])/(t[3] - t[1])*A3; out.append((t[2] - u)/(t[2] - t[1])*B1 + (u - t[1])/(t[2] - t[1])*B2)
    Q = np.vstack(out + [P[-2:-1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n = max(4, int(d[-1]/step)); s = np.linspace(0, d[-1], n); return np.stack([np.interp(s, d, Q[:, k]) for k in range(3)], 1)
def frames(P, up=None):                                                              # tangent and two side directions carried along the path without twisting
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.array(up if up is not None else ((0, 0, 1) if abs(T[0, 2]) < .9 else (1, 0, 0)), float); U = np.zeros_like(P); u = u - T[0]*(u@T[0]); U[0] = u/np.linalg.norm(u)
    for i in range(1, len(P)): v = U[i - 1] - T[i]*(U[i - 1]@T[i]); U[i] = v/np.linalg.norm(v)
    return T, U, np.cross(T, U)
class Geo:
    def __init__(s): s.V, s.F, s.M, s.n, s.names = [], [], [], 0, []
    def add(s, V, F, m, T=None):                                                     # m: a material name or an index array with names in 'm[1]'
        V = np.asarray(V, float); F = np.asarray(F)
        if T is not None: V = V@T[:3, :3].T + T[:3, 3]; F = F[:, ::-1] if np.linalg.det(T[:3, :3]) < 0 else F
        idx = lambda q: s.names.index(q) if q in s.names else (s.names.append(q), len(s.names) - 1)[1]
        s.M.append(np.full(len(F), idx(m)) if isinstance(m, str) else np.array([idx(q) for q in m[1]])[m[0]]); s.V.append(V); s.F.append(F + s.n); s.n += len(V); return s
    def box(s, c, size, m, bev=.12, rot=None, seg=2): V, F = box_mesh(size, min(bev, min(size)*.45)); T = np.eye(4); T[:3, 3] = c; T[:3, :3] = np.eye(3) if rot is None else rot; return s.add(V, F, m, T)
    def cyl(s, c, r, h, m, axis=2, n=32, bev=.0): p = [(1e-4, 0), (r - bev, 0), (r, bev), (r, h - bev), (r - bev, h), (1e-4, h)]; V, F = lathe_mesh(crease(p), n); A = {2: np.eye(3), 0: np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]), 1: np.array([[0, 1., 0], [0, 0, 1], [1, 0, 0]])}[axis]; T = np.eye(4); T[:3, :3] = A; T[:3, 3] = c; return s.add(V, F, m, T)
    def lathe(s, prof, m, T=None, n=64): V, F = lathe_mesh(prof, n); return s.add(V, F, m, T)
    def comp(s, name, at=(0, 0, 0), rot=0., back=False, over={}, scale=1.):          # a KiCad part; back = sits on the lower side
        d = np.load(os.path.join(COMP, name + ".npz")); T = np.eye(4); T[:3, :3] = (FLIP if back else np.eye(3))@rotz(rot)*scale; T[:3, 3] = at; return s.add(d["V"], d["F"], (d["C"], [over.get(i, colour(c)) for i, c in enumerate(d["cols"])]), T)
    def tube(s, pts, r, m, step=.8, n=10, raw=False):
        P = pts if raw else smooth_path(pts, step); T, U, W = frames(P); a = np.linspace(0, 2*math.pi, n, endpoint=False); V = (P[:, None] + r*(U[:, None]*np.cos(a)[None, :, None] + W[:, None]*np.sin(a)[None, :, None])).reshape(-1, 3); k = len(P); i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing="ij"); q = (j + 1) % n
        a_, b, c, d = i*n + j, i*n + q, (i + 1)*n + q, (i + 1)*n + j; F = np.stack([np.stack([a_, b, c], -1), np.stack([a_, c, d], -1)], 2).reshape(-1, 3); V = np.vstack([V, P[0], P[-1]]); cap = [(k*n, (g + 1) % n, g) for g in range(n)] + [(k*n + 1, (k - 1)*n + g, (k - 1)*n + (g + 1) % n) for g in range(n)]; return s.add(V, np.vstack([F, cap]), m)
    def solder(s, x, y, z, r=.85, h=.75, m="solder", up=1): q = np.linspace(0, 1, 7); return s.lathe([(max(1e-4, r*(1 - t)**1.0*(.45 + .55*(1 - t)) + .22*(t < .99)), up*h*t**.62) for t in q], m, frame((x, y, z), (1, 0, 0), (0, up, 0), (0, 0, 1)), 14)
    def make(s, name, smooth=True, autosmooth=None):
        V, F, M = np.vstack(s.V)*S, np.vstack(s.F), np.concatenate(s.M); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype("f").ravel()); me.loops.add(len(F)*3); me.loops.foreach_set("vertex_index", F.astype("i").ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F)*3, 3, dtype="i")); me.polygons.foreach_set("material_index", M.astype("i"))
        [me.materials.append(MATS[q]) for q in s.names]; me.polygons.foreach_set("use_smooth", np.full(len(F), smooth)); me.update(calc_edges=True); me.validate(); return me
KEY = {(.65, .64, .57): "tin", (.78, .77, .63): "tin", (.02, .02, .02): "epoxy", (.22, .22, .22): "steel", (.71, .5, .21): "gold", (.75, .46, .21): "resistor", (.44, .4, .32): "mark", (.12, .06, .04): "ceramic", (.66, .42, .01): "tantal", (.62, .15, .02): "tantband", (.02, .13, .49): "sleeve", (.09, .42, .17): "ledgreen", (.01, .01, .01): "epoxy", (.06, .06, .06): "epoxy", (.11, .11, .11): "tin", (.45, .01, 0.): "red", (.5, .5, .5): "ivory"}
def colour(c): return KEY[min(KEY, key=lambda k: sum((a - b)**2 for a, b in zip(k, c)))]
def obj(name, me, parent=None, T=None):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if T is not None: q = Matrix(T.tolist()); q.translation *= S; o.matrix_world = q
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix()
    return o
def sharp(me, deg=30): me.set_sharp_from_angle(angle=math.radians(deg))
# ------------------------------------------------------------------ circuit boards with drawn faces
def pcb(name, w, h, t, front, back, holes=(), side="fr4", outline=None):             # z = 0 back .. t front, middle at the origin
    from mathutils.geometry import tessellate_polygon
    if outline is None: r = .4; outline = [(sx*(w/2 - r) + r*math.cos(a), sy*(h/2 - r) + r*math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in [math.radians(a0 + 30*i) for i in range(4)]]
    L = [outline] + [[(x + r*math.cos(-2*math.pi*i/16), y + r*math.sin(-2*math.pi*i/16)) for i in range(16)] for x, y, r in holes]; P = [p for l in L for p in l]; tri = tessellate_polygon([[Vector((x, y, 0)) for x, y in l] for l in L]); n = len(P)
    V = [(x, y, t) for x, y in P] + [(x, y, 0) for x, y in P]; F, M = [], []
    for a, b, c in tri:
        A, B, C = P[a], P[b], P[c]
        if (B[0] - A[0])*(C[1] - A[1]) - (B[1] - A[1])*(C[0] - A[0]) < 0: b, c = c, b
        F += [(a, b, c), (n + a, n + c, n + b)]; M += [0, 1]
    base = 2*n; V += V[:]; k = 0                                                        # separate edge vertices keep the rim sharp
    for li, l in enumerate(L):
        m = len(l)
        for i in range(m): a, b = base + k + i, base + k + (i + 1) % m; F += [(a, a + n, b + n), (a, b + n, b)]; M += [2 if li == 0 else 3]*2
        k += m
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(c*S for c in v) for v in V], [], F); [me.materials.append(MATS[q]) for q in (front, back, side, "tin")]; me.polygons.foreach_set("material_index", M); uv = me.uv_layers.new().data
    for p in me.polygons:
        for li in p.loop_indices: x, y, _ = V[me.loops[li].vertex_index]; uv[li].uv = ((x/w + .5) if p.material_index != 1 else (-x/w + .5), y/h + .5)
    me.update(); return me
def card(name, w, h, m, z=0.): me = bpy.data.meshes.new(name); me.from_pydata([(-w/2*S, -h/2*S, z*S), (w/2*S, -h/2*S, z*S), (w/2*S, h/2*S, z*S), (-w/2*S, h/2*S, z*S)], [], [(0, 1, 2, 3)]); me.materials.append(MATS[m]); uv = me.uv_layers.new().data; [setattr(uv[i], "uv", q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; return me
Y = lambda d: 25.25 - d; PIN = [(s*12.7, Y(1.12 + 2.54*i)) for s in (-1, 1) for i in range(20)]
def esp_board():                                                                     # ESP32-S3 camera board; origin = middle of the 28 x 50.5 board, z = 0 its back
    p = pcb("esp_pcb", 28, 50.5, 1.6, "esp_front", "esp_back", [(x, y, .52) for x, y in PIN]); g = Geo(); t = 1.6
    g.comp("wroom", (0, Y(6.25), t), over={0: "maskblack", 1: "cansteel", 2: "tin"})
    for i in range(14): [g.solder(sx*9.15, Y(1.9 + 1.27*i), t, .5, .7) for sx in (-1, 1)]
    g.comp("fpc24", (0, Y(28.3), t), 180., over={0: "ivory"}); g.box((0, Y(25.0), t + 1.35), (15.6, 1.7, 1.3), "blackgloss", .15)
    for x in (-9.0, 9.0): g.comp("btn", (x, Y(36.5), t), 90., over={0: "epoxy", 1: "tin", 2: "steel"})
    for x, m in ((-3.6, "ledgreen"), (-1.9, "ledgreen"), (-.2, "ledgreen"), (1.5, "ledgreen")): g.comp("led0603", (x, Y(36.45), t), 90., over={0: "tin", 1: "ledclear", 2: m})
    g.box((3.8, Y(36.5), t + .45), (2.0, 2.0, .85), "white", .08); g.cyl((3.8, Y(36.5), t + .84), .72, .06, "ledclear", n=24)
    for x in (-5.8, 5.8): g.comp("usbc", (x, Y(46.6), t), 0., over={0: "gold", 1: "epoxy", 2: "usbsteel"})
    b = lambda n, x, d, r=0, **k: g.comp(n, (x, Y(d), 0), r, True, **k)
    b("msd", 0., 8.3, 180., over={0: "cansteel", 1: "epoxy", 2: "gold"}); b("qfn16", 5.8, 34.6); b("tant", 0, 39.6, 90.); b("sot223", -5.9, 39.4, 180.); b("sot23", -2.8, 32.6, 90.); b("sot23", -7.0, 32.6, 90.)
    for x, d, n, r in [(-2.8, 29.8, "c0603", 0), (-7.0, 29.8, "c0603", 0), (-2.8, 35.2, "c0603", 0), (-7.0, 35.2, "c0603", 0)] + [(1.6, 28.4 + 1.15*i, "r0402" if i not in (0, 5) else "c0402", 0) for i in range(7)] + [(6.2 + .0*i, 30.5 + 1.1*i, "c0402", 0) for i in range(2)] + [(-3.4, 45.3 + 1.1*i, "r0402", 0) for i in range(3)] + [(8.8, 33.0 + 1.1*i, "r0402", 90) for i in range(3)] + [(-3.0, 48.0, "r1206", 0)]: b(n, x, d, r)
    for x in (-5.8, 5.8): [g.solder(x + a*4.35, Y(d), 0, .5, .35, up=-1) for a in (-1, 1) for d in (42.6, 46.9)]
    return p, g.make("esp_parts"), shift(card("can", 15.5, 17.3, "can", 3.118 + t), Y(9.35))
def shift(me, y): me.transform(Matrix.Translation((0, y*S, 0))); return me
def camera_module():                                                                 # OV5640 with 160 degree lens after the seller's drawing; z = 0 is the front rim, looking along +z, cable leaves towards -y
    g = Geo(); g.box((0, 0, -8.87), (8.5, 8.5, 2.25), "lensblack", .25, seg=3); g.box((0, 0, -10.0), (8.3, 8.3, .2), "steel", .03); [g.box((a*3.6, b*3.6, -7.6), (.9, .9, .5), "lensblack", .15) for a in (-1, 1) for b in (-1, 1)]
    g.lathe(crease([(4.0, -7.9), (4.0, -5.8), (3.3, -5.8), (3.3, -3.0), (4.7, -3.0), (5.0, -2.75), (5.0, -.25), (4.78, 0), (4.35, 0), (4.2, -.18), (3.55, -.75), (3.5, -.95), (3.28, -.95), (3.28, -1.5), (2.7, -1.62), (2.7, -2.2), (2.0, -2.35), (2.0, -3.4), (1.15, -3.6), (1.15, -6), (1e-4, -6)]), "lensblack", n=72)
    for i in range(3): g.lathe([(3.35 + .035*math.cos(a), -5.3 + .8*i + .12*math.sin(a)) for a in np.linspace(0, 2*math.pi, 9)], "lensblack", n=48)
    r = 4.6; a1 = math.asin(3.26/r); dome = [(r*math.sin(a), r*math.cos(a) - r + .28) for a in np.linspace(1e-4, a1, 16)]; edge = dome[-1][1]; g.lathe(dome[::-1], "lensfront", n=72); r2 = 3.4; a2 = math.asin(2.6/r2); g.lathe([(3.26, edge), (3.26, edge), (2.62, edge - .12)] + [(r2*math.sin(a), edge - .12 - (r2 - r2*math.cos(a2)) + (r2 - r2*math.cos(a))*1. ) for a in np.linspace(a2, 1e-4, 12)], "lensfront", n=72)
    for z, q, rr, m in ((-2.1, 1.95, 3.0, "lensmid"), (-3.3, 1.12, 1.9, "lensback")): aa = math.asin(q/rr); g.lathe([(rr*math.sin(a), z + rr*math.cos(a) - rr*math.cos(aa)) for a in np.linspace(aa, 1e-4, 10)], m, n=48)
    return g.make("camera_module")
def strip(P, U, w, th, m, name, ends=None):                                          # flat cable: middle line P, width direction U (one per point)
    T, _, _ = frames(P); U = U - T*np.sum(U*T, 1)[:, None]; U /= np.linalg.norm(U, axis=1)[:, None]; N = np.cross(T, U); w = np.broadcast_to(w, len(P)); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; V, F, uv = [], [], []
    for sgn in (1, -1): V += list(P + U*w[:, None]/2 + N*sgn*th/2) + list(P - U*w[:, None]/2 + N*sgn*th/2)
    k = len(P)
    for i in range(k - 1): F += [(i, i + 1, k + i + 1, k + i), (2*k + i, 3*k + i, 3*k + i + 1, 2*k + i + 1), (i, 2*k + i, 2*k + i + 1, i + 1), (k + i, k + i + 1, 3*k + i + 1, 3*k + i)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v*S) for v in V], [], F); me.materials.append(MATS[m]); u = me.uv_layers.new().data
    for l in me.loops: i = l.vertex_index; u[l.index].uv = (1. if (i//k) % 2 == 0 else 0., d[i % k]/60.)
    me.update(); return me
def lamp_module():                                                                   # lamp board without cup and light sensor; x = towards the horns, front face z = 0, LED in the middle
    e, r = 18.2, 10.4; th = [math.radians(a) for a in range(90, 271, 6)]; out = [(r*math.cos(a), r*math.sin(a)) for a in th] + [(e - 2.8 + 2.8*math.cos(math.radians(a)), -r + 2.8 + 2.8*math.sin(math.radians(a))) for a in range(-90, 41, 13)] + [(e + 1.0 - 3.6*math.cos(math.radians(a)) + .2, -3.6*math.sin(math.radians(a))) for a in range(60, -61, -12)] + [(e - 2.8 + 2.8*math.cos(math.radians(a)), r - 2.8 + 2.8*math.sin(math.radians(a))) for a in range(-40, 91, 13)]
    out = [(x - 4.0, y) for x, y in out]; p = pcb("lamp_pcb", 29.4, 21.6, 1.6, "lamp_front", "lamp_back", [(11.6, 7.6, 1.1), (11.6, -7.6, 1.1)], outline=out); g = Geo()
    g.lathe(crease([(1e-4, 0), (3.9, 0), (4.0, .1), (4.0, 1.9), (3.85, 2.05), (3.15, 2.05), (2.6, 1.0), (1e-4, .9)]), "white", n=64); [g.box((sx*5.0, 0, .55), (2.6, 1.6, .25), "tin", .06) for sx in (-1, 1)]; g.box((0, 0, 1.05), (1.15, 1.15, .22), "led", .02); g.box((0, 0, .95), (2.2, 2.2, .08), "gold", .02); g.lathe([(3.1*math.cos(a)**.8 if a < 1.57 else 1e-4, 1.6 + 2.9*math.sin(a)) for a in np.linspace(0, math.pi/2, 18)], "silicone", n=56)
    for x, y, rr in ((8.6, 6.8, 0), (8.6, -2.6, 0), (6.6, -5.0, 180)): g.comp("sot23", (x, y, 0), rr + 90)
    g.comp("r0603", (9.0, .2, 0)); g.comp("c0805", (8.4, -8.6, 0), 90); g.comp("trim", (5.0, -8.6, 0), 90, scale=.62); g.solder(11.9 + 3.6, 7.6, -1.6, 1.7, 1.3, up=-1); g.solder(11.9 + 3.6, -7.6, -1.6, 1.7, 1.3, up=-1); return p, g.make("lamp_parts")
def pir_dome():                                                                      # AM312: moulded lens cap, 5.6 mm radius, 4.6 mm high, with rows of small lens fields
    n, k = 240, 70; th = np.linspace(0, 2*math.pi, n, endpoint=False); rows = [(0., .17, 1), (.17, .44, 6), (.44, .72, 11), (.72, .97, 14)]; V = []; 
    for i in range(k + 1):
        t = i/k; el = t*math.pi/2; rr = 5.45*math.cos(el)**.62 if t < 1 else 0.; zz = .5 + 4.3*math.sin(el)**1.15; u = 1 - t
        for a in th:
            d = 0.
            for u0, u1, m in rows:
                if u0 <= u < u1: c = (u - (u0 + u1)/2)/((u1 - u0)/2); f = ((a*m/(2*math.pi)) % 1)*2 - 1 if m > 1 else 0.; e = max(abs(c), abs(f)); d = .13*(1 - .55*(c*c + f*f)/1.1) - (.075 if e > .95 else 0.); break
            V.append(((rr + d*math.cos(el))*math.cos(a), (rr + d*math.cos(el))*math.sin(a), zz + d*math.sin(el)))
    F = [q for i in range(k) for j in range(n) for q in ((i*n + j, i*n + (j + 1) % n, (i + 1)*n + (j + 1) % n), (i*n + j, (i + 1)*n + (j + 1) % n, (i + 1)*n + j))]; g = Geo(); g.add(V, F, "hdpe"); g.lathe(crease([(5.3, .9), (5.95, .55), (6.1, .3), (6.1, -8), (1e-4, -8)]), "hdpe", n=72); return g.make("pir")
def braid(path, r=1.0, colour=("cordA", "cordB"), pitch=8.4, step=.36, strands=12, tracer=(0, 6)):      # woven cord sheath: strands run both ways and pass over and under each other
    P = smooth_path(path, step); T, U, W = frames(P); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; g = Geo(); ph = d/pitch*2*math.pi; rs = r*.30; rc = r - rs*.92
    for sgn in (1, -1):
        for i in range(strands):
            a = 2*math.pi*i/strands + sgn*ph; over = sgn*np.cos(2*strands*ph)*rs*.40; q = P + (U*np.cos(a)[:, None] + W*np.sin(a)[:, None])*(rc + over)[:, None]; tt = np.gradient(q, axis=0); tt /= np.linalg.norm(tt, axis=1)[:, None]; n = (q - P); n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(tt, n); c = np.linspace(0, 2*math.pi, 6, endpoint=False); wd = r*math.pi/strands*.98
            V = (q[:, None] + n[:, None]*(np.cos(c)*rs*.78)[None, :, None] + b[:, None]*(np.sin(c)*wd)[None, :, None]).reshape(-1, 3); k = len(P); I, J = np.meshgrid(np.arange(k - 1), np.arange(6), indexing="ij"); Q = (J + 1) % 6; A, B, C, D = I*6 + J, I*6 + Q, (I + 1)*6 + Q, (I + 1)*6 + J; g.add(V, np.stack([np.stack([A, B, C], -1), np.stack([A, C, D], -1)], 2).reshape(-1, 3)[:, ::-1], colour[1] if i in tracer and sgn == 1 else colour[0])
    g.tube(P, rc - rs*.5, colour[0], raw=True, n=6); return g
def overhand(at, r=1.0, size=2.3): t = np.linspace(.35, 2*math.pi + .1, 40); return [(at[0] + size*.62*(math.sin(a) + 2*math.sin(2*a))*.62, at[1] + size*.62*(math.cos(a) - 2*math.cos(2*a))*.62, at[2] - size*.75*math.sin(3*a)) for a in t]
