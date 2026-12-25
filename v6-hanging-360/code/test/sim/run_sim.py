"""Runs the real firmware (src/ and lib/, unchanged) on six virtual boards and checks what ends up on the virtual memory card.
    python test/sim/run_sim.py            all scenarios
Needs: pip install ziglang numpy opencv-python pillow, and one 'pio run' before it (for the photo decoder library)."""
import csv, glob, json, os, re, shutil, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from PIL import Image, ImageOps
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(H, "..", ".."); T = os.path.join(C, "..", "tools"); W = os.path.join(H, "work"); BANK = os.path.join(W, "bank"); os.makedirs(BANK, exist_ok=True); sys.path.insert(0, T)

# ---- pictures the six cameras would take.  0 empty, 1 animal at 2 m in front of camera 2, 2 animal at 9 m, 3 rat under the camera, 4 bird overhead, 5 and 6 = 0 and 1 again, but the wind has turned the hanging camera by 7 degrees
ANIMALS = {0: [], 1: [(2.0, 100, .60, .35, 0)], 2: [(9.0, 190, 1.2, .9, 0)], 3: [(.25, 300, .20, .08, 0)], 4: [(1.2, 45, .35, .2, 2.7)], 5: [], 6: [(2.0, 100, .60, .35, 0)]}; TWIST = {5: 7.0, 6: 7.0}
def pictures():
    if os.path.exists(os.path.join(BANK, "done")): return
    import test_stitch as ts; from rig import load; rig = load(); rig["width"], rig["height"] = 2048, 1536
    for sc, an in ANIMALS.items():
        s = ts.Scene(77, far=30, animals=an)
        a = np.radians(TWIST.get(sc, 0)); Z = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        for k, c in enumerate(rig["cameras"]):
            c = dict(c, yaw=c["yaw"] + TWIST.get(sc, 0), pos=(Z @ c["pos"]).tolist())
            for night in (False, True):
                n = os.path.join(BANK, f"C{k+1}_{'night' if night else 'day'}_{sc}")
                if os.path.exists(n + "_hd.jpg"): continue
                im, _ = ts.photo(s, c, 2048, 1536, night); cv2.imwrite(n + ".jpg", im, [1, 52, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_422]); cv2.imwrite(n + "_hd.jpg", cv2.resize(im[192:1344], (1280, 720)), [1, 35])
        print("pictures for scene", sc, flush=True)
    for k in range(6): b = np.random.default_rng(k).normal(3, 2, (1536, 2048, 3)).clip(0, 255).astype(np.uint8); cv2.imwrite(os.path.join(BANK, f"C{k+1}_black_0.jpg"), b, [1, 80]); cv2.imwrite(os.path.join(BANK, f"C{k+1}_black_0_hd.jpg"), b[:720, :1280], [1, 80])
    for p in glob.glob(os.path.join(BANK, "C?_*_?.jpg")):         # what the 1600 x 1200 camera sees of the same scenes; _r = delivered upside down
        if re.search(r"_\d\.jpg$", p): im = cv2.resize(cv2.imread(p), (1600, 1200), interpolation=cv2.INTER_AREA); o = [1, 60, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_422]; cv2.imwrite(p[:-4] + "_s.jpg", im, o); cv2.imwrite(p[:-4] + "_s_r.jpg", im[::-1, ::-1], o)
    open(os.path.join(BANK, "done"), "w").close()
# ---- one program out of six copies of the firmware, built for a 32-bit processor like the chip (the photo decoder's 64-bit code does not work on Windows)
def build():
    exe = os.path.join(W, "sim" + (".exe" if os.name == "nt" else "")); lib = glob.glob(os.path.join(C, ".pio", "libdeps", "*", "JPEGDEC", "src"))[0]; src = []
    parts = ["lib/core/oc_core.h", "lib/core/oc_link.h", "src/pins.h", "src/cam.h", "lib/core/oc_core.cpp", "lib/core/oc_link.cpp", "src/cam.cpp", "src/main.cpp"]
    code = "\n".join(f'#line 1 "{p}"\n' + re.sub(r"^\s*#(pragma once|include).*$", "", open(os.path.join(C, p), encoding="utf-8").read(), flags=re.M) for p in parts); code = code.replace("static JPEGDEC jpg;", "static SlowJpeg jpg;")
    for k in range(6): f = os.path.join(W, f"board_{k}.cpp"); open(f, "w", encoding="utf-8").write(f'#include "fake.h"\n#include <initializer_list>\n#include <cstddef>\nnamespace board_{k} {{\n{code}\nvoid forget() {{ haveBg = haveSetup = isDark = sdOk = clockOk = tiltOk = false; blobs = 0; used = 0; motion = handled = seen = late = 0; rxi = rxn = 0; lastCheck = lastPulse = 0; }}      // a restart clears the memory\n}}\n'); src.append(f)
    subprocess.run([sys.executable, "-m", "ziglang", "c++", "-target", "x86-windows-gnu" if os.name == "nt" else "x86-linux-musl", "-std=c++17", "-O2", "-w", "-D__LINUX__", f"-I{H}", f"-I{lib}", *src, os.path.join(H, "sim.cpp"), os.path.join(lib, "JPEGDEC.cpp"), "-o", exe], check=True); return exe
def body(b): return b[2 + 36:] if b[2:4] == b"\xff\xe1" else b[2:]
def turn(b): return b[2 + 28] if b[2:4] == b"\xff\xe1" else None
def run(exe, name, script, files={}):
    root = os.path.join(W, name); shutil.rmtree(root, ignore_errors=True); os.makedirs(root); shutil.copy(os.path.join(C, "sd_card", "config.txt"), root)
    for n, v in files.items(): open(os.path.join(root, n), "wb").write(v if isinstance(v, bytes) else v.encode())
    open(os.path.join(root, "script.txt"), "w").write(script); r = subprocess.run([exe, BANK, root, os.path.join(root, "script.txt")], capture_output=True, text=True, timeout=1500); assert r.returncode == 0, (name, r.returncode, r.stdout[-500:], r.stderr[-500:]); o = json.loads(r.stdout); o["trace"] = open(os.path.join(root, "sim_trace.txt")).read(); o["root"] = root
    p = os.path.join(root, "SITE01", "log.csv"); o["log"] = list(csv.DictReader(open(p))) if os.path.exists(p) else []; o["photos"] = sorted(glob.glob(os.path.join(root, "SITE01", "*", "*.jpg"))); o["boot"] = open(os.path.join(root, "boot.txt")).read() if os.path.exists(os.path.join(root, "boot.txt")) else ""
    return o
KNOWN = {}
def same(o):                                                    # every saved photo must be, byte for byte, one that the right camera really took
    if not KNOWN: KNOWN.update({body(open(p, "rb").read()): os.path.basename(p).replace("_s.jpg", ".jpg") for p in glob.glob(os.path.join(BANK, "*.jpg"))})
    out = []
    for p in o["photos"]:
        n = KNOWN.get(body(open(p, "rb").read())); cam = int(re.search(r"_C(\d)\.jpg", p).group(1)); out.append((n is not None and n.startswith(f"C{cam}_"), n))
    return out
FAILS = []; COUNT = [0]
OUT = threading.local(); LOCK = threading.Lock()
def say(*a): OUT.lines.append(" ".join(str(x) for x in a))
def check(what, ok, extra=""):
    with LOCK: COUNT[0] += 1; FAILS.append(what) if not ok else None
    say(f"   {'ok  ' if ok else 'FAIL'} {what} {extra}")
def many(f, xs):                                                # the same scenario at many moments, several at a time
    with ThreadPoolExecutor(4) as p: return [x for x, ok in zip(xs, p.map(f, xs)) if not ok]
def healthy(o, name): check("two boards never drive the same wire, nothing lost for lack of room, no board hangs", o["collisions"] == 0 and o["overflow"] == 0 and o["watchdog"] == 0, f"{o['collisions']} {o['overflow']} {o['watchdog']}")

def part1(exe, R):
    say("1. daylight: boot, then an animal at 2 m, a far animal, and nothing at all"); o = run(exe, "day", "event 40 2 0 1 30\nevent 100 3 1 2 30\nevent 160 1 0 0 30\nend 220"); L = o["log"]; s = same(o)
    healthy(o, "day"); check("all six boards answer at start", "boards=3F cameras=6/6 card=ok" in o["boot"], o["boot"].strip()[-150:]); check("three triggers, three log lines", len(L) == 3, str([(l["camera"], l["verdict"], l["range_m"], l["files"]) for l in L]))
    check("near animal: accepted, seen by camera 2, distance right", L and L[0]["verdict"] == "OK" and L[0]["camera"] == "C2" and abs(float(L[0]["range_m"]) - 1.9) < .4 and L[0]["files"] == "18"); check("far animal: rejected, one photo kept", len(L) > 1 and L[1]["verdict"] in ("TOO_FAR", "NO_MOTION") and L[1]["files"] == "1"); check("nothing there: rejected", len(L) > 2 and L[2]["verdict"] == "NO_MOTION")
    check("20 photos on the card, each byte-for-byte what that camera took", len(s) == 20 and all(a for a, _ in s), str(len(s))); check("all 18 photos of the event show the animal's scene", all(n.endswith("_day_1.jpg") for a, n in s if n and "_1" in n) and sum(n.endswith("_day_1.jpg") for _, n in s if n) == 18)
    t = {int(re.search(r"_C(\d)\.jpg", p).group(1)): turn(open(p, "rb").read()) for p in o["photos"][:18]}; check("photos carry the right turn tag (cameras 2 and 4 are on edge)", t == {1: 1, 2: 8, 3: 1, 4: 8, 5: 1, 6: 1}, str(t)); R["day"] = o
def part2(exe, R):
    say("2. night: animal at 2 m, a rat underneath, a bird overhead"); o = run(exe, "night", "night\nevent 50 2 1 1 40\nevent 130 6 0 3 40\nevent 210 5 0 4 40\nend 290"); L = o["log"]; s = same(o); healthy(o, "night")
    check("all three accepted", len(L) == 3 and all(l["files"] == "18" for l in L), str([(l["camera"], l["verdict"], l["range_m"], l["files"]) for l in L])); check("no photo was taken without its lamp", len(s) == 54 and all(a and "_night_" in n for a, n in s), str(len(s))); check("only one lamp at a time", o["max_lamps"] == 1); check("peak current under 2.4 A", o["peak_A"] < 2.4, f"{o['peak_A']} A"); R["night"] = o
def part3(exe, R):
    say("3. noisy wires: one byte in 5,000 damaged"); o = run(exe, "noise", "ber 0.000025\nevent 40 2 0 1 40\nend 130"); s = same(o); healthy(o, "noise"); check("every photo still arrives intact", len(s) == 18 and all(a for a, _ in s), str(len(s)))
def part4(exe, R):
    say("4. things break"); o = run(exe, "missing", "absent 3\nevent 40 2 0 1 30\nend 110"); s = same(o); check("one dead board: the other five still record", len(s) == 15 and all(a for a, _ in s) and "boards=3B cameras=5/6" in o["boot"], str(len(s)))
    o = run(exe, "blind", "nocam 1\nevent 40 2 0 1 30\nend 110"); s = same(o); check("one dead camera: the other five still record", len(s) == 15, str(len(s))); o = run(exe, "dies", "event 40 2 0 1 30\nkill 43 4\nevent 110 2 0 1 30\nend 180"); s = same(o); healthy(o, "dies"); check("a board dies in the middle of an event: nothing hangs, later events work", len(o["log"]) == 2 and all(a for a, _ in s) and int(o["log"][1]["files"]) == 15, str([l["files"] for l in o["log"]]))
    o = run(exe, "reboot", "event 40 2 0 1 30\nreboot 60.5 2\nevent 110 2 0 1 30\nend 180"); s = same(o); check("a board restarts on its own: it gets its settings back and takes part again", len(o["log"]) == 2 and o["log"][1]["files"] == "18", str([l["files"] for l in o["log"]]))
    o = run(exe, "nocard", "nosd\nevent 40 2 0 1 30\nend 110"); check("no card: no crash", o["watchdog"] == 0 and not o["photos"]); o = run(exe, "noclock", "noclock\nnotilt\nevent 40 2 0 1 30\nevent 110 2 0 1 30\nreboot 160 6\nevent 210 2 0 1 30\nend 280"); check("no clock, no tilt sensor and a restart: three events, none overwrites another", len(o["photos"]) == 54 and "tilt=MISSING" in o["boot"] and "clock=NOT SET" in o["boot"], str(len(o["photos"])))
    o = run(exe, "stuck", "event 40 2 0 1 30\nstuck 90 1\nevent 150 2 0 1 30\nend 1500"); L = o["log"]; check("the wake wire is held low by a broken board for 20 minutes: real visits are still recorded, no junk events", [l["source"] for l in L].count("MOTION") == 2 and all(l["files"] == "18" for l in L if l["source"] == "MOTION") and "wake wire" in (open(os.path.join(o["root"], "problems.txt")).read() if os.path.exists(os.path.join(o["root"], "problems.txt")) else ""), str([(l["time"], l["source"], l["verdict"], l["files"]) for l in L]))
    o = run(exe, "leadreboot", "event 40 2 0 1 30\nreboot 75 6\nevent 120 2 0 1 30\nend 190"); s = same(o); healthy(o, "leadreboot"); check("the lead board restarts on its own: it wakes the others and all six record again", o["boot"].count("boards=3F") == 2 and len(s) == 36 and all(a for a, _ in s), str(len(s)))
    o = run(exe, "latecard", "pull 0 30\nevent 70 2 0 1 30\nend 140"); check("card put in after switching on: found within seconds", len(o["photos"]) == 18 and "card=ok" in o["boot"], str(len(o["photos"])))
    o = run(exe, "swap", "pull 70 85\nevent 40 2 0 1 25\nevent 110 2 0 1 25\nevent 190 2 0 1 25\nend 260"); s = same(o); healthy(o, "swap"); check("card swapped with the power on: no event is lost", len(s) == 54 and all(a for a, _ in s), str(len(s)))
    o = run(exe, "pulled", "pull 45 47\nevent 40 2 0 1 25\nevent 110 2 0 1 25\nend 180"); healthy(o, "pulled"); check("card pulled while photos are being saved: carries on with the next event", sum(int(l["files"]) == 18 for l in o["log"]) >= 1, str([l["files"] for l in o["log"]]))
    for x in (1.5, 2.5): o = run(exe, "detail", f"detail {x}\nevent 60 2 0 1 30\nend 150"); s = same(o); check(f"very detailed scenes, photos {x} times bigger than usual: compressed harder, none lost", len(s) == 18 and all(a for a, _ in s), f"{len(s)} saved, {o['too_big']} oversized frames skipped")
def part5(exe, R):
    say("5. an animal that turns up at a bad moment"); bad = many(lambda t: len(run(exe, f"moment_a{t:.2f}", f"event {t:.2f} 1 1 1 30\nend {t + 24:.2f}")["log"]) == 1, [round(float(t), 2) for t in np.arange(38.0, 55.0, .85)])
    check("20 triggers spread over one power-bank cycle: none is missed", not bad, f"missed at {bad}" if bad else ""); o = run(exe, "stays", "event 40 2 0 1 400\nevent 303 2 0 1 137\nend 1300"); check("an animal that stays for a while does not become part of the empty scene", sum(l["source"] == "MOTION" for l in o["log"]) == 2 and all(l["source"] == "MOTION" for l in o["log"]), str([(l["time"], l["source"], l["verdict"]) for l in o["log"]]))
    bad = many(lambda t: sum(l["source"] == "MOTION" for l in run(exe, f"moment_b{t}", f"night\nevent {t:.2f} 3 0 0 30\nend {t + 26:.2f}")["log"]) == 1, [float(t) for t in np.arange(305.0, 312.0, .5)]); check("14 triggers around a routine check at night: none is missed", not bad, f"missed at {bad}" if bad else "")
    pre = "night\n" + "\n".join(f"event {200 + i*330} {[2, 1, 6, 3, 2][i]} 0 {[1, 0, 3, 2, 1][i]} 60" for i in range(5)); bad = many(lambda t: sum(l["source"] == "MOTION" for l in run(exe, f"moment_c{t}", pre + f"\nevent {t:.2f} 4 0 0 30\nend {t + 26:.2f}")["log"]) == 6, [float(t) for t in np.arange(1846.0, 1855.5, .5)]); check("19 more after a busy half hour, when the boards wake one after the other: none is missed", not bad, f"missed at {bad}" if bad else "")
    o = run(exe, "after", "night\nevent 860 4 0 0 25\nevent 1520 2 0 1 60\nevent 1850 4 0 0 60\nend 1900"); L = o["log"]; check("after a routine check has saved photos, the next empty trigger is still recognised as empty", [l["source"] for l in L] == ["MOTION", "MOTION", "CHECK", "MOTION"] and L[2]["files"] == "18" and L[3]["verdict"] == "NO_MOTION" and L[3]["files"] == "1", str([(l["source"], l["verdict"], l["files"]) for l in L]))
def part6(exe, R):
    say("6. leaning and hanging"); o = run(exe, "lean", "tilt -0.139 0.0 0.990\nevent 40 2 0 1 30\nend 110"); g = re.search(r"leaning ([\d.]+) degrees towards (\d+)", o["boot"]); check("leaning 8 degrees towards camera 1: the log agrees within 1 and 8 degrees", abs(float(g[1]) - 8) < 1 and abs((int(g[2]) + 180) % 360 - 180) < 8, g[0]); o = run(exe, "hang", "tilt 0 0 -1\nevent 40 2 0 1 30\nend 110"); t = {int(re.search(r"_C(\d)\.jpg", p).group(1)): turn(open(p, "rb").read()) for p in o["photos"][:18]}; check("hung upside down: photos are tagged the other way up", all(t.get(k) == v for k, v in {1: 3, 2: 6, 3: 3, 4: 6}.items()), str(t))
    o = run(exe, "level", "tilt 0.05 -0.03 0.998\nend 60", {"setlevel.txt": ""}); check("setlevel.txt makes a crooked sensor read level, and is used up", "leaning 0." in o["boot"] and not os.path.exists(os.path.join(o["root"], "setlevel.txt")), o["boot"].strip()[-60:])
    for name in ("day", "night"): o = run(exe, "wind_" + name, ("night\n" if name == "night" else "") + "event 60 2 0 5 40\nevent 130 2 0 6 40\nend 200"); L = o["log"]; healthy(o, "wind_" + name); check(f"wind, {name}: camera twisted 7 degrees, nothing there: rejected; with the animal: accepted", len(L) == 2 and L[0]["files"] == "1" and L[1]["files"] == "18", str([(l["camera"], l["verdict"], l["range_m"], l["files"], l["sway_deg"]) for l in L]))
    calm = open(os.path.join(C, "sd_card", "config.txt")).read().replace("steady=1", "steady=0"); o = run(exe, "wind_off", "event 60 2 0 5 40\nend 130", {"config.txt": calm}); check("the same twist without the sway correction would have filled the card", len(o["log"]) == 1 and o["log"][0]["files"] == "18", str([(l["verdict"], l["files"]) for l in o["log"]]))
def part7(exe, R):
    say("7. a video clip and a program update from the card"); cfg = open(os.path.join(C, "sd_card", "config.txt")).read().replace("clip_seconds=0", "clip_seconds=4"); o = run(exe, "clip", "event 40 2 0 1 60\nend 160", {"config.txt": cfg}); v = glob.glob(os.path.join(o["root"], "SITE01", "*", "*.avi")); n = 0
    if v:                                                       # walk through the file itself: a player may hide a damaged start
        c = cv2.VideoCapture(v[0]); hd = {open(p, "rb").read() for p in glob.glob(os.path.join(BANK, "C2_*_hd.jpg"))}; d = open(v[0], "rb").read(); at = d.find(b"movi") + 4
        while d[at:at + 4] == b"00dc": L = int.from_bytes(d[at + 4:at + 8], "little"); n += d[at + 8:at + 8 + L] in hd; at += 8 + L + (L & 1)
    healthy(o, "clip"); secs = n/c.get(cv2.CAP_PROP_FPS) if v and c.isOpened() else 0; check("the camera that saw the animal also saves a clip: every frame intact, right speed", n >= 24 and n == int.from_bytes(d[48:52], "little") == int(c.get(cv2.CAP_PROP_FRAME_COUNT)) and 3.2 < secs < 4.2, f"{n} frames, {secs:.1f} s"); fw = os.urandom(516785); o = run(exe, "update", "end 140", {"firmware.bin": fw}); g = [os.path.join(o["root"], f"flashed_{k}.bin") for k in range(1, 7)]; check("firmware.bin on the card reaches all six boards unchanged", all(os.path.exists(p) and open(p, "rb").read() == fw for p in g), open(os.path.join(o["root"], "problems.txt")).read().strip() if os.path.exists(os.path.join(o["root"], "problems.txt")) else "")
def part8(exe, R):
    say("8. the bigger camera (OV5640), and modules that deliver upside down")
    for name in ("day", "night"): o = run(exe, "big_" + name, ("night\n" if name == "night" else "") + "ov5640\nevent 60 2 0 1 30\nend 130"); s = same(o); healthy(o, "big_" + name); check(f"OV5640, {name}: recognised, 18 full-size photos, distance right", len(s) == 18 and all(a for a, _ in s) and Image.open(o["photos"][0]).size == (2048, 1536) and abs(float(o["log"][0]["range_m"]) - 1.9) < .4 and o["max_lamps"] <= 1, f"{len(s)} {o['log'][0]['range_m'] if o['log'] else ''}")
    flip = open(os.path.join(C, "sd_card", "config.txt")).read().replace("camera_flip=0", "camera_flip=1"); wrong, right = (run(exe, "upside", "upside\nevent 60 2 0 1 30\nend 130", f) for f in ({}, {"config.txt": flip})); check("upside-down modules: camera_flip=1 gives the right distance, camera_flip=0 does not", right["log"][0]["verdict"] == "OK" and abs(float(right["log"][0]["range_m"]) - 1.9) < .4 and not (wrong["log"][0]["verdict"] == "OK" and abs(float(wrong["log"][0]["range_m"]) - 1.9) < .4), str([(o["log"][0]["verdict"], o["log"][0]["range_m"]) for o in (right, wrong)]))
def part9(exe, R):
    say("9. one hour with ten events, by night and by day (these times go into the battery estimate)")
    for name in ("night", "day"):
        ev = "\n".join(f"event {200 + i*330} {[2, 1, 6, 3, 2, 4, 5, 2, 1, 6][i]} 0 {[1, 0, 3, 2, 1, 0, 4, 1, 2, 3][i]} 60" for i in range(10)); o = run(exe, "hour_" + name, ("night\n" if name == "night" else "") + ev + "\nend 3600"); healthy(o, name); L = [l for l in o["log"] if l["source"] == "MOTION"]; s = same(o); check("ten triggers, ten log lines, every photo intact", len(L) == 10 and all(a for a, _ in s), f"{len(s)} photos; all six views taken and judged after {np.mean([int(l['first_set_ms']) for l in L]):.0f} ms, event done after {np.mean([int(l['cycle_ms']) for l in L if l['files'] == '18'])/1000:.1f} s"); R["hour_" + name] = o
def part10(exe, R):
    say("10. an empty hour and a busy hour, only to measure working times")
    for name in ("day", "night"):
        pre = "night\n" if name == "night" else ""; R["idle_" + name] = run(exe, "idle_" + name, pre + "end 3600"); R["busy_" + name] = run(exe, "busy_" + name, pre + "\n".join(f"event {210 + i*330} 2 0 1 25" for i in range(10)) + "\nend 3600"); L = R["busy_" + name]["log"]; check(f"{name}: ten events recorded in the busy hour", sum(l["files"] == "18" for l in L if l["source"] == "MOTION") == 10 and all(l["blob_cells"] != "0" for l in L), f"{len(L)}")
def main():
    pictures(); exe = build(); R = {}; same(dict(photos=[])); todo = [part1, part2, part3, part4, part5, part6, part7, part8, part9, part10]
    def one(f): OUT.lines = []; f(exe, R); return OUT.lines
    with ThreadPoolExecutor(6) as pool:                         # the parts do not depend on each other; each scenario is a program of its own
        for lines in pool.map(one, todo): print("\n".join(lines), flush=True)
    for n in ("day", "night", "hour_day", "hour_night", "idle_day", "idle_night", "busy_day", "busy_night"): R[n] = dict(boards=R[n]["boards"], seconds=R[n]["seconds"], log=R[n]["log"], photos=len(R[n]["photos"]), peak_A=R[n]["peak_A"])
    R["checks"] = COUNT[0]; R["failed"] = len(FAILS); json.dump(R, open(os.path.join(H, "result.json"), "w"), indent=1); print(f"\n{COUNT[0] - len(FAILS)} of {COUNT[0]} checks passed" + (f"; failed: {FAILS}" if FAILS else "")); sys.exit(bool(FAILS))
if __name__ == "__main__": main()
