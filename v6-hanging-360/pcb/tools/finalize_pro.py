"""KiCad rewrites a generator-made minimal .kicad_pro with default design rules on first load.  This script primes
that rewrite (one throw-away DRC run) and then patches in the intended rules/net classes from <name>.rules.json.
Usage: python finalize_pro.py <board_dir> <project_name>"""
import json, os, subprocess, sys
d, n = sys.argv[1], sys.argv[2]
K = os.path.join(os.environ["KICAD_BIN"], "kicad-cli.exe" if os.name == "nt" else "kicad-cli")
want = json.load(open(os.path.join(d, n + ".rules.json")))
pro = os.path.join(d, n + ".kicad_pro")
subprocess.run([K, "pcb", "drc", "-o", os.devnull if False else os.path.join(d, "_prime.json"), os.path.join(d, n + ".kicad_pcb")], capture_output=True)
if os.path.exists(os.path.join(d, "_prime.json")):
    os.remove(os.path.join(d, "_prime.json"))
p = json.load(open(pro))
p["board"]["design_settings"]["rules"].update(want["rules"])
cls = {c["name"]: c for c in p["net_settings"]["classes"]}
for c in want["classes"]:
    cls.setdefault(c["name"], {"name": c["name"]}).update(c)
if len(sys.argv) > 3 and sys.argv[3] == "route" and "route_clearance" in want:
    cls["Default"]["clearance"] = want["route_clearance"]      # looser clearance only while autorouting (see route3.sh)
p["net_settings"]["classes"] = list(cls.values())
p["net_settings"]["netclass_patterns"] = [{"netclass": c, "pattern": pat if pat.startswith("/") else "/" + pat} for c, pat in want["patterns"]]
json.dump(p, open(pro, "w"), indent=2)
print("rules patched:", {k: p["board"]["design_settings"]["rules"][k] for k in ("min_clearance", "min_track_width", "min_via_diameter", "min_through_hole_diameter")})
