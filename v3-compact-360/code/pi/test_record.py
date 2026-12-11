"""PC test of the rev5 recorder logic with a fake Pi (no hardware involved)."""
import json, os, tempfile, unittest
import opencanopy_record as oc

LIST = """Available cameras
-----------------
0 : imx219 [3280x2464 10-bit RGGB] (/base/soc/i2c0mux/i2c@1/i2c@70/i2c@2/imx219@10)
    Modes: 'SRGGB10_CSI2P' : 640x480 [206.65 fps]
1 : imx219 [3280x2464 10-bit RGGB] (/base/soc/i2c0mux/i2c@1/i2c@70/i2c@0/imx219@10)
2 : imx219 [3280x2464 10-bit RGGB] (/base/soc/i2c0mux/i2c@1/i2c@70/i2c@1/imx219@10)
"""

class Fake:
    def __init__(self, script, lux=500.0, camlist=LIST):
        self.script = list(script); self.lux = lux; self.camlist = camlist
        self.gpio = {}; self.sent = []; self.cmds = []; self.history = []
    def gpio_out(self, n, v): self.gpio[n] = v; self.history.append((n, v))
    def gpio_in(self, n): return False
    def write(self, s): self.sent.append(s)
    def read_lines(self, t): return self.script.pop(0) if self.script else []
    def sync(self): pass
    def run(self, argv, timeout):
        self.cmds.append(argv)
        if argv[0] == "rpicam-hello": return 0, self.camlist
        if "--metadata" in argv:
            with open(argv[argv.index("--metadata") + 1], "w") as f: json.dump({"Lux": self.lux}, f)
        return 0, ""

def videos(hw): return [c for c in hw.cmds if c[0] == "rpicam-vid"]
def cam_of(c): return int(c[c.index("--camera") + 1])

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.cfg = oc.Config({"OC_SECONDS": "5"})
    def test_port_mapping_ignores_libcamera_numbering(self):
        self.assertEqual(oc.parse_cameras(LIST), {2: 0, 0: 1, 1: 2})
    def test_only_the_fired_sector_is_recorded(self):
        hw = Fake([["EVT PIR 2"]]); log = oc.run_event(self.cfg, hw, self.d)
        self.assertEqual([c["sector"] for c in log["clips"]], [1])
        self.assertEqual(cam_of(videos(hw)[0]), 2)                # sector 1 -> port 1 -> libcamera 2
        self.assertEqual(hw.sent, ["ALIVE", "DONE"]); self.assertFalse(log["night"]); self.assertEqual(hw.gpio[20], 0)
    def test_retrigger_queues_another_sector(self):
        hw = Fake([["EVT PIR 1"], ["EVT PIR 4"]]); log = oc.run_event(self.cfg, hw, self.d)
        self.assertEqual([c["sector"] for c in log["clips"]], [0, 2])
    def test_night_switches_ir_and_filter_then_restores(self):
        hw = Fake([["EVT PIR 1"]], lux=0.5); log = oc.run_event(self.cfg, hw, self.d)
        self.assertTrue(log["night"]); self.assertIn((20, 1), hw.history); self.assertIn((21, 1), hw.history)
        self.assertIn("--tuning-file", videos(hw)[0]); self.assertEqual((hw.gpio[20], hw.gpio[21]), (0, 0))
    def test_full_field_of_view_sensor_mode(self):
        hw = Fake([["EVT PIR 1"]]); oc.run_event(self.cfg, hw, self.d)
        v = videos(hw)[0]; self.assertEqual(v[v.index("--mode") + 1], "1640:1232")
    def test_no_message_records_all_three(self):
        self.cfg = oc.Config({"OC_SECONDS": "5"}); hw = Fake([])
        real = oc.time.monotonic; t = [0.0]
        def tick(): t[0] += 3.0; return t[0]
        oc.time.monotonic = tick
        try: log = oc.run_event(self.cfg, hw, self.d)
        finally: oc.time.monotonic = real
        self.assertEqual([c["sector"] for c in log["clips"]], [0, 1, 2])
    def test_no_camera_still_says_done_and_ir_off(self):
        hw = Fake([["EVT PIR 1"]], camlist="No cameras available!"); log = oc.run_event(self.cfg, hw, self.d)
        self.assertEqual(log["clips"], []); self.assertEqual(hw.sent[-1], "DONE"); self.assertEqual(hw.gpio[20], 0)
    def test_shutdown_request_stops(self):
        hw = Fake([["EVT PIR 7"], ["SHDN"]]); log = oc.run_event(self.cfg, hw, self.d)
        self.assertEqual(len(log["clips"]), 1)

if __name__ == "__main__":
    unittest.main()
