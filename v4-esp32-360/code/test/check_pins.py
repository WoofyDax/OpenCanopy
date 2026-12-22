"""Compares src/pins.h with the net list exported from the carrier board generator."""
import json, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); h = open(os.path.join(R, "src/pins.h")).read(); m = json.load(open(os.path.join(R, "../pcb/carrier/pinmap.json")))
net = {n: g for j in m.values() for g, n in j if n and isinstance(g, int)}
arr = lambda k: [int(x) for x in re.search(k + r"\[\d\]\s*=\s*\{([^}]*)\}", h).group(1).split(",")]; one = lambda k: int(re.search(k + r" = (\d+)", h).group(1))
want = {**{f"PIR{i}": v for i, v in enumerate(arr("PIN_PIR"))}, **{f"CS{i}": v for i, v in enumerate(arr("PIN_CS"))}, **{f"IR_{'ABC'[i]}": v for i, v in enumerate(arr("PIN_LAMP"))}, "SCK_A": one("PIN_SCK_A"), "MOSI_A": one("PIN_MOSI_A"), "MISO_A": one("PIN_MISO_A"), "SCK_B": one("PIN_SCK_B"), "MOSI_B": one("PIN_MOSI_B"), "MISO_B": one("PIN_MISO_B"), "CAM_EN": one("PIN_CAM_EN"), "SD_CLK": one("PIN_SD_CLK"), "SD_CMD": one("PIN_SD_CMD"), "SD_D0": one("PIN_SD_D0"), "SCL": one("PIN_SCL"), "SDA": one("PIN_SDA")}
bad = [(k, v, net.get(k)) for k, v in want.items() if net.get(k) != v]; print(f"{len(want)} firmware pins compared with the board net list:", "all match" if not bad and len(want) == len(net) else f"MISMATCH {bad} {set(net) ^ set(want)}"); sys.exit(bool(bad) or len(want) != len(net))
