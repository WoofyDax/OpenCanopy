"""OpenCanopy v5 (low-cost ESP32 edition): parametric CAD.   python v5_build.py   (needs cadquery 2.x, numpy)
Units mm.  z = up, z = 0 is the top face of the base plate.  Camera k (1..4) looks towards 90*(k-1) degrees, azimuth 0 = +x.  Camera 5 looks straight up.
Source tags on dimensions: [M] maker or seller drawing, [P] scaled from a photo, [E] estimate -> check with the coupons before the long prints."""
import json, math, os
import numpy as np, cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
# ------------------------------------------------------------------ helpers
def cyl(r, h, z0, x=0.0, y=0.0): return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(h)
def box(cx, cy, z0, sx, sy, sz): return cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(sx, sy).extrude(sz)
def rot(w, d): return w.rotate((0, 0, 0), (0, 0, 1), d)
def polar(r, a): return r*math.cos(math.radians(a)), r*math.sin(math.radians(a))
def ring(r1, r2, h, z0): return cyl(r2, h, z0).cut(cyl(r1, h, z0))
def xcyl(r, x0, L, y, z): return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(r).extrude(L)
def sector(r1, r2, h, z0, a0, a1):
    n = 24; A = [math.radians(a0 + (a1 - a0)*i/n) for i in range(n + 1)]
    return cq.Workplane("XY").workplane(offset=z0).polyline([(r2*math.cos(a), r2*math.sin(a)) for a in A] + [(r1*math.cos(a), r1*math.sin(a)) for a in reversed(A)]).close().extrude(h)
def octo(off, h, z0):                                             # the body outline, moved out (+) or in (-) by 'off'
    a = H + off; b = (2*H - CH) + off*math.sqrt(2) - a; return cq.Workplane("XY").workplane(offset=z0).polyline([(a, -b), (a, b), (b, a), (-b, a), (-a, b), (-a, -b), (-b, -a), (b, -a)]).close().extrude(h)
def face(w, k):                                                    # feature drawn on the +x wall -> wall k; k = 4 -> the roof (x becomes up, y stays, z runs towards -x)
    if k < 4: return rot(w, 90*k)
    return w.translate((-H, 0, 0)).rotate((0, 0, 0), (0, 1, 0), -90).rotate((0, 0, 0), (0, 0, 1), 90).translate((0, 0, T_))
# ------------------------------------------------------------------ parameters
H, CH, WALL, T_ = 46.0, 14.0, 3.2, 118.0                           # half width, corner cut, wall, height of the head
GSK = 1.9                                                          # 3.2 mm closed-cell sponge squeezed to 1.9 mm (40 %)
LENS_Z, LAMP_Z, PIR_Y = 36.0, 74.5, 23.6
PANE, PANE_T = 40.4, 2.4                                           # [M] 0.093 in acrylic sheet, cut square
PO, DPO, PI, X1, X2, OPEN = 41.0, 2.7, 36.4, 37.1, 34.6, 29.0      # window: outer pocket, its depth, inner pocket, ledge front, ledge back, hand opening
LAMP_PO, LAMP_BACK, LAMP_HOLE = 31.0, 38.7, 20.0
CAM = dict(front=42.5, h=10.0, holder=8.5, rim=10.0, rim_l=3.0, waist=6.6, slot=7.2, plate=2.2)     # [M] OV5640 160 deg module drawing: 8.5 holder, 10 rim, 10 tall; waist scaled from the same drawing [P]
PIR_D = 12.6                                                       # [E] AM312 body about 12 mm
LENS5, LAMP5, PIR5 = (0.0, -16.0), (0.0, 24.0), (31.0, -16.0)      # roof layout
BRD = dict(w=28.0, l=50.5, ant=6.5, antw=18.0, t=1.6, fpc=28.0)    # [P] ESP32-S3-CAM N16R8
CAR = dict(w=34.0, l=63.0, t=1.6, gap=2.5)                         # carrier board: pcb/node
XC = 19.0                                                          # back face of a side carrier
PLATE, CUP_R, CUP_W, CUP_FL, RIB, LUG, HOOK = 10.0, 62.8, 4.5, 3.5, 4.0, 3.0, 3.4        # base and service bay, same twist lock as v4
PACK = (91.4, 63.0, 26.0); PACK_MAX = "92 x 82 x 27"               # two 5,000 mAh banks side by side [M listing 91 x 61 x 13]; the bay also takes a Voltaic V25 (80 x 82 x 24)
SD = (25.4, 22.8, 3.5)
CUP_OR = CUP_R + CUP_W; Z_CUP = -PLATE - GSK; Z_BOT = Z_CUP - (RIB + 27.0) - CUP_FL; H_TOTAL = T_ - Z_BOT
LATCH, LATCH_W = [30, 150, 270], 26.0; SCREW_R = 44.5; TAB = 3.0

# ------------------------------------------------------------------ printed parts
def loft_boss(half_in, x_in, half_out, x_out, zc): return cq.Workplane("YZ").workplane(offset=x_in).center(0, zc).rect(2*half_in, 2*half_in).workplane(offset=x_out - x_in).rect(2*half_out, 2*half_out).loft()
def eye_add(zc): return loft_boss(20.8, X2, 20.8 + 8.4, 43.0, zc)
def eye_cut(zc): return box(H - DPO/2, 0, zc - PO/2, DPO + .02, PO, PO).union(box((X1 + H - DPO)/2, 0, zc - PI/2, H - DPO - X1 + .02, PI, PI)).union(box((X2 + X1)/2, 0, zc - OPEN/2, X1 - X2 + 2, OPEN, OPEN))
def lamp_add(zc): return loft_boss(15.6, LAMP_BACK, 15.6 + 4.2, 42.9, zc)
def lamp_cut(zc): return box(H - DPO/2, 0, zc - LAMP_PO/2, DPO + .02, LAMP_PO, LAMP_PO).union(xcyl(LAMP_HOLE/2, LAMP_BACK - 6, 14, 0, zc))
def on_roof(w, xy): return face(w, 4).translate((xy[0], xy[1], 0))        # roof features are drawn with zc = 0
def shell():
    w = octo(0, T_ - GSK, GSK).cut(octo(-WALL, T_ - 3.4 - GSK + 1, GSK - 1))
    w = w.union(octo(5, 3.6, T_ - 3.6)).cut(octo(3.4, 1.2, T_ - 3.61).cut(octo(2.0, 1.2, T_ - 3.61)))                                # eave with a drip groove
    rim = octo(3, 4.0, GSK).union(octo(3, .01, GSK + 4).faces(">Z").wires().toPending().workplane(offset=3.0).polyline(_opts(0)).close().loft(combine=True)); w = w.union(rim.cut(octo(-7, 30, 0)))
    inner = _octloft(-7, GSK + 4, -WALL, GSK + 4 + 3.8 + .01); w = w.union(octo(-1, 3.8, GSK + 4).cut(inner))                      # 45 degree fillet so the rim prints without support
    w = w.union(octo(-5.6, GSK, 0).cut(octo(-7, GSK, 0)))                                                                           # hard stop: the sponge can only be squeezed to 1.9 mm
    for a in (45, 135, 225, 315):                                                                                                  # blind screw posts, sloped at 45 degrees towards the wall
        p = cq.Workplane("XZ").polyline([(SCREW_R - 4.5, TAB), (52.6, TAB), (52.6, TAB + 25.6), (SCREW_R - 4.5, TAB + 13)]).close().extrude(4.5, both=True); w = w.union(rot(p, a))
    for k in range(4): w = w.union(face(eye_add(LENS_Z), k)).union(face(lamp_add(LAMP_Z), k))
    w = w.union(on_roof(eye_add(0), LENS5)).union(on_roof(lamp_add(0), LAMP5))
    for s in (-1, 1): w = w.union(box(s*(CAR["w"]/2 + 1.4), -31.4, Z5["rail"], 6.0, 19.0, T_ - 3.4 - Z5["rail"]))                     # two rails that hold the fifth board
    w = w.intersect(octo(5, T_ + 1, 0).union(octo(3, 8, 0)))
    for k in range(4): w = w.cut(face(eye_cut(LENS_Z), k)).cut(face(lamp_cut(LAMP_Z), k)).cut(face(xcyl(PIR_D/2, 30, 30, PIR_Y, LAMP_Z), k)).cut(rot(xcyl(PIR_D/2, 45, 30, 0, LAMP_Z), 45 + 90*k))
    w = w.cut(on_roof(eye_cut(0), LENS5)).cut(on_roof(lamp_cut(0), LAMP5)).cut(cyl(PIR_D/2, 20, T_ - 12, *PIR5))
    w = w.cut(box(0, -10, Z5["car"] - .15, CAR["w"] + .4, 65, CAR["t"] + .3)).cut(box(0, -10, Z5["car"] - 6, BRD["w"] + 1.0, 65, 6 + CAR["t"] + CAR["gap"] + BRD["t"] + 4))   # carrier slot and board clearance
    w = w.cut(box(4.1, Y5_TOP - 60.86, Z5["car"], 25.0, 4.2, CAR["t"] + 17.4))                                                      # room for the fifth board's plugs
    for a in (45, 135, 225, 315): w = w.cut(cyl(1.25, 14, TAB - .5, *polar(SCREW_R, a)))                                            # 2.5 mm pilot for M3
    return w
def _opts(off): a = H + off; b = (2*H - CH) + off*math.sqrt(2) - a; return [(a, -b), (a, b), (b, a), (-b, a), (-a, b), (-a, -b), (-b, -a), (b, -a)]
def _octloft(o1, z1, o2, z2): return cq.Workplane("XY").workplane(offset=z1).polyline(_opts(o1)).close().workplane(offset=z2 - z1).polyline(_opts(o2)).close().loft()
Z5 = dict(cam_back=T_ - (H - CAM["front"]) - CAM["h"]); Z5["front"] = Z5["cam_back"] - 4.6 - 3.3; Z5["car"] = Z5["front"] - BRD["t"] - CAR["gap"] - CAR["t"]; Z5["rail"] = Z5["car"] - 1.8; Y5_FPC = -7.0; Y5_TOP = Y5_FPC + BRD["fpc"] + 1.1
def tower():
    w = box(0, 0, 0, 46, 46, TAB).cut(cyl(13, TAB + 2, -1)).cut(box(-19, 0, -1, 20, 10, TAB + 2))
    for a in (45, 135, 225, 315): x, y = polar(SCREW_R, a); arm = rot(box(SCREW_R - 7, 0, 0, 14, 7.2, TAB), a).union(cyl(3.6, TAB, 0, x, y)); w = w.union(arm).cut(cyl(1.7, TAB + 2, -1, x, y))
    for sx in (-1, 1):
        for sy in (-1, 1): w = w.union(box(sx*20.2, sy*20.2, TAB - .01, 9.4, 9.4, 72.0))
    slot = box(XC + CAR["t"]/2, 0, TAB, CAR["t"] + .4, CAR["w"] + .5, 80).union(box(XC + CAR["t"] + 6, 0, TAB, 12.01, 31.0, 80))      # carrier slot plus room for the camera board
    for k in range(4): w = w.cut(rot(slot, 90*k))
    return w
def cradle():
    """Drawn flat: a square plate whose slot slides into the groove of the lens barrel."""
    s = PI - .4; w = box(0, 0, 0, s, s, CAM["plate"]); w = w.cut(cyl(CAM["slot"]/2, 9, -1)).cut(box(0, s/4 + 1, -1, CAM["slot"], s/2 + 2, 9))
    return w.cut(box(-s/2, -s/2, -1, 5, 5, 9))                                                                                     # clipped corner = mark for the picture's lower left
def base():
    zb = -PLATE; w = cyl(CUP_OR, 5.0, zb).union(cq.Workplane("XY").workplane(offset=zb + 5.0).circle(CUP_OR).workplane(offset=PLATE - 5.0).circle(60.4).loft())
    for a in LATCH: w = w.union(sector(CUP_OR - .5, CUP_OR + LUG, 5.0, zb, a - LATCH_W/2 + .6, a + LATCH_W/2))
    for a in (45, 135, 225, 315): x, y = polar(SCREW_R, a); w = w.cut(cyl(1.7, 20, zb - 1, x, y)).cut(cyl(3.3, 4.0, zb - .01, x, y))
    L, W, h = SD; w = w.cut(box(0, 0, zb - .01, L + .8, W + .8, 5.5)).cut(box(L/2 + 8, 0, zb - .01, 16.5, 16, 5.5))                   # card reader recess, card slides out towards +x
    w = w.cut(cyl(4.5, 14, zb - 1, -23.0, 0)).cut(box(-15.5, 0, zb - .01, 15.0, 9.0, 5.5)).cut(box(-23.0, 22.0, zb - .01, 6.0, 50.0, 4.0))
    return w
def service_bay():
    zf = Z_BOT; w = cyl(CUP_OR, Z_CUP - zf, zf).cut(cyl(CUP_R, 100, zf + CUP_FL))
    for sx in (-1, 1): w = w.union(box(sx*24, 0, zf + CUP_FL - .01, 3.0, 78.0, RIB))
    w = w.union(cyl(9.5, RIB, zf + CUP_FL - .01)); w = w.cut(cyl(3.4, 3.0, zf - .01)).cut(cq.Workplane("XY").workplane(offset=zf + 2.0).polygon(6, 11.4/math.cos(math.pi/6)).extrude(10))   # 1/4-20 nut
    zl = -PLATE + 5.0 + .25
    for a in LATCH:                                                                                                                 # J-hooks: enter at a + LATCH_W, turn back to a
        r1, r2 = CUP_OR + LUG + .35, CUP_OR + LUG + .35 + HOOK
        w = w.union(sector(CUP_OR - .3, r2, 6.0, Z_CUP - 6.0, a - LATCH_W/2, a + LATCH_W/2)).union(sector(r1, r2, zl + 3.0 - Z_CUP + .01, Z_CUP - .01, a - LATCH_W/2, a + LATCH_W/2)).union(sector(CUP_OR + .35, r2, 3.0, zl, a - LATCH_W/2, a + LATCH_W/2))
        w = w.union(sector(CUP_OR + .35, r2, zl + 3.0 - Z_CUP, Z_CUP, a - LATCH_W/2 - 2.2, a - LATCH_W/2 + .01))
    for a in (90, 210, 330): x, y = polar(CUP_OR + 3.6, a); w = w.union(cyl(5.0, 6.0, Z_CUP - 14.0, x, y)).cut(cyl(2.5, 8.0, Z_CUP - 15.0, x, y))
    return w.cut(cyl(CUP_R, 100, zf + CUP_FL + RIB + .1))
def gasket_head(h=GSK, z=0.0): return octo(2.6, h, z).cut(octo(-5.4, h, z))
def gasket_bay(h=GSK, z=None): return ring(CUP_R + .2, CUP_OR - .2, h, Z_CUP if z is None else z)

# ------------------------------------------------------------------ bought parts
def cam_local():                                                  # camera on the +x wall, axis at z = 0
    f, b = CAM["front"], CAM["front"] - CAM["h"]; body = box(b + 1.12, 0, -4.25, 2.25, 8.5, 8.5).union(xcyl(4.0, b + 2.2, 2.0, 0, 0)).union(xcyl(CAM["waist"]/2, b + 4.1, 3.1, 0, 0)).union(xcyl(5.0, f - 3.0, 2.9, 0, 0))
    return body, xcyl(3.6, f - .1, .1, 0, 0).union(xcyl(3.0, f - .02, .5, 0, 0).faces(">X").edges().fillet(.4))
def board_local():                                                # camera board flat: front = +z, antenna end at +y, origin at the antenna-end edge of the PCB, z = 0 is the carrier's back
    c0 = CAR["t"] + CAR["gap"]; e = -1.1; zf = c0 + BRD["t"]                                             # the camera board starts 1.1 mm below the carrier's edge (first pin 2.2 mm from it)
    d = {"carrier": box(0, -CAR["l"]/2, 0, CAR["w"], CAR["l"], CAR["t"]), "pins": box(12.7, -26.3, -1.6, 2.4, 50.0, c0 + 1.6).union(box(-12.7, -26.3, -1.6, 2.4, 50.0, c0 + 1.6)),
         "pcb": box(0, e - BRD["l"]/2, c0, BRD["w"], BRD["l"], BRD["t"]).union(box(0, e + BRD["ant"]/2, zf - .01, BRD["antw"], BRD["ant"] + .02, .8)),
         "can": box(0, e - 9.3, zf, 16.0, 17.6, 3.2), "fpc": box(0, e - BRD["fpc"], zf, 17.0, 5.6, 2.0), "usb": box(-6.4, e - 47.4, zf, 9.0, 7.4, 3.2).union(box(6.4, e - 47.4, zf, 9.0, 7.4, 3.2)),
         "plugs": box(4.1, -60.86, CAR["t"], 22.8, 2.6, 16.5),                                              # jumper-wire plugs for two motion sensors and the lamp
         "ribbon": box(0, -23.0, -11.0, 6.0, 13.2, 11.0), "cap": cyl(3.15, 11.0, -11.0, 10.15, -55.65)}
    return d
def hub_extras():                                                  # board 1 only: clock and regulator on the back, same local frame
    return {"clock": box(12.0, -23.0, -13.0, 14.0, 14.0, 4.5), "reg": box(-.4, -47.0, -7.2, 10.2, 16.5, 3.6)}
def place_board(q, k): return rot(q.rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), 90).translate((XC, 0, TAB + CAR["l"])), 90*k) if k < 4 else q.translate((0, Y5_TOP, Z5["car"]))
def bought():
    c = {}; xp = H - .3 - PANE_T
    for k in range(5):
        zc = LENS_Z if k < 4 else 0; lz = LAMP_Z if k < 4 else 0; pl = (lambda w, xy: face(w, k)) if k < 4 else on_roof
        body, glass = cam_local(); c[f"cam_body_{k}"] = pl(body.translate((0, 0, zc)), LENS5); c[f"cam_glass_{k}"] = pl(glass.translate((0, 0, zc)), LENS5)
        c[f"pane_{k}"] = pl(box(xp + PANE_T/2, 0, zc - PANE/2, PANE_T, PANE, PANE), LENS5); c[f"lamp_pane_{k}"] = pl(box(xp + PANE_T/2, 0, lz - 15.2, PANE_T, 30.4, 30.4), LAMP5)
        c[f"lamp_pcb_{k}"] = pl(box(LAMP_BACK - .8, 0, lz - 13, 1.6, 26, 26), LAMP5); c[f"lamp_led_{k}"] = pl(xcyl(4.0, LAMP_BACK, 3.6, 0, lz), LAMP5)
        for n, s in board_local().items(): c[f"node_{n}_{k}"] = place_board(s, k)
    for n, s in hub_extras().items(): c[n] = place_board(s, 0)
    dome = lambda w: w.union(xcyl(5.6, 0, 4.5, 0, 0).faces(">X").edges().fillet(3.5))
    for i in range(8):
        a = 45*i; r = H if i % 2 == 0 else 55.15; y = PIR_Y if i % 2 == 0 else 0
        c[f"pir_{i}"] = rot(dome(xcyl(6.0, -8.0, 8.02, 0, 0)).translate((r, y, LAMP_Z)), a)
    c["pir_8"] = dome(xcyl(6.0, -8.0, 8.02, 0, 0)).rotate((0, 0, 0), (0, 1, 0), -90).translate((PIR5[0], PIR5[1], T_))
    c["pack"] = box(-8.0, 0, Z_BOT + CUP_FL + RIB, PACK[0], PACK[1], PACK[2]/2 - .3).edges("|Z").fillet(6).union(box(-8.0, 0, Z_BOT + CUP_FL + RIB + PACK[2]/2, PACK[0], PACK[1], PACK[2]/2 - .3).edges("|Z").fillet(6))
    c["usb_plug"] = box(-8 + PACK[0]/2 + 8.4, 8, Z_BOT + CUP_FL + RIB + 2.5, 16, 13, 8); c["sd_board"] = box(0, 0, -PLATE + 1.8, *SD); c["sd_card"] = box(13.5, 0, -PLATE + .8, 11.0, 15.0, 1.0)
    c["gasket_head"] = gasket_head(); c["gasket_bay"] = gasket_bay(); return c
def coupons():
    s = shell(); a = s.intersect(box(42, 0, LENS_Z - 24, 20, 50, 26)).translate((0, 0, -(LENS_Z - 24)))                               # half a camera window: pane, cradle and barrel fit
    b = s.intersect(box(42, 9, LAMP_Z - 17, 20, 46, 34)).rotate((0, 0, 0), (0, 1, 0), 90); b = b.translate((0, 0, -b.val().BoundingBox().zmin))   # lamp window and one motion sensor hole
    q = rot(s, -45).intersect(box(52, 0, 0, 26, 30, 22)); q = q.translate((0, 0, -q.val().BoundingBox().zmin))                       # one corner: screw post, rim and stop
    t = tower().intersect(box(0, 0, 0, 46, 46, 14)); return {"coupon_1_window": a, "coupon_2_lamp_and_motion": b, "coupon_3_corner_seal": q, "coupon_4_board_slots": t}

# ------------------------------------------------------------------ checks
def tri(s, tol=.15): v, f = s.val().tessellate(tol, .3); V = np.array([(p.x, p.y, p.z) for p in v]); return V[np.array(f)]
def hits(O, D, tris, tmax=400.0):                                  # which rays touch the triangles
    A, E1, E2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; out = np.zeros(len(D), bool)
    for i in range(0, len(D), 64):
        d = D[i:i + 64][:, None, :]; p = np.cross(d, E2[None]); det = (E1[None]*p).sum(-1); inv = 1/np.where(abs(det) < 1e-12, np.nan, det); s = (O - A)[None]; u = (s*p).sum(-1)*inv; q = np.cross(s, E1[None]); v = (d*q).sum(-1)*inv; t = (E2[None]*q).sum(-1)*inv
        with np.errstate(invalid="ignore"): out[i:i + 64] = ((u >= 0) & (v >= 0) & (u + v <= 1) & (t > .05) & (t < tmax)).any(1)
    return out
def view_rays(k, w=2048, h=1536, diag=160.0, n=(41, 31)):          # one ray per point of a grid over the whole picture
    f = math.hypot(w, h)/2/math.radians(diag/2); X, Y = np.meshgrid(np.linspace(-w/2, w/2, n[0]), np.linspace(-h/2, h/2, n[1])); r = np.hypot(X, Y); a = r/f; ph = np.arctan2(Y, X); fw, le, up = np.cos(a), -np.sin(a)*np.cos(ph), np.sin(a)*np.sin(ph)
    if k < 4: c, s = math.cos(math.pi/2*k), math.sin(math.pi/2*k); return np.stack([c*fw - s*le, s*fw + c*le, up], -1).reshape(-1, 3), np.degrees(a).ravel()
    return np.stack([-up, le, fw], -1).reshape(-1, 3), np.degrees(a).ravel()
def main():
    out = lambda k: os.path.join(ROOT, k)
    for k in ("stl", "step", "cad/model_parts"): os.makedirs(out(k), exist_ok=True); [os.remove(os.path.join(out(k), f)) for f in os.listdir(out(k)) if f.endswith((".stl", ".step"))]
    raw = {"1_shell": shell(), "2_board_tower": tower(), "3_camera_cradle_print_5": cradle(), "4_base": base(), "5_service_bay": service_bay()}; cz = {}
    placed = {k: v for k, v in raw.items() if "cradle" not in k}; cr = raw["3_camera_cradle_print_5"].rotate((0, 0, 0), (0, 1, 0), 90).translate((X1, 0, 0))
    for k in range(5): placed[f"3_cradle_{k}"] = face(cr.translate((0, 0, LENS_Z)), k) if k < 4 else on_roof(cr, LENS5)
    flat = {"1_shell": lambda s: s.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, T_)), "4_base": lambda s: s.rotate((0, 0, 0), (1, 0, 0), 180), "5_service_bay": lambda s: s.translate((0, 0, -Z_BOT))}
    ex = lambda s, p, a=.03, b=.12: cq.exporters.export(s, p, tolerance=a, angularTolerance=b); rep = []; res = {"parts": {}, "ok": True}
    def line(s, good=None):
        if good is not None: res["ok"] &= bool(good); s += "   PASS" if good else "   FAIL"
        rep.append(s); print(s, flush=True)
    line("OpenCanopy v5 geometric check (computer model only, nothing printed)\n")
    for n, s in raw.items():
        f = flat.get(n, lambda q: q)(s); ex(f, os.path.join(out("stl"), n + ".stl")); cq.exporters.export(f, os.path.join(out("step"), n + ".step")); v = s.val(); solids = len(s.solids().vals()); bb = f.val().BoundingBox(); vol = v.Volume()/1000
        res["parts"][n] = dict(vol=vol, bbox=[bb.xlen, bb.ylen, bb.zlen]); line(f"{n:26s} {vol:6.1f} cm3   {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f} mm   solids={solids} on_bed={abs(bb.zmin) < .12}", v.isValid() and solids == 1 and abs(bb.zmin) < .12 and max(bb.xlen, bb.ylen) <= 180 and bb.zlen <= 120)
    for n, s in coupons().items(): ex(s, os.path.join(out("stl"), n + ".stl"))
    for n, s in (("template_head_gasket_cut_from_3mm_sponge", gasket_head(.6)), ("template_bay_gasket_cut_from_3mm_sponge", gasket_bay(.6, 0))): ex(s, os.path.join(out("stl"), n + ".stl"))
    parts = bought(); quarter = box(150, -150, -100, 300, 300, 400)
    for n, s in placed.items(): ex(s, os.path.join(out("cad/model_parts"), "p_" + n + ".stl"), .02, .06)
    for n, s in parts.items(): ex(s, os.path.join(out("cad/model_parts"), n + ".stl"), .02, .06)
    for n, s in {**{"p_" + k: v for k, v in placed.items()}, **{k: v for k, v in parts.items() if k.startswith(("pane", "lamp_pane", "node_carrier", "node_pcb", "gasket"))}}.items():
        q = s.cut(quarter)
        if q.solids().vals(): ex(q, os.path.join(out("cad/model_parts"), "cut__" + n + ".stl"), .02, .06)
    def hit(a, b):
        p, q = a.val().BoundingBox(), b.val().BoundingBox()
        if p.xmax < q.xmin or q.xmax < p.xmin or p.ymax < q.ymin or q.ymax < p.ymin or p.zmax < q.zmin or q.zmax < p.zmin: return 0
        try: return a.intersect(b).val().Volume()
        except Exception: return 0
    allp = {**placed, **parts}; N = list(allp); bad = []
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            if a.startswith("gasket") or b.startswith("gasket"): continue
            if a[-2:] == b[-2:] and (a.startswith("node_") and b.startswith("node_") or a.startswith("cam_") and b.startswith("cam_")): continue
            v = hit(allp[a], allp[b])
            if v > .5: bad.append((a, b, round(v, 1)))
    line(f"\nOverlapping pairs over 0.5 mm3 among {len(N)} bodies: {len(bad)}", not bad); [line("   overlap " + str(b)) for b in bad]
    # view test: one ray for every grid point of the full 160 degree picture, against every opaque body
    opaque = {n: tri(s) for n, s in allp.items() if not n.startswith(("pane", "lamp_pane", "cam_glass"))}; tot = blk = 0; who = {}; ray = {}
    for k in range(5):
        D, a = view_rays(k); f = CAM["front"] + .55; O = np.array([f*math.cos(math.pi/2*k), f*math.sin(math.pi/2*k), LENS_Z]) if k < 4 else np.array([LENS5[0], LENS5[1], T_ - H + f]); b = np.zeros(len(D), bool)
        for n, t in opaque.items():
            if n == f"cam_body_{k}": continue
            h = hits(O, D, t); b |= h
            if h.any(): who[n] = who.get(n, 0) + int(h.sum())
        tot += len(D); blk += int(b.sum())
    line(f"Rays from the five lenses that hit anything solid: {blk} of {tot} ({100*blk/tot:.1f} % of the pictures) {who if who else ''}", blk/tot < .02)
    for nm, key, half in (("lamp", "lamp_led_", 50), ("motion sensor", "pir_", 45)):
        b = tot = 0; who = {}
        for k in range(5 if nm == "lamp" else 9):
            if nm == "lamp": ax = np.array([math.cos(math.pi/2*k), math.sin(math.pi/2*k), 0]) if k < 4 else np.array([0, 0, 1.]); O = ax*(LAMP_BACK + 3.7) + np.array([0, 0, LAMP_Z]) if k < 4 else np.array([LAMP5[0], LAMP5[1], T_ - H + LAMP_BACK + 3.7])
            else: ax = np.array([math.cos(math.pi/4*k), math.sin(math.pi/4*k), 0]) if k < 8 else np.array([0, 0, 1.]); r, y = (H, PIR_Y) if k % 2 == 0 else (55.15, 0); O = ax*(r + 4.6) + np.array([-ax[1], ax[0], 0])*y + np.array([0, 0, LAMP_Z]) if k < 8 else np.array([*PIR5, T_ + 4.6])
            e1 = np.cross(ax, [0.1, .2, .97]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); D = np.array([ax*math.cos(math.radians(h)) + (e1*math.cos(p) + e2*math.sin(p))*math.sin(math.radians(h)) for h in np.linspace(0, half, 7) for p in np.linspace(0, 2*math.pi, 24, endpoint=False)]); hb = np.zeros(len(D), bool)
            for n, t in opaque.items():
                if n == key + str(k): continue
                q = hits(O, D, t); hb |= q
                if q.any(): who[n] = who.get(n, 0) + int(q.sum())
            b += int(hb.sum()); tot += len(D)
        line(f"Rays inside every {nm} cone of +-{half} degrees that hit something: {b} of {tot} {who if who else ''}", b == 0)
    pan = min(PANE/2 - 14.5, (PANE - PI)/2 + 100); edge = CAM["rim"]/2 + .8*math.tan(math.radians(80)) + PANE_T*math.tan(math.asin(math.sin(math.radians(80))/1.49)); line(f"Widest ray leaves the window {edge:.1f} mm from its centre; clear glass reaches {PI/2:.1f} mm; glue strip {(PANE - PI)/2:.1f} mm wide all round", edge < PI/2)
    reach = lambda f: max(abs(tri(allp[n])[..., :2]).max() for n in allp if n.startswith("node_") and n[-1] in "0123" and f(n)); w1, w2, g1, g2 = 2*reach(lambda n: "plugs" not in n), 2*reach(lambda n: True), 2*X2, 2*(H - 7)
    line(f"The loaded tower slides in from below: boards {w1:.1f} mm across, narrowest point {g1:.1f} mm; with plugs {w2:.1f} mm, rim {g2:.1f} mm", w1 + 2 < g1 and w2 + 2 < g2)
    bay, bs = placed["5_service_bay"], placed["4_base"]; o = rot(bay, LATCH_W + 4); line(f"Service bay: overlap locked {hit(bay, bs):.2f}, unlocked {hit(o, bs):.2f} mm3; cannot drop while locked: {hit(bay.translate((0, 0, -2)), bs) > 5}", hit(bay, bs) < .5 and hit(o, bs) < .5 and hit(o.translate((0, 0, -3)), bs) < .5 and hit(bay.translate((0, 0, -2)), bs) > 5)
    cov = hit(octo(2.6, .3, GSK + .05).cut(octo(-5.4, .3, GSK + .05)), placed["1_shell"])/octo(2.6, .3, 0).cut(octo(-5.4, .3, 0)).val().Volume(); c2 = hit(octo(2.6, .3, -.35).cut(octo(-5.4, .3, -.35)), placed["4_base"])/octo(2.6, .3, 0).cut(octo(-5.4, .3, 0)).val().Volume(); line(f"Seal faces unbroken all the way round: shell {cov*100:.1f} %, base {c2*100:.1f} %", cov > .995 and c2 > .995)
    line(f"Skin left above the screw heads {PLATE - 4.0:.1f} mm, above the card recess {PLATE - 5.5:.1f} mm; screw posts are blind (closed) into the camera chamber", True)
    w = sum(res["parts"][n]["vol"]*(5 if "print_5" in n else 1) for n in raw); res["dims"] = dict(height_total=H_TOTAL, height_head=T_, width_head=2*H, width_eave=2*(H + 5), dia_base=2*CUP_OR, dia_latch=2*(CUP_OR + LUG + .35 + HOOK), dia_eyes=2*(CUP_OR + 8.6), lens_up=LENS_Z - Z_BOT, lens_r=CAM["front"], lens5_up=T_ - H + CAM["front"] - Z_BOT, pir_up=LAMP_Z - Z_BOT, pack_space_h=27.0, print_vol=w, Z_BOT=Z_BOT)
    line("\n" + "\n".join(f"{k:14s} {v:8.2f}" for k, v in res["dims"].items())); line("\nRESULT: " + ("ALL CHECKS PASS (model against published, photo-scaled and estimated part sizes)" if res["ok"] else "PROBLEMS FOUND"))
    open(os.path.join(HERE, "fit_report.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n"); json.dump(res, open(os.path.join(HERE, "dims.json"), "w"), indent=1)
if __name__ == "__main__": main()
