"""Compares three things that must agree: the pin names in src/pins.h, the wires in wiring/hub.py, and the camera directions in cad/dims.json."""
import json, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, os.path.join(R, "..", "wiring")); import hub as W
h = open(os.path.join(R, "src/pins.h")).read(); one = lambda k: int(re.search(r"\b" + k + r" = (\d+)", h).group(1)); net = W.FIRMWARE
want = {"TRIG": "PIN_TRIG", "BUS_A": "PIN_BUS_A", "BUS_B": "PIN_BUS_B", "GATE": "PIN_LAMP", "MOTION_A": "PIN_MOTION_A", "MOTION_B": "PIN_MOTION_B", "SDA": "PIN_SDA", "SCL": "PIN_SCL", "SD_CLK": "PIN_SD_CLK", "SD_D0": "PIN_SD_D0", "SD_CMD": "PIN_SD_CMD"}
holes = {**{n.replace("GATE{n}", "GATE"): int(p) for p, n, _ in W.NODE + W.NODE6 if p.isdigit()}, "SD_CLK": 39, "SD_D0": 40, "SD_CMD": 38}      # the card slot is wired on the camera board itself (seller's pinout picture)                                  # the wire list a builder follows
eye = dict(CAM_XCLK=15, CAM_SDA=4, CAM_SCL=5, CAM_VSYNC=6, CAM_HREF=7, CAM_PCLK=13); cam = [int(x) for x in re.search(r"CAM_D\[8\] = \{([^}]*)\}", h).group(1).split(",")]
bad = [(k, one(v), net[k], holes.get(k)) for k, v in want.items() if not one(v) == net[k] == holes.get(k)] + [(k, one(k), v) for k, v in eye.items() if one(k) != v] + ([] if cam == [11, 9, 8, 10, 12, 18, 17, 16] else ["camera data pins"])
used = list(net.values()) + list(eye.values()) + cam; bad += ["a pin is used twice"] if len(used) != len(set(used)) else []; bad += [f"pin {p} belongs to the memory chip" for p in used if 26 <= p <= 37]
src = open(os.path.join(R, "lib/core/oc_core.cpp")).read(); rows = [[[int(x) for x in v.split(",")] for v in re.findall(r"\{(-?\d, -?\d, -?\d)\}", src[src.index("AXES[NODES][3] ="):src.index("// right, up, forward")])][i:i + 3] for i in range(0, 18, 3)]
cad = json.load(open(os.path.join(R, "..", "cad", "dims.json")))["axes"]; same = all(abs(a - b) < 1e-3 for k in range(6) for i in range(3) for a, b in zip(rows[k][i], cad[k][i])); bad += [] if same else ["camera directions differ from the CAD"]
print(f"{len(want)} wires, {len(eye) + 8} camera pins and 6 camera directions checked:", "all agree" if not bad else f"PROBLEM {bad}"); sys.exit(bool(bad))
