"""OpenCanopy v6 hub board generator (KiCad 10).  45.72 x 81.28 mm, 2 layers, all parts on one side, made and assembled by a board house.
It carries the six board plugs, the six lamp plugs with their switches, the 3.3 V supply of the lamps, the tilt sensor and the plug for the clock module.
Uses the helper scripts in tools/.  Run it through run_board.sh.
Pinouts: TLV62569DBV and MMA8452Q from their datasheets, compared with the JLCPCB part library (check_parts.py)."""
import csv, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "tools"), os.path.join(HERE, "..", "wiring")]
import kicad_gen; kicad_gen.CUSTOM_DIR = os.path.join(HERE, "lib")
from boardlib import *
import hub as HUB
OUT = os.path.join(HERE, "hub"); NAME = "opencanopy_v6_hub"; W, Hh = HUB.W, HUB.H; PL = HUB.plugs(); D = Design(NAME, "OpenCanopy v6 hub board", OUT)
# ------------------------------------------------------------------ library: two footprints and one symbol that KiCad does not have
def eff(s=1.0): return f"(effects (font (size {s:g} {s:g}) (thickness 0.15)))"
def fline(a, b, c, d, lay, w=.12): return f'\t(fp_line (start {a:g} {b:g}) (end {c:g} {d:g}) (stroke (width {w:g}) (type default)) (layer "{lay}") (uuid "{U()}"))\n'
def frect(x0, y0, x1, y1, lay, w=.12): return fline(x0, y0, x1, y0, lay, w) + fline(x1, y0, x1, y1, lay, w) + fline(x1, y1, x0, y1, lay, w) + fline(x0, y1, x0, y0, lay, w)
def model(name, at=(0, 0, 0), turn=0): return '\t(model "${KICAD10_3DMODEL_DIR}/%s"\n\t\t(offset (xyz %g %g %g))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 %g))\n\t)\n' % (name, *at, turn)          # look-alikes from the KiCad library, for pictures only
def footprint(name, descr, body, attr, ry):
    pr = lambda k, v, y, lay: f'\t(property "{k}" "{v}"\n\t\t(at 0 {y:g} 0)\n\t\t(layer "{lay}")\n\t\t(uuid "{U()}")\n\t\t{eff()}\n\t)\n'
    open(os.path.join(HERE, "lib", "opencanopy.pretty", name + ".kicad_mod"), "w", encoding="utf-8", newline="\n").write(f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "opencanopy_gen")\n\t(generator_version "1.0")\n\t(layer "F.Cu")\n\t(descr "{descr}")\n' + pr("Reference", "REF**", -ry, "F.SilkS") + pr("Value", name, ry, "F.Fab") + f"\t(attr {attr})\n" + body + ")\n")
def smd(n, x, y, w, h): return f'\t(pad "{n}" smd rect\n\t\t(at {x:g} {y:g})\n\t\t(size {w:g} {h:g})\n\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t\t(uuid "{U()}")\n\t)\n'
H06 = "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical"; HE = "opencanopy:PinHeader_1x06_P2.54mm_Edge"
def library():
    os.makedirs(os.path.join(HERE, "lib", "opencanopy.pretty"), exist_ok=True); p = ""
    for i in range(5): p += smd(1 + i, -1.35, -1 + .5*i, .6, .25) + smd(9 + i, 1.35, 1 - .5*i, .6, .25)
    for i in range(3): p += smd(6 + i, -.5 + .5*i, 1.35, .25, .6) + smd(14 + i, .5 - .5*i, -1.35, .25, .6)
    p += frect(-1.5, -1.5, 1.5, 1.5, "F.Fab", .1) + frect(-1.95, -1.95, 1.95, 1.95, "F.CrtYd", .05) + "".join(fline(s*1.62, t*1.62, s*1.35, t*1.62, "F.SilkS") + fline(s*1.62, t*1.62, s*1.62, t*1.35, "F.SilkS") for s in (1, -1) for t in (1, -1) if (s, t) != (-1, -1)) + fline(-2.2, -1.0, -2.0, -1.0, "F.SilkS", .3) + model("Package_DFN_QFN.3dshapes/MPS_QFN-16_3x3mm_P0.5mm.step")
    footprint("MMA8452Q_QFN-16_3x3mm_P0.5mm", "NXP MMA8452Q, 16 pins, five on two sides and three on the other two", p, "smd", 2.8)
    q = "".join(f'\t(pad "{n}" thru_hole circle\n\t\t(at {x:g} 0)\n\t\t(size 2.2 2.2)\n\t\t(drill 1.3)\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n\t\t(uuid "{U()}")\n\t)\n' for n, x in ((1, -2.54), (2, 2.54)))
    q += frect(-5.08, -5.64, 5.08, 4.52, "F.SilkS") + frect(-5.08, -5.64, 5.08, 4.52, "F.Fab", .1) + frect(-5.35, -5.68, 5.35, 4.8, "F.CrtYd", .05) + fline(-5.08, 2.6, 5.08, 2.6, "F.SilkS") + model("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal.step", (2.54, .7, 0), 180)
    footprint("ScrewTerminal_WJ500V_1x02_P5.08mm", "Kangnex WJ500V-5.08-2P screw terminal, the wires enter at the -y side", q, "through_hole", 6.6)
    e_ = footprint_text(H06); e_ = re.sub(r'\n\t\(fp_line(?:(?!\n\t\)).)*?\(layer "F\.SilkS"\)(?:(?!\n\t\)).)*\n\t\)', "", e_, flags=re.S).replace('"PinHeader_1x06_P2.54mm_Vertical"', '"PinHeader_1x06_P2.54mm_Edge"'); open(os.path.join(HERE, "lib", "opencanopy.pretty", "PinHeader_1x06_P2.54mm_Edge.kicad_mod"), "w", encoding="utf-8", newline="\n").write(e_)       # the same without print beyond the edge of the board
    L_ = [("1", "VDDIO", "power_in"), ("14", "VDD", "power_in"), ("2", "BYP", "passive"), ("4", "SCL", "input"), ("6", "SDA", "bidirectional"), ("7", "SA0", "input")]; R_ = [("11", "INT1", "output"), ("9", "INT2", "output"), ("5", "GND", "power_in"), ("10", "GND", "power_in"), ("12", "GND", "power_in")]; N_ = [("3", "NC", "no_connect"), ("8", "NC", "no_connect"), ("13", "NC", "no_connect"), ("15", "NC", "no_connect"), ("16", "NC", "no_connect")]
    pin = lambda n, nm, ty, x, y, a: f'\t\t\t(pin {ty} line\n\t\t\t\t(at {x:g} {y:g} {a})\n\t\t\t\t(length 2.54)\n\t\t\t\t(name "{nm}"\n\t\t\t\t\t(effects (font (size 1 1)))\n\t\t\t\t)\n\t\t\t\t(number "{n}"\n\t\t\t\t\t(effects (font (size 1 1)))\n\t\t\t\t)\n\t\t\t)\n'
    pr = lambda k, v, y, h=True: f'\t\t(property "{k}" "{v}"\n\t\t\t(at 0 {y:g} 0)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)' + ("\n\t\t\t\t(hide yes)" if h else "") + "\n\t\t\t)\n\t\t)\n"
    s = '\t(symbol "MMA8452Q"\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n' + pr("Reference", "U", 16, False) + pr("Value", "MMA8452Q", -16, False) + pr("Footprint", "opencanopy:MMA8452Q_QFN-16_3x3mm_P0.5mm", 0) + pr("Datasheet", "https://www.nxp.com/docs/en/data-sheet/MMA8452Q.pdf", 0) + pr("Description", "3-axis accelerometer, 12 bit, I2C", 0)
    s += '\t\t(symbol "MMA8452Q_0_1"\n\t\t\t(rectangle\n\t\t\t\t(start -10.16 13.97)\n\t\t\t\t(end 10.16 -13.97)\n\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n\t\t\t\t(fill\n\t\t\t\t\t(type background)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t\t(symbol "MMA8452Q_1_1"\n'
    s += "".join(pin(n, nm, ty, -12.7, 11.43 - 2.54*i, 0) for i, (n, nm, ty) in enumerate(L_)) + "".join(pin(n, nm, ty, 12.7, 11.43 - 2.54*i, 180) for i, (n, nm, ty) in enumerate(R_)) + "".join(pin(n, nm, ty, 12.7, -1.27 - 2.54*i, 180) for i, (n, nm, ty) in enumerate(N_)) + "\t\t)\n\t\t(embedded_fonts no)\n\t)\n"
    open(os.path.join(HERE, "lib", "opencanopy.kicad_sym"), "w", encoding="utf-8", newline="\n").write('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "opencanopy_gen")\n\t(generator_version "1.0")\n' + s + ")\n")
library()
# ------------------------------------------------------------------ parts.  The last field is the part number at JLCPCB / LCSC
C06 = "Connector_Generic:Conn_01x06"; LCSC = {}
def part(b, ref, sym, val, fp, nets, mpn, lcsc, size=(30, 20)): D.part(b, ref, sym, val, fp, nets, mpn, size=size); LCSC[ref] = lcsc
def R(b, ref, val, x, y): part(b, ref, "Device:R", val, R0603, {"1": x, "2": y}, f"{val} 1% 0603", {"10k": "C25804", "100k": "C25803", "22k": "C31850", "100R": "C22775"}[val], (14, 14))
def C(b, ref, val, x, y): fp, m, l = {"22u": (C0805, "22 uF 25 V X5R 0805", "C45783"), "10u": (C0805, "10 uF 25 V X5R 0805", "C15850"), "100n": (C0603, "100 nF 50 V X7R 0603", "C14663"), "100u": ("Capacitor_SMD:C_1206_3216Metric", "100 uF 6.3 V X5R 1206", "C15008")}[val]; part(b, ref, "Device:C", val, fp, {"1": x, "2": y}, m, l, (14, 14))
def header(b, ref, val, nets): part(b, ref, C06, val, HE if ref[0] == "P" else H06, {str(i + 1): n for i, n in enumerate(nets)}, "PZ254V-11-06P", "C492405", (24, 22))
net = lambda r: [q[1] for q in PL[r][1]]; b = "BOARD_PLUGS"
for n in range(1, 7): header(b, f"P{n}", f"BOARD {n}", net(f"P{n}"))
header(b, "P7", "BOARD 6 second plug", [None]*3 + net("P7")); b = "LAMPS"
for k in (1, 2, 3): header(b, f"L{k + 3}{k}", f"LAMP {k + 3} and LAMP {k}", net(f"L{k + 3}") + net(f"L{k}")[::-1])
for n in range(1, 7): part(b, f"Q{n}", "Transistor_FET:AO3400A", "AO3400A", SOT23, {"1": f"GATE{n}", "2": "GND", "3": f"LAMP{n}-"}, "AO3400A", "C20917", (20, 18)); R(b, f"R{n}", "10k", f"GATE{n}", "GND")
R(b, "R7", "10k", "+3V3_LAMP", "TRIG"); R(b, "R8", "10k", "+3V3_LAMP", "BUS_B"); b = "POWER"
part(b, "J1", "Connector:Screw_Terminal_01x02", "5V IN", "opencanopy:ScrewTerminal_WJ500V_1x02_P5.08mm", {"1": "+5V_IN", "2": "GND"}, "WJ500V-5.08-2P", "C8465", (24, 16)); part(b, "F1", "Device:Polyfuse", "3A hold", "Fuse:Fuse_1812_4532Metric", {"1": "+5V_IN", "2": "+5V"}, "BSMD1812-300-16V", "C883162", (16, 14))
part(b, "D1", "Device:D_Schottky", "SS34", "Diode_SMD:D_SMA", {"1": "+5V", "2": "GND"}, "SS34", "C8678", (18, 14)); C(b, "C1", "100u", "+5V", "GND"); C(b, "C2", "100u", "+5V", "GND"); C(b, "C3", "22u", "+5V", "GND"); C(b, "C4", "22u", "+5V", "GND")
part(b, "U1", "Regulator_Switching:TLV62569DBV", "TLV62569DBV", "Package_TO_SOT_SMD:SOT-23-5", {"1": "+5V", "2": "GND", "3": "SW", "4": "+5V", "5": "FB"}, "TLV62569DBVR", "C141836", (34, 24)); part(b, "L1", "Device:L", "2.2uH", "Inductor_SMD:L_Sunlord_SWPA4030S", {"1": "SW", "2": "+3V3_LAMP"}, "SWPA4030S2R2NT", "C279948", (14, 14))
R(b, "R9", "100k", "+3V3_LAMP", "FB"); R(b, "R10", "22k", "FB", "GND"); C(b, "C5", "22u", "+3V3_LAMP", "GND"); C(b, "C6", "22u", "+3V3_LAMP", "GND"); b = "CLOCK_AND_TILT"
header(b, "U2", "CLOCK DS3231", net("U2") + [None]); R(b, "R12", "100R", "+3V3", "VCLK"); R(b, "R13", "10k", "+3V3", "SDA"); R(b, "R14", "10k", "+3V3", "SCL")
part(b, "U3", "opencanopy:MMA8452Q", "MMA8452Q", "opencanopy:MMA8452Q_QFN-16_3x3mm_P0.5mm", {"1": "+3V3", "2": "BYP", "3": None, "4": "SCL", "5": "GND", "6": "SDA", "7": "GND", "8": None, "9": None, "10": "GND", "11": None, "12": "GND", "13": None, "14": "+3V3", "15": None, "16": None}, "MMA8452QR1", "C11360", (44, 34))
C(b, "C7", "10u", "+3V3", "GND"); C(b, "C8", "100n", "+3V3", "GND"); C(b, "C9", "100n", "BYP", "GND")
D.pflags = ["+5V_IN", "+5V", "GND", "+3V3", "+3V3_LAMP", "VCLK"]
D.schematic({"BOARD_PLUGS": (30, 40), "LAMPS": (30, 140), "POWER": (260, 40), "CLOCK_AND_TILT": (260, 180), "_notes": (30, 330)},
    ["The board plugs carry the numbers that are printed next to the holes of the camera boards: 5V, GND, 21, 42, 41, 47.", "Lamp plugs: -, empty, +.  Turned round, the lamp stays dark and nothing is damaged.", "3.3 V for the lamps = 0.6 V x (1 + 100k/22k) = 3.33 V.  The clock, the tilt sensor and their pull-ups run on the 3.3 V of camera board 6.", "D1 protects the camera boards if the two battery wires are swapped: it shorts the reversed voltage and the fuse opens.  R12 protects the clock."], paper="A2")
rules = {"min_clearance": .15, "min_track_width": .2, "min_via_diameter": .6, "min_through_hole_diameter": .3, "min_copper_edge_clearance": .3, "min_resolved_spokes": 1, "min_text_height": .7, "min_text_thickness": .1}
cls = [{"name": "Default", "clearance": .2, "track_width": .25, "via_diameter": .7, "via_drill": .35}, {"name": "Power", "clearance": .2, "track_width": .8, "via_diameter": .8, "via_drill": .4}, {"name": "Ground", "clearance": .2, "track_width": .4, "via_diameter": .7, "via_drill": .35}]
D.tables(rules, cls, [("Power", n) for n in ("+5V_IN", "+3V3_LAMP", *[f"LAMP{n}-" for n in range(1, 7)])] + [("Ground", "GND"), ("Ground", "+5V")]); rj = os.path.join(OUT, NAME + ".rules.json"); q = json.load(open(rj)); q["route_clearance"] = .24; json.dump(q, open(rj, "w"), indent=2)
# ------------------------------------------------------------------ places: x, y, turn
xy = lambda r, i=0: PL[r][1][i][2:]; pl = {**{f"P{n}": (*xy(f"P{n}"), 270 if n < 4 else 90) for n in range(1, 7)}, "P7": (31.75, 62.23, 90), "U2": (*xy("U2"), 90), **{f"L{k + 3}{k}": (*xy(f"L{k + 3}"), 90) for k in (1, 2, 3)}, "J1": (6.4, 75.3, 180)}
for k in (0, 1, 2): y = 27.9 + 15.24*k; pl.update({f"Q{k + 1}": (31.2, y, 180), f"R{k + 1}": (34.9, y + .95, 0), f"Q{k + 4}": (14.5, y, 0), f"R{k + 4}": (10.8, y - .95, 180)})
pl.update({"F1": (14.6, 73.4, 90), "D1": (18.7, 73.4, 270), "C1": (14.6, 4.3, 90), "C2": (31.0, 4.3, 90), "U1": (22.86, 11.2, 90), "C3": (26.9, 9.7, 0), "C4": (31.0, 9.7, 0), "L1": (24.6, 16.2, 270), "C5": (20.2, 17.7, 180), "C6": (29.0, 17.7, 0), "R10": (18.9, 10.06, 180), "R9": (18.9, 12.0, 0), "R7": (26.4, 25.0, 0), "R8": (19.3, 25.0, 180),
           "R12": (25.3, 68.4, 0), "R13": (38.0, 56.6, 180), "R14": (38.0, 58.6, 180), "U3": (24.7, 75.4, 0), "C7": (25.5, 71.6, 0), "C8": (22.1, 71.6, 180), "C9": (21.5, 75.5, 270)})
pl = {k: (*v, "T") for k, v in pl.items()}; D.pcb(pl, W, Hh, gnd_layers=("F.Cu", "B.Cu")); p = os.path.join(OUT, NAME + ".kicad_pcb"); t = open(p, encoding="utf-8").read()
t = re.sub(r'\t\t\(4 "In1\.Cu" signal\)\n\t\t\(6 "In2\.Cu" signal\)\n', "", t); t = re.sub(r'\t\(setup\n\t\t\(stackup.*?\n\t\t\)\n\t\t\(pad_to_mask_clearance 0\)\n\t\)\n', "\t(setup\n\t\t(pad_to_mask_clearance 0)\n\t)\n", t, flags=re.S)
# ------------------------------------------------------------------ print on the board: every plug says what goes there
def txt(x, y, s, h=1.0, a=0, layer="F.SilkS", th=.15): return '\t(gr_text "%s"\n\t\t(at %g %g %g)\n\t\t(layer "%s")\n\t\t(uuid "%s")\n\t\t(effects (font (size %g %g) (thickness %g))%s)\n\t)\n' % (s, x, y, a, layer, U(), h, h, th, " (justify mirror)" if layer[0] == "B" else "")
def gl(a, b_, c, d, w=.15, layer="F.SilkS"): return '\t(gr_line\n\t\t(start %g %g)\n\t\t(end %g %g)\n\t\t(stroke\n\t\t\t(width %g)\n\t\t\t(type default)\n\t\t)\n\t\t(layer "%s")\n\t\t(uuid "%s")\n\t)\n' % (a, b_, c, d, w, layer, U())
ex = ""
for n in range(1, 8):                                              # own outline for the plugs at the edge of the board
    y = PL[f"P{n}"][1][0][3]; r = n < 4 or n == 7; x0, x1 = (30.48, 45.4) if r else (.32, 15.24); s = x0 if r else x1; ex += gl(x0, y - 1.33, x1, y - 1.33) + gl(x0, y + 1.33, x1, y + 1.33) + gl(s, y - 1.33, s, y + 1.33)
for n in range(1, 7):
    q = PL[f"P{n}"][1]; y = q[0][3]; ex += "".join(txt(x, y - 2.05, s, .8, th=.13) for s, _, x, _ in q) + txt(40.4 if n < 4 else 5.4, y - 3.9, f"BOARD {n}", 1.3, th=.22)
    q = PL[f"L{n}"][1]; y = q[0][3]; ex += "".join(txt(x, y + 2.3, s, 1.3, th=.2) for s, _, x, _ in q if s != "empty") + txt(q[1][2] + (-.35 if n < 4 else .55), y - 2.35, f"LAMP {n}", 1.1, th=.18)
ex += "".join(txt(x, 62.23 - 2.05, s, .8, th=.13) for s, _, x, _ in PL["P7"][1]) + txt(41.2, 64.9, "BOARD 6", 1.3, th=.22) + txt(33.3, 64.7, "empty", .8, th=.13) + "".join(txt(x, 68.58 - 2.0, s, .9, th=.15) for s, _, x, _ in PL["U2"][1] if s != "NC")
x0, x1, y0, y1 = 27.4, 41.2, 70.3, 80.95; ex += gl(x0, y0, x0, y1) + gl(x1, y0, x1, y1) + gl(x0, y1, x1, y1) + txt(34.3, 73.4, "CLOCK", 1.3, th=.2) + txt(34.3, 75.4, "covers this box,", .9) + txt(34.3, 76.9, "battery to the board", .8, th=.13)
ex += txt(8.94, 69.1, "+ red", .9) + txt(3.7, 69.1, "- black", .9) + txt(14.0, 78.2, "5 V IN", .9) + txt(8.6, 10.8, "OpenCanopy", 1.5, th=.25) + txt(8.6, 13.0, "v6 hub", 1.2, th=.2) + txt(8.6, 15.0, "<- camera 1 side", .8, th=.13)
ex += txt(22.86, 24, "OpenCanopy v6 hub board", 1.6, 0, "B.SilkS", .25) + txt(22.86, 27, "exploreopencanopy.com", 1.2, 0, "B.SilkS", .18) + txt(22.86, 29.4, "open hardware, 2026-12-25", 1.0, 0, "B.SilkS")
for q in [p_["ref"] for p_ in D.P if p_["ref"][0] in "PJFUQD" or p_["ref"] in ("L41", "L52", "L63")]: t = re.sub(r'(\(property "Reference" "%s"\n(?:.*?\n)*?\s*\(layer "F\.SilkS"\))' % q, lambda m: m.group(1) + "\n\t\t\t(hide yes)", t, count=1)
i = t.rindex(")"); open(p, "w", encoding="utf-8").write(t[:i] + ex + t[i:])
for f in os.listdir(OUT):
    if f.startswith(("BOM_", "CPL_")): os.remove(os.path.join(OUT, f))
json.dump({"lcsc": LCSC, "parts": [{k: v for k, v in q.items() if k in ("ref", "value", "fp", "mpn", "nets")} for q in D.P]}, open(os.path.join(OUT, "parts.json"), "w"), indent=1); print("hub board generated:", len(D.P), "parts,", len(set(LCSC.values())), "different ones")
