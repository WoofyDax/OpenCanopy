"""What the project money buys: two cameras, one comparison trap, tests and shipping.  Used by the booklet and by the THINK proposal."""
import csv, os
P = list(csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "parts_list.csv"), encoding="utf-8")))
def _b(key): return next(x for x in P if key in x["Part"])
def _r(name, key, n): x = _b(key); return (name, n, float(x["Unit USD"]), x["Link"])
BUDGET = [
_r("ESP32-S3 camera boards (one spare)", "ESP32-S3 camera board", 13), _r("OV5640 160° night cameras (one spare)", "OV5640 5 MP", 13), _r("3 W infrared lamp boards", "850 nm 3 W", 13), _r("Motion sensors, packs of ten", "AM312", 2), _r("5,000 mAh power banks, packs of two", "Two 5,000 mAh", 2), _r("Lamp converters", "step-down board", 2),
_r("Memory card readers", "microSD reader", 2), _r("Clock boards", "DS3231", 2), _r("Tilt sensor boards", "ADXL345", 2), _r("Memory cards, 32 GB", "microSD card", 2), _r("Stripboard sheets", "Stripboard", 2), _r("Transistors, packs of ten", "IRLZ44N", 2), _r("Jumper ribbons", "40-wire", 2), _r("Clear tubes, 10 in", "Clear acrylic tube", 2), _r("Acrylic sheet", "Clear acrylic sheet", 1), _r("Cord, 30 m", "Cord, 2 to 3 mm", 1),
("Filament (1 kg ASA), silicone, epoxy, foam, screws, plugs, small parts", 1, 52.00, ""),
("Fallback camera with documented night vision", 1, 29.99, "https://docs.arducam.com/Arduino-SPI-camera/MEGA-SPI/MEGA-SPI-Camera/"),
("Commercial 360° trail camera, for comparison", 1, 149.99, "https://www.trailcampro.com/blogs/reviews/stealth-cam-revolver-360-cellular"),
("Test supplies: sprayer, targets, USB power meter", 1, 40.00, ""), ("Shipping, duty and tax, estimated", 1, 150.00, "")]
TOTAL = round(sum(q*u for _, q, u, _ in BUDGET), 2)
if __name__ == "__main__": [print(f"{n:75s} {q:3d} {u:8.2f} {q*u:8.2f}  {l}") for n, q, u, l in BUDGET]; print("total", TOTAL)
