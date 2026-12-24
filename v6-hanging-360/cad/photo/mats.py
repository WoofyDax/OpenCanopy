"""Materials for the photo-like renderings (Cycles)."""
import bpy, os, math
class N:                                                           # small helper to write node trees as formulas
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
    def n(s, kind, **k): q = s.t.nodes.new("ShaderNode" + kind); [setattr(q, a, b) for a, b in k.items()]; return q
    def l(s, a, b): s.t.links.new(a, b)
    def set(s, inp, v): s.l(v, inp) if hasattr(v, "is_output") else setattr(inp, "default_value", v)
    def math(s, op, a, b=0., c=0.): q = s.n("Math", operation=op); [s.set(q.inputs[i], v) for i, v in enumerate((a, b, c)) if i < len(q.inputs)]; return q.outputs[0]
    def vm(s, op, a, b=(0, 0, 0), scale=None):
        q = s.n("VectorMath", operation=op); s.set(q.inputs[0], a)
        if op == "SCALE": s.set(q.inputs["Scale"], scale)
        elif op not in ("NORMALIZE", "LENGTH"): s.set(q.inputs[1], b)
        return q.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH") else q.outputs[0]
    def noise(s, vec, scale, detail=3., rough=.5, dim="3D", w=None):
        q = s.n("TexNoise", noise_dimensions=dim); q.inputs["Scale"].default_value = scale; q.inputs["Detail"].default_value = detail; q.inputs["Roughness"].default_value = rough
        if vec is not None and dim != "1D": s.l(vec, q.inputs["Vector"])
        if w is not None: s.set(q.inputs["W"], w)
        return next(o for o in q.outputs if o.enabled)
    def map(s, v, a, b, c, d): q = s.n("MapRange"); s.set(q.inputs[0], v); [setattr(q.inputs[i + 1], "default_value", x) for i, x in enumerate((a, b, c, d))]; return q.outputs[0]
    def mix(s, f, a, b): q = s.n("Mix", data_type="RGBA"); s.set(q.inputs[0], f); s.set(q.inputs[6], a); s.set(q.inputs[7], b); return q.outputs[2]
    def mixs(s, f, a, b): q = s.n("MixShader"); s.set(q.inputs[0], f); s.l(a, q.inputs[1]); s.l(b, q.inputs[2]); return q.outputs[0]
    def bsdf(s, rgb=(.5, .5, .5), rough=.5, metal=0., normal=None, **k):
        q = s.n("BsdfPrincipled"); s.set(q.inputs["Base Color"], (*rgb, 1) if isinstance(rgb, tuple) else rgb); s.set(q.inputs["Roughness"], rough); s.set(q.inputs["Metallic"], metal)
        if normal is not None: s.l(normal, q.inputs["Normal"])
        for a, v in k.items(): s.set(q.inputs[a.replace("_", " ")], v)
        return q.outputs[0]
    def done(s, sh): s.l(sh, s.out.inputs["Surface"]); return s.m
    def obj(s): return s.n("TexCoord").outputs["Object"]
    def bevel(s, r, k=4): q = s.n("Bevel", samples=k); q.inputs["Radius"].default_value = r; return q.outputs[0]
def rgb(h): return tuple(((int(h[i:i + 2], 16)/255 + .055)/1.055)**2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16)/255/12.92 for i in (1, 3, 5))
def printed(name, col, rough=.52, layer=.0002, amp=.40, bevel=.0005, spec=.42, band=.85):
    """3D-printed plastic: 0.2 mm layer lines on walls, 0.42 mm diagonal lines on level faces, small differences from layer to layer."""
    s = N(name); o = s.obj(); sp = s.n("SeparateXYZ"); s.l(o, sp.inputs[0]); x, y, z = sp.outputs; nb = s.bevel(bevel); sn = s.n("SeparateXYZ"); s.l(nb, sn.inputs[0]); level = s.map(s.math("ABSOLUTE", sn.outputs[2]), .80, .93, 0., 1.)
    wob = s.noise(o, 60., 2.); zz = s.math("DIVIDE", s.math("ADD", z, s.math("MULTIPLY", wob, .00003)), layer); f = s.math("SUBTRACT", s.math("MULTIPLY", s.math("FRACT", zz), 2.), 1.); per = s.noise(None, 1., 0., dim="1D", w=s.math("MULTIPLY", s.math("FLOOR", zz), .73)); slow = s.noise(None, 1., 5., .62, dim="1D", w=s.math("ADD", s.math("MULTIPLY", z, 1150.), s.math("MULTIPLY", wob, .35)))      # bands a few layers high, as real prints have
    tilt = s.math("MULTIPLY", s.math("ADD", s.math("POWER", f, 3.), s.math("ADD", s.math("MULTIPLY", s.math("SUBTRACT", per, .5), .5), s.math("MULTIPLY", s.math("SUBTRACT", slow, .5), band))), s.math("MULTIPLY", s.math("SUBTRACT", 1., level), amp)); up = s.n("CombineXYZ"); s.l(tilt, up.inputs[2])
    d = s.math("DIVIDE", s.math("ADD", x, y), .00042*1.4142); g = s.math("POWER", s.math("SUBTRACT", s.math("MULTIPLY", s.math("FRACT", d), 2.), 1.), 3.); t2 = s.math("MULTIPLY", g, s.math("MULTIPLY", level, amp*.6)); fl = s.n("CombineXYZ"); s.l(t2, fl.inputs[0]); s.l(t2, fl.inputs[1])
    nn = s.vm("NORMALIZE", s.vm("ADD", s.vm("ADD", nb, up.outputs[0]), fl.outputs[0])); fine = s.n("Bump"); fine.inputs["Strength"].default_value = .10; fine.inputs["Distance"].default_value = .00005; s.l(s.noise(o, 5200., 2.), fine.inputs["Height"]); s.l(nn, fine.inputs["Normal"])
    v = s.math("ADD", s.math("MULTIPLY", s.math("SUBTRACT", per, .5), .30), s.math("ADD", s.math("MULTIPLY", s.math("SUBTRACT", slow, .5), .62), s.math("MULTIPLY", s.math("SUBTRACT", s.noise(o, 42., 6., .6), .5), .55))); dark = tuple(c*.72 for c in col); lite = tuple(min(1, c*1.30 + .002) for c in col); c = s.mix(s.math("ADD", v, .5), (*dark, 1), (*lite, 1))
    return s.done(s.bsdf(c, s.math("ADD", rough, s.math("MULTIPLY", s.math("SUBTRACT", s.noise(o, 170., 5., .65), .5), .42)), 0., fine.outputs[0], Specular_IOR_Level=spec))
def plastic(name, col, rough=.4, grain=0., bevel=0., scale=3500., coat=0., **k):
    s = N(name); o = s.obj(); nb = s.bevel(bevel) if bevel else None
    if grain:
        b = s.n("Bump"); b.inputs["Strength"].default_value = grain; b.inputs["Distance"].default_value = .00006; s.l(s.noise(o, scale, 3.), b.inputs["Height"])
        if nb: s.l(nb, b.inputs["Normal"])
        nb = b.outputs[0]
    return s.done(s.bsdf(col, s.map(s.noise(o, 400., 3.), .3, .7, max(.02, rough - .07), rough + .09), 0., nb, Coat_Weight=coat, Coat_Roughness=.12, **k))
def metal(name, col, rough=.28, grain=.05, scale=2600., aniso=0.):
    s = N(name); o = s.obj(); b = s.n("Bump"); b.inputs["Strength"].default_value = grain; b.inputs["Distance"].default_value = .00006; s.l(s.noise(o, scale, 4.), b.inputs["Height"]); dk = tuple(c*.93 for c in col)
    return s.done(s.bsdf(s.mix(s.noise(o, 700., 4.), (*dk, 1), (*col, 1)), s.map(s.noise(o, 260., 5.), .3, .7, max(.05, rough - .05), rough + .07), 1., b.outputs[0], Anisotropic=aniso))
def art(name, folder, coat=.35, bump=.5):                          # circuit board or label from the drawn pictures
    s = N(name); im = lambda f, cs: s.n("TexImage", image=bpy.data.images.load(os.path.join(folder, f)), interpolation="Cubic"); a = im(name + ".png", 0); b = im(name + "_m.png", 1); b.image.colorspace_settings.name = "Non-Color"; sp = s.n("SeparateColor"); s.l(b.outputs[0], sp.inputs[0]); o = s.obj()
    bp = s.n("Bump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .00005; s.l(sp.outputs[2], bp.inputs["Height"]); rg = s.math("ADD", sp.outputs[1], s.math("MULTIPLY", s.math("SUBTRACT", s.noise(o, 500., 4.), .5), .16))
    return s.done(s.bsdf(a.outputs[0], rg, sp.outputs[0], bp.outputs[0], Coat_Weight=s.math("MULTIPLY", s.math("SUBTRACT", 1., sp.outputs[0]), coat), Coat_Roughness=.16))
def acrylic(name, tint=(.985, .995, .990), dust=.05):              # real refraction and reflection; light and shadow rays go straight through so the inside is lit
    s = N(name); o = s.obj(); gl = s.n("BsdfGlass"); gl.inputs["IOR"].default_value = 1.49; gl.inputs["Color"].default_value = (*tint, 1); gl.inputs["Roughness"].default_value = 0.; tr = s.n("BsdfTransparent"); tr.inputs[0].default_value = (.93, .95, .94, 1); lp = s.n("LightPath"); straight = s.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"])
    df = s.n("BsdfDiffuse"); df.inputs[0].default_value = (.62, .62, .58, 1); vo = s.n("TexVoronoi"); vo.inputs["Scale"].default_value = 420.; s.l(o, vo.inputs["Vector"]); spk = s.math("MULTIPLY", s.math("LESS_THAN", vo.outputs[0], .055), s.math("GREATER_THAN", s.noise(o, 90., 2.), .54)); film = s.math("MULTIPLY", s.map(s.noise(o, 26., 5., .62), .50, .78, 0., 1.), dust*.45)
    return s.done(s.mixs(straight, s.mixs(s.math("ADD", s.math("MULTIPLY", spk, .28), film), gl.outputs[0], df.outputs[0]), tr.outputs[0]))
def glass(name, ior=1.5, tint=(1, 1, 1), rough=0., film=0.):       # small optics and water; film = thickness of an anti-reflection coat in nanometres
    s = N(name); q = s.n("BsdfPrincipled"); q.inputs["Base Color"].default_value = (*tint, 1); q.inputs["Roughness"].default_value = rough; q.inputs["IOR"].default_value = ior; q.inputs["Transmission Weight"].default_value = 1.
    if film: q.inputs["Thin Film Thickness"].default_value = film; q.inputs["Thin Film IOR"].default_value = 1.9
    tr = s.n("BsdfTransparent"); lp = s.n("LightPath"); return s.done(s.mixs(s.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), q.outputs[0], tr.outputs[0]))
def cloth(name, col, rough=.72, clip=None):                        # nylon strands; 'clip' hides everything below a moving height (cords being drawn out)
    s = N(name); o = s.obj(); b = s.bsdf(s.mix(s.noise(o, 900., 3.), (*[c*.7 for c in col], 1), (*[c*1.25 for c in col], 1)), rough, 0., None, Sheen_Weight=.35, Sheen_Roughness=.4, Specular_IOR_Level=.35); return s.done(cut(s, b, clip) if clip else b)
def cut(s, b, clip):
    g = s.n("NewGeometry"); sp = s.n("SeparateXYZ"); s.l(g.outputs["Position"], sp.inputs[0]); v = s.n("Value"); v.label = clip; v.name = "clip"; v.outputs[0].default_value = -9. if clip == "below" else 9.
    return s.mixs(s.math("LESS_THAN" if clip == "below" else "GREATER_THAN", sp.outputs[2], v.outputs[0]), b, s.n("BsdfTransparent").outputs[0])
def wire(name, col, clip="above"): s = N(name); b = s.bsdf(col, s.map(s.noise(s.obj(), 500., 2.), .3, .7, .30, .46), 0., None, Specular_IOR_Level=.5); return s.done(cut(s, b, clip))
def hdpe(name): s = N(name); return s.done(s.bsdf((.80, .80, .765), .34, 0., None, Subsurface_Weight=.7, Subsurface_Radius=(1, .9, .75), Subsurface_Scale=.0022, Specular_IOR_Level=.45))
def lamp(name, col, strength=0.): s = N(name); b = s.bsdf((.12, .11, .10), .3, .6); q = s.t.nodes[-1]; q = next(n for n in s.t.nodes if n.type == "BSDF_PRINCIPLED"); q.inputs["Emission Color"].default_value = (*col, 1); q.inputs["Emission Strength"].default_value = strength; return s.done(b)
def stripboard(name):                                              # brown paper laminate; on the copper side 2 mm strips with bare gaps
    s = N(name); o = s.obj(); sp = s.n("SeparateXYZ"); s.l(o, sp.inputs[0]); g = s.n("NewGeometry"); fib = s.noise(s.vm("MULTIPLY", o, (900., 90., 900.)), 1., 4.); c = s.mix(fib, (.30, .165, .060, 1), (.44, .265, .105, 1)); return s.done(s.bsdf(c, s.map(fib, .3, .7, .30, .44), 0., None, Coat_Weight=.15, Coat_Roughness=.2))
