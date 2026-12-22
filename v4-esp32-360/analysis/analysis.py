"""OpenCanopy v4 engineering numbers.   python analysis.py   -> results.json, tables and charts used in the booklet.
Every input carries a source: M = maker page, S = seller page, C = CAD, E = estimate to be replaced by a measurement (test case in brackets)."""
import json, math, os, csv
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(H, "..", "images"); D = json.load(open(os.path.join(H, "..", "cad", "dims.json"))); dm = D["dims"]; R = {}
rad = math.radians; plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#5b665f", "axes.labelcolor": "#24302a", "xtick.color": "#5b665f", "ytick.color": "#5b665f"})
INK, G1, G2, OR, RD, MU = "#24302a", "#2f6b4f", "#8fb8a2", "#c96f1e", "#b5382a", "#8a948e"

# ------------------------------------------------------------------ 1. coverage
r = dm["lens_r"] / 1000; hf = 37.5
def close_dist(h): return (r * math.cos(rad(30)) + r * math.sin(rad(30)) / math.tan(rad(h - 30)))     # distance from the axis where neighbouring views meet
R["coverage"] = dict(cameras=6, hfov=75, vfov=56.4, spacing=60, overlap_deg=15, seam_closes_m=close_dist(hf), seam_closes_worst_m=close_dist(hf - 3), seam_worst_note="with every camera 3 degrees narrow or misaimed")
def seen(d, hfov): # fraction of azimuth seen by >=1 camera on a circle of radius d around the axis
    a = np.radians(np.arange(0, 360, 0.1)); p = np.c_[d * np.cos(a), d * np.sin(a)]; ok = np.zeros(len(a), bool)
    for k in range(6): t = rad(60 * k); c = np.array([r * math.cos(t), r * math.sin(t)]); v = p - c; f = v @ [math.cos(t), math.sin(t)]; s = v @ [-math.sin(t), math.cos(t)]; ok |= (f > 0) & (np.abs(np.arctan2(s, f)) <= rad(hfov / 2))
    return ok.mean()
R["coverage"]["seen_at"] = {str(d): round(100 * seen(d, 75), 2) for d in (0.1, 0.2, 0.3, 0.6, 1, 3)}
f_px = 1024 / math.tan(rad(37.5)); R["optics"] = dict(px_per_m={str(d): round(f_px / d) for d in (1, 2, 3, 4, 5)}, f_px=f_px)
R["optics"]["animal_30cm_px"] = {str(d): round(0.3 * f_px / d) for d in (1, 2, 3, 4, 5)}
hm = 0.5; z = [(hm * 1000 + dm[k]) / 1000 for k in ("lens_A", "lens_B")]; R["optics"]["nearest_ground_m"] = [round(q / math.tan(rad(28.2)), 2) for q in z]; R["optics"]["top_of_view_at_3m"] = [round(q + 3 * math.tan(rad(28.2)), 2) for q in z]
R["pir"] = dict(sensors=6, cone=100, spacing=60, overlap_deg=40, gap_with_3=20, range_m_spec=7)

# ------------------------------------------------------------------ 2. infrared light
def lamp(optical_w, half): return optical_w / (2 * math.pi * (1 - math.cos(rad(half))))     # W/sr if spread evenly over the cone
strip = 20 / 5 * 0.24 * 0.40; I_strip = strip / (2 * math.pi * 2 * math.sin(rad(60)))     # old strip: 4 W/m x 0.24 m [S] x 40 % [E], spread over 360 x 120 deg
I_board = lamp(3 * 0.40, 50)                                                             # one 3 W board [M], 40 % [E], 100 degree cone [M]
R["ir"] = dict(strip_W_sr=round(I_strip, 3), board_W_sr=round(I_board, 3), gain=round(I_board / I_strip, 1), range_gain=round(math.sqrt(I_board / I_strip), 1), board_good_m=3.0, board_max_m=6.0, strip_equiv_m=round(3.0 / math.sqrt(I_board / I_strip), 1), eye_limit_W_sr=4.0, eye_margin=round(4.0 / I_board, 1))

# ------------------------------------------------------------------ 3. power and battery
V = 5.0; LDO = 5.0                                                                       # ESP32 rail comes through a linear regulator, so its power is taken at 5 V
P = {"cam_idle": 6 * 0.185, "cam_work": 0.585}                                             # W at 3.3 V [M]
cases = {"best": dict(buck=.93, nap=.010, run=.070, misc=.004, lamp=.8, cyc=5.0, lampon=1.0, bank=.90, wh=24), "typical": dict(buck=.90, nap=.018, run=.095, misc=.008, lamp=1.6, cyc=9.0, lampon=1.8, bank=.85, wh=24), "worst": dict(buck=.85, nap=.035, run=.130, misc=.020, lamp=3.0, cyc=16.0, lampon=4.5, bank=.75, wh=23)}
#  nap/run/misc: amps at 5 V for the DevKit napping / running and for card+clock+PIR [E, TC-20]; lamp: W per lamp [M max 3 W, rest E, TC-08]; cyc: s awake per event; lampon: s lamps lit per event [E, TC-14]; wh: 24 Wh [M] (page title says 23)
def load(c, ev_h, gated=False):
    q = cases[c]; idle = V * (q["nap"] + q["misc"]) + .026 + (0 if gated else P["cam_idle"] / q["buck"])                                                 # 26 mW is the pack's own always-on drain [M]
    e = q["cyc"] * V * (q["run"] - q["nap"]) + q["cyc"] * (P["cam_work"] * 2) / q["buck"] + q["lampon"] * 2 * q["lamp"] / q["buck"]                                # J per event: two cameras working at a time, one lamp pair
    if gated: e += 2.5 * (P["cam_idle"] + 2 * P["cam_work"]) / q["buck"] + 2.5 * V * q["run"]                                                              # restart of six cameras, 2.5 s [E, TC-15]
    return idle, e, idle + e * ev_h / 3600
def hours(c, ev_h, wh=None, gated=False): q = cases[c]; return (wh or q["wh"]) * q["bank"] / load(c, ev_h, gated)[2]
R["power"] = {c: dict(idle_W=round(load(c, 0)[0], 2), event_J=round(load(c, 0)[1], 1), avg_W_10=round(load(c, 10)[2], 2), usable_Wh=round(cases[c]["wh"] * cases[c]["bank"], 1)) for c in cases}
R["battery"] = {f"{c}_{e}": round(hours(c, e), 1) for c in cases for e in (0, 5, 10, 30, 60)}
R["battery_v50"] = {c: round(hours(c, 10, 48), 1) for c in cases}; R["battery_gated"] = {f"{c}_{e}": round(hours(c, e, None, True), 1) for c in cases for e in (2, 10, 30)}
R["battery_need_Wh"] = {c: round(8 * load(c, 10)[2] / cases[c]["bank"], 1) for c in cases}
pk = {"DevKit running": .13 * V, "4 cameras idle + 2 working": (4 * .185 + 2 * .585) / .85, "2 lamps at 3 W": 6 / .85, "card, clock, PIR": .1 * V}; R["peak"] = dict(items={k: round(v, 2) for k, v in pk.items()}, W=round(sum(pk.values()), 2), A=round(sum(pk.values()) / V, 2), limit_A=3.0, rail_3v3_A=round((4 * .056 + 2 * .136) + 6 / 3.3, 2), rail_limit_A=2.0, rail_peak_A=3.0)
fig, ax = plt.subplots(figsize=(6.4, 3.1)); e = np.linspace(0, 60, 61)
lo, mid, hi = ([hours(c, x) for x in e] for c in ("worst", "typical", "best")); ax.fill_between(e, lo, hi, color=G2, alpha=.45, lw=0); ax.plot(e, mid, color=G1, lw=2); ax.axhline(8, color=OR, lw=1.6); ax.text(60, 8.25, "8 h requirement", color=OR, ha="right", va="bottom", fontweight="bold")
ax.text(1, hi[1] + .4, "best case", color=G1); ax.text(1, mid[1] + .4, "typical", color=G1, fontweight="bold"); ax.text(1, lo[1] - 1.1, "worst case", color=G1); ax.axvline(30, color=MU, lw=1, ls=":"); ax.text(30.6, 20.6, "default limit, 30 per hour", color=MU); ax.set_xlabel("events per hour (each a burst of three 360° sweeps)"); ax.set_ylabel("run time, hours"); ax.set_ylim(0, 22); ax.set_xlim(0, 60); fig.tight_layout(); fig.savefig(os.path.join(IMG, "chart_battery.png"), dpi=220); plt.close()
q = load("typical", 10); c = cases["typical"]; parts = [("Six cameras waiting", P["cam_idle"] / c["buck"]), ("ESP32 board napping", V * c["nap"]), ("Card, clock, PIRs, pack", V * c["misc"] + .026), ("Events (10 per hour)", q[1] * 10 / 3600)]; R["power_split"] = {k: round(v, 3) for k, v in parts}
fig, ax = plt.subplots(figsize=(6.4, 1.9)); ax.barh([p[0] for p in parts][::-1], [p[1] for p in parts][::-1], color=[OR if "waiting" in p[0] else G1 for p in parts][::-1], height=.62)
for i, p in enumerate(parts[::-1]): ax.text(p[1] + .015, i, f"{p[1]:.2f} W", va="center", color=INK)
ax.set_xlim(0, 1.5); ax.xaxis.set_visible(False); ax.spines["bottom"].set_visible(False); fig.tight_layout(); fig.savefig(os.path.join(IMG, "chart_power_split.png"), dpi=220); plt.close()

# ------------------------------------------------------------------ 4. card, timing, governor
kb = 550; clipmb = 0; per = (18 + 0) * kb / 1024; R["storage"] = dict(jpeg_kb=kb, jpeg_range_kb=[250, 900], event_MB=round(per, 1), day8h_10_GB=round(per * 80 / 1024, 2), worst8h_GB=round(18 * 900 / 1024 / 1024 * 30 * 8, 1), card_GB=64, events_on_64GB=int((59000 - 200) / per), events_on_64GB_worst=int(58800 / (18 * 900 / 1024)))
t_read = 3 * kb * 1024 / (8e6 / 8 * .80); R["timing"] = dict(first_frame_ms=[180, 350, 700], sweep_s=[0.5, 0.8, 1.6], readout_s=round(t_read, 1), cycle_s=[5, 9, 16])
rows = list(csv.DictReader(open(os.path.join(H, "..", "code", "test", "out", "sim.csv")))); b = [(1, 2), (2, 3), (3, 4), (4, 5)]
acc = {n: [100 * np.mean([x["verdict"] == "OK" for x in rows if x["kind"] == "0" and x["night"] == n and lo_ <= float(x["true_m"]) < hi_]) for lo_, hi_ in b] for n in "01"}
inr = [x for x in rows if x["kind"] == "0"]; er = np.array([(float(x["est_m"]) - float(x["true_m"])) / float(x["true_m"]) for x in inr if x["verdict"] == "OK" and float(x["est_m"]) > 0])
R["governor"] = dict(scenes=len(rows), accept_in=round(100 * np.mean([x["verdict"] == "OK" for x in inr]), 1), reject_far=round(100 * np.mean([x["verdict"] != "OK" for x in rows if x["kind"] == "1"]), 1), reject_empty=round(100 * np.mean([x["verdict"] != "OK" for x in rows if x["kind"] == "2"]), 1), range_rms_pct=round(100 * float(np.sqrt((er ** 2).mean())), 1), day=[round(v) for v in acc["0"]], night=[round(v) for v in acc["1"]], bands=b)
fig, ax = plt.subplots(figsize=(6.4, 2.7)); x = np.arange(4); ax.bar(x - .19, acc["0"], .36, color=G2); ax.bar(x + .19, acc["1"], .36, color=G1); [ax.text(i + d, v + 1.5, f"{v:.0f}%", ha="center", fontsize=8.5, color=INK) for d, k in ((-.19, "0"), (.19, "1")) for i, v in enumerate(acc[k])]
ax.set_xticks(x, [f"{lo_}–{hi_} m" for lo_, hi_ in b]); ax.set_ylim(0, 118); ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.text(3.42, 108, "day", color="#6b9a82", ha="right", fontweight="bold"); ax.text(3.42, 98, "night, infrared", color=G1, ha="right", fontweight="bold"); ax.set_xlabel("true distance to the simulated animal"); fig.tight_layout(); fig.savefig(os.path.join(IMG, "chart_governor.png"), dpi=220); plt.close()
fig, ax = plt.subplots(figsize=(6.4, 3.0)); ax.plot([0, 6], [0, 6], color=MU, lw=1); pts = [(float(x["true_m"]), float(x["est_m"]), x["night"]) for x in inr if x["verdict"] == "OK" and float(x["est_m"]) > 0]
for n, c_, l in (("0", G2, "day"), ("1", G1, "night")): ax.scatter([p[0] for p in pts if p[2] == n], [p[1] for p in pts if p[2] == n], s=5, color=c_, alpha=.7, lw=0, label=l)
ax.set_xlim(.8, 5.1); ax.set_ylim(.5, 6); ax.set_xlabel("true distance, m"); ax.set_ylabel("distance estimated on the chip, m"); ax.legend(frameon=False, markerscale=3, loc="upper left"); fig.tight_layout(); fig.savefig(os.path.join(IMG, "chart_range.png"), dpi=220); plt.close()
# analytic range error from a tilt of 1 degree and one-row error
R["range_error"] = {str(d): dict(one_row_pct=round(100 * d / (z[0] * 179), 1), tilt1deg_pct=round(100 * d / z[0] * rad(1), 1)) for d in (1, 2, 3, 5)}

# ------------------------------------------------------------------ 5. structure, seal, heat, mass
A_neck = math.pi * 5.2 ** 2 / 4; q_ = (0.35, 1.3); L = math.pi * 86; F = [round(x * L) for x in q_]                                                   # N per mm of 3 mm cord at 27 % squeeze, 50 A silicone / EPDM [E, TC-23]
R["seal"] = dict(squeeze=26.7, squeeze_rng=[17, 35], clamp_N=F, neck_MPa=[round(f / 2 / A_neck, 1) for f in F], asa_MPa=35, sf=[round(35 / (f / 2 / A_neck), 1) for f in F])
vol = dm["print_vol"]; asa = 1.07; mass = {"printed parts": vol * asa * .80, "acrylic tube": math.pi * (44.45 ** 2 - 41.275 ** 2) * dm["tube_len"] / 1000 * 1.19, "battery pack": 230, "six cameras": 6 * 14, "electronics, lamps, PIRs, wire": 130}; R["mass"] = {k: round(v) for k, v in mass.items()}; R["mass"]["total"] = round(sum(mass.values()))
Ah = math.pi * .0889 * dm["tube_len"] / 1000 + math.pi * .052 ** 2 + math.pi * .1346 * .04; avg = load("typical", 10)[2]; R["heat"] = dict(avg_W=round(avg, 2), rise_C=round(avg / (8 * Ah), 1), sun_rise_C=[10, 20], pack_out_max_C=60, pack_charge_max_C=45, ambient_design_C=[10, 40])
R["dims"] = {k: round(v, 1) for k, v in dm.items()}
bom = list(csv.DictReader(open(os.path.join(H, "..", "parts_list.csv"), encoding="utf-8"))) if os.path.exists(os.path.join(H, "..", "parts_list.csv")) else []
if bom: t = {}; [t.__setitem__(x["Group"], t.get(x["Group"], 0) + float(x["Qty"]) * float(x["Unit USD"])) for x in bom]; R["cost"] = {k: round(v, 2) for k, v in t.items()}; R["cost"]["total"] = round(sum(t.values()), 2); R["cost"]["verified_share"] = round(100 * sum(float(x["Qty"]) * float(x["Unit USD"]) for x in bom if x["Price status"].startswith("read")) / sum(t.values()))
json.dump(R, open(os.path.join(H, "results.json"), "w"), indent=1); print(json.dumps(R, indent=0)[:6500])
