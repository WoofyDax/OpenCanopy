"""OpenCanopy v6: parametric CAD of the hanging tube, the shapes.  Run v6_build.py to export and check them.   (needs cadquery 2.x and numpy)

Units mm.  z = up, z = 0 is the lower face.  Camera k = 0..3 looks through the clear tube towards 90*k degrees (azimuth 0 = +x), camera 4 looks up through the top cap,
camera 5 down through the bottom cap.  Cameras 1 and 3 (the +y and -y sides) are turned on edge.
Source tags on dimensions: [M] maker or seller drawing, [P] scaled from a photo, [E] estimate -> check with the coupons first."""
import math
import numpy as np, cadquery as cq

# ------------------------------------------------------------------ helpers
def box(cx, cy, z0, sx, sy, sz): return cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(sx, sy).extrude(sz)
def span(x0, x1, y0, y1, z0, z1): x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1); return box((x0 + x1)/2, (y0 + y1)/2, z0, x1 - x0, y1 - y0, z1 - z0)
def cyl(r, h, z0, x=0.0, y=0.0): return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(h)
def ring(r1, r2, z0, z1): return cyl(r2, z1 - z0, z0).cut(cyl(r1, z1 - z0 + 2, z0 - 1))
def cone(r1, z1, r2, z2): return cq.Workplane("XY").workplane(offset=z1).circle(r1).workplane(offset=z2 - z1).circle(r2).loft()
def xcyl(r, x0, L, y, z): return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(r).extrude(L)
def rot(w, d): return w.rotate((0, 0, 0), (0, 0, 1), d)
def polar(r, a): return r*math.cos(math.radians(a)), r*math.sin(math.radians(a))
def along(w, d, p):                                                # shape drawn along +z from the origin -> along direction d from point p
    d = cq.Vector(*d).normalized(); ax = cq.Vector(0, 0, 1).cross(d); an = math.degrees(math.acos(max(-1, min(1, d.z))))
    return (w.rotate((0, 0, 0), (ax.x, ax.y, ax.z), an) if ax.Length > 1e-9 else w).translate(p)

# ------------------------------------------------------------------ parameters
RI, RO, TUBE = 47.0, 50.0, (10.5, 203.5)                           # clear acrylic tube 100 x 94 mm [M], where it starts and ends (193 mm, cut from a 10 in length).  The US size 4 x 3.75 in (101.6 x 95.25 mm) fits the same groove
RC, RH, ZT = 55.0, 59.0, 223.5                                     # outside of the caps, rain hat, upper face
GR, SK0, SK1, LIP = (46.4, 51.4), 21.0, 193.0, 43.4                # groove for the tube, edge of the lower and upper skirt, inside of the inner lip
FLOOR = 3.4
H = 52.0                                                           # reference plane of 'place': the outer face of a cap lies here in its own drawing
PANE, LPANE, PANE_T, HOLE = 30.0, 26.0, 2.4, 12.8                  # [M] 0.093 in acrylic sheet, cut square; radius of the clear hole
CAM = dict(front=3.5, h=10.0, waist=6.6, slot=7.2, plate=2.2)      # 160 degree module with 75 mm ribbon: 8.5 holder, 10 rim, 10 tall ([M] drawing of the OV5640 one; the OV2640 one scaled from its photo: holder 8 to 8.5, rim 10 to 10.5 [P]); waist [P]; 'front' = depth behind the outer face of a cap
FRONT, ZL, ZLAMP = 45.4, 152.0, 179.6                              # side cameras: distance of the lens front from the axis, height of the lenses and of the lamps
LAMP_BACK, LAMP_HOLE, LAMP_X = 9.0, 20.0, 40.4                     # lamps: depth behind a cap's face; front of the side lamp boards
LAMP = dict(r=10.4, horn=18.2, led=4.0, tall=5.6)                  # lamp board 27.7 x 19.5 mm [M seller drawing]: round end, two horns for the wires; the pocket leaves about 1 mm of play. Its black lens cup and light sensor are pulled off; bare LED height [E]
SPOT = {4: ((15.5, 0.0), (-18.0, 0.0), (0.0, -31.0)), 5: ((15.5, 19.3), (-17.3, 18.2), (-38.0, 7.0))}      # lens, lamp and motion sensor in the caps, in the camera's own directions
PIR_D, PIR_Z = 12.6, 212.5                                         # [E] AM312 body about 12 mm; height of the ring of eight
BRD = dict(w=28.0, l=50.5, ant=6.5, antw=18.0, t=1.6, fpc=28.0)    # [P] ESP32-S3-CAM N16R8
DECK, XB, YB, ZB13, ZB24 = (120.0, 123.0), 26.4, 22.3, 124.4, 132.0      # rack: its floor; back of the upright boards (1, 3), of the lying boards (2, 4); their lowest edges
SLV = dict(x=32.4, y0=-30.4, y1=-3.9, t=1.6, z0=5.2, z1=116.6)    # battery sleeve, inside
PACK = (96.0, 63.0, 26.0); PACK_MAX = "97 x 64 x 26"; PLUG = 14.0      # room for: Walmart onn 5,000 mAh 96 x 63 x 14 [M], Miady 5,000 mAh 91 x 61 x 13 [M listing] (even two of them), or one 10,000 mAh bank up to 22 thick; and for the USB plug under it
DOOR = dict(x=36.6, y0=-35.2, y1=1.0, t=3.3, g=1.9)                # flush door in the lower face, g = squeezed sponge
SCREW = (0.0, -39.6)
SD, SDX = (25.4, 22.8, 3.5), 5.0                                   # card reader board, upright in the sleeve wall, card comes out downwards
HUB = dict(x=45.72, y=9.4, z0=30.0, z1=110.0, t=1.6)               # stripboard 18 x 32 holes, upright in front of the sleeve
CLK = dict(x=27.0, y0=2.9, y1=30.84, z0=26.0, z1=84.42)            # second stripboard, 11 x 23 holes
DRUM, BAF = (40.0, 42.4, 123.2, 197.0), (159.6, 166.2)             # black drum that carries side cameras and lamps; light baffle between them
EYE_R, EYE = 61.0, 5.4                                             # cord eyes at 45, 135, 225 and 315 degrees
CORD, KNOT = 2.0, 250.0                                            # cord thickness; height of the knot above the camera when it hangs from one branch
A8 = [(k, s) for k in range(4) for s in (1, -1)]                   # the eight sensors around: camera k, +22.5 or -22.5 degrees

def place(w, k):                                                   # drawn on the +x side -> side k, or a cap (4 up, 5 down; there the cap's outer face is the plane x = H and y = z = 0 its middle)
    if k < 4: return rot(w, 90*k)
    pl = cq.Plane(origin=(0, 0, ZT if k == 4 else 0), xDir=(0, 0, 1 if k == 4 else -1), normal=(0, -1 if k == 4 else 1, 0)); return cq.Workplane(obj=w.val().translate(cq.Vector(-H, 0, 0)).moved(cq.Location(pl)))
def M(k):                                                          # the same as a matrix: columns = where local x, y, z go
    if k < 4: a = math.radians(90*k); return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.]])
    return np.array([[0, -1, 0], [0, 0, -1], [1, 0, 0.]]) if k == 4 else np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0.]])
def pt(k, x, y, z): return M(k) @ np.array([x, y, z], float) if k < 4 else np.array([0, 0, ZT if k == 4 else 0.]) + M(k) @ np.array([x - H, y, z], float)
def lens_at(k): return (FRONT, 0.0, ZL) if k < 4 else (H - CAM["front"], *SPOT[k][0])
def lamp_at(k): return (LAMP_X, 0.0, ZLAMP) if k < 4 else (H - LAMP_BACK, *SPOT[k][1])      # front face of the lamp's circuit board

# ------------------------------------------------------------------ printed parts
def windows(w, k):                                                 # lens window, lamp window and motion sensor hole in a cap
    (y, z), (u, v), (p, q) = SPOT[k]; sq = lambda d0, d1, s, a, b: span(H - d1, H - d0, a - s/2, a + s/2, b - s/2, b + s/2)
    w = w.union(place(sq(1, 6.7, 30.0, y, z), k)).union(place(sq(1, LAMP_BACK, 28.0, u, v), k)).union(place(xcyl(8.4, H - 7, 6, p, q), k))
    w = w.cut(place(sq(-1, 2.7, PANE + .6, y, z), k)).cut(place(xcyl(HOLE, H - 12, 12, y, z), k)).cut(place(sq(-1, 2.7, LPANE + .6, u, v), k)).cut(place(xcyl(LAMP_HOLE/2, H - 12, 12, u, v), k))
    return w.cut(place(xcyl(PIR_D/2, H - 20, 22, p, q), k))
def eyes(z0, z1):
    e = None
    for a in (45, 135, 225, 315): x, y = polar(EYE_R, a); q = cyl(EYE, z1 - z0, z0, x, y).union(rot(span(48, EYE_R, -EYE, EYE, z0, z1), a)); e = q if e is None else e.union(q)
    return e
def eye_holes(w):
    for a in (45, 135, 225, 315): w = w.cut(cyl(2.3, 400, -50, *polar(EYE_R, a)))
    return w
def bottom_cap():                                                  # floor with windows, groove for the tube, and the battery sleeve standing on it
    S, D = SLV, DOOR; t = S["t"]; w = cyl(RC, SK0, 0).faces("<Z").edges().chamfer(2.0).union(eyes(0, 9.0)).cut(cyl(LIP, 40, FLOOR)).cut(ring(*GR, TUBE[0] - .5, 40))
    w = w.union(span(-D["x"] - 2.6, D["x"] + 2.6, D["y0"] - 2.6, D["y1"] + 2.4, .5, S["z0"] + 3.0).union(cyl(7.0, 13.2, .5, *SCREW)).intersect(cyl(LIP + 1, 40, 0)))
    w = windows(w, 5).cut(door_shape(.3, S["z0"] + 1, -1)).cut(span(-26.6, 26.6, D["y1"], D["y1"] + 2.0, 1.1, S["z0"]))              # recess for the door, and a slot for its tongue
    w = w.union(span(-S["x"] - t, S["x"] + t, S["y0"] - t, S["y1"] + t, S["z0"], S["z1"] + t).edges("|Z").fillet(3.0))
    w = w.union(span(SDX - 1.6, SDX + SD[1] + 2.4, S["y1"], S["y1"] + 6.6, S["z0"], 37.5))                                          # hump for the card reader
    for s in (1, -1): w = w.union(cyl(4.2, 19.0, DECK[0] - 19.0, s*28.0, S["y1"] + 3.6)).union(cone(.6, DECK[0] - 28, 4.2, DECK[0] - 19).translate((s*28.0, S["y1"] + 3.6, 0)))      # two posts for the screws that hold the rack
    w = w.cut(span(-S["x"], S["x"], S["y0"], S["y1"], S["z0"] - 1, S["z1"])).cut(span(SDX, SDX + SD[1] + .8, S["y1"] - 1, S["y1"] + 5.0, 9.0, 9.0 + SD[0] + .8)).cut(span(SDX + 3.5, SDX + 19.5, S["y1"] - 1, S["y1"] + 1.6, S["z0"] - 1, 12))
    w = w.cut(span(SDX + 2.5, SDX + 20.5, S["y1"] + 1.8, S["y1"] + 9, 31.5, 35.0)).cut(cyl(3.0, 12, S["z1"] - 4, 20.0, -16.5))       # slot for the six card wires, hole for the two battery wires: both filled with epoxy
    for s in (1, -1): w = w.cut(cyl(1.25, 14, DECK[0] - 12, s*28.0, S["y1"] + 3.6))
    return eye_holes(w.cut(cyl(2.2, 30, -1, *SCREW)).cut(cq.Workplane("XY").workplane(offset=8.6).center(*SCREW).polygon(6, 8.25).extrude(10)))           # M4 nut dropped in from inside, covered with silicone
def door_shape(g, h, z0):                                          # outline of the door: a rounded plate with a tab for one screw
    D = DOOR; w = span(-D["x"] - g, D["x"] + g, D["y0"] - g, D["y1"] + g, z0, z0 + h).edges("|Z").fillet(7.0)
    return w.union(cyl(6.6 + g, h, z0, *SCREW)).union(span(-6.6 - g, 6.6 + g, SCREW[1], D["y0"] + 2, z0, z0 + h))
def door():                                                        # hooks in with a tongue on one long side, one screw on the other
    D = DOOR; return door_shape(-.15, D["t"], 0).faces("<Z").edges().chamfer(.6).union(span(-26, 26, D["y1"] - 2, D["y1"] + 1.6, 1.5, 2.9)).cut(cyl(2.3, 20, -5, *SCREW))
def rack():                                                        # stands on the battery sleeve: floor, clips for the four side boards
    B, t = BRD, BRD["t"]; w = cyl(46.2, 3.0, DECK[0]).union(ring(37.4, DRUM[0] - .25, DECK[1] - .1, DECK[1] + 3.2)); za = ZB13 + B["l"] - 36.0
    w = w.cut(span(-19, 19, -14.5, 14.5, 0, 300))
    for a in (45, 135, 225, 315): w = w.cut(rot(span(31.0, 42.6, -5.5, 5.5, 0, 300), a))                                              # wires pass here
    for s in (1, -1):
        w = w.union(span(s*24.6, s*30.6, -15.6, 15.6, DECK[1] - .1, ZB13).cut(span(s*20, s*40, -11.7, 11.7, ZB13 - .8, 300)))          # shelf: the board stands on its corners, the USB sockets hang between
        for y in (1, -1):                                                                                                           # gripped 25 to 36 mm from the aerial end, where no wires are soldered
            p = span(s*24.4, s*30.6, y*14.35, y*18.6, DECK[1] - .1, za + 13).union(span(s*24.4, s*30.6, y*12.4, y*15, za, za + 10.6)); w = w.union(p.cut(span(s*(XB - .25), s*(XB + t + .25), y*10, y*14.35, 0, 300)))
    for s in (1, -1):                                              # boards 2 and 4 lie on their side: groove below, spring finger behind with a hook over the top edge
        a = -22.0*s; x0, x1 = a + s*25.2, a + s*35.8; m = (x0 + x1)/2; top = ZB24 + B["w"]
        q = span(x0, x1, s*(YB - 3.7), s*(YB + t + 4), DECK[1] - .1, ZB24).union(span(x0, x1, s*(YB + t + .2), s*(YB + t + 2.2), ZB24 - .1, ZB24 + 1.8)).union(span(x0, x1, s*(YB - 3.7), s*(YB - .2), ZB24 - .1, ZB24 + 1.4))
        f = span(m - 3.2, m + 3.2, s*(YB - 3.7), s*(YB - 1.8), ZB24 - .1, top + 2.6).union(span(m - 3.2, m + 3.2, s*(YB - 3.7), s*(YB + t + 1.5), top + .3, top + 2.6))
        w = w.union(q).union(f.cut(cq.Workplane("YZ").polyline([(s*(YB + t + .1), top + 2.7), (s*(YB + t + 1.6), top + 2.7), (s*(YB + t + 1.6), top + 1.0)]).close().extrude(60, both=True)))
    for s in (1, -1): w = w.cut(cyl(1.7, 20, DECK[0] - 5, s*28.0, SLV["y1"] + 3.6)).cut(cyl(3.2, 20, DECK[1] - 1.2, s*28.0, SLV["y1"] + 3.6))
    return w
def lamp_board(g=0.0, h=0.0):                                      # drawn on the +x side, front face at x = 0, LED in the middle; g = room around it, h = open space in front of it
    r, e = LAMP["r"] + g, LAMP["horn"] + g; w = xcyl(r, -1.6, 1.6 + h, 0, 0).union(span(-1.6, h, 0, e, -r, r).edges("|X and >Y").fillet(2.8))
    return w if g else w.cut(xcyl(3.6, -3, 9, e + 1.0, 0)).cut(xcyl(1.1, -3, 9, e - 2.6, 7.6)).cut(xcyl(1.1, -3, 9, e - 2.6, -7.6))
def drum():                                                        # carries the four side cameras and their lamps; the collar keeps lamp light out of the lenses
    r1, r2, z0, z1 = DRUM; w = ring(r1, r2, z0, z1).union(cone(r2 - .1, BAF[0] - 2.4, 46.2, BAF[0]).cut(cyl(r1, 300, 0))).union(ring(r1, 46.2, BAF[0] - .01, BAF[1])); pad = cyl(r2, 40, ZLAMP - 18.4).cut(cyl(35.6, 60, ZLAMP - 14)).cut(cone(r1, ZLAMP - 18.41, 35.6, ZLAMP - 14))
    for k in range(4): w = w.union(pad.intersect(place(span(30, 41.4, -15.2, 15.2, ZLAMP - 18.4, ZLAMP + 13.8), k)))
    for k in range(4):
        n = CAM["slot"]/2; w = w.cut(place(xcyl(n, 30, 20, 0, ZL), k)).cut(place(span(30, 50, -n, n, z0 - 1, ZL), k))                 # slot open at the bottom: the four lenses are already on their boards and slip in as the drum comes down
        w = w.cut(place(cq.Workplane("YZ").workplane(offset=30).polyline([(-n - 4, z0 - .1), (n + 4, z0 - .1), (n, z0 + 5), (-n, z0 + 5)]).close().extrude(20), k))
        w = w.cut(place(lamp_board(.5, 20).translate((LAMP_X, 0, ZLAMP)), k)).cut(place(span(30, 45, -7.5, 13.5, ZLAMP - 7.5, ZLAMP + 7.5), k))
    return w
def board5_back(): return ZT - 18.7 - BRD["t"]
def top_cap():
    w = cyl(RC, ZT - SK1, SK1).union(cone(RC - .1, ZT - 9, RH, ZT - 5)).union(cyl(RH, 5.0, ZT - 5.0)).faces(">Z").edges().chamfer(1.6).union(eyes(ZT - 12, ZT - 1.6)); w = w.cut(cyl(LIP, ZT - FLOOR - SK1 + 5, SK1 - 5)).cut(ring(*GR, SK1 - 5, TUBE[1] + .5))
    for k, s in A8: w = w.union(rot(xcyl(8.6, 42, 14.2, 0, PIR_Z), 90*k + 22.5*s))
    w = windows(w, 4)
    for k, s in A8: w = w.cut(rot(xcyl(PIR_D/2, 30, 40, 0, PIR_Z), 90*k + 22.5*s))
    z = board5_back() + BRD["t"]
    for x in (-11.4, 11.4):
        for y in (-18.6, 18.0): w = w.union(cyl(2.2, ZT - FLOOR + .1 - z, z, x, y))                                                    # four pegs, board 5 is glued against them
    return eye_holes(w)
def lens_plate():                                                  # square plate whose slot slides into the groove of the lens barrel; two pieces, for the caps
    s = 28.0; return box(0, 0, 0, s, s, CAM["plate"]).edges("|Z").chamfer(6.0).cut(cyl(CAM["slot"]/2, 9, -1)).cut(box(0, s/4 + 1, -1, CAM["slot"], s/2 + 2, 9))
def gasket_door(h=None, z=None): D = DOOR; h = D["g"] if h is None else h; return door_shape(-.6, h, D["t"] if z is None else z).intersect(span(-99, 99, D["y0"] + .3, 99, -5, 99)).cut(span(-SLV["x"] - .4, SLV["x"] + .4, SLV["y0"] - .4, SLV["y1"] + .4, -9, 99)).cut(span(SDX + 3.1, SDX + 19.9, -9, SLV["y1"] + 1.9, -9, 99))

# ------------------------------------------------------------------ bought parts
def cam_body(k):
    f, y, z = lens_at(k); b = f - CAM["h"]; c = lambda r, d0, L: xcyl(r, b + d0, L, y, z); q = span(b, b + 2.25, y - 4.25, y + 4.25, z - 4.25, z + 4.25).union(c(4.0, 2.2, 2.0)).union(c(CAM["waist"]/2, 4.1, 3.1)).union(c(5.0, 7.0, 2.9))
    return place(q, k), place(xcyl(3.6, f - .1, .1, y, z).union(xcyl(3.0, f - .02, .5, y, z).faces(">X").edges().fillet(.4)), k)
def board():                                                       # camera board lying flat: z = 0 is the back of the PCB, front = +z, aerial end at +y, middle of the whole board (with aerial) at y = 0
    L, W = BRD["l"], BRD["w"]; e = (L + BRD["ant"])/2 - BRD["ant"]; t = BRD["t"]
    return {"pcb": span(-W/2, W/2, e - L, e, 0, t).union(span(-9, 9, e - .01, e + BRD["ant"], t - .8, t)), "can": span(-8, 8, e - 18.2, e - .5, t, t + 3.2), "fpc": box(0, e - BRD["fpc"], t, 17, 5.6, 2.0),
            "usb": box(-6.4, e - L + 3.1, t, 9.0, 7.4, 3.2).union(box(6.4, e - L + 3.1, t, 9.0, 7.4, 3.2)),
            "back": span(-7.2, 7.2, e - 15.5, e, -1.9, 0).union(box(-6.5, e - 43, -1.8, 7, 7, 1.8)), "wires": box(12.0, e - 45.5, -3.0, 3.0, 9.0, 3.0).union(box(12.0, e - 8.0, -3.0, 3.0, 12.0, 3.0))}
def put_board(w, k):
    e = (BRD["l"] + BRD["ant"])/2; up = lambda: w.rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), 90)
    if k in (0, 2): return rot(up().translate((XB, 0, ZB13 + e)), 90*k)                                                              # upright, aerial up
    if k in (1, 3): return rot(up().rotate((0, 0, 0), (1, 0, 0), -90).translate((YB, 0, ZB24 + BRD["w"]/2)), 90*k)                    # lying, aerial towards the picture's upper edge
    if k == 4: return w.rotate((0, 0, 0), (0, 0, 1), 180).translate((0, 0, board5_back()))                                          # flat under the top cap
    return w.rotate((0, 0, 0), (1, 0, 0), -90).translate((-16.0, 1.9, 21.5 + e))                                                    # board 6: upright beside the battery, aerial down, next to its camera
def cords(one_branch=True):                                        # four cords carry the bottom cap, pass the eyes of the top cap and go on to the tree
    c = {}
    for i, a in enumerate((45, 135, 225, 315)):
        x, y = polar(EYE_R, a); c[f"cord_{i}"] = cyl(CORD/2, ZT + 9, -4.0, x, y).union(cyl(3.4, 4.5, -4.6, x, y)); top = (0, 0, ZT + KNOT) if one_branch else (900 if x > 0 else -900, 0, ZT + 700)
        d = tuple(q - p for p, q in zip((x, y, ZT + 4), top)); c[f"cord_up_{i}"] = along(cyl(CORD/2, math.sqrt(sum(q*q for q in d)), 0), d, (x, y, ZT + 4))
    return c
def bought():
    c = {}
    for k in range(6):
        c[f"cam_body_{k}"], c[f"cam_glass_{k}"] = cam_body(k); x, y, z = lamp_at(k); c[f"lamp_pcb_{k}"] = place(lamp_board().translate((x, y, z)), k); c[f"lamp_led_{k}"] = place(xcyl(LAMP["led"], x, LAMP["tall"], y, z).faces(">X").edges().fillet(2.0), k)
        if k > 3:
            (y, z), (u, v), _ = SPOT[k]; q = H - .3 - PANE_T; c[f"pane_{k}"] = place(span(q, q + PANE_T, y - PANE/2, y + PANE/2, z - PANE/2, z + PANE/2), k); c[f"lamp_pane_{k}"] = place(span(q, q + PANE_T, u - LPANE/2, u + LPANE/2, v - LPANE/2, v + LPANE/2), k)
        for n, s in board().items(): c[f"node_{n}_{k}"] = put_board(s, k)
    c["tube"] = ring(RI, RO, *TUBE); dome = xcyl(6.0, -8.0, 8.02, 0, 0).union(xcyl(5.6, 0, 4.5, 0, 0).faces(">X").edges().fillet(3.5)); pins = span(-13.0, -8.0, -3.9, 3.9, -1.3, 1.3)
    for i, (k, s) in enumerate(A8): a = 90*k + 22.5*s; c[f"pir_{i}"] = rot(dome.translate((RC + 1.2, 0, PIR_Z)), a); c[f"pirpins_{i}"] = rot(pins.translate((RC + 1.2, 0, PIR_Z)), a)
    for i, k in ((8, 4), (9, 5)): c[f"pir_{i}"] = place(dome.translate((H, *SPOT[k][2])), k); c[f"pirpins_{i}"] = place(pins.translate((H, *SPOT[k][2])), k)
    y, z0, z1 = HUB["y"], HUB["z0"], HUB["z1"]; zm = (z0 + z1)/2; c["hub_pcb"] = span(-HUB["x"]/2, HUB["x"]/2, y, y + HUB["t"], z0, z1); y += HUB["t"]
    c["hub_plugs"] = span(-20, 20, y, y + 19.0, zm - 22.5, zm + 22.5); c["hub_parts"] = span(-19, 19, y, y + 4, zm + 23, zm + 38).union(span(-17.0, -4.4, y, y + 8.5, zm - 33.5, zm - 23)).union(span(-5, 5, y, y + 6.5, zm - 39.9, zm - 23))
    x = CLK["x"]; c["clk_pcb"] = span(x, x + 1.6, CLK["y0"], CLK["y1"], CLK["z0"], CLK["z1"]); x += 1.6; c["clk_parts"] = span(x, x + 8.5, 4, 17, CLK["z0"] + 1, CLK["z0"] + 14).union(span(x, x + 5, 4.5, 25.5, CLK["z0"] + 41, CLK["z0"] + 56))
    S = SLV; zb = S["z1"] - .6 - PACK[0]; ym = (S["y0"] + S["y1"])/2
    for i in (0, 1): c[f"pack_{i}"] = span(-PACK[1]/2, PACK[1]/2, ym - 13 + 13.1*i, ym - .2 + 13.1*i, zb, zb + PACK[0]).edges("|Y").fillet(6)
    c["usb_plug"] = span(-26, -8, ym - 11, ym - 2.5, zb - PLUG, zb - .1); y = S["y1"] + 1.4; c["sd_board"] = span(SDX + .4, SDX + .4 + SD[1], y, y + SD[2], 9.4, 9.4 + SD[0]); c["sd_card"] = span(SDX + 6, SDX + 17, y - 1.1, y, 7.4, 22.0)
    c["gasket_door"] = gasket_door(); c["screw_door"] = cyl(2.0, 14.0, -.1, *SCREW).union(cyl(5.0, 3.0, -3.0, *SCREW)); c["foam_ring"] = ring(46.2, RI - .02, BAF[0] + 1, BAF[1] - 1); return c
def coupons():
    b, d, t = bottom_cap(), drum(), top_cap(); lo = lambda s: s.translate((0, 0, -s.val().BoundingBox().zmin))
    return {"coupon_1_tube_groove": lo(b.intersect(rot(span(36, 70, -16, 16, 0, 21), 45))), "coupon_2_side_camera_and_lamp": lo(d.intersect(span(30, 50, -20, 20, 138, 198))),
            "coupon_3_motion_sensor": lo(rot(t, -22.5).intersect(span(36, 70, -13, 13, 193, 226)).rotate((0, 0, 0), (1, 0, 0), 180)), "coupon_4_board_clip": lo(rack().intersect(span(20, 40, -20, 20, 120, 156))), "coupon_5_door": lo(b.intersect(span(-45, 45, -50, 6, 0, 12)))}
