# the pictures and the film (run by scene.py)
def sm(x): x = max(0., min(1., x)); return x*x*x*(x*(6*x - 15) + 10)
def track(f, K):
    if f <= K[0][0]: return K[0][1]
    for (a, u), (b, v) in zip(K, K[1:]):
        if f <= b: return u + (v - u)*sm((f - a)/(b - a))
    return K[-1][1]
INNER = ("p_5", "tube", "p_4", "foam", "pir_0", "pir_1", "pir_2", "pir_3", "pir_4", "pir_5", "pir_6", "pir_7", "pir_8", "cam_0", "cam_1", "cam_2", "cam_3", "cam_4", "lamp_0", "lamp_1", "lamp_2", "lamp_3", "lamp_4", "pane_4", "lamp_pane_4", "p_6_lens_plate_4", "board_4", "scr_five", "flex", "lampw", "cord", "knot", "rope", "rain", "bead_top")
CUTAWAY = ("cord", "knot", "rope", "rain", "pir_0", "pir_3", "pir_8", "pir_9")                 # the sensors of the removed quarter would hang in the air
SHOTS = dict(hero=((), {}, dict(az=-22, el=8, V=.31, t=(0, 0, 122)), (1500, 1700)), wide=((), {}, dict(az=-30, el=6, V=.33, t=(0, 0, 124), px=.2), (1920, 1080)), eye=((), {}, dict(az=-14, el=4, V=.135, t=(0, 0, 160), fstop=8), (1500, 1300)), inside=(INNER, {}, dict(az=62, el=14, V=.19, t=(0, 0, 84), fstop=11), (1400, 1700)), under=((), {}, dict(az=-28, el=-34, V=.27, t=(0, 0, 100)), (1500, 1500)), top=((), {}, dict(az=-30, el=42, V=.28, t=(0, 0, 125)), (1500, 1500)),
    exploded=((), dict(k=1, cords=1, wires=1), dict(az=-38, el=9, V=.80, t=(0, 0, 172), fstop=11), (1100, 2000)), service=((), dict(door=1, slide=.62), dict(az=-66, el=-10, V=.40, t=(0, -10, 62)), (1400, 1800)), section=(CUTAWAY, {}, dict(az=45, el=10, V=.27, t=(0, 0, 108), fstop=11), (1500, 1700)), night=((), {}, dict(az=-22, el=8, V=.31, t=(0, 0, 122), night=1), (1500, 1700)), cover=((), {}, dict(az=-22, el=6, V=.44, t=(0, 0, 150)), (1500, 2300)))
CUTOUT = dict(hub_board=((), {}, dict(az=90, el=0, V=.0860, t=(0, 11, 71.5), fstop=0), (1070, 1850)), card=((), {}, dict(az=-22, el=8, V=.36, t=(0, 0, 133), fstop=0), (1000, 1600)), ortho_front=((), {}, dict(az=0, el=0, V=.27, t=(0, 0, 108), fstop=0), (1500, 2025)), ortho_top=((), {}, dict(az=0, el=89.99, V=.27, t=(0, 0, 108), fstop=0), (1500, 2025)), ortho_section=(CUTAWAY, {}, dict(az=45, el=0, V=.27, t=(0, 0, 108), fstop=0), (1500, 2025)))      # no background; ortho = true scale, 200 x 270 mm
if MODE == "still":
    for n in A[2:]:
        cut_ = n in CUTOUT; keys, P_, V_, res = (CUTOUT if cut_ else SHOTS)[n]; sc.render.resolution_x, sc.render.resolution_y = res; hide(keys, n.endswith("section")); pose(**P_); children(); view(**V_); backdrop(look(V_["az"], V_["el"]), look(8, -12) if n == "under" else look(V_["az"], V_["el"]))
        if n == "hub_board": [setattr(o, "hide_render", not q.startswith("hub_")) for q, o in O.items()]; children(); cd.type = "ORTHO"; cd.ortho_scale = .0860; sc.view_settings.exposure += 1.1      # the board alone, as it arrives
        if n.startswith("ortho_"): cd.type = "ORTHO"; cd.ortho_scale = .27; [setattr(O[q], "hide_render", True) for q in ("knot", "rope")]
        shoot(os.path.join(os.environ.get("OC_OUT", OUT), n + ".png"), res, int(os.environ.get("OC_SPP", 256)), cut_); cd.type = "PERSP"
if MODE == "film":                                                                    # the scrolling film of the website: 180 pictures, wide for screens, tall for phones
    KIND, F0, F1, ST, FO = A[2], int(A[3]), int(A[4]), int(A[5]), A[6]; os.makedirs(FO, exist_ok=True); W_ = KIND == "wide"; res = (1920, 1080) if W_ else (1080, 1920)
    EX = [(0, 0), (62, 0), (92, 1), (99, 1), (117, 0), (179, 0)]; CO = [(0, 0), (55, 0), (66, 1), (113, 1), (124, 0)]; WI = [(0, 0), (59, 0), (68, 1), (110, 1), (118, 0)]; DO = [(0, 0), (116, 0), (126, 1), (131, 1), (141, 0), (179, 0)]; SL = [(0, 0), (120, 0), (129, .8), (134, 0), (179, 0)]
    AZ = [(0, -30), (26, 0), (44, 36), (60, 62), (92, 132), (102, 146), (126, 296), (134, 302), (150, 372), (179, 420)]; EL = [(0, 6), (22, 32), (42, -27), (60, 4), (92, 8), (106, 9), (122, -16), (134, -14), (150, 3), (179, 8)]; NI = [(0, 0), (150, 0), (166, 1), (179, 1)]
    VV = [(0, .34), (24, .30), (44, .29), (62, .31), (92, .75), (100, .75), (120, .42), (134, .42), (148, .20), (162, .31), (179, .33)] if W_ else [(0, .54), (24, .47), (44, .46), (62, .50), (92, 1.16), (100, 1.16), (120, .66), (134, .66), (148, .32), (162, .50), (179, .54)]
    TZ = [(0, 126), (24, 120), (44, 104), (62, 118), (92, 172), (100, 172), (120, 62), (134, 66), (148, 172), (162, 124), (179, 122)]
    BA = [(0, -30), (24, -12), (44, 8), (60, 15), (92, 48), (102, 52), (126, 85), (134, 88), (150, 105), (179, 122)]; BE = [(0, 1), (22, 12), (42, -12), (60, 2), (92, 5), (106, 5), (122, -9), (134, -9), (150, 0), (179, 2)]      # direction of the forest behind it
    for f in range(F0, F1 + 1, ST):
        out = os.path.join(FO, f"f{f:03d}.png")
        if os.path.exists(out): continue
        k = track(f, EX); sc.render.resolution_x, sc.render.resolution_y = res; hide(); pose(k if k > .001 else 0, 0 if k > .001 else track(f, DO), 0 if k > .001 else track(f, SL), track(f, CO), track(f, WI)); children(); backdrop(look(track(f, AZ), track(f, EL)), look(track(f, BA), track(f, BE))); pan(look(track(f - .5, BA), track(f - .5, BE)), look(track(f + .5, BA), track(f + .5, BE))); view(track(f, AZ), track(f, EL), track(f, VV), (0, 0, track(f, TZ)), night=track(f, NI), fstop=5.6 + 5*k, key=1 + .45*k, px=.2 if W_ else 0, py=0 if W_ else .15); shoot(out, res, int(os.environ.get("OC_SPP", 144)))
