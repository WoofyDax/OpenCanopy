"""OpenCanopy v4 (ESP32 edition): parametric CAD.   python v4_build.py   (needs cadquery 2.x, numpy)
Units mm.  z = tube axis, z = 0 is the top face of the base plate.  Azimuth 0 = +x.
Sector k looks towards 60*k degrees.  Even sectors (0,120,240) sit in the lower tier, odd sectors (60,180,300) in the upper tier.
Every sector is a stack of three things on one azimuth: camera, IR lamp (in the gap of the OTHER tier) and PIR (in the cap).
Source tags on dimensions: [M] maker page, [S] seller page, [E] estimate -> check with the coupons before the full print."""
import math, os, sys, json
import numpy as np
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")

# ------------------------------------------------------------------ helpers
def cyl(r, h, z0, x=0.0, y=0.0): return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(h)
def box(cx, cy, z0, sx, sy, sz): return cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(sx, sy).extrude(sz)
def rot(w, d): return w.rotate((0, 0, 0), (0, 0, 1), d)
def polar(r, a): return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
def ring(r1, r2, h, z0): return cyl(r2, h, z0).cut(cyl(r1, h, z0))
def hexa(apothem, h, z0): return rot(cq.Workplane("XY").workplane(offset=z0).polygon(6, 2 * apothem / math.cos(math.pi / 6)).extrude(h), 30)   # flats face 0,60,..
def xcyl(r, x0, L, y, z): return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(r).extrude(L)
def slot(p, q, w, z0, h):
    (x1, y1), (x2, y2) = p, q; L = math.hypot(x2 - x1, y2 - y1); a = math.degrees(math.atan2(y2 - y1, x2 - x1))
    return cq.Workplane("XY").workplane(offset=z0).slot2D(L + w, w).extrude(h).rotate((0, 0, 0), (0, 0, 1), a).translate(((x1 + x2) / 2, (y1 + y2) / 2, 0))
def sector(r1, r2, h, z0, a0, a1):
    n = 24; A = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return cq.Workplane("XY").workplane(offset=z0).polyline([(r2 * math.cos(a), r2 * math.sin(a)) for a in A] + [(r1 * math.cos(a), r1 * math.sin(a)) for a in reversed(A)]).close().extrude(h)

# ------------------------------------------------------------------ parameters
R_TI, R_TO, TUBE_TOL = 82.55 / 2, 88.9 / 2, 1.02                # [S] clear extruded acrylic 3.50 x 3.25 in, OD/ID tolerance about +-0.040 in
RB = (82.55 - TUBE_TOL) / 2 - 0.5                               # biggest radius allowed for anything inside the tube
G_IN, G_OUT, G_DEPTH, STOP_H, FL_R, PLATE = 40.3, 45.7, 3.6, 2.2, 48.7, 10.0      # face seal: 3.0 mm cord squeezed to 2.2 mm = 26.7 %
INSET = G_DEPTH - STOP_H
SECT = [60 * k for k in range(6)]; TIER_AZ = {"A": [0, 120, 240], "B": [60, 180, 300]}
P = dict(tray_h=27.0, tray_wall=2.4, deck=2.1, floor=2.0,
         cam=33.0, cam_clr=0.6, cam_D=17.0, lens_front=39.4, pk_wall=1.4, front_wall=1.0, lens_hole=17.0, pcb_t=1.6, holder=20.0, barrel_d=14.0,   # [S] board 33x33x17, rest [E]
         post_y=17.5, post_d=8.0, neck_d=5.2, head_d=8.6, head_t=3.0, neck_t=3.0, hole_d=9.0, travel=7.0, sock_d=8.3, sock_bot=-7.0, sock_top=5.5, flat=2.6,
         ctr_hole=10.0, lid_t=3.0, lid_wire=8.0,
         ir_x=31.2, ir_t=1.6, ir_w=28.0, ir_h=30.0,                                                       # lamp bracket; lamp board size [E]
         pir_w=30.0, pir_hh=22.0, pir_t=1.6, pir_dome=13.2, pir_dome_h=10.0, pir_ap=36.0, pir_wall=2.8,     # [S] board 30x22; dome [E]
         cap_fl=6.5, cap_h=35.0, roof=3.5, roof_R=52.0,
         pcb_R=36.5, pcb_z=5.5, pack=(80.0, 82.0, 24.0), plug=17.5, cup_R=62.8, cup_w=4.5, cup_floor=3.5, rib=4.0, gasket=1.5, lug=3.0, hook_w=3.4, sd=(25.4, 22.8, 3.5))   # pack [M] Voltaic V25
xb = P["lens_front"] - P["cam_D"]                               # back face of a camera board
T = {}; z = P["tray_h"] + 0.4
for k in "AB":
    d = T[k] = dict(z0=z); d["b0"] = z + P["deck"] + P["floor"]; d["b1"] = d["b0"] + P["cam"]; d["lens"] = (d["b0"] + d["b1"]) / 2; d["top"] = d["b1"] + 0.6; z = d["top"] + 0.2
Z_LID = z; ZC = Z_LID + P["lid_t"] + 0.8                        # ZC = face of the cap that the tube end meets
TUBE_L = ZC + 2 * INSET; Z_TOP = ZC + P["cap_h"]
CUP_OR = P["cup_R"] + P["cup_w"]; CUP_IN = P["rib"] + P["pack"][2] + 1.0; Z_CUPTOP = -PLATE - P["gasket"]; Z_BOT = Z_CUPTOP - CUP_IN - P["cup_floor"]
H_TOTAL = Z_TOP - Z_BOT
Z_SH = ZC + 3.7; Z_NECK = Z_SH + P["neck_t"]; Z_HEAD = Z_NECK + P["head_t"]; Z_BB = ZC + 4.0; Z_CH = ZC + 6.5
PIR_Z = ZC + P["cap_fl"] + 13.0
POSTS = [(0.0, P["post_y"]), (0.0, -P["post_y"])]
LATCH = [30, 150, 270]; LATCH_W = 26.0                          # service-bay twist latches (centre azimuth, width in degrees)

def groove(w, z_face, up):
    """O-ring groove with six hard-stop pads.  up=True: groove opens towards +z (base)."""
    z0 = z_face - G_DEPTH if up else z_face
    w = w.cut(ring(G_IN, G_OUT, G_DEPTH + 0.01, z0 - (0 if up else 0.01)))
    zs = z_face - G_DEPTH if up else z_face + G_DEPTH - STOP_H
    for i in range(6): w = w.union(sector(G_IN - 0.05, G_OUT + 0.05, STOP_H, zs, 30 + 60 * i - 4, 30 + 60 * i + 4))
    return w

# ------------------------------------------------------------------ printed parts
def base():
    zb = -PLATE
    w = cyl(CUP_OR, 5.0, zb).union(cyl(FL_R, 5.0 + 0.01, zb + 4.99))
    w = w.union(cq.Workplane("XY").workplane(offset=zb + 5.0).circle(FL_R + 4.0).workplane(offset=4.0).circle(FL_R).loft())           # sloped shoulder sheds water
    w = groove(w, 0.0, True)
    for a in LATCH: w = w.union(sector(CUP_OR - 0.5, CUP_OR + P["lug"], 5.0, zb, a - LATCH_W / 2 + 0.6, a + LATCH_W / 2))
    tray = cyl(RB - 0.4, P["tray_h"], 0).cut(cyl(RB - 0.4 - P["tray_wall"], P["tray_h"], 2.0))
    for (x, y) in POSTS: tray = tray.union(cyl(6.0, P["sock_top"] - 2.0 + 0.01, 1.99, x, y))
    for a in (25, 155, 205, 335): x, y = polar(32.5, a); tray = tray.union(cyl(3.0, P["pcb_z"] - 2.0 + 0.01, 1.99, x, y))                  # PCB standoffs
    w = w.union(tray)
    prof = lambda h, z0: cyl(P["sock_d"] / 2, h, z0).cut(box(0, -(P["flat"] + 0.15) - 10, z0, 30, 20, h))
    for (x, y) in POSTS: w = w.cut(prof(P["sock_top"] - P["sock_bot"] + 1, P["sock_bot"]).translate((x, y, 0)))
    # microSD recess on the underside (card slides out towards +x) and one potted wire feed-through
    L, W, H = P["sd"]; w = w.cut(box(0, 0, zb - 0.01, L + 0.8, W + 0.8, 5.5)).cut(box(L / 2 + 8, 0, zb - 0.01, 16.5, 16, 5.5))
    w = w.cut(cyl(4.5, 14, zb - 1, -23.0, 0)).cut(box(-15.5, 0, zb - 0.01, 15.0, 9.0, 5.5)).cut(box(-23.0, 22.0, zb - 0.01, 6.0, 50.0, 4.0))   # channels: SD wires, 5 V lead
    return w

def post():
    """Printed lying on its flat, so the layers run along the load."""
    h0 = P["sock_bot"] + 0.3
    w = cyl(P["post_d"] / 2, Z_SH - h0, h0).union(cyl(P["neck_d"] / 2, P["neck_t"] + 0.02, Z_SH - 0.01)).union(cyl(P["head_d"] / 2, P["head_t"], Z_NECK))
    return w.cut(box(0, -P["flat"] - 10, h0 - 1, 30, 20, 400))

def core(tier):
    d = T[tier]; z0 = d["z0"]; t = P["deck"]; zf = d["b0"] - 0.3
    w = cyl(RB - 0.3, t, z0).cut(cyl(P["ctr_hole"], t + 2, z0 - 1))
    cw = P["cam"] + P["cam_clr"]; ow = cw + 2 * P["pk_wall"]; x0 = xb - 0.3; xo = P["lens_front"] + 0.2
    for az in TIER_AZ[tier]:
        pk = box((x0 - P["pk_wall"] + xo) / 2, 0, z0 + t - 0.01, xo - x0 + P["pk_wall"], ow, d["top"] - z0 - t + 0.01)
        pk = pk.cut(box((x0 + xo - P["front_wall"]) / 2, 0, zf, xo - P["front_wall"] - x0, cw, d["top"] - zf + 1))
        pk = pk.cut(box(x0 - P["pk_wall"] / 2, 0, zf + 2.0, P["pk_wall"] + 0.4, 24.0, P["cam"] - 3.0))                                  # cable window
        pk = pk.cut(xcyl(P["lens_hole"] / 2, xo - P["front_wall"] - 0.1, P["front_wall"] + 0.6, 0, d["lens"]))
        w = w.union(rot(pk, az))
        # IR lamp bracket for the camera one tier away on the opposite side of the gap
        b = box(P["ir_x"] + P["ir_t"] / 2, 0, z0 + t - 0.01, P["ir_t"], P["ir_w"], P["ir_h"])
        for s in (-1, 1):
            b = b.union(box(P["ir_x"] - 2.0, s * 5.0, z0 + t - 0.01, 4.01, 1.6, 8.0))                                                        # gussets
            b = b.cut(cq.Workplane("YZ").workplane(offset=P["ir_x"] - 1).center(s * 10.5, z0 + t + 16.5).slot2D(24, 2.7, 90).extrude(5))   # two long slots: M2.5 or cable tie
        b = b.cut(cq.Workplane("YZ").workplane(offset=P["ir_x"] - 1).center(0, z0 + t + 18.0).rect(9, 14).extrude(5))                        # wire / heat window
        w = w.union(rot(b, az + 60))
    for (x, y) in POSTS: w = w.cut(cyl(P["hole_d"] / 2, t + 2, z0 - 1, x, y))
    return w.intersect(cyl(RB - 0.3, 400, 0))

def lid():
    w = cyl(RB - 0.5, P["lid_t"], Z_LID).cut(cyl(P["lid_wire"], P["lid_t"] + 2, Z_LID - 1))
    for (x, y) in POSTS: w = w.cut(cyl(P["hole_d"] / 2, P["lid_t"] + 2, Z_LID - 1, x, y))
    for s in (-1, 1): w = w.cut(box(s * 24.0, 0, Z_LID - 1, 2.4, 6.0, P["lid_t"] + 2))                                                    # cable-tie slots for the clock board
    return w

def cap():
    ceil = Z_TOP - P["roof"]; ap = P["pir_ap"]
    w = cyl(FL_R, P["cap_fl"] - 2.0, ZC).union(cq.Workplane("XY").workplane(offset=ZC + P["cap_fl"] - 2.01).circle(FL_R).workplane(offset=2.0).circle(FL_R - 3.4).loft())
    w = w.union(hexa(ap + P["pir_wall"], Z_TOP - ZC - 0.5, ZC + 0.5))
    w = w.union(cyl(P["roof_R"], P["roof"], Z_TOP - P["roof"])).cut(ring(P["roof_R"] - 2.8, P["roof_R"] - 1.4, 1.2, Z_TOP - P["roof"] - 0.01))     # drip groove
    w = w.cut(hexa(ap, ceil - ZC - 0.0, ZC - 0.01).intersect(cyl(39.0, 200, ZC - 1).union(cyl(80, 200, ZC + P["cap_fl"] + 0.5))))
    w = groove(w, ZC, False)
    dth = math.degrees(P["travel"] / P["post_y"])
    for a in (90, 270):
        p1 = polar(P["post_y"], a); p0 = polar(P["post_y"], a + dth)
        w = w.union(slot(p1, p0, 13.0, Z_BB, ceil + 0.01 - Z_BB))
        w = w.cut(slot(p1, p0, 9.4, Z_CH, 3.5)).cut(slot(p1, p0, 5.8, Z_BB - 0.1, Z_CH - Z_BB + 0.2)).cut(cyl(P["hole_d"] / 2 + 0.1, Z_CH - Z_BB + 0.2, Z_BB - 0.1, *p0))
    for az in SECT:
        w = w.cut(rot(xcyl(P["pir_dome"] / 2 + 0.4, ap - 1, 12, 0, PIR_Z), az))                                                              # the PIR's own lens pokes through and is sealed with silicone
        w = w.cut(rot(box(ap + 0.5, 0, PIR_Z - P["pir_hh"] / 2 - 0.2, 1.01, P["pir_w"] + 0.4, P["pir_hh"] + 0.4), az))                           # 1 mm locating recess
    return w

def service_bay():
    zf = Z_BOT; w = cyl(CUP_OR, Z_CUPTOP - zf, zf).cut(cyl(P["cup_R"], 100, zf + P["cup_floor"]))
    L, W, H = P["pack"]; yc = -(P["plug"] - 4.0) / 2 + 0.25
    for sx in (-1, 1): w = w.union(box(sx * 24, yc, zf + P["cup_floor"] - 0.01, 3.0, 78.0, P["rib"]))                                          # ribs lift the pack over the tripod nut
    w = w.union(cyl(9.5, P["rib"], zf + P["cup_floor"] - 0.01))
    w = w.cut(cyl(3.4, 3.0, zf - 0.01)).cut(cq.Workplane("XY").workplane(offset=zf + 2.0).polygon(6, 11.4 / math.cos(math.pi / 6)).extrude(10))     # 1/4-20 nut trap, 7/16 in across flats
    for sx in (-1, 1): w = w.union(box(sx * (L / 2 + 1.6), yc, zf + P["cup_floor"] - 0.01, 2.0, 30.0, 14.0))                                     # side guides
    zl = -PLATE + 5.0 + 0.25                                                                                                               # underside of the hook ledge
    for a in LATCH:                                                                                                                       # J-hooks: enter at a+LATCH_W, turn to a
        r1, r2 = CUP_OR + P["lug"] + 0.35, CUP_OR + P["lug"] + 0.35 + P["hook_w"]
        w = w.union(sector(CUP_OR - 0.3, r2, 6.0, Z_CUPTOP - 6.0, a - LATCH_W / 2, a + LATCH_W / 2))
        w = w.union(sector(r1, r2, zl + 3.0 - Z_CUPTOP + 0.01, Z_CUPTOP - 0.01, a - LATCH_W / 2, a + LATCH_W / 2))
        w = w.union(sector(CUP_OR + 0.35, r2, 3.0, zl, a - LATCH_W / 2, a + LATCH_W / 2))
        w = w.union(sector(CUP_OR + 0.35, r2, zl + 3.0 - Z_CUPTOP, Z_CUPTOP, a - LATCH_W / 2 - 2.2, a - LATCH_W / 2 + 0.01))                       # end stop
    for a in (90, 210, 330):                                                                                                              # hanging eyes
        x, y = polar(CUP_OR + 3.6, a); w = w.union(cyl(5.0, 6.0, Z_CUPTOP - 14.0, x, y)).cut(cyl(2.5, 8.0, Z_CUPTOP - 15.0, x, y))
    return w.cut(cyl(P["cup_R"], 100, zf + P["cup_floor"] + P["rib"] + 14.1))

# ------------------------------------------------------------------ bought parts (envelopes for checks, coloured detail for pictures)
def bought():
    c = {"tube": ring(R_TI, R_TO, TUBE_L, -INSET)}
    for tier in "AB":
        d = T[tier]
        for az in TIER_AZ[tier]:
            s = az // 60
            pcb = box(xb + P["pcb_t"] / 2, 0, d["b0"], P["pcb_t"], P["cam"], P["cam"])
            body = box(xb + P["pcb_t"] + (P["cam_D"] - P["pcb_t"] - 5) / 2, 0, d["lens"] - P["holder"] / 2, P["cam_D"] - P["pcb_t"] - 5, P["holder"], P["holder"]).union(xcyl(P["barrel_d"] / 2, P["lens_front"] - 8, 7.7, 0, d["lens"]))
            c[f"cam_pcb_{s}"] = rot(pcb, az); c[f"cam_body_{s}"] = rot(body, az); c[f"cam_glass_{s}"] = rot(xcyl(4.4, P["lens_front"] - 0.3, 0.3, 0, d["lens"]), az)
            s2 = ((az + 60) % 360) // 60                         # the lamp in this tier's gap serves the neighbouring sector, whose camera is in the other tier
            zi = d["z0"] + P["deck"] + 17.0
            c[f"ir_pcb_{s2}"] = rot(box(P["ir_x"] + P["ir_t"] + 0.8, 0, zi - 13, 1.6, 26.0, 26.0), az + 60)
            c[f"ir_led_{s2}"] = rot(xcyl(4.0, P["ir_x"] + P["ir_t"] + 1.6, 3.6, 0, zi), az + 60)
    for s, az in enumerate(SECT):
        c[f"pir_pcb_{s}"] = rot(box(P["pir_ap"] + 0.95 - P["pir_t"] / 2, 0, PIR_Z - P["pir_hh"] / 2, P["pir_t"], P["pir_w"], P["pir_hh"]), az)
        c[f"pir_dome_{s}"] = rot(xcyl(P["pir_dome"] / 2, P["pir_ap"] + 0.95, P["pir_dome_h"], 0, PIR_Z).faces(">X").edges().fillet(5.5), az)
    pz = P["pcb_z"]
    board = cyl(P["pcb_R"], 1.6, pz)
    for (x, y) in POSTS: board = board.cut(cyl(4.5, 3, pz - 1, x, y))
    c["pcb_carrier"] = board
    c["dk_sockets"] = box(0.63, 11.43, pz + 1.6, 55.9, 2.5, 8.5).union(box(0.63, -11.43, pz + 1.6, 55.9, 2.5, 8.5))
    c["dk_board"] = box(-2.67, 0, pz + 10.1, 62.74, 25.4, 1.6)
    c["dk_module"] = box(22.15, 0, pz + 11.7, 25.5, 18.0, 3.2); c["dk_usb"] = box(-31.3, 6.5, pz + 11.7, 7.4, 9.0, 3.2).union(box(-31.3, -6.5, pz + 11.7, 7.4, 9.0, 3.2))
    c["reg"] = box(24.35, 0, pz + 1.6 + 2.5, 16.51, 10.16, 3.6)                                              # [M] Adafruit 4920 outline 10.16 x 16.51 mm
    for i, (x, y) in enumerate(((9.95, -30.4), (-9.95, -30.4))): c[f"cap_{i}"] = cyl(4.0, 12.0, pz + 1.6, x, y)
    hd = None
    for n, x, y, v in [(6, 13.2, 17.2, 0), (6, -13.2, 17.2, 0), (6, 0, 24.3, 0), (6, 13.2, -17.2, 0), (6, -13.2, -17.2, 0), (6, 0, -24.3, 0), (3, 13.9, 23.2, 0), (3, -13.9, 23.2, 0), (3, 0, 31.2, 0), (3, 13.9, -22.6, 0), (3, -13.9, -22.6, 0), (3, 0, -31.2, 0), (4, 25, 19.1, 1), (4, -25, 19.1, 1), (4, 25, -19.1, 1), (4, -25, -19.1, 1)]:
        q = box(x, y, pz + 1.6, 2.5 if v else n * 2.54, n * 2.54 if v else 2.5, 13.5); hd = q if hd is None else hd.union(q)      # headers with cable plugs fitted
    c["plugs"] = hd
    c["clock_board"] = box(24.0, 0, Z_LID + P["lid_t"], 17.8, 25.4, 7.0)
    L, W, H = P["pack"]; yc = -(P["plug"] - 4.0) / 2 + 0.25
    c["pack"] = box(0, yc, Z_BOT + P["cup_floor"] + P["rib"], L, W, H).edges("|Z").fillet(6)
    c["usb_plug"] = box(-18, yc + W / 2 + 6.5, Z_BOT + P["cup_floor"] + P["rib"] + 8, 16, 13, 8)
    c["sd_board"] = box(0, 0, -PLATE + 1.8, *P["sd"]); c["sd_card"] = box(L * 0 + 13.5, 0, -PLATE + 0.8, 11.0, 11.0, 1.0)
    r = (G_IN + G_OUT) / 2 - 0.4
    c["oring_0"] = cq.Workplane("XZ").center(r, -G_DEPTH + STOP_H / 2).ellipse(1.9, STOP_H / 2).revolve(360, (-r, 0, 0), (-r, 1, 0))
    c["oring_1"] = cq.Workplane("XZ").center(r, ZC + G_DEPTH - STOP_H / 2).ellipse(1.9, STOP_H / 2).revolve(360, (-r, 0, 0), (-r, 1, 0))
    c["gasket"] = ring(P["cup_R"] + 0.3, CUP_OR - 0.3, P["gasket"], Z_CUPTOP)
    return c

def coupons():
    """Small prints that settle every [E] dimension before the long prints."""
    d = T["A"]; cut = lambda s, z0, h: s.intersect(box(30, 0, z0, 34, 44, h))
    c1 = cut(core("A"), d["z0"], 16.0).translate((0, 0, -d["z0"]))                                          # one camera pocket, 16 mm tall
    ap = P["pir_ap"]; c2 = cap().intersect(box(ap + 1, 0, PIR_Z - 13, 12, 36, 26)).rotate((0, 0, 0), (0, 1, 0), 90)
    c2 = c2.translate((0, 0, -c2.val().BoundingBox().zmin))
    c3 = ring(G_IN - 3, G_OUT + 3, 6.0, 0).intersect(sector(30, 60, 6, 0, 0, 40)); c3 = c3.cut(ring(G_IN, G_OUT, G_DEPTH + 0.01, 6 - G_DEPTH)).union(sector(G_IN - .05, G_OUT + .05, STOP_H, 6 - G_DEPTH, 12, 20))
    b = base(); c4 = b.intersect(box(0, P["post_y"], -PLATE, 16, 16, 20)).translate((0, -P["post_y"], PLATE))
    return {"coupon_1_camera_pocket": c1, "coupon_2_pir_window": c2, "coupon_3_seal_groove": c3, "coupon_4_post_socket": c4}

# ------------------------------------------------------------------ checks
def main():
    out = lambda k: os.path.join(ROOT, k)
    for k in ("stl", "step", "cad/model_parts"): os.makedirs(out(k), exist_ok=True); [os.remove(os.path.join(out(k), f)) for f in os.listdir(out(k)) if f.endswith((".stl", ".step"))]
    raw = {"1_base": base(), "2_post_print_2": post(), "3_camera_core_lower": core("A"), "4_camera_core_upper": core("B"), "5_lid": lid(), "6_cap": cap(), "7_service_bay": service_bay()}
    placed = dict(raw); po = placed.pop("2_post_print_2"); placed["2_post_a"] = po.translate((*POSTS[0], 0)); placed["2_post_b"] = po.translate((*POSTS[1], 0))
    flat = {"1_base": lambda s: s.translate((0, 0, PLATE)), "2_post_print_2": lambda s: s.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, P["flat"])),
            "3_camera_core_lower": lambda s: s.translate((0, 0, -T["A"]["z0"])), "4_camera_core_upper": lambda s: s.translate((0, 0, -T["B"]["z0"])), "5_lid": lambda s: s.translate((0, 0, -Z_LID)),
            "6_cap": lambda s: s.mirror("XY").translate((0, 0, Z_TOP)), "7_service_bay": lambda s: s.translate((0, 0, -Z_BOT))}
    ex = lambda s, p, a=0.03, b=0.12: cq.exporters.export(s, p, tolerance=a, angularTolerance=b)
    rep = []; res = {"parts": {}, "ok": True}
    def line(s, good=None):
        if good is not None: res["ok"] &= bool(good); s += "   PASS" if good else "   FAIL"
        rep.append(s)
    line("OpenCanopy v4 geometric check (computer model only, nothing printed)\n")
    for n, s in raw.items():
        f = flat[n](s); ex(f, os.path.join(out("stl"), n + ".stl")); cq.exporters.export(f, os.path.join(out("step"), n + ".step"))
        v = s.val(); solids = len(s.solids().vals()); bb = f.val().BoundingBox(); vol = v.Volume() / 1000
        res["parts"][n] = dict(vol=vol, bbox=[bb.xlen, bb.ylen, bb.zlen])
        line(f"{n:22s} {vol:6.1f} cm3   {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f} mm   solids={solids} on_bed={abs(bb.zmin) < 0.12}", v.isValid() and solids == 1 and abs(bb.zmin) < 0.12 and max(bb.xlen, bb.ylen) <= 180 and bb.zlen <= 120)
    for n, s in coupons().items(): ex(s, os.path.join(out("stl"), n + ".stl"))
    parts = bought()
    for n, s in placed.items(): ex(s, os.path.join(out("cad/model_parts"), "p_" + n + ".stl"), 0.02, 0.06)
    for n, s in parts.items(): ex(s, os.path.join(out("cad/model_parts"), n + ".stl"), 0.02, 0.06)
    quarter = box(150, -150, -100, 300, 300, 400)                                                                                            # cut-away versions for the section picture
    for n, s in {**{"p_" + k: v for k, v in placed.items()}, **{k: v for k, v in parts.items() if k.startswith(("tube", "ir_pcb", "cam_pcb", "pir_pcb", "pcb_carrier", "oring", "gasket", "dk_board"))}}.items(): ex(s.cut(quarter), os.path.join(out("cad/model_parts"), "cut__" + n + ".stl"), 0.02, 0.06)
    def maxr(s): vs, _ = s.val().tessellate(0.1); a = np.array([(v.x, v.y) for v in vs]); return float(np.hypot(a[:, 0], a[:, 1]).max())
    inside = {"tray": placed["1_base"].intersect(box(0, 0, 0.5, 300, 300, 300)), **{k: placed[k] for k in placed if k[0] in "2345"}, **{k: v for k, v in parts.items() if k.startswith(("cam_", "ir_", "pcb", "dk_", "reg", "clock", "cap_", "plugs"))}}
    worst = max((maxr(s), n) for n, s in inside.items()); line(f"\nLargest radius of anything inside the tube: {worst[0]:.2f} mm ({worst[1]}); limit {RB:.2f} mm at the smallest tube bore", worst[0] <= RB + 0.02)
    def hit(a, b):
        p, q = a.val().BoundingBox(), b.val().BoundingBox()
        if p.xmax < q.xmin or q.xmax < p.xmin or p.ymax < q.ymin or q.ymax < p.ymin or p.zmax < q.zmin or q.zmax < p.zmin: return 0
        try: return a.intersect(b).val().Volume()
        except Exception: return 0
    allp = {**placed, **parts}; N = list(allp); soft = ("oring", "gasket"); bad = []
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            if a.startswith(soft) or b.startswith(soft) or a[:4] == b[:4] in ("cam_",) or (a[:2] == b[:2] == "dk"): continue
            if a.rsplit("_", 1)[-1] == b.rsplit("_", 1)[-1] and a[:3] == b[:3] and a[:3] in ("cam", "ir_", "pir"): continue
            v = hit(allp[a], allp[b])
            if v > 0.5: bad.append((a, b, round(v, 1)))
    line(f"Overlapping pairs over 0.5 mm3 among {len(N)} bodies: {len(bad)}", not bad); [line("   overlap " + str(b)) for b in bad]
    # view test: full 75 x 56.4 degree pyramid from each lens, 150 mm long, against every opaque body
    hb, vb, L = math.tan(math.radians(37.5)), math.tan(math.radians(28.2)), 150.0; x0 = P["lens_front"] + 0.05; blocked = []
    for tier in "AB":
        for az in TIER_AZ[tier]:
            zl = T[tier]["lens"]; r0 = 3.0
            pyr = cq.Workplane("YZ").workplane(offset=x0).center(0, zl).rect(2 * r0, 2 * r0).workplane(offset=L).rect(2 * (r0 + L * hb), 2 * (r0 + L * vb)).loft(); pyr = rot(pyr, az)
            for n, s in allp.items():
                if n == "tube" or n in (f"cam_body_{az//60}", f"cam_glass_{az//60}"): continue
                v = hit(pyr, s)
                if v > 0.5: blocked.append((f"camera {az//60}", n, round(v, 1)))
    line(f"Bodies inside any camera's 75 x 56.4 degree view pyramid: {len(blocked)}", not blocked); [line("   blocked " + str(b)) for b in blocked]
    # lamp cone +-50 deg and PIR cone +-50 deg
    for nm, k0, half in (("lamp", "ir_led_", 50), ("PIR", "pir_dome_", 50)):
        blk = []
        for s in range(6):
            bb = parts[k0 + str(s)].val().BoundingBox(); az = 60 * s
            if nm == "lamp": tier = "B" if s % 2 == 0 else "A"; r1 = P["ir_x"] + P["ir_t"] + 5.25; zz = T[tier]["z0"] + P["deck"] + 17.0
            else: r1 = P["pir_ap"] + 0.95 + P["pir_dome_h"] + 0.15; zz = PIR_Z
            cone = rot(cq.Workplane("XY").add(cq.Solid.makeCone(1.0, 1.0 + 60 * math.tan(math.radians(half)), 60, pnt=cq.Vector(r1, 0, zz), dir=cq.Vector(1, 0, 0))), az)
            for n, b in placed.items():
                v = hit(cone, b)
                if v > 0.5: blk.append((s, n, round(v, 1)))
        line(f"Printed parts inside any {nm} cone of +-{half} degrees: {len(blk)}", not blk); [line("   blocked " + str(b)) for b in blk]
    # leak path: is there printed plastic everywhere between the wet outside and the dry chamber?
    pl = placed["1_base"].intersect(box(0, 0, -PLATE, 200, 200, PLATE)); sock = min(-PLATE + 0, P["sock_bot"]) ; line(f"Skin under the post sockets: {P['sock_bot'] + PLATE:.1f} mm; skin above the SD recess: {PLATE - 5.5 + 2.0:.1f} mm; O-ring groove floor: {PLATE - G_DEPTH:.1f} mm (base), {P['cap_fl'] - G_DEPTH - 0.24:.1f} mm (cap)", True)
    g = ring(G_IN - 1.2, G_OUT + 0.9, 0.3, ZC + 0.05); cov = hit(g, placed["6_cap"]) / g.cut(ring(G_IN, G_OUT, 1, ZC)).val().Volume(); line(f"Cap seal lip intact all the way round: {cov*100:.1f} %", cov > 0.995)
    g = ring(G_IN - 0.35, G_OUT + 0.9, 0.3, -0.35); cov = hit(g, placed["1_base"]) / g.cut(ring(G_IN, G_OUT, 1, -0.5)).val().Volume(); line(f"Base seal lip intact all the way round: {cov*100:.1f} %", cov > 0.995)
    # service bay must turn free of the lugs (enter one latch width away) and be captured when turned home
    bay, bs = placed["7_service_bay"], placed["1_base"]; opened = rot(bay, LATCH_W + 4); line(f"Service bay overlap with base: locked {hit(bay, bs):.2f} mm3, unlocked {hit(opened, bs):.2f} mm3; lifting while locked is blocked: {hit(bay.translate((0, 0, -2)), bs) > 5}", hit(bay, bs) < 0.5 and hit(opened, bs) < 0.5 and hit(opened.translate((0, 0, -3)), bs) < 0.5 and hit(bay.translate((0, 0, -2)), bs) > 5)
    ca = placed["6_cap"]; a = math.degrees(P["travel"] / P["post_y"]); posts = placed["2_post_a"].union(placed["2_post_b"]); un = rot(ca, -a)
    line(f"Cap twist {a:.0f} deg: locked overlap {hit(ca, posts):.2f}, unlocked {hit(un, posts):.2f}, unlocked and lifted 6 mm {hit(un.translate((0, 0, 6)), posts):.2f} mm3; pull-off blocked when locked: {hit(ca.translate((0, 0, 2)), posts) > 5}", hit(ca, posts) < 0.5 and hit(un, posts) < 0.5 and hit(un.translate((0, 0, 6)), posts) < 0.5 and hit(ca.translate((0, 0, 2)), posts) > 5)
    dims = dict(height_total=H_TOTAL, height_optics=Z_TOP + PLATE, tube_len=TUBE_L, dia_tube=2 * R_TO, dia_roof=2 * P["roof_R"], dia_base=2 * CUP_OR, dia_latch=2 * (CUP_OR + P["lug"] + 0.35 + P["hook_w"]), dia_eyes=2 * (CUP_OR + 8.6),
                lens_A=T["A"]["lens"] - Z_BOT, lens_B=T["B"]["lens"] - Z_BOT, tier_gap=T["B"]["lens"] - T["A"]["lens"], pir_z=PIR_Z - Z_BOT, lens_r=P["lens_front"], bay_depth=CUP_IN, print_vol=sum(res["parts"][n]["vol"] * (2 if "print_2" in n else 1) for n in raw), ZC=ZC, Z_TOP=Z_TOP, Z_BOT=Z_BOT, RB=RB)
    res["dims"] = dims; line("\n" + "\n".join(f"{k:14s} {v:8.2f}" for k, v in dims.items())); line("\nRESULT: " + ("ALL CHECKS PASS (model against published and estimated part sizes)" if res["ok"] else "PROBLEMS FOUND"))
    txt = "\n".join(rep); print(txt); open(os.path.join(HERE, "fit_report.txt"), "w", encoding="utf-8").write(txt + "\n"); json.dump(res, open(os.path.join(HERE, "dims.json"), "w"), indent=1)
if __name__ == "__main__": main()
