#!/usr/bin/env python3
"""OpenCanopy rev5 recorder: Raspberry Pi 4 B + Arducam 4-port camera multiplexer + 3 x IMX219-160 IR-CUT.

NEVER RUN ON HARDWARE. The sequencing logic is tested on a PC with a fake runner (test_record.py).

One event: raise ALIVE -> ask the trigger board which PIR sector fired -> decide day/night (camera Lux metadata) -> for each fired sector
take one 8 MP still and one video clip with THAT camera (the multiplexer can only stream one camera at a time) -> re-arm on further PIR
messages -> IR off -> "DONE" -> drop ALIVE -> power off.

Settings: environment variables OC_* (see Config). UART5 on GPIO12/13 (the multiplexer covers header pins 1-26, so everything uses pins 32-40).
"""
import json, os, re, select, subprocess, sys, time

class Config:
    def __init__(self, env=os.environ):
        g = env.get
        self.sd = g("OC_SD", "/media/sd")
        self.seconds = int(g("OC_SECONDS", "20"))
        self.max_clips = int(g("OC_MAX_CLIPS", "12"))
        self.tty = g("OC_TTY", "")                                  # empty = first of /dev/ttyAMA5, /dev/ttyAMA1
        self.gpio_alive = int(g("OC_GPIO_ALIVE", "16"))              # header pin 36
        self.gpio_shdn = int(g("OC_GPIO_SHDN", "26"))                # header pin 37
        self.gpio_ir = int(g("OC_GPIO_IR", "20"))                    # header pin 38
        self.gpio_ircut = int(g("OC_GPIO_IRCUT", "21"))              # header pin 40 -> IO pad of all three cameras
        self.ircut_night_level = int(g("OC_IRCUT_NIGHT", "1"))       # 1 = filter out (Waveshare wiki, via search summary): BENCH TEST IT
        self.dark_lux = float(g("OC_DARK_LUX", "10"))
        self.rotation = int(g("OC_ROTATE", "180"))                   # ribbon connector is on top
        self.video = (int(g("OC_VIDEO_W", "1440")), int(g("OC_VIDEO_H", "1080")), int(g("OC_FPS", "30")))
        self.sensor_mode = g("OC_SENSOR_MODE", "1640:1232")          # full field of view; the 1920x1080 sensor mode is a CROP
        self.sector_port = [int(x) for x in g("OC_SECTOR_PORT", "0,1,2").split(",")]   # PIR sector -> multiplexer port
        self.noir_tuning = g("OC_NOIR_TUNING", "/usr/share/libcamera/ipa/rpi/vc4/imx219_noir.json")
        self.poweroff = g("OC_POWEROFF", "1") == "1"

class Hw:
    """Everything that touches the Pi. Replaced by a fake in the tests."""
    def __init__(self, cfg):
        import termios, tty
        path = cfg.tty or next((p for p in ("/dev/ttyAMA5", "/dev/ttyAMA1") if os.path.exists(p)), None)
        if not path:
            raise RuntimeError("no UART5 device: is dtoverlay=uart5 in config.txt?")
        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY)
        tty.setraw(self.fd)
        a = termios.tcgetattr(self.fd); a[4] = a[5] = termios.B115200; termios.tcsetattr(self.fd, termios.TCSANOW, a)
        self.buf = b""
    def gpio_out(self, n, level):
        subprocess.run(["pinctrl", "set", str(n), "op", "dh" if level else "dl"], check=False)
    def gpio_in(self, n):
        r = subprocess.run(["pinctrl", "get", str(n)], capture_output=True, text=True)
        return "| hi" in r.stdout
    def write(self, line):
        os.write(self.fd, (line + "\n").encode())
    def read_lines(self, timeout):
        end = time.monotonic() + timeout; out = []
        while True:
            r, _, _ = select.select([self.fd], [], [], max(0.0, end - time.monotonic()))
            if r:
                self.buf += os.read(self.fd, 256)
                while b"\n" in self.buf:
                    ln, self.buf = self.buf.split(b"\n", 1); out.append(ln.decode(errors="replace").strip())
            if out or time.monotonic() >= end:
                return out
    def run(self, argv, timeout):
        try:
            r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
            return r.returncode, r.stdout + r.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            return 255, str(e)
    def sync(self):
        os.sync()
    def poweroff(self):
        subprocess.run(["systemctl", "poweroff"], check=False)

def parse_cameras(text):
    """`rpicam-hello --list-cameras` output -> {multiplexer port: libcamera index}. Libcamera's numbering is not guaranteed,
    so the port is taken from the device path (.../i2c@70/i2c@N/imx219@10)."""
    found = {}
    for m in re.finditer(r"^\s*(\d+)\s*:\s*imx219\b.*?\((/[^)]*)\)", text, re.M):
        port = re.findall(r"i2c@(\d+)/imx219", m.group(2))
        if port:
            found[int(port[-1])] = int(m.group(1))
    return found

def parse_mask(line):
    m = re.match(r"EVT PIR (\d+)", line)
    return int(m.group(1)) & 7 if m else 0

def sectors(mask):
    return [i for i in range(3) if mask & (1 << i)]

def still_cmd(cfg, cam, jpg, meta, night):
    c = ["rpicam-still", "--camera", str(cam), "-n", "-t", "1200", "--width", "3280", "--height", "2464", "--rotation", str(cfg.rotation),
         "--metadata", meta, "--metadata-format", "json", "-o", jpg]
    return c + (["--tuning-file", cfg.noir_tuning, "--saturation", "0"] if night else [])

def video_cmd(cfg, cam, out, night):
    w, h, fps = cfg.video
    c = ["rpicam-vid", "--camera", str(cam), "-n", "--mode", cfg.sensor_mode, "--width", str(w), "--height", str(h), "--framerate", str(fps),
         "--rotation", str(cfg.rotation), "-t", str(cfg.seconds * 1000), "--codec", "h264", "-o", out]
    return c + (["--tuning-file", cfg.noir_tuning, "--saturation", "0"] if night else [])

def read_lux(path):
    try:
        with open(path) as f:
            return float(json.load(f)["Lux"])
    except (OSError, ValueError, KeyError, TypeError):
        return None

def set_night(cfg, hw, night):
    hw.gpio_out(cfg.gpio_ircut, cfg.ircut_night_level if night else 1 - cfg.ircut_night_level)
    hw.gpio_out(cfg.gpio_ir, 1 if night else 0)

def run_event(cfg, hw, event_dir):
    os.makedirs(event_dir, exist_ok=True)
    log = {"clips": [], "errors": []}
    set_night(cfg, hw, False)
    hw.gpio_out(cfg.gpio_alive, 1)
    hw.write("ALIVE")
    try:
        mask = 0; end = time.monotonic() + 10
        while not mask and time.monotonic() < end:
            for ln in hw.read_lines(1.0):
                mask |= parse_mask(ln)
        if not mask:
            mask = 7; log["errors"].append("no PIR message from the trigger board: recording all sectors")
        rc, out = hw.run(["rpicam-hello", "--list-cameras"], 20)
        cams = parse_cameras(out)
        if not cams:
            log["errors"].append("no IMX219 found: " + out.strip()[-300:]); return log
        queue = sectors(mask)
        # day/night from the first sector's camera, measured with the IR belt off and the filter in
        night = False
        first = cams.get(cfg.sector_port[queue[0]], next(iter(cams.values())))
        meta = os.path.join(event_dir, "lightcheck.json")
        hw.run(still_cmd(cfg, first, os.path.join(event_dir, "lightcheck.jpg"), meta, False), 30)
        lux = read_lux(meta); log["lux"] = lux
        if lux is None:
            log["errors"].append("no Lux in camera metadata: assuming day")
        elif lux < cfg.dark_lux:
            night = True
        log["night"] = night
        set_night(cfg, hw, night)
        n = 0
        while queue and n < cfg.max_clips:
            s = queue.pop(0); port = cfg.sector_port[s]
            if port not in cams:
                log["errors"].append("sector %d: no camera on multiplexer port %d" % (s, port)); continue
            base = os.path.join(event_dir, "%02d_sector%d" % (n, s))
            rc1, o1 = hw.run(still_cmd(cfg, cams[port], base + ".jpg", base + ".json", night), 30)
            rc2, o2 = hw.run(video_cmd(cfg, cams[port], base + ".h264", night), cfg.seconds + 30)
            for what, rc, o in (("still", rc1, o1), ("video", rc2, o2)):
                if rc:
                    log["errors"].append("sector %d %s failed (%d): %s" % (s, what, rc, o.strip()[-200:]))
            log["clips"].append({"sector": s, "port": port, "camera": cams[port], "still_ok": rc1 == 0, "video_ok": rc2 == 0})
            n += 1; hw.sync()
            stop = False
            for ln in hw.read_lines(0.2):
                if ln == "SHDN":
                    stop = True
                for t in sectors(parse_mask(ln)):
                    if t not in queue:
                        queue.append(t)
            if stop or hw.gpio_in(cfg.gpio_shdn):
                log["errors"].append("trigger board asked for shutdown with %d sectors still queued" % len(queue)); break
        return log
    finally:
        set_night(cfg, hw, False)
        with open(os.path.join(event_dir, "event.json"), "w") as f:
            json.dump(log, f, indent=1)
        hw.sync()
        hw.write("DONE")

def main():
    cfg = Config(); hw = Hw(cfg)
    try:
        run_event(cfg, hw, os.path.join(cfg.sd, "events", time.strftime("%Y%m%d_%H%M%S")))
    finally:
        if cfg.poweroff:
            time.sleep(1.0)
            hw.gpio_out(cfg.gpio_alive, 0)        # the trigger board waits a further 15 s before cutting 5 V
            hw.poweroff()

if __name__ == "__main__":
    main()
