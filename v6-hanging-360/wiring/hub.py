"""OpenCanopy v6 wiring: what every plug on the hub board carries.   python hub.py   -> connections.csv, check.txt

This table is the only place where the plugs are defined.  The circuit board (../pcb/gen_hub.py), the wire lengths (harness.py),
the CAD check for solder joints under a mount and the comparison with the firmware (../code/test/check_pins.py) all read it.

Positions are millimetres on the board seen from the parts side, from its upper left corner: x to the right, y down.
In the camera the parts side faces camera 2 and the board stands upright, so x = 0 is the side of camera 1."""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, G = 45.72, 81.28, 2.54
BOARD = ["5V", "GND", "21", "42", "41", "47"]; NETS = ["+5V", "GND", "TRIG", "BUS_A", "BUS_B", "GATE{}"]                     # what is printed next to the hole on the camera board -> what it is
FIRMWARE = {"TRIG": 21, "BUS_A": 42, "BUS_B": 41, "GATE": 47, "MOTION_A": 1, "MOTION_B": 14, "SDA": 19, "SCL": 20, "SD_CLK": 39, "SD_D0": 40, "SD_CMD": 38}

def plugs():                                                       # name -> (label, [(pin, net or None, x, y)])
    p = {}
    for k in range(6):                                             # boards 1 to 3 on the right, 4 to 6 on the left, mirrored, so that 5 V is always at the outer edge
        n = k + 1; y = 21.59 + 15.24*(k % 3); x, d = (44.45, -G) if k < 3 else (1.27, G)
        p[f"P{n}"] = (f"BOARD {n}", [(b, q.format(n), round(x + d*i, 2), y) for i, (b, q) in enumerate(zip(BOARD, NETS))])
        y = 31.75 + 15.24*(k % 3); x, d = (28.19, -G) if k < 3 else (15.49, G)
        p[f"L{n}"] = (f"LAMP {n}", [("-", f"LAMP{n}-", x, y), ("empty", None, round(x + d, 2), y), ("+", "+3V3_LAMP", round(x + 2*d, 2), y)])
    p["P7"] = ("BOARD 6, second plug", [(b, q, round(31.75 + G*(i + 3), 2), 62.23) for i, (b, q) in enumerate((("3V3", "+3V3"), ("19", "SDA"), ("20", "SCL")))])
    p["U2"] = ("CLOCK", [(b, q, round(29.21 + G*i, 2), 68.58) for i, (b, q) in enumerate((("+", "VCLK"), ("D", "SDA"), ("C", "SCL"), ("NC", None), ("-", "GND")))])
    p["J1"] = ("5 V IN", [("+", "+5V_IN", 8.94, 75.3), ("-", "GND", 3.86, 75.3)]); return p
def joints(): return [(x, y) for _, q in plugs().values() for *_, x, y in q] + [(31.75 + G*i, 62.23) for i in range(3)] + [(41.91, 68.58)]       # every pin that comes out at the back

# ------------------------------------------------------------------ wires soldered straight to the camera boards (the number is printed next to the hole)
NODE = [("5V", "+5V", "hub plug P{n}, pin 5V"), ("GND", "GND", "hub plug P{n}, pin GND, and the GND pin of {m}"), ("21", "TRIG", "hub plug P{n}, pin 21"), ("42", "BUS_A", "hub plug P{n}, pin 42"), ("41", "BUS_B", "hub plug P{n}, pin 41"), ("47", "GATE{n}", "hub plug P{n}, pin 47"),
        ("3V3", "+3V3", "+ pin of {m}"), ("1", "MOTION_A", "signal pin of the first motion sensor"), ("14", "MOTION_B", "signal pin of the second motion sensor (boards 1 to 4)")]
NODE6 = [("3V3", "+3V3", "hub plug P7, pin 3V3"), ("19", "SDA", "hub plug P7, pin 19"), ("20", "SCL", "hub plug P7, pin 20")]

def main():
    P, rep, bad = plugs(), [], 0
    def line(s, ok): nonlocal bad; bad += not ok; rep.append(s + ("   PASS" if ok else "   FAIL"))
    xy = [(round(x, 2), round(y, 2)) for x, y in joints()]; line(f"{len(xy)} pins, none closer together than 2.5 mm, all at least 1.2 mm inside the edge", min((a[0] - b[0])**2 + (a[1] - b[1])**2 for i, a in enumerate(xy) for b in xy[:i]) > 6.25 and all(1.2 <= x <= W - 1.2 and 1.2 <= y <= H - 1.2 for x, y in xy))
    line("Plug numbers agree with the firmware pin names", all(str(FIRMWARE[n]) == b for b, n in zip(BOARD[2:5], NETS[2:5])) and str(FIRMWARE["GATE"]) == BOARD[5] and [str(FIRMWARE["SDA"]), str(FIRMWARE["SCL"])] == [q[0] for q in P["P7"][1][1:]])
    line("A lamp plug pushed on the wrong way round is harmless: the empty pin is in the middle", all(q[1][1] is None for r, (_, q) in P.items() if r[0] == "L"))
    with open(os.path.join(HERE, "connections.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["From", "Pin or hole", "Connection", "To"])
        for n in range(1, 7):
            m = "both motion sensors" if n < 5 else "its motion sensor"
            for h, net, to in NODE:
                if n < 5 or h != "14": w.writerow([f"Camera board {n}", h, net.format(n=n), to.format(n=n, m=m).replace("the first motion sensor", "the first motion sensor" if n < 5 else m)])
        for h, net, to in NODE6: w.writerow(["Camera board 6", h, net, to])
        for r, (label, q) in P.items():
            for b, net, x, y in q: w.writerow([f"Hub board, {r} ({label})", b, net or "not connected", {"L": "lamp wire", "P": "camera board wire", "U": "clock module, pushed on", "J": "power bank lead: red to +, black to -"}[r[0]]])
    open(os.path.join(HERE, "check.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n"); print("\n".join(rep)); return bad
if __name__ == "__main__": sys.exit(main() > 0)
