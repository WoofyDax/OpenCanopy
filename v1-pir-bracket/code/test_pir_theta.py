import unittest
import pir_theta

class T(unittest.TestCase):
    def run_capture(self, mode, sleep=lambda s: None):
        sent = []
        pir_theta.capture(lambda name, p=None: sent.append(name), mode, 1, sleep)
        return sent

    def test_photo(self):
        self.assertEqual(self.run_capture("photo"), ["camera.setOptions", "camera.takePicture"])

    def test_video(self):
        self.assertEqual(self.run_capture("video"), ["camera.setOptions", "camera.startCapture", "camera.stopCapture"])

    def test_video_always_stops(self):
        sent = []
        def boom(s):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            pir_theta.capture(lambda name, p=None: sent.append(name), "video", 1, boom)
        self.assertEqual(sent[-1], "camera.stopCapture")

if __name__ == "__main__":
    unittest.main()
