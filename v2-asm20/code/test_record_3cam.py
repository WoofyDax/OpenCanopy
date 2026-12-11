import tempfile, unittest
import record_3cam as r

LIST = """
0 : imx219 [3280x2464] (/base/soc/i2c0mux/i2c@1/i2c-mux@70/i2c@0/imx219@10)
1 : imx219 [3280x2464] (/base/soc/i2c0mux/i2c@1/i2c-mux@70/i2c@1/imx219@10)
2 : imx219 [3280x2464] (/base/soc/i2c0mux/i2c@1/i2c-mux@70/i2c@2/imx219@10)
"""

class T(unittest.TestCase):
    def test_finds_three(self):
        self.assertEqual(r.find_cameras(LIST), {0: 0, 1: 1, 2: 2})

    def test_one_bad_camera_does_not_stop_the_rest(self):
        used = []
        def fake(argv, timeout):
            used.append(argv[2])
            return (1, "boom") if argv[2] == "1" else (0, "")
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(r.record_round({0: 0, 1: 1, 2: 2}, d, fake, "video", 1), [1])
        self.assertEqual(used, ["0", "1", "2"])

    def test_photo(self):
        self.assertEqual(r.command(2, "x", "photo")[-1], "x.jpg")

if __name__ == "__main__":
    unittest.main()
