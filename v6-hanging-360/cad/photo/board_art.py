"""Draws the printed faces of the circuit boards (solder mask, copper, pads, white print) for the photo-like renderings.   python board_art.py OUT_FOLDER
Drawn from the sellers' photos: positions are real, the hidden copper tracks are only plausible.  Two pictures per face: NAME.png (colour) and NAME_m.png (red = bare metal, green = roughness, blue = height)."""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); PX = 48
FONT = next(p for p in (r"C:\Windows\Fonts\bahnschrift.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf") if os.path.exists(p))
class Face:
    def __init__(s, w, h, mask, track, rough=.30):                                   # mm, x to the right, y up, origin in the middle
        s.w, s.h = w, h; q = (round(w*PX), round(h*PX)); s.track = track; s.c = Image.new("RGB", q, mask); s.m = Image.new("RGB", q, (0, round(255*rough), 110)); s.dc, s.dm = ImageDraw.Draw(s.c), ImageDraw.Draw(s.m); s.rough = round(255*rough); s.mask = mask
    def p(s, x, y): return ((x + s.w/2)*PX, (s.h/2 - y)*PX)
    def tr(s, pts, w=.2):
        P = [s.p(*q) for q in pts]; k = max(1, round(w*PX))
        for d, f in ((s.dc, s.track), (s.dm, (0, s.rough + 6, 165))):
            d.line(P, f, k, "curve"); [d.ellipse((a - k/2, b - k/2, a + k/2, b + k/2), f) for a, b in P]
    def metal(s, box, col=(196, 196, 190), r=0., rough=.26, h=200):
        (a, b), (c, d) = s.p(box[0], box[3]), s.p(box[2], box[1])
        for dr, f in ((s.dc, col), (s.dm, (255, round(255*rough), h))): dr.rounded_rectangle((a, b, c, d), r*PX, f)
    def pad(s, x, y, w, h, **k): s.metal((x - w/2, y - h/2, x + w/2, y + h/2), **k)
    def ring(s, x, y, ro, ri, col=(200, 200, 194)):
        a, b = s.p(x, y)
        for dr, f, g in ((s.dc, col, (3, 3, 3)), (s.dm, (255, 60, 215), (0, 230, 0))): dr.ellipse((a - ro*PX, b - ro*PX, a + ro*PX, b + ro*PX), f); ri and dr.ellipse((a - ri*PX, b - ri*PX, a + ri*PX, b + ri*PX), g)
    def via(s, x, y):
        a, b = s.p(x, y); r = .28*PX; [d.ellipse((a - r, b - r, a + r, b + r), f) for d, f in ((s.dc, s.track), (s.dm, (0, s.rough, 170)))]; r = .13*PX; [d.ellipse((a - r, b - r, a + r, b + r), f) for d, f in ((s.dc, (6, 6, 6)), (s.dm, (0, 200, 20)))]
    def silk(s, pts, w=.15, col=(226, 227, 222)): P = [s.p(*q) for q in pts]; s.dc.line(P, col, max(1, round(w*PX))); s.dm.line(P, (0, 165, 180), max(1, round(w*PX)))
    def text(s, x, y, t, size=1.1, rot=0, col=(228, 229, 224), metal=0):
        f = ImageFont.truetype(FONT, round(size*PX*1.32)); a, b, c, d = f.getbbox(t); im = Image.new("L", (c - a + 8, d - b + 8)); ImageDraw.Draw(im).text((4 - a, 4 - b), t, 255, font=f); im = im.rotate(rot, expand=True, resample=Image.BICUBIC); u, v = s.p(x, y); q = (round(u - im.width/2), round(v - im.height/2)); s.c.paste(Image.new("RGB", im.size, col), q, im); s.m.paste(Image.new("RGB", im.size, (metal, 165, 180)), q, im)
    def save(s, n): s.c.save(os.path.join(OUT, n + ".png")); s.m.filter(ImageFilter.GaussianBlur(.8)).save(os.path.join(OUT, n + "_m.png"))
R = random.Random(7)
def bus(f, a, b, n=8, pitch=.42, w=.17):                                             # a group of parallel tracks with 45 degree corners from a to b
    (x0, y0), (x1, y1) = a, b
    for i in range(n):
        o = (i - n/2)*pitch; dx, dy = x1 - x0, y1 - y0; k = min(abs(dx), abs(dy)); sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0); mid = (x0 + o, y1 - sy*k) if abs(dy) > abs(dx) else (x1 - sx*k, y0 + o); f.tr([(x0 + o, y0) if abs(dy) > abs(dx) else (x0, y0 + o), mid, (x1, y1 + (o if abs(dx) > .1 else 0))], w)
def vias(f, n, x0, x1, y0, y1): [f.via(R.uniform(x0, x1), R.uniform(y0, y1)) for _ in range(n)]
BLK, BLKT = (13, 14, 16), (27, 29, 32); L, W = 50.5, 28.0; Y = lambda d: L/2 - d                                 # d = mm below the aerial-side edge
LEFT = "3V3 EN 4 5 6 7 15 16 17 18 8 3 46 9 10 11 12 13 14 5V".split(); RIGHT = "TX RX 1 2 42 41 40 39 38 37 36 35 0 45 48 47 21 20 19 GND".split()
def esp_front():
    f = Face(W, L, BLK, BLKT)
    for i in range(20):
        y = Y(1.12 + 2.54*i)
        for sg in (-1, 1): e = sg*(9.4 - .3*(i % 3)); f.tr([(sg*12.7, y), (sg*11.0, y), (e, y + (1.2 if i > 8 else -.4)), (e, y + (2.6 if i > 8 else -1.0))], .22)
    for sg in (-1, 1): bus(f, (sg*4.2, Y(30.8)), (sg*8.4, Y(19.6)), 9, .5); bus(f, (sg*2.0, Y(33)), (sg*6.5, Y(41.4)), 6, .5)
    bus(f, (0, Y(19.5)), (0, Y(25)), 14, .5); vias(f, 60, -10, 10, Y(43), Y(19.5))
    for i in range(20):
        y = Y(1.12 + 2.54*i); f.ring(-12.7, y, .92, .52); f.ring(12.7, y, .92, .52); f.text(-10.9, y, LEFT[i], .95, 90); f.text(10.9, y, RIGHT[i], .95, 90)
    for i in range(14): y = Y(1.9 + 1.27*i); f.pad(-8.75, y, 1.5, .9); f.pad(8.75, y, 1.5, .9)
    for i in range(12): f.pad(-6.985 + 1.27*i, Y(19.0), .9, 1.5)
    for i in range(24): f.pad(-5.75 + .5*i, Y(30.6), .3, 1.3)
    for sg in (-1, 1): f.pad(sg*7.6, Y(26.1), 1.8, 2.2); f.silk([(sg*8.6, Y(24)), (sg*8.6, Y(31.4)), (sg*6.4, Y(31.4))])
    f.text(-4.6, Y(32.9), "ESP32-S3", 1.35); f.text(4.9, Y(32.9), "WROOM", 1.35)
    for x, t in ((-9.0, "EN/RST"), (9.0, "BOOT")):
        f.silk([(x - 1.9, Y(33.9)), (x + 1.9, Y(33.9)), (x + 1.9, Y(39.2)), (x - 1.9, Y(39.2)), (x - 1.9, Y(33.9))]); f.text(x + (2.7 if x < 0 else -2.7), Y(36.5), t, .9, 90)
        for a in (-1, 1):
            for b in (-1, 1): f.pad(x + a*1.05, Y(36.5) + b*2.05, 1.0, .8)
    for x, t in ((-3.6, "ON"), (-1.9, "TX"), (-.2, "RX"), (1.5, "IO2")): f.pad(x, Y(35.6), .85, .7); f.pad(x, Y(37.3), .85, .7); f.text(x, Y(39.0), t, .8, 90)
    f.text(3.8, Y(39.0), "48", .8, 90); [f.pad(3.8 + a*.75, Y(36.5) + b*.75, .7, .6) for a in (-1, 1) for b in (-1, 1)]
    for x in (-5.8, 5.8): [f.pad(x - 3.2 + .5*i, Y(41.4), .32, 1.2) for i in range(14)]; [f.pad(x + a*4.35, Y(d), 1.1, 2.0, r=.5) for a in (-1, 1) for d in (42.6, 46.9)]
    f.save("esp_front")
def esp_back():                                                                      # seen from behind, x to the right
    f = Face(W, L, BLK, BLKT); vias(f, 70, -10, 10, Y(49), Y(17)); bus(f, (0, Y(17.4)), (-6, Y(30)), 7, .5); bus(f, (4, Y(18)), (7, Y(29)), 6, .55); bus(f, (-3, Y(39)), (-8.5, Y(47.5)), 5, .5); bus(f, (-9.5, Y(20)), (-9.5, Y(40)), 3, .5)
    for i in range(20): y = Y(1.12 + 2.54*i); f.tr([(-12.7, y), (-10.6, y), (-9.9, y - .7)], .22); f.tr([(12.7, y), (10.6, y), (9.9, y - .7)], .22); f.ring(-12.7, y, .92, .52); f.ring(12.7, y, .92, .52)
    for s in (-1, 1): f.silk([(s*11.4, Y(.4)), (s*11.4, Y(L - .4))], .16)
    for i in range(8): f.pad(-4.4 + 1.1*i, Y(17.2), .7, 1.4)
    f.text(-8.7, Y(28.5), "ESP32S3-CAM  N16R8", 1.15, 90); f.text(5.5, Y(21.0), "= : Camera", 1.0); f.text(5.6, Y(22.8), "~ : SD Card", 1.0); f.text(5.4, Y(24.6), "* : PSRAM", 1.0); f.text(-5.6, Y(49.2), "USB-UART", 1.15); f.text(5.0, Y(49.2), "USB-OTG", 1.15)
    for x in (-5.8, 5.8):
        for a in (-1, 1):
            for d in (42.6, 46.9):
                f.metal((x + a*4.35 - .5, Y(d) - 1.0, x + a*4.35 + .5, Y(d) + 1.0), r=.5); f.metal((x + a*4.35 - .22, Y(d) - .62, x + a*4.35 + .22, Y(d) + .62), (150, 146, 128), .2, .5, 120)
    f.save("esp_back")
def can():                                                                           # laser marking of the radio module's cover, 15.8 x 17.6
    f = Face(15.8, 17.6, (186, 184, 174), (0, 0, 0)); f.dm.rectangle((0, 0, 9999, 9999), (255, 95, 128)); g = (104, 100, 88); t = lambda x, y, s, z: f.text(x, y, s, z, 0, g, 160)
    t(0, 6.6, "ESP32-S3-WROOM-1", 1.18); t(-5.2, 3.7, "CE", 1.9); t(-2.4, 1.3, "FCC ID:2AC7Z-ESPS3WROOM1", .58); t(-2.75, .2, "IC:21098-ESPS3WROOM1", .58); t(-3.2, -.9, "CMIIT ID:2022DP2892", .58); t(-.6, -6.8, "N16R8", 1.35); a, b = f.p(-6.6, -6.8); f.dc.ellipse((a - 18, b - 18, a + 18, b + 18), g)
    for i in range(21):
        for j in range(21):
            fin = any(max(abs(i - u), abs(j - v)) in (0, 1, 3) for u, v in ((3, 3), (3, 17), (17, 3))); near = any(max(abs(i - u), abs(j - v)) <= 4 for u, v in ((3, 3), (3, 17), (17, 3)))
            if fin or not near and R.random() < .5: a, b = f.p(2.6 + .2*i, -1.6 - .2*j); q = .2*PX; f.dc.rectangle((a, b, a + q, b + q), g)
    f.save("can")
def lamp(front):                                                                     # infrared lamp board: the horns are to the right in front view
    f = Face(29.4, 21.6, (10, 11, 12), (24, 26, 28), .22); s = 1 if front else -1; ox = -4.0                              # the LED sits 4 mm left of the middle of the board
    G = (206, 164, 92)
    for v in (-1, 1): a = sorted((s*(ox + 12.2), s*(ox + 18.4))); f.metal((a[0], min(v*4.3, v*10.6), a[1], max(v*4.3, v*10.6)), G, .2, .3); f.ring(s*(ox + 15.6), v*7.6, 1.25, 1.1, G)
    if front:
        f.ring(ox, 0, 9.6, 0, (212, 213, 208)); f.ring(ox, 0, 9.35, 0, (10, 11, 12)); a, b = f.p(ox, 0); q = 9.35*PX; f.dm.ellipse((a - q, b - q, a + q, b + q), (0, 60, 110)); [f.pad(ox + v*5.0, 0, 2.6, 2.4) for v in (-1, 1)]
        for x, y in ((8.6, 6.8), (8.6, -2.6), (6.6, -5.0)): [f.pad(ox + x + a*.95, y + 1.2, .7, .9) for a in (-1, 0, 1)]; [f.pad(ox + x + a*.95, y - 1.2, .7, .9) for a in (-1, 1)]
        f.metal((ox + 2.2, 8.6, ox + 6.4, 10.7), G, .6, .3); f.pad(ox + 8.2, 0.2, .8, .9); f.pad(ox + 9.8, 0.2, .8, .9); f.pad(ox + 5.0, -8.8, 3.6, 2.6); f.pad(ox + 8.4, -9.4, .9, .8); f.pad(ox + 8.4, -7.8, .9, .8); f.ring(ox + 7.6, 5.2, .8, .4); f.ring(ox + 7.6, 9.0, .8, .4)
    else: f.ring(-ox, 0, 4.2, 0, G); [f.ring(-ox + 3.6*math.cos(k*.785), 3.6*math.sin(k*.785), .16, .15) for k in range(8)]; f.text(-ox - 10.8, 7.6, "+", 2.2); f.text(-ox - 10.8, -7.6, "-", 2.2); vias(f, 12, -ox - 11, -ox - 6, -8, 8); f.tr([(-ox - 7, 6), (-ox - 9, 3), (-ox - 9, -6)], .3)
    f.save("lamp_front" if front else "lamp_back")
BLU, BLUT = (12, 48, 128), (22, 66, 156)
def rtc(): f = Face(14, 13.5, BLU, BLUT); vias(f, 14, -6, 6, -3, 6); [f.pad(-4.445 + 1.27*i, 4.65, .6, 1.9) for i in range(8)]; [f.pad(-4.445 + 1.27*i, -4.65, .6, 1.9) for i in range(8)]; [f.ring(-5.08 + 2.54*i, -5.3, .85, .5, (212, 172, 100)) for i in range(5)]; f.text(0, 6.1, "+ D C NC -", .9); f.save("rtc")
def tilt():
    f = Face(20.5, 15, BLU, BLUT); vias(f, 26, -9, 9, -6, 3); bus(f, (0, 0), (-7, 5), 5, .5); bus(f, (0, 0), (7, 5), 5, .5)
    for i, t in enumerate("GND VCC CS INT1 INT2 SDO SDA SCL".split()): x = -8.89 + 2.54*i; f.ring(x, 6.0, .9, .5, (212, 172, 100)); f.text(x, 3.6, t, .85, 90)
    for v in (-1, 1): f.ring(v*8.2, -5.4, 1.9, 1.5, (212, 172, 100))
    f.text(0, -6.2, "GY-291", 1.2); [f.pad(-2.0 + .8*i, y, .5, .8) for i in range(6) for y in (-3.0, .1)]; [f.pad(x + d, -3.0, .7, .8) for x in (-5.2, 5.2) for d in (-.8, .8)]; f.save("tilt")
def sd():
    f = Face(22.8, 25.4, (10, 62, 140), (20, 82, 168)); vias(f, 24, -10, 10, -9, 11); bus(f, (0, -2), (0, -9), 7, 2.54, .25)
    for i, t in enumerate("3V GND CLK SO SI CS D1 D2".split()): x = -8.89 + 2.54*i; f.ring(x, -11.0, .95, .5, (212, 172, 100)); f.text(x, -8.6, t, .95, 90)
    for v in (-1, 1): f.ring(v*8.9, 10.2, 1.9, 1.25, (212, 172, 100))
    f.save("sd")
def buck():
    f = Face(10.2, 16.5, (10, 62, 140), (20, 82, 168)); vias(f, 12, -4, 4, -4, 4); f.ring(-2.9, 6.1, 1.9, 1.25, (212, 172, 100)); [f.pad(1.2 + d, -1.2, 1.0, 3.2) for d in (-1.7, 1.7)]
    for i, t in enumerate("GND 3V Vin EN".split()): f.ring(-3.81 + 2.54*i, -6.9, .9, .5, (212, 172, 100)); f.text(-3.81 + 2.54*i, -4.6, t, .85, 90)
    f.save("buck")
def bank():                                                                          # printed side of the power bank, 61 x 91.4: plain text, no brand
    f = Face(61, 91.4, (22, 23, 25), (22, 23, 25), .50); f.dm.rectangle((0, 0, 9999, 9999), (0, 128, 128)); c = (150, 152, 152); f.text(0, 24, "5000 mAh", 5.6, 0, c); [f.text(0, 14 - 2.6*i, t, 1.35, 0, c) for i, t in enumerate(("POWER BANK   3.7 V / 18.5 Wh", "INPUT  5 V  2 A", "OUTPUT  5 V  2.4 A"))]; f.text(0, -36, "Do not open, crush, heat above 60 C or put in fire.", 1.0, 0, c); f.save("bank")
def flex():                                                                          # 6 mm wide camera cable, 60 mm long
    f = Face(6, 60, (168, 96, 14), (112, 62, 10), .22)
    for i in range(16): x = -2.55 + .34*i; f.dc.line([f.p(x, 30), f.p(x, -30)], (206, 132, 30), round(.17*PX)); f.dm.line([f.p(x, 30), f.p(x, -30)], (90, 60, 170), round(.17*PX))
    f.text(0, 6, "OV5640-75MM", 2.0, 90, (232, 224, 200)); f.save("flex")
esp_front(); esp_back(); can(); lamp(True); lamp(False); rtc(); tilt(); sd(); buck(); bank(); flex(); print("drawn", len(os.listdir(OUT)))
