#!/usr/bin/env python3
"""PIR -> Ricoh Theta trigger for OpenCanopy v1 / v2.

3 PIR sensors on the Pi GPIO; when any of them fires, ask the Theta (over its own wifi) to take a photo
or record a short clip. Uses the Theta web API (Open Spherical Control) so there are no extra Theta libraries.

NOT TESTED ON A REAL THETA YET. The logic is tested with a fake camera (test_pir_theta.py).

Setup: turn the Theta's wifi on, connect the Pi to it (the network is named like THETAxxxxxxxx.OSC,
default password is the digits in the name), then:   python3 pir_theta.py
"""
import json, os, queue, time, urllib.request

THETA = os.environ.get("THETA_URL", "http://192.168.1.1")
PINS = {17: "PIR1", 27: "PIR2", 22: "PIR3"}          # BCM numbers = header pins 11, 13, 15
MODE = os.environ.get("OC_MODE", "video")            # "video" or "photo"
CLIP_SECONDS = int(os.environ.get("OC_SECONDS", "20"))
COOLDOWN = float(os.environ.get("OC_COOLDOWN", "5"))
LOG = os.environ.get("OC_LOG", "events.csv")

def osc(name, parameters=None, base=THETA):
    body = {"name": name}
    if parameters:
        body["parameters"] = parameters
    req = urllib.request.Request(base + "/osc/commands/execute", json.dumps(body).encode(),
                                 {"Content-Type": "application/json;charset=utf-8", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)

def capture(send=osc, mode=MODE, seconds=CLIP_SECONDS, sleep=time.sleep):
    if mode == "photo":
        send("camera.setOptions", {"options": {"captureMode": "image"}})
        send("camera.takePicture")
        return
    send("camera.setOptions", {"options": {"captureMode": "video"}})
    send("camera.startCapture")
    try:
        sleep(seconds)
    finally:                                         # never leave it recording
        send("camera.stopCapture")

def log(sensor, result, path=LOG):
    with open(path, "a") as f:
        f.write("%s,%s,%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), sensor, result))

def main():
    from gpiozero import MotionSensor                # only exists on the Pi
    events = queue.Queue()
    sensors = []
    for pin, name in PINS.items():
        s = MotionSensor(pin)
        s.when_motion = lambda n=name: events.put(n)
        sensors.append(s)
    print("warming up the PIRs (60 s)...")
    time.sleep(60)
    while not events.empty():
        events.get()
    print("armed")
    while True:
        who = events.get()
        print("motion on", who)
        try:
            capture()
            log(who, "ok")
        except Exception as e:                       # wifi drops, camera asleep, etc: keep running
            print("capture failed:", e)
            log(who, "failed: %s" % e)
        time.sleep(COOLDOWN)
        while not events.empty():                    # ignore triggers that happened while recording
            events.get()

if __name__ == "__main__":
    main()
