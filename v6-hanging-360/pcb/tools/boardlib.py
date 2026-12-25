"""Shared board-generation helpers for the OpenCanopy SoC and sensor boards.

A design is a list of parts (dicts).  build() writes: .kicad_sch (net-labelled), .kicad_pcb (placed, nets
assigned, GND planes), .kicad_pro, sym/fp lib tables, BOM and CPL.  Placement is supplied by the caller as
{ref: (x, y, rot, side)}; side 'B' footprints are flipped afterwards by flip_bottom.py (pcbnew API).
"""
import os, re, csv, json, glob
from kicad_gen import *

R0402 = "Resistor_SMD:R_0402_1005Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
TP = "TestPoint:TestPoint_Pad_D1.5mm"


class Design:
    def __init__(self, name, title, outdir):
        self.name, self.title, self.outdir = name, title, outdir
        os.makedirs(outdir, exist_ok=True)
        self.P = []
        self.pflags = []

    def part(self, block, ref, sym, value, fp, nets, mpn="", note="", size=(30, 20), dnp=False):
        self.P.append(dict(block=block, ref=ref, sym=sym, value=value, fp=fp, nets=nets, mpn=mpn, note=note, size=size, dnp=dnp))

    def R(self, block, ref, val, a, b, mpn="generic 1% 0402", fp=R0402):
        self.part(block, ref, "Device:R", val, fp, {"1": a, "2": b}, mpn, size=(14, 14))

    def C(self, block, ref, val, a, b, mpn="generic X5R/X7R 0402", fp=C0402):
        self.part(block, ref, "Device:C", val, fp, {"1": a, "2": b}, mpn, size=(14, 14))

    def TPT(self, block, ref, net):
        self.part(block, ref, "Connector:TestPoint", "TP_" + net, TP, {"1": net}, "none (pad)", size=(10, 10))

    # ------------------------------------------------------------ schematic
    def schematic(self, boff, notes, paper="A0", maxw=None):
        sh = Sheet(self.title, paper)
        blocks = {}
        for p in self.P:
            blocks.setdefault(p["block"], []).append(p)
        snap = lambda v: round(v / 2.54) * 2.54
        for bn, plist in blocks.items():
            ox, oy = boff[bn]
            x = y = 0.0
            rowh = 0
            mw = (maxw or {}).get(bn, 200)
            sh.text(ox, oy - 8, bn.replace("_", " "), 3)
            for p in plist:
                w, h = p["size"]
                if x + w > mw and x > 0:
                    x = 0
                    y += rowh + 6
                    rowh = 0
                px, py = snap(ox + x + w / 2), snap(oy + y + h / 2)
                sh.add(p["ref"], p["sym"], p["value"], p["fp"], p["nets"], (px, py), dnp=p["dnp"])
                x += w + 6
                rowh = max(rowh, h)
        for i, n in enumerate(self.pflags):
            sh.add("#FLG0%d" % (i + 1), "power:PWR_FLAG", "PWR_FLAG", "", {"1": n}, (snap(30 + i * 12), 20.32))
        for i, t in enumerate(notes):
            sh.text(30, boff["_notes"][1] + i * 6, t, 2)
        open(os.path.join(self.outdir, self.name + ".kicad_sch"), "w", encoding="utf-8").write(sh.render(self.name))

    # ------------------------------------------------------------ project + tables
    def tables(self, rules, classes, patterns, custom_libs=True):
        syms = sorted(os.path.basename(x)[:-10] for x in glob.glob(os.path.join(SYM_DIR, "*.kicad_sym")))
        fpl = sorted(os.path.basename(x)[:-7] for x in glob.glob(os.path.join(FP_DIR, "*.pretty")))

        def tbl(kind, items, var, ext, extra):
            s = "(%s" % kind + chr(10) + "  (version 7)" + chr(10)
            for n in items:
                s += '  (lib (name "%s")(type "KiCad")(uri "${%s}/%s.%s")(options "")(descr ""))' % (n, var, n, ext) + chr(10)
            return s + extra + ")" + chr(10)
        rel = "${KIPRJMOD}/../lib/"
        xs = '  (lib (name "opencanopy")(type "KiCad")(uri "%sopencanopy.kicad_sym")(options "")(descr "OpenCanopy custom"))' % rel + chr(10)
        xf = '  (lib (name "opencanopy")(type "KiCad")(uri "%sopencanopy.pretty")(options "")(descr "OpenCanopy custom"))' % rel + chr(10)
        open(os.path.join(self.outdir, "sym-lib-table"), "w").write(tbl("sym_lib_table", syms, "KICAD10_SYMBOL_DIR", "kicad_sym", xs))
        open(os.path.join(self.outdir, "fp-lib-table"), "w").write(tbl("fp_lib_table", fpl, "KICAD10_FOOTPRINT_DIR", "pretty", xf))
        pro = {"meta": {"filename": self.name + ".kicad_pro", "version": 3},
               "board": {"design_settings": {"rules": rules}},
               "net_settings": {"classes": classes, "netclass_patterns": [{"netclass": c, "pattern": p} for c, p in patterns]},
               "sheets": [["", ""]]}
        json.dump(pro, open(os.path.join(self.outdir, self.name + ".kicad_pro"), "w"), indent=2)
        json.dump({"rules": rules, "classes": classes, "patterns": patterns, "route_clearance": rules.get("route_clearance", 0.105) if rules.get("min_clearance", 1) < 0.1 else None}, open(os.path.join(self.outdir, self.name + ".rules.json"), "w"), indent=2)

    # ------------------------------------------------------------ pcb
    def pcb(self, placements, W, H, gnd_layers=("In1.Cu", "B.Cu"), n_layers=4):
        nets = []
        for p in self.P:
            lib, nm = p["sym"].split(":")
            pins = symbol_pins(lib, nm) if not p["sym"].startswith("Mechanical:") else {}
            p["pcbnets"] = dict(p["nets"])
            for pn, n in p["nets"].items():
                if n is None and pn in pins:
                    p["pcbnets"][pn] = nc_name(p["ref"], pins, pn)
            for n in p["pcbnets"].values():
                if n and n not in nets:
                    nets.append(n)
        netids = {n: i + 1 for i, n in enumerate(nets)}
        out = ['(kicad_pcb\n\t(version 20260206)\n\t(generator "opencanopy_gen")\n\t(generator_version "1.0")\n\t(general\n\t\t(thickness 1.6)\n\t\t(legacy_teardrops no)\n\t)\n\t(paper "A3")\n']
        inner = '\t\t(4 "In1.Cu" signal)\n\t\t(6 "In2.Cu" signal)\n' + ('\t\t(8 "In3.Cu" signal)\n\t\t(10 "In4.Cu" signal)\n' if n_layers == 6 else '')
        out.append('\t(layers\n\t\t(0 "F.Cu" signal)\n' + inner + '\t\t(2 "B.Cu" signal)\n\t\t(9 "F.Adhes" user "F.Adhesive")\n\t\t(11 "B.Adhes" user "B.Adhesive")\n\t\t(13 "F.Paste" user)\n\t\t(15 "B.Paste" user)\n\t\t(5 "F.SilkS" user "F.Silkscreen")\n\t\t(7 "B.SilkS" user "B.Silkscreen")\n\t\t(1 "F.Mask" user)\n\t\t(3 "B.Mask" user)\n\t\t(17 "Dwgs.User" user "User.Drawings")\n\t\t(19 "Cmts.User" user "User.Comments")\n\t\t(25 "Edge.Cuts" user)\n\t\t(27 "Margin" user)\n\t\t(31 "F.CrtYd" user "F.Courtyard")\n\t\t(29 "B.CrtYd" user "B.Courtyard")\n\t\t(35 "F.Fab" user)\n\t\t(33 "B.Fab" user)\n\t)\n')
        if n_layers == 6:
            out.append('\t(setup\n\t\t(stackup\n\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))\n\t\t\t(layer "F.Paste" (type "Top Solder Paste"))\n\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))\n\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))\n\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1) (loss_tangent 0.02))\n\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.0152))\n\t\t\t(layer "dielectric 2" (type "core") (thickness 0.585) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))\n\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.0152))\n\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1) (loss_tangent 0.02))\n\t\t\t(layer "In3.Cu" (type "copper") (thickness 0.0152))\n\t\t\t(layer "dielectric 4" (type "core") (thickness 0.585) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))\n\t\t\t(layer "In4.Cu" (type "copper") (thickness 0.0152))\n\t\t\t(layer "dielectric 5" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1) (loss_tangent 0.02))\n\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))\n\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))\n\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))\n\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))\n\t\t\t(copper_finish "ENIG")\n\t\t)\n\t\t(pad_to_mask_clearance 0)\n\t)\n')
        else:
          out.append('\t(setup\n\t\t(stackup\n\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))\n\t\t\t(layer "F.Paste" (type "Top Solder Paste"))\n\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))\n\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))\n\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))\n\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.0152))\n\t\t\t(layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))\n\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.0152))\n\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))\n\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))\n\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))\n\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))\n\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))\n\t\t\t(copper_finish "ENIG")\n\t\t)\n\t\t(pad_to_mask_clearance 0)\n\t)\n')
        for n in nets:
            out.append('\t(net %d "%s")\n' % (netids[n], pcbname(n)))
        for p in self.P:
            x, y, rot, side = placements[p["ref"]]
            f = pcb_footprint(p["fp"], p["ref"], p["value"], x, y, p["pcbnets"], netids, rot=0)   # rotation is applied later with pcbnew (apply_rot.py)
            out.append("\t" + f.replace("\n", "\n\t") + "\n")
        for (a, b, c, d) in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)]:
            out.append('\t(gr_line\n\t\t(start %g %g)\n\t\t(end %g %g)\n\t\t(stroke\n\t\t\t(width 0.1)\n\t\t\t(type default)\n\t\t)\n\t\t(layer "Edge.Cuts")\n\t\t(uuid "%s")\n\t)\n' % (a, b, c, d, U()))
        for layer in gnd_layers:
            out.append('\t(zone\n\t\t(net %d)\n\t\t(net_name "/GND")\n\t\t(layer "%s")\n\t\t(uuid "%s")\n\t\t(hatch edge 0.5)\n\t\t(connect_pads\n\t\t\t(clearance 0.15)\n\t\t)\n\t\t(min_thickness 0.15)\n\t\t(filled_areas_thickness no)\n\t\t(fill yes\n\t\t\t(thermal_gap 0.2)\n\t\t\t(thermal_bridge_width 0.25)\n\t\t)\n\t\t(polygon\n\t\t\t(pts\n\t\t\t\t(xy 0.3 0.3) (xy %g 0.3) (xy %g %g) (xy 0.3 %g)\n\t\t\t)\n\t\t)\n\t)\n' % (netids["GND"], layer, U(), W - 0.3, W - 0.3, H - 0.3, H - 0.3))
        out.append(")\n")
        open(os.path.join(self.outdir, self.name + ".kicad_pcb"), "w", encoding="utf-8").write("".join(out))
        json.dump({p["ref"]: placements[p["ref"]][2] for p in self.P if placements[p["ref"]][2]}, open(os.path.join(self.outdir, "rotations.json"), "w"))
        return nets

    # ------------------------------------------------------------ bom / cpl
    def bom_cpl(self, placements):
        rows = {}
        for p in self.P:
            if p["sym"].startswith("power:") or p["fp"] == "":
                continue
            rows.setdefault((p["value"], p["fp"], p["mpn"]), []).append(p["ref"])
        with open(os.path.join(self.outdir, "BOM_%s.csv" % self.name), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Comment", "Designator", "Footprint", "Quantity", "Manufacturer Part (design intent)", "LCSC Part # (JLC)"])
            for (val, fp, mpn), refs in sorted(rows.items(), key=lambda kv: kv[1][0]):
                w.writerow([val, " ".join(sorted(refs)), fp.split(":")[1], len(refs), mpn, "UNVERIFIED - search at jlcpcb.com/parts"])
        with open(os.path.join(self.outdir, "CPL_%s.csv" % self.name), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for p in self.P:
                if p["ref"].startswith("TP") or p["fp"] == "":
                    continue
                x, y, rot, side = placements[p["ref"]]
                w.writerow([p["ref"], "%.3fmm" % x, "%.3fmm" % -y, "Top" if side == "T" else "Bottom", rot])


def crtyd_box(libfp):
    """(xmin, xmax, ymin, ymax) of the courtyard (fallback: pads)."""
    t = footprint_text(libfp)
    xs, ys = [], []
    for m in re.finditer(r'\(fp_(?:line|rect)\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)(?:(?!\(fp_).)*?\(layer "F\.CrtYd"\)', t, re.S):
        a, b_, c, d = map(float, m.groups())
        xs += [a, c]
        ys += [b_, d]
    if not xs:
        for m in re.finditer(r'\(pad .*?\(at ([-\d.]+) ([-\d.]+)[^)]*\)\s*\(size ([-\d.]+) ([-\d.]+)\)', t, re.S):
            x, y, w, h = map(float, m.groups())
            xs += [x - w / 2, x + w / 2]
            ys += [y - h / 2, y + h / 2]
    return (min(xs), max(xs), min(ys), max(ys))
