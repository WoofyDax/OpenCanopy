"""OpenCanopy v4 carrier board generator (KiCad 10).  Round 73 mm, 2 layers, ESP32-S3-DevKitC-1 plugs in on sockets.
Needs the board helper scripts from the main OpenCanopy hardware tools folder: set OC_TOOLS to that folder.
Pin orders: DevKitC-1 v1.1 [Espressif drawing], TPS62827 / microSD #4682 / DS3231 #5188 [Adafruit board files], Mega camera [Arducam wiring figure]."""
import os, re, sys, math, json
sys.path.insert(0, os.environ["OC_TOOLS"]); from boardlib import *
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "carrier"); NAME = "opencanopy_v4_carrier"
D = Design(NAME, "OpenCanopy v4 carrier (ESP32-S3)", OUT)
H = lambda n: f"Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical"; S = lambda n: f"Connector_PinSocket_2.54mm:PinSocket_1x{n:02d}_P2.54mm_Vertical"
CN = lambda n: f"Connector_Generic:Conn_01x{n:02d}"
J1 = ["+3V3", "+3V3", None, "PIR3", "PIR4", "PIR5", "IR_C", "SD_CLK", "SD_CMD", "SD_D0", "IR_A", "IR_B", "PIR2", "CAM_EN", "CS4", "CS0", "MOSI_A", "SCK_A", "MISO_A", "CS2", "+5V", "GND"]
J3 = ["GND", None, None, "PIR0", "PIR1", "MISO_B", "MOSI_B", "SCK_B", "CS1", None, None, None, None, "SCL", None, "SDA", "CS5", "CS3", None, None, "GND", "GND"]
GPIO1 = [None, None, "RST", 4, 5, 6, 7, 15, 16, 17, 18, 8, 3, 46, 9, 10, 11, 12, 13, 14, None, None]; GPIO3 = [None, 43, 44, 1, 2, 42, 41, 40, 39, 38, 37, 36, 35, 0, 45, 48, 47, 21, 20, 19, None, None]
D.part("ESP32", "J1", CN(22), "DevKitC-1 J1", S(22), {str(i + 1): n for i, n in enumerate(J1)}, "2.54 mm female header 1x22", size=(30, 64))
D.part("ESP32", "J2", CN(22), "DevKitC-1 J3", S(22), {str(i + 1): n for i, n in enumerate(J3)}, "2.54 mm female header 1x22", size=(30, 64))
b = "POWER"
D.part(b, "J3", CN(2), "5V IN", "Connector_Wire:SolderWire-0.75sqmm_1x02_P4.8mm_D1.25mm_OD2.3mm", {"1": "VBUS_IN", "2": "GND"}, "20 AWG lead from the battery pack", size=(24, 16))
D.part(b, "F1", "Device:Polyfuse", "2.6A hold", "Fuse:Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder", {"1": "VBUS_IN", "2": "+5V"}, "1812 PTC, 2.6 A hold, 6 V or more (e.g. MF-MSMF260)", size=(16, 14))
D.part(b, "U1", CN(4), "TPS62827 3V3 2A", H(4), {"1": "CAM_EN", "2": "+5V", "3": "+3V3_CAM", "4": "GND"}, "Adafruit 4920", size=(24, 20))
D.part(b, "C1", "Device:C_Polarized", "470u 10V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", {"1": "+3V3_CAM", "2": "GND"}, "low-ESR electrolytic 8x12 mm", size=(16, 14))
D.part(b, "C2", "Device:C_Polarized", "470u 10V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", {"1": "+5V", "2": "GND"}, "low-ESR electrolytic 8x12 mm", size=(16, 14))
R8, C8 = "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder", "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"
D.R(b, "R1", "10k", "CAM_EN", "GND", "0805 5%", R8); D.R(b, "R2", "10R", "+3V3", "+3V3_PIR", "0805 5%", R8); D.C(b, "C3", "10u", "+3V3_PIR", "GND", "0805 X5R 10 V", C8); D.C(b, "C4", "100n", "+3V3", "GND", "0805 X7R", C8)
b = "CAMERAS"
for k in range(6):
    s = "AB"[k % 2]; D.part(b, f"J{10+k}", CN(6), f"CAM{k}", H(6), {"1": "+3V3_CAM", "2": "GND", "3": f"SCKX_{s}", "4": f"MISO_{s}", "5": f"MOSI_{s}", "6": f"CS{k}"}, "2.54 mm header 1x6 (Arducam Mega cable)", size=(26, 24))
    D.R(b, f"R{10+k}", "10k", f"CS{k}", "+3V3_CAM", "0805 5%", R8)
D.R(b, "R3", "33R", "SCK_A", "SCKX_A", "0805 5%", R8); D.R(b, "R4", "33R", "SCK_B", "SCKX_B", "0805 5%", R8); D.C(b, "C5", "100n", "+3V3_CAM", "GND", "0805 X7R", C8); D.C(b, "C6", "100n", "+3V3_CAM", "GND", "0805 X7R", C8)
b = "IR_LAMPS"
for i, p in enumerate("ABC"):
    D.part(b, f"Q{i+1}", "Transistor_FET:AO3400A", "AO3400A", SOT23, {"1": f"G_{p}", "2": "GND", "3": f"LAMP_{p}"}, "AO3400A", size=(20, 18))
    D.R(b, f"R{20+2*i}", "100R", f"IR_{p}", f"G_{p}", "0805 5%", R8); D.R(b, f"R{21+2*i}", "10k", f"G_{p}", "GND", "0805 5%", R8)
    D.part(b, f"J{20+i}", CN(4), f"LAMPS {p} ({i}+{i+3})", H(4), {"1": "+3V3_CAM", "2": f"LAMP_{p}", "3": "+3V3_CAM", "4": f"LAMP_{p}"}, "2.54 mm header 1x4", size=(24, 20))
b = "PIR"
for k in range(6): D.part(b, f"J{30+k}", CN(3), f"PIR{k}", H(3), {"1": f"PIR{k}", "2": "+3V3_PIR", "3": "GND"}, "2.54 mm header 1x3 (DFRobot SEN0171 cable)", size=(24, 18))
b = "SD_RTC"
D.part(b, "J40", CN(6), "microSD (4682 pins 1-6)", H(6), {"1": "+3V3", "2": "GND", "3": "SD_CLK", "4": "SD_D0", "5": "SD_CMD", "6": "SD_D3"}, "wires to Adafruit 4682", size=(26, 24))
D.part(b, "J41", CN(4), "DS3231 (5188 pins 1-4)", H(4), {"1": "+3V3", "2": "GND", "3": "SCL", "4": "SDA"}, "wires to Adafruit 5188", size=(26, 20))
for r, n in (("R30", "SD_CMD"), ("R31", "SD_D0"), ("R32", "SD_D3")): D.R(b, r, "10k", n, "+3V3", "0805 5%", R8)
D.pflags = ["+5V", "GND", "+3V3", "VBUS_IN", "+3V3_CAM", "+3V3_PIR"]
boff = {"ESP32": (30, 40), "POWER": (120, 40), "CAMERAS": (30, 130), "IR_LAMPS": (250, 40), "PIR": (250, 150), "SD_RTC": (30, 225), "_notes": (250, 264)}
D.schematic(boff, ["J1/J2 carry an ESP32-S3-DevKitC-1 (v1.1). All CAM_EN, IR and CS lines have resistors that keep them off while the ESP32 boots.", "+3V3_CAM is switched by CAM_EN: cameras and IR lamps only. PIRs, clock and card run from the DevKit's own 3.3 V.", "Even cameras (lower tier) use SPI bus A, odd cameras (upper tier) use SPI bus B; lamp pairs are opposite sectors 0+3, 1+4, 2+5."], paper="A3", maxw={"ESP32": 80, "POWER": 110, "CAMERAS": 200, "IR_LAMPS": 120, "PIR": 120, "SD_RTC": 200})
rules = {"min_clearance": 0.2, "min_track_width": 0.25, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3, "min_copper_edge_clearance": 0.3, "min_resolved_spokes": 1, "min_text_height": 0.6, "min_text_thickness": 0.1}
cls = [{"name": "Default", "clearance": 0.2, "track_width": 0.3, "via_diameter": 0.8, "via_drill": 0.4}, {"name": "Power", "clearance": 0.2, "track_width": 1.0, "via_diameter": 1.0, "via_drill": 0.5}, {"name": "Ground", "clearance": 0.2, "track_width": 0.8, "via_diameter": 1.0, "via_drill": 0.5}]
D.tables(rules, cls, [("Power", n) for n in ("+5V", "VBUS_IN", "+3V3_CAM", "LAMP_A", "LAMP_B", "LAMP_C")] + [("Ground", "GND")])
rj = os.path.join(OUT, NAME + ".rules.json"); q = json.load(open(rj)); q["route_clearance"] = 0.25; json.dump(q, open(rj, "w"), indent=2)
C = 40.0
def at(x, y, r=0): return (C + x, C - y, r, "T")
# header footprints have pin 1 at the origin and run towards +y (down); rot 90 (KiCad CCW) makes them run towards +x
def hx(n, x, y): return at(x - (n - 1) * 1.27, y, 90)       # horizontal header centred on x, pin 1 at the left
def hv(n, x, y): return at(x, y + (n - 1) * 1.27, 0)        # vertical header centred on y, pin 1 at the top
pl = {"J1": at(27.3, 11.43, 270), "J2": at(27.3, -11.43, 270), "J3": at(-31.4, 10.0, 270), "J40": hv(6, -30.0, -5.3), "F1": at(-21.5, 6.5), "U1": at(17.4, -3.81, 180)}
for k, (x, y) in {0: (13.2, 17.2), 2: (-13.2, 17.2), 4: (0, 24.3), 1: (13.2, -17.2), 5: (-13.2, -17.2), 3: (0, -24.3)}.items(): pl[f"J{10+k}"] = hx(6, x, y)
for k, (x, y) in {2: (13.9, 23.2), 3: (-13.9, 23.2), 4: (0, 31.2), 0: (13.9, -22.6), 1: (-13.9, -22.6), 5: (0, -31.2)}.items(): pl[f"J{30+k}"] = hx(3, x, y)
pl.update({"J20": hv(4, 25.0, 19.1), "J21": hv(4, -25.0, 19.1), "J22": hv(4, 25.0, -19.1), "J41": hv(4, -25.0, -19.1), "C1": at(8.2, -30.4), "C2": at(-11.7, -30.4)})
small = {"R2": (-13.4, 7.4), "C3": (-13.4, 3.9), "C4": (-13.4, 0.4), "R30": (-13.4, -3.1), "R31": (-13.4, -6.6), "R32": (-19.6, -0.4), "R11": (-19.6, -3.9), "R13": (-19.6, -7.2),
         "R3": (-7.4, 7.4), "R10": (-7.4, 3.9), "R12": (-7.4, 0.4), "R14": (-7.4, -3.1), "R4": (-7.4, -6.6), "Q1": (-1.2, 6.6), "Q2": (-1.2, 0.0), "Q3": (-1.2, -6.6),
         "R20": (4.6, 7.4), "R21": (4.6, 3.9), "R22": (4.6, 0.4), "R23": (4.6, -3.1), "R24": (4.6, -6.6), "C5": (10.6, 7.4), "R25": (10.6, 3.9), "R15": (10.6, 0.4), "R1": (10.6, -3.1), "C6": (10.6, -6.6)}
for k, (x, y) in small.items(): pl[k] = at(x, y)
D.pcb(pl, 2 * C, 2 * C, gnd_layers=("F.Cu", "B.Cu"))
p = os.path.join(OUT, NAME + ".kicad_pcb"); t = open(p, encoding="utf-8").read()
t = re.sub(r'\t\t\(4 "In1\.Cu" signal\)\n\t\t\(6 "In2\.Cu" signal\)\n', "", t); t = re.sub(r'\t\(setup\n\t\t\(stackup.*?\n\t\t\)\n\t\t\(pad_to_mask_clearance 0\)\n\t\)\n', "\t(setup\n\t\t(pad_to_mask_clearance 0)\n\t)\n", t, flags=re.S)
t = re.sub(r'\t\(gr_line\n.*?"Edge\.Cuts"\).*?\n\t\)\n', "", t, flags=re.S)
circ = lambda x, y, r: '\t(gr_circle\n\t\t(center %g %g)\n\t\t(end %g %g)\n\t\t(stroke (width 0.1) (type default))\n\t\t(fill no)\n\t\t(layer "Edge.Cuts")\n\t\t(uuid "%s")\n\t)\n' % (x, y, x + r, y, U())
ex = circ(C, C, 36.5) + circ(C, C - 17.5, 4.5) + circ(C, C + 17.5, 4.5)
poly = " ".join("(xy %.3f %.3f)" % (C + 36.0 * math.cos(i * math.pi / 36), C + 36.0 * math.sin(i * math.pi / 36)) for i in range(72))
t = re.sub(r'\(polygon\n\t\t\t\(pts\n.*?\n\t\t\t\)\n\t\t\)', "(polygon\n\t\t\t(pts\n\t\t\t\t" + poly + "\n\t\t\t)\n\t\t)", t, flags=re.S)
def txt(x, y, s, h=1.2, a=0): return '\t(gr_text "%s"\n\t\t(at %g %g %g)\n\t\t(layer "F.SilkS")\n\t\t(uuid "%s")\n\t\t(effects (font (size %g %g) (thickness 0.16)))\n\t)\n' % (s, C + x, C - y, a, U(), h, h)
ex += txt(0, 9.6, "OpenCanopy v4", 0.9) + txt(32.4, 0, "ANTENNA END", 0.9, 90) + txt(25.4, 0, "REG 4920", 0.9, 90) + txt(-33.4, -4.2, "3V G CK D0 CM D3", 0.8, 90) + txt(-31.4, 13.0, "+5V", 0.9) + txt(-34.2, 2.6, "GND", 0.8)
for k, (x, y) in {0: (13.2, 17.2), 2: (-13.2, 17.2), 4: (0, 24.3), 1: (13.2, -17.2), 5: (-13.2, -17.2), 3: (0, -24.3)}.items(): ex += txt(x, y + (2.3 if y > 0 else -2.3), f"CAM{k} V G CK MI MO CS", 0.7)
for k, (x, y) in {2: (13.9, 23.2), 3: (-13.9, 23.2), 4: (0, 31.0), 0: (13.9, -23.2), 1: (-13.9, -23.2), 5: (0, -31.0)}.items(): ex += txt(x, y + (2.4 if y > 0 else -2.4), f"PIR{k} D+-", 0.7)
for x, y, q in ((27.2, 18.6, "LAMP03 + - + -"), (-27.2, 18.6, "LAMP14 + - + -"), (27.4, -19.1, "LAMP25 + - + -"), (-27.4, -19.1, "RTC V G CL DA")): ex += txt(x, y, q, 0.7, 270 if x > 0 else 270)
for q in [f"J{n}" for n in (10,11,12,13,14,15,20,21,22,30,31,32,33,34,35,40,41,3)] + ["U1"]:
    t = re.sub(r'(\(property "Reference" "%s"\n(?:.*?\n)*?\s*\(layer "F\.SilkS"\))' % q, lambda m: m.group(1) + "\n\t\t\t(hide yes)", t, count=1)
for sy in (-1, 1):
    pts = " ".join("(xy %.3f %.3f)" % (C + 5.05 * math.cos(i * math.pi / 18), C + sy * 17.5 + 5.05 * math.sin(i * math.pi / 18)) for i in range(36))
    ex += '\t(zone\n\t\t(net 0)\n\t\t(net_name "")\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(uuid "%s")\n\t\t(name "post hole")\n\t\t(hatch edge 0.5)\n\t\t(connect_pads\n\t\t\t(clearance 0)\n\t\t)\n\t\t(min_thickness 0.25)\n\t\t(filled_areas_thickness no)\n\t\t(keepout\n\t\t\t(tracks not_allowed)\n\t\t\t(vias not_allowed)\n\t\t\t(pads allowed)\n\t\t\t(copperpour not_allowed)\n\t\t\t(footprints allowed)\n\t\t)\n\t\t(fill\n\t\t\t(thermal_gap 0.5)\n\t\t\t(thermal_bridge_width 0.5)\n\t\t)\n\t\t(polygon\n\t\t\t(pts\n\t\t\t\t%s\n\t\t\t)\n\t\t)\n\t)\n' % (U(), pts)
i = t.rindex(")"); t = t[:i] + ex + t[i:]; open(p, "w", encoding="utf-8").write(t); D.bom_cpl(pl)
json.dump({"J1": list(zip(GPIO1, J1)), "J3": list(zip(GPIO3, J3))}, open(os.path.join(OUT, "pinmap.json"), "w"))
print("carrier generated:", len(D.P), "parts")
