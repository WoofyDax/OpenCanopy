"""Build and run the PC tests (needs: pip install ziglang opencv-python numpy).   python test/run_tests.py"""
import os, re, subprocess, sys
import cv2, numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); os.chdir(R); os.makedirs("test/out", exist_ok=True)
for i in range(1, 9):
    im = np.full((720, 1280, 3), 40, np.uint8); cv2.circle(im, (150 * i, 360), 90, (60, 200, 90), -1); cv2.putText(im, f"frame {i}", (60, 120), 0, 3, (255, 255, 255), 6); cv2.imwrite(f"test/out/f{i}.jpg", im, [1, 85])
arrow = np.zeros((120, 160, 3), np.uint8); arrow[:, 80:] = (0, 0, 255); arrow[:60, :80] = (255, 0, 0); cv2.imwrite("test/out/arrow.jpg", arrow, [1, 95])      # right half red, top left quarter blue
fz = "test/out/fuzz" + (".exe" if os.name == "nt" else ""); subprocess.run([sys.executable, "-m", "ziglang", "c++", "-std=c++17", "-O1", "-fsanitize=undefined", "-fno-sanitize-recover=all", "-Ilib/core", "test/fuzz.cpp", "lib/core/oc_core.cpp", "lib/core/oc_link.cpp", "-o", fz], check=True); junk = subprocess.Popen([os.path.abspath(fz)])      # runs beside the other tests: damaged packets, nonsense settings, extreme pictures must neither crash nor leave the allowed range
exe = "test/out/test_core" + (".exe" if os.name == "nt" else "")
subprocess.run([sys.executable, "-m", "ziglang", "c++", "-std=c++17", "-O3", "-Wall", "-Wextra", "-Ilib/core", "test/test_core.cpp", "lib/core/oc_core.cpp", "lib/core/oc_link.cpp", "-o", exe], check=True)
run = subprocess.run([os.path.abspath(exe), "test/out/sim.csv", "test/out"] + sys.argv[1:], capture_output=True, text=True); print(run.stdout, end=""); rc = run.returncode; open("test/out/result.txt", "w").write("{:,} of {:,}".format(*(lambda a, b: (a, a + b))(*map(int, re.search(r"(\d+) checks passed, (\d+) failed", run.stdout).groups()))))
rc |= junk.wait()
c = cv2.VideoCapture("test/out/out.avi"); n = 0
while c.read()[0]: n += 1
ok = c.isOpened() and n == 8 and (c.get(3), c.get(4)) == (1280, 720); print("video file opens in OpenCV and all 8 frames decode:", ok); 
from PIL import Image, ImageOps
up = lambda n: np.asarray(ImageOps.exif_transpose(Image.open(f"test/out/arrow_{n}.jpg")).convert("RGB")).astype(int); red = lambda a: a[..., 0].mean() - a[..., 2].mean()
right = lambda a: red(a[:, a.shape[1]//2:]) > 100; top = lambda a: red(a[:a.shape[0]//2]) > 100; bottom = lambda a: red(a[a.shape[0]//2:]) > 100; left = lambda a: red(a[:, :a.shape[1]//2]) > 100
turn = right(up(1)) and left(up(3)) and bottom(up(6)) and top(up(8)) and up(8).shape[:2] == (160, 120); print("photos of the cameras on edge open the right way up in an ordinary viewer:", turn); sys.exit(rc or not (ok and turn))
