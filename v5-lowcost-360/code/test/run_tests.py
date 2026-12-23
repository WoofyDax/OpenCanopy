"""Build and run the PC tests (needs: pip install ziglang opencv-python numpy).   python test/run_tests.py"""
import os, subprocess, sys
import cv2, numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); os.chdir(R); os.makedirs("test/out", exist_ok=True)
for i in range(1, 9):
    im = np.full((720, 1280, 3), 40, np.uint8); cv2.circle(im, (150 * i, 360), 90, (60, 200, 90), -1); cv2.putText(im, f"frame {i}", (60, 120), 0, 3, (255, 255, 255), 6); cv2.imwrite(f"test/out/f{i}.jpg", im, [1, 85])
exe = "test/out/test_core" + (".exe" if os.name == "nt" else "")
subprocess.run([sys.executable, "-m", "ziglang", "c++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Ilib/core", "test/test_core.cpp", "lib/core/oc_core.cpp", "lib/core/oc_link.cpp", "-o", exe], check=True)
rc = subprocess.run([os.path.abspath(exe), "test/out/sim.csv", "test/out"]).returncode
c = cv2.VideoCapture("test/out/out.avi"); n = 0
while c.read()[0]: n += 1
ok = c.isOpened() and n == 8 and (c.get(3), c.get(4)) == (1280, 720); print("video file opens in OpenCV and all 8 frames decode:", ok); sys.exit(rc or not ok)
