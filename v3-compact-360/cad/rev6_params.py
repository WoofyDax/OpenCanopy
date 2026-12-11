"""Rev 6 (compact): 3 x Waveshare IMX219-160 IR-CUT + Raspberry Pi 4 B in a 3-1/2 in OD clear tube, THREE printed files.
Single source of dimensions, mm, plus the fit check.  Tube axis = z, z = 0 is the top face of the base plate (inside the tube).
Tags: [SRC] published, [DRAW] read off a picture, [KICAD] from our board, [ASSUMED] MEASURE ON THE REAL PART and re-run.
Run from this folder:  python rev6_params.py   (writes rev6_params.scad and fit_report.txt)"""
import json, math
P = dict(
  # clear EXTRUDED acrylic tube 3-1/2 in OD x 3-1/4 in ID x 1/8 in wall, cut to 6 in [SRC onlinemetals.com mp-00063189: OD and ID tolerance +-0.040 in = +-1.02 mm]
  tube_od=88.9, tube_id=82.55, tube_tol=1.02, tube_L=152.4,
  # face seal at both ends: tube end sits in a groove in the cap on a 3.0 mm O-ring / cord (squeeze set by 6 stop pads)
  g_in=40.3, g_out=45.7, g_depth=3.6, stop_h=2.2, oring_cs=3.0,
  plate_t=10.0, cap_R=48.7, top_h=20.5, top_plate=3.5,
  rod_az=[60, 180, 308], rod_R=50.4, ear_R=4.5, rod_d=3.4, nut_af=5.6, nut_depth=2.8,   # 3 x M3 threaded rod outside the tube clamps the caps (308 = 8 deg off: one way round)
  strap_w=22.0, strap_az=[90, 270],                       # strap tabs on the base cap
  tripod_d=8.0, tripod_depth=8.0,                         # BLIND hole for a 1/4-20 heat-set insert [ASSUMED: check yours]
  # ---- Waveshare IMX219-160 IR-CUT, IR LED boards REMOVED
  cam_w=32.04, cam_h=26.44, cam_pcb_t=1.2,                # [SRC] board size; thickness [ASSUMED]
  hole_u=13.95, hole_v_top=2.3, hole_v_bot=-11.6,         # [DRAW] 4 corner holes, from board centre (checked against the user's photo)
  lens_u=1.2, lens_v=-4.0,                                # [DRAW] lens axis from board centre
  ircut_w=19.2, ircut_h=25.8, ircut_depth=14.0,           # [DRAW] width/height; depth [ASSUMED]
  lens_d=14.0, lens_tip=24.0,                             # [ASSUMED] *** MEASURE: PCB back face to front of lens (must be <= about 26) ***
  pupil_back=3.0,
  cam_d=13.0, cam_az=[0, 120, 240],
  hfov=124.0, vfov=91.0,                                  # [SRC single retailer]
  # ---- Raspberry Pi 4 B standing on edge (USB end up) with the Arducam 4-port multiplexer on GPIO pins 1-26
  pi=(22.0, 56.0, 88.0), pi_x=0.0, pi_dy=-4.0, pi_z0=11.0,   # [SRC] 85 x 56; stack thickness [ASSUMED]; pi_dy = sideways shift so the USB-C plug stays inside the tube
  usbc=(6.0, 11.0, 11.0), usbc_pos=(-5.0, 30.7, 22.2),    # right-angle USB-C power pigtail [ASSUMED]
  pack=(19.2, 37.6, 70.0), pack_x=22.1, pack_z0=10.0,     # [ASSUMED] 2S1P 18650 pack with PCM
  trig=(11.94, 56.0, 63.3), trig_x=-19.5, trig_z0=11.0,   # [KICAD] trigger board, parts face +x
  hub_z0=100.0, wall_t=2.0, base_top=91.0,                # camera hub bottom; the Pi/battery/trigger guides stop at base_top
  baffle_t=3.0, baffle_R=40.0, ribbon_gap=5.8,            # IR baffle thickness and the room above the camera boards for the ribbon bend
  belt_r=39.2, belt_h=12.0, belt_len=240.0,               # [KICAD] IR flex belt rev6 (2*pi*39.3 = 247 mm)
  pir_pcb=(1.2, 10.0, 8.0), pir_az=[0, 120, 240],         # AM312 mini PIR: PCB 10 x 8 [SRC seller pages]; thickness [ASSUMED]
  pir_lens_d=9.5, pir_lens_h=8.0,                         # [ASSUMED]
  win_d=14.0, win_depth=2.5, win_bore=10.6, pir_dz=12.0,  # HDPE window recess, lens bore, PIR height above the cap's inner face
  reed=(2.7, 2.7, 14.0), reed_pos=(0.0, -36.5, 52.0),
  # Gore PolyVent Standard M12x1.5 PMF100320 [SRC Gore datasheet: head 17, overall 15.55, thread 10, hole 12.2, 60 deg chamfer to 14.3]
  vent_hole=12.2, vent_chamfer=14.3, vent_xy=(0.0, -22.0), vent_cb_d=24.0, vent_cb_h=7.0, vent_head_d=17.0, vent_head_h=5.55, vent_thread=10.0,
)
P["R_to"] = P["tube_od"] / 2; P["R_ti"] = P["tube_id"] / 2
P["R_ti_min"] = (P["tube_id"] - P["tube_tol"]) / 2; P["R_to_max"] = (P["tube_od"] + P["tube_tol"]) / 2
P["inset"] = P["g_depth"] - P["stop_h"]                     # how far each tube end sits inside its groove
P["z_tube0"] = -P["inset"]; P["z_tube1"] = P["z_tube0"] + P["tube_L"]
P["z_c"] = P["z_tube1"] - P["inset"]                        # inner face of the top cap
P["R_in"] = 37.9                                            # top-cap cavity radius = front face of the PIR board
P["pir_z"] = P["z_c"] + P["pir_dz"]
P["z_top"] = P["z_c"] + P["top_h"]
P["H_total"] = P["z_top"] + P["plate_t"]
P["Rb"] = P["R_ti_min"] - 0.5                               # limit for everything that goes inside the tube
P["hub_zb"] = P["hub_z0"] + 2.0 + P["cam_h"] / 2           # camera board centre height
P["cam_z"] = P["hub_zb"] + P["lens_v"]                      # lens axis height
P["baffle_z0"] = P["hub_zb"] + P["cam_h"] / 2 + P["ribbon_gap"]
P["baffle_z1"] = P["baffle_z0"] + P["baffle_t"]
open("rev6_params.scad", "w").write("\n".join("%s = %s;" % (k, json.dumps(list(v) if isinstance(v, tuple) else v)) for k, v in P.items()) + "\n")

rep = []; ok = True
def line(s, good=True):
    global ok; ok &= good; rep.append(s + ("  OK" if good else "  FAIL"))
lim = P["Rb"]
boxes = {}
def box(n, cx, cy, sx, sy, z0, z1): boxes[n] = (cx - sx/2, cx + sx/2, cy - sy/2, cy + sy/2, z0, z1)
box("pi4+mux_stack", P["pi_x"], P["pi_dy"], P["pi"][0], P["pi"][1], P["pi_z0"], P["pi_z0"] + P["pi"][2])
box("usb_c_pigtail", P["usbc_pos"][0], P["usbc_pos"][1], P["usbc"][0], P["usbc"][1], P["usbc_pos"][2] - 5.5, P["usbc_pos"][2] + 5.5)
box("battery_pack", P["pack_x"], 0, P["pack"][0], P["pack"][1], P["pack_z0"], P["pack_z0"] + P["pack"][2])
box("trigger_board", P["trig_x"], 0, P["trig"][0], P["trig"][1], P["trig_z0"], P["trig_z0"] + P["trig"][2])
box("reed", P["reed_pos"][0], P["reed_pos"][1], P["reed"][0], P["reed"][1], P["reed_pos"][2] - 7, P["reed_pos"][2] + 7)
for n, b in boxes.items():
    r = max(math.hypot(x, y) for x in b[:2] for y in b[2:4])
    line("%-14s corner radius %.1f mm (limit %.1f)  z %.1f..%.1f" % (n, r, lim, b[4], b[5]), r <= lim and b[5] <= P["hub_z0"] - 0.5)
names = list(boxes)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        A, B = boxes[names[i]], boxes[names[j]]
        gap = max(B[0] - A[1], A[0] - B[1], B[2] - A[3], A[2] - B[3], B[4] - A[5], A[4] - B[5])
        if names[i] == "pi4+mux_stack" and names[j] == "usb_c_pigtail": continue
        if gap < 2.0: line("gap %.1f mm  %s / %s" % (gap, names[i], names[j]), gap >= 0)
d = P["cam_d"]
pts = []
for r, c, w in ((d, 0.0, P["cam_w"]), (d + P["cam_pcb_t"], 0.0, P["cam_w"]), (d + P["ircut_depth"], 0.6, P["ircut_w"]), (d + P["lens_tip"], P["lens_u"], P["lens_d"])):
    pts += [(r, c - w / 2), (r, c + w / 2)]
rmax = max(math.hypot(*p) for p in pts)
line("camera x3      max radius %.1f mm (limit %.1f); lens tip to inner wall %.2f mm (nominal ID), %.2f mm (min ID)"
     % (rmax, lim, P["R_ti"] - d - P["lens_tip"], P["R_ti_min"] - d - P["lens_tip"]), rmax <= lim)
side = min(r * math.tan(math.radians(60)) - abs(t) for r, t in pts)
line("camera x3      smallest clearance to the neighbour's sector %.1f mm" % side, side > 0.5)
tipmax = math.sqrt(lim ** 2 - (P["lens_u"] + P["lens_d"] / 2) ** 2) - d
line("longest lens (PCB back -> lens front) that still fits at cam_d=%.0f: %.1f mm" % (d, tipmax), tipmax >= P["lens_tip"])
line("hub: Pi/USB top z %.1f, hub bottom z %.1f" % (P["pi_z0"] + P["pi"][2], P["hub_z0"]), P["hub_z0"] >= P["pi_z0"] + P["pi"][2] + 0.5)
line("camera board top z %.1f; room under the baffle %.1f mm" % (P["hub_zb"] + P["cam_h"] / 2, P["ribbon_gap"]), P["ribbon_gap"] >= 5)
line("IR belt: LED tips at radius %.2f (min tube inner radius %.2f)" % (P["belt_r"] + 1.0, P["R_ti_min"]), P["belt_r"] + 1.0 < P["R_ti_min"])
circ = 2 * math.pi * (P["belt_r"] + 0.1)
line("IR belt length %.0f mm on a %.1f mm circumference (gap %.1f mm)" % (P["belt_len"], circ, circ - P["belt_len"]), 1 <= circ - P["belt_len"] <= 12)
line("belt zone z %.1f..%.1f fits between baffle top and cap face z %.1f" % (P["baffle_z1"], P["baffle_z1"] + P["belt_h"], P["z_c"]), P["baffle_z1"] + P["belt_h"] <= P["z_c"])
line("groove %.1f..%.1f holds the whole tube wall incl. tolerance (%.2f..%.2f)" % (P["g_in"], P["g_out"], P["R_ti_min"], P["R_to_max"]), P["g_in"] < P["R_ti_min"] - 0.3 and P["g_out"] > P["R_to_max"] + 0.0)
line("O-ring squeeze %.0f %% (stop %.1f vs cord %.1f)" % (100 * (P["oring_cs"] - P["stop_h"]) / P["oring_cs"], P["stop_h"], P["oring_cs"]), 15 <= 100 * (P["oring_cs"] - P["stop_h"]) / P["oring_cs"] <= 35)
line("cap wall beside the groove: inside %.1f mm, outside %.1f mm" % (P["g_in"] - P["R_in"], P["cap_R"] - P["g_out"]), P["g_in"] - P["R_in"] >= 2 and P["cap_R"] - P["g_out"] >= 2.5)
line("rod hole edge to groove %.1f mm" % (P["rod_R"] - P["rod_d"] / 2 - P["g_out"]), P["rod_R"] - P["rod_d"] / 2 - P["g_out"] >= 2.5)
line("rod clear of the largest tube OD by %.1f mm" % (P["rod_R"] - P["rod_d"] / 2 - P["R_to_max"]), P["rod_R"] - P["rod_d"] / 2 - P["R_to_max"] >= 1.0)
line("PIR window recess (z %.1f..%.1f) clears the groove top (z %.1f)" % (P["pir_dz"] - P["win_d"] / 2, P["pir_dz"] + P["win_d"] / 2, P["g_depth"]), P["pir_dz"] - P["win_d"] / 2 - P["g_depth"] >= 0.6)
line("PIR window recess top %.1f below the cap top face %.1f" % (P["pir_dz"] + P["win_d"] / 2, P["top_h"]), P["top_h"] - P["pir_dz"] - P["win_d"] / 2 >= 1.0)
pxf = P["cap_R"] - P["win_depth"] - 0.3 - P["pir_lens_h"]
line("PIR lens room: PCB front at radius %.1f, cavity wall at %.1f" % (pxf, P["R_in"]), pxf <= P["R_in"] + 0.05)
line("floor left above the blind tripod hole %.1f mm" % (P["plate_t"] - P["tripod_depth"]), P["plate_t"] - P["tripod_depth"] >= 2)
wall = P["plate_t"] - P["vent_cb_h"]
line("vent seat wall %.1f mm, thread left for the nut %.1f mm, head recessed %.2f mm" % (wall, P["vent_thread"] - wall, P["vent_cb_h"] - P["vent_head_h"]), P["vent_thread"] - wall >= 4 and P["vent_cb_h"] >= P["vent_head_h"])
vx, vy = P["vent_xy"]
line("vent counterbore (r %.1f at %.0f,%.0f) vs tripod hole: gap %.1f mm; counterbore inside the groove: %s" % (P["vent_cb_d"] / 2, vx, vy, math.hypot(vx, vy) - P["vent_cb_d"] / 2 - P["tripod_d"] / 2, "yes"),
     math.hypot(vx, vy) - P["vent_cb_d"] / 2 - P["tripod_d"] / 2 >= 2 and math.hypot(vx, vy) + P["vent_cb_d"] / 2 <= P["g_in"] - 1)
rod_len = P["H_total"] - 0.8
rep.append("tube %.1f OD x %.1f long; cap diameter %.1f (rod ears reach R %.1f); total height %.1f mm; envelope %.2f L"
           % (P["tube_od"], P["tube_L"], 2 * P["cap_R"], P["rod_R"] + P["ear_R"], P["H_total"], math.pi * P["cap_R"] ** 2 * P["H_total"] / 1e6))
rep.append("3 x M3 threaded rod about %.0f mm (cut to fit after assembly) + 6 nuts + 6 washers" % rod_len)
rep.append("RESULT: " + ("ALL PARTS FIT (box model, assumed dimensions)" if ok else "PROBLEMS FOUND"))
print("\n".join(rep)); open("fit_report.txt", "w", encoding="utf-8").write("\n".join(rep) + "\n")
