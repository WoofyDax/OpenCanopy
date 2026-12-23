"""Compares src/pins.h with the net list exported from the node board generator, and the camera pins with the ESP32-S3-EYE map used by these camera boards."""
import json, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); h = open(os.path.join(R, "src/pins.h")).read(); m = json.load(open(os.path.join(R, "../pcb/node/pinmap.json")))
net = {n: g for j in m.values() for g, n in j if n and isinstance(g, int)}; one = lambda k: int(re.search(r"\b" + k + r" = (\d+)", h).group(1))
want = {"PIR_A": one("PIN_MOTION_A"), "PIR_B": one("PIN_MOTION_B"), "TRIG": one("PIN_TRIG"), "IO47": one("PIN_LAMP"), "IO42": one("PIN_BUS_A"), "IO41": one("PIN_BUS_B"), "SD_CLK": one("PIN_SD_CLK"), "SD_CMD": one("PIN_SD_CMD"), "SD_D0": one("PIN_SD_D0"), "RTC_SDA": one("PIN_SDA"), "RTC_SCL": one("PIN_SCL")}
eye = dict(CAM_XCLK=15, CAM_SDA=4, CAM_SCL=5, CAM_VSYNC=6, CAM_HREF=7, CAM_PCLK=13); cam = [int(x) for x in re.search(r"CAM_D\[8\] = \{([^}]*)\}", h).group(1).split(",")]
bad = [(k, v, net.get(k)) for k, v in want.items() if net.get(k) != v] + [(k, one(k), v) for k, v in eye.items() if one(k) != v] + ([] if cam == [11, 9, 8, 10, 12, 18, 17, 16] else ["camera data pins"])
used = list(want.values()) + list(eye.values()) + cam; dup = len(used) != len(set(used)); psram = [p for p in used if 26 <= p <= 37]; ok = not bad and set(net) == set(want) and not dup and not psram
print(f"{len(want)} board pins and {len(eye) + 8} camera pins checked:", "all match, none used twice, none on the memory chips" if ok else f"PROBLEM {bad} {set(net) ^ set(want)} duplicate={dup} psram={psram}"); sys.exit(not ok)
