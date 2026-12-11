#!/usr/bin/env python3
"""OpenCanopy v2: record from 3 x IMX219 cameras through a 4-port camera multiplexer on a Raspberry Pi.

The multiplexer can only run one camera at a time, so each round goes camera 1, then 2, then 3.
The IR "flash" boards on the cameras switch themselves on in the dark, so there is no code for them.

NOT TESTED ON REAL HARDWARE. The logic is tested with a fake camera (test_record_3cam.py).

    python3 record_3cam.py                  # keeps recording, one round after another
    OC_PIR_PIN=17 python3 record_3cam.py    # only records when a motion sensor on that GPIO fires
"""
import os, re, subprocess, time

OUT = os.environ.get("OC_DIR", "recordings")
SECONDS = int(os.environ.get("OC_SECONDS", "10"))       # clip length per camera
PAUSE = float(os.environ.get("OC_PAUSE", "0"))          # wait between rounds
MODE = os.environ.get("OC_MODE", "video")               # "video" or "photo"
PIR_PIN = os.environ.get("OC_PIR_PIN", "")              # empty = no motion sensor
MIN_FREE_MB = int(os.environ.get("OC_MIN_FREE_MB", "500"))

def run(argv, timeout):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout + r.stderr
    except (OSError, subprocess.TimeoutExpired) as e:
        return 255, str(e)

def find_cameras(text):
    """output of `rpicam-hello --list-cameras` -> {multiplexer port: camera number}"""
    found = {}
    for m in re.finditer(r"^\s*(\d+)\s*:\s*imx219\b.*?\((/[^)]*)\)", text, re.M):
        port = re.findall(r"i2c@(\d+)/imx219", m.group(2))
        if port:
            found[int(port[-1])] = int(m.group(1))
    return found

def command(camera, path, mode=MODE, seconds=SECONDS):
    if mode == "photo":
        return ["rpicam-still", "--camera", str(camera), "-n", "-t", "1200", "-o", path + ".jpg"]
    return ["rpicam-vid", "--camera", str(camera), "-n", "--mode", "1640:1232", "--width", "1440", "--height", "1080",
            "-t", str(seconds * 1000), "--codec", "h264", "-o", path + ".h264"]

def record_round(cameras, folder, runner=run, mode=MODE, seconds=SECONDS):
    """one clip or photo from every camera; a broken camera doesn't stop the others. Returns the ports that failed."""
    os.makedirs(folder, exist_ok=True)
    failed = []
    stamp = time.strftime("%Y%m%d_%H%M%S")
    for port, camera in sorted(cameras.items()):
        path = os.path.join(folder, "%s_cam%d" % (stamp, port + 1))
        code, text = runner(command(camera, path, mode, seconds), seconds + 30)
        if code:
            failed.append(port)
            print("camera %d failed: %s" % (port + 1, text.strip()[-200:]))
    return failed

def free_mb(folder):
    st = os.statvfs(folder)
    return st.f_bavail * st.f_frsize // (1024 * 1024)

def main():
    cameras = find_cameras(run(["rpicam-hello", "--list-cameras"], 20)[1])
    if not cameras:
        raise SystemExit("no cameras found: check the ribbons and /boot/firmware/config.txt")
    print("cameras on ports:", ", ".join(str(p + 1) for p in sorted(cameras)))
    sensor = None
    if PIR_PIN:
        from gpiozero import MotionSensor               # only exists on the Pi
        sensor = MotionSensor(int(PIR_PIN))
    os.makedirs(OUT, exist_ok=True)
    while free_mb(OUT) > MIN_FREE_MB:
        if sensor:
            sensor.wait_for_motion()
        record_round(cameras, OUT)
        time.sleep(PAUSE)
    print("stopping: the card is nearly full")

if __name__ == "__main__":
    main()
