"""Minimal KiCad 10 schematic + PCB generator used by OpenCanopy.

Copies real symbols from the installed KiCad symbol libraries (raw s-expression
text, flattening `extends`) and real footprints from the .pretty libraries, so
the output references genuine library geometry.  Every symbol pin is connected
by a net label placed exactly on the pin end.  Nothing here routes copper.
"""
import os, re, uuid

KICAD = os.path.join(os.path.dirname(os.environ["KICAD_BIN"].rstrip("/")), "share", "kicad")          # the bin folder is set in run_board.sh
SYM_DIR = os.path.join(KICAD, "symbols")
FP_DIR = os.path.join(KICAD, "footprints")
CUSTOM_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")

NL = chr(10)
TT = chr(9) * 2

def U():
    return str(uuid.uuid4())

# ---------------------------------------------------------------- sexpr utils
def _block(text, start):
    depth = 0
    i = start
    instr = False
    while i < len(text):
        c = text[i]
        if instr:
            if c == "\\":
                i += 1
            elif c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
        i += 1
    raise ValueError("unbalanced")

_libcache = {}
def _lib(name):
    if name not in _libcache:
        p = os.path.join(SYM_DIR, name + ".kicad_sym")
        if not os.path.exists(p):
            p = os.path.join(CUSTOM_DIR, name + ".kicad_sym")
        with open(p, encoding="utf-8") as f:
            _libcache[name] = f.read()
    return _libcache[name]

def raw_symbol(lib, name):
    t = _lib(lib)
    m = re.search(r'\n\t\(symbol "%s"\s' % re.escape(name), t)
    if not m:
        raise KeyError(f"{lib}:{name}")
    return _block(t, m.start() + 2)

def _children(blk):
    """Top-level child blocks of an s-expression block (strings)."""
    inner = blk[blk.index(NL):]  # skip '(symbol "name"'
    out = []
    i = 0
    while True:
        j = inner.find("(", i)
        if j < 0:
            break
        c = _block(inner, j)
        out.append(c)
        i = j + len(c)
    return out

def flat_symbol(lib, name):
    """Return symbol text named `name`, with `extends` resolved (child properties win)."""
    txt = raw_symbol(lib, name)
    m = re.search(r'\(extends "([^"]+)"\)', txt)
    if not m:
        return txt
    parent = m.group(1)
    ptxt = flat_symbol(lib, parent)
    kids = [c for c in _children(txt) if not c.startswith("(extends")]
    pkids = [c for c in _children(ptxt) if not c.startswith("(property")]
    body = []
    for c in pkids:
        c = re.sub(r'\(symbol "%s_(\d+_\d+)"' % re.escape(parent), lambda m: '(symbol "%s_%s"' % (name, m.group(1)), c)
        body.append(c)
    sep = NL + TT
    return '(symbol "%s"' % name + sep + sep.join(kids + body) + NL + chr(9) + ')'

def flat_symbol_raw(lib, name):
    return flat_symbol(lib, name)

def embed(lib, name):
    s = flat_symbol(lib, name)
    s = s.replace('(symbol "%s"' % name, '(symbol "%s:%s"' % (lib, name), 1)
    # indent one more level is unnecessary for KiCad's parser
    return s

def symbol_pins(lib, name):
    s = flat_symbol(lib, name)
    pins = {}
    for m in re.finditer(r'\(pin (\w+) (\w+)\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s*\(length ([-\d.]+)\)(.*?)\(name "([^"]*)".*?\(number "([^"]*)"', s, re.S):
        etype, style, x, y, a, ln, _mid, pname, pnum = m.groups()
        pins[pnum] = dict(x=float(x), y=float(y), a=int(a), name=pname, etype=etype)
    return pins

def footprint_text(libfp):
    lib, name = libfp.split(":")
    p = os.path.join(FP_DIR, lib + ".pretty", name + ".kicad_mod")
    if not os.path.exists(p):
        p = os.path.join(CUSTOM_DIR, lib + ".pretty", name + ".kicad_mod")
    with open(p, encoding="utf-8") as f:
        return f.read()

# ---------------------------------------------------------------- schematic
class Sheet:
    def __init__(self, title, paper="A2"):
        self.title = title
        self.paper = paper
        self.uuid = U()
        self.libs = {}
        self.items = []
        self.parts = []   # (ref, lib, name, value, fp, pinmap, pos)
        self.notes = []

    def add(self, ref, libname, value, fp, nets, pos, dnp=False, extra=None, datasheet="~"):
        lib, name = libname.split(":")
        self.libs[libname] = embed(lib, name)
        pins = symbol_pins(lib, name)
        pos = self._free_pos(pins, nets, pos)
        self.parts.append(dict(ref=ref, lib=lib, name=name, value=value, fp=fp, nets=nets,
                               pos=pos, pins=pins, extra=extra or {}, datasheet=datasheet, dnp=dnp))

    # ---- collision-free placement: pins of different parts must never share a coordinate (labels would merge nets)
    def _bbox(self, pins, nets):
        """bounding box (x0, y0, x1, y1) relative to the symbol origin in SHEET coordinates (y down), incl. label room."""
        xs, ys = [0.0], [0.0]
        for pn, pi in pins.items():
            x, y = pi["x"], -pi["y"]
            lab = nets.get(pn)
            L = (len(lab) * 1.5 + 2.0) if lab else 1.0
            xs.append(x); ys.append(y)
            if pi["a"] == 0: xs.append(x - L)
            elif pi["a"] == 180: xs.append(x + L)
            elif pi["a"] == 90: ys.append(y + L)       # pin points up in symbol space = bottom pins, label below in sheet space
            else: ys.append(y - L)
        return (min(xs) - 3.0, min(ys) - 3.0, max(xs) + 3.0, max(ys) + 3.0)

    def _free_pos(self, pins, nets, pos):
        bb = self._bbox(pins, nets)
        placed = getattr(self, "_placed", [])
        self._placed = placed
        def ok(px, py):
            a = (px + bb[0], py + bb[1], px + bb[2], py + bb[3])
            return all(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1] for b in placed)
        px, py = pos
        step = 2.54
        found = None
        for r in range(0, 400):
            cands = [(px, py)] if r == 0 else []
            if r:
                for dx in range(-r, r + 1):
                    for dy in (-r, r): cands.append((px + dx * step * 2, py + dy * step * 2))
                for dy in range(-r + 1, r):
                    for dx in (-r, r): cands.append((px + dx * step * 2, py + dy * step * 2))
            for cx, cy in cands:
                if cx + bb[0] > 5 and cy + bb[1] > 5 and ok(cx, cy):
                    found = (round(cx / 1.27) * 1.27, round(cy / 1.27) * 1.27)
                    break
            if found: break
        if not found: raise RuntimeError("no free schematic position")
        placed.append((found[0] + bb[0], found[1] + bb[1], found[0] + bb[2], found[1] + bb[3]))
        return found

    def text(self, x, y, s, size=1.8):
        self.notes.append((x, y, s, size))

    def render(self, project):
        out = []
        out.append('(kicad_sch\n\t(version 20250114)\n\t(generator "opencanopy_gen")\n\t(generator_version "1.0")\n')
        out.append('\t(uuid "%s")\n\t(paper "%s")\n' % (self.uuid, self.paper))
        out.append('\t(title_block\n\t\t(title "%s")\n\t\t(company "OpenCanopy")\n\t\t(comment 1 "Generated by hardware/tools/gen_trigger_board.py - see docs/07_design_review_checklist.md")\n\t)\n' % self.title)
        out.append('\t(lib_symbols\n')
        for k in self.libs:
            out.append("\t\t" + self.libs[k].replace("\n", "\n\t\t") + "\n")
        out.append('\t)\n')
        labels = []
        symbols = []
        for p in self.parts:
            px, py = p["pos"]
            props = {"Reference": p["ref"], "Value": p["value"], "Footprint": p["fp"], "Datasheet": p["datasheet"]}
            props.update(p["extra"])
            s = '\t(symbol\n\t\t(lib_id "%s:%s")\n\t\t(at %g %g 0)\n\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom %s)\n\t\t(on_board yes)\n\t\t(dnp %s)\n\t\t(uuid "%s")\n' % (
                p["lib"], p["name"], px, py, "no" if p["name"] in ("TestPoint", "MountingHole") else "yes", "yes" if p["dnp"] else "no", U())
            hidden = lambda k: "" if k in ("Reference", "Value") else " (hide yes)"
            offs = {"Reference": (3, -4), "Value": (3, 4)}
            yy = 0
            for k, v in props.items():
                ox, oy = offs.get(k, (0, 0))
                s += '\t\t(property "%s" "%s"\n\t\t\t(at %g %g 0)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)%s\n\t\t\t)\n\t\t)\n' % (
                    k, v, px + ox, py + oy, "" if k in ("Reference", "Value") else "\n\t\t\t\t(hide yes)")
            for pn in p["pins"]:
                s += '\t\t(pin "%s"\n\t\t\t(uuid "%s")\n\t\t)\n' % (pn, U())
            s += '\t\t(instances\n\t\t\t(project "%s"\n\t\t\t\t(path "/%s"\n\t\t\t\t\t(reference "%s")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n' % (project, self.uuid, p["ref"])
            symbols.append(s)
            seen = set()
            for pn, net in p["nets"].items():
                if pn not in p["pins"]:
                    raise KeyError("%s has no pin %s (has %s)" % (p["ref"], pn, sorted(p["pins"])))
                pi = p["pins"][pn]
                x, y = px + pi["x"], py - pi["y"]
                if net is None:
                    continue
                key = (round(x, 2), round(y, 2))
                if key in seen:
                    continue
                seen.add(key)
                ang = {0: 180, 180: 0, 90: 270, 270: 90}[pi["a"]]
                just = {0: "left", 180: "right"}.get(ang, "left")
                labels.append('\t(label "%s"\n\t\t(at %g %g %d)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify %s bottom)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (net, x, y, ang, just, U()))
            # unconnected pins that are explicit NC get no-connect flags
            for pn, net in p["nets"].items():
                if net is None:
                    pi = p["pins"][pn]
                    labels.append('\t(no_connect\n\t\t(at %g %g)\n\t\t(uuid "%s")\n\t)\n' % (px + pi["x"], py - pi["y"], U()))
        out += symbols + labels
        for (x, y, s, size) in self.notes:
            out.append('\t(text "%s"\n\t\t(exclude_from_sim no)\n\t\t(at %g %g 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size %g %g)\n\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (s.replace('"', "'").replace("\n", "\\n"), x, y, size, size, U()))
        out.append('\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)\n')
        return "".join(out)

# ---------------------------------------------------------------- PCB
def _pad_nets(fp_text, ref, netmap, netids, x, y, rot=0):
    """Return footprint s-expression placed at x,y with pad nets injected."""
    t = fp_text
    # rename top-level to include placement
    t = re.sub(r'\(footprint "([^"]+)"', lambda m: '(footprint "%s"' % m.group(1), t, count=1)
    return t

def pcb_footprint(libfp, ref, value, x, y, netmap, netids, layer="F.Cu", rot=0):
    lib, name = libfp.split(":")
    t = footprint_text(libfp)
    t = t.replace('(footprint "%s"' % name, '(footprint "%s:%s"' % (lib, name), 1)
    # strip existing version/generator lines kept; insert layer/at/uuid after generator_version or version
    head = '\n\t(layer "%s")\n\t(uuid "%s")\n\t(at %g %g%s)' % (layer, U(), x, y, (" %g" % rot) if rot else "")
    t = re.sub(r'(\(footprint "[^"]+"\s*(?:\(version [^)]*\)\s*)?(?:\(generator "[^"]*"\)\s*)?(?:\(generator_version "[^"]*"\)\s*)?)\(layer "[^"]*"\)', r'\1' + head.replace("\\", "\\\\"), t, count=1)
    # set Reference / Value
    t = re.sub(r'(\(property "Reference" )"[^"]*"', lambda m: m.group(1) + '"%s"' % ref, t, count=1)
    t = re.sub(r'(\(property "Value" )"[^"]*"', lambda m: m.group(1) + '"%s"' % value, t, count=1)
    # inject nets into pads
    def padfix(m):
        blk = m.group(0)
        pm = re.match(r'\(pad "([^"]*)"', blk)
        num = pm.group(1)
        if num in netmap and netmap[num]:
            nn = netmap[num]
            blk = blk[:-1].rstrip() + '\n\t\t\t(net %d "%s")\n\t\t)' % (netids[nn], pcbname(nn))
        return blk
    out = []
    i = 0
    while True:
        j = t.find("(pad ", i)
        if j < 0:
            out.append(t[i:])
            break
        blk = _block(t, j)
        out.append(t[i:j])
        out.append(padfix(re.match(r'.*', blk, re.S)))
        i = j + len(blk)
    res = "".join(x if isinstance(x, str) else x.group(0) for x in out)
    return res


def nc_name(ref, pins, pn):
    """KiCad's name for the net of an explicitly unconnected pin."""
    return "unconnected-(%s-%s-Pad%s)" % (ref, pins[pn]["name"], pn)


def pcbname(n):
    """PCB net name for a schematic local-label net (KiCad prefixes local labels with the sheet path '/')."""
    return n if n.startswith("unconnected-") else "/" + n
