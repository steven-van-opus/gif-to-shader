import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from gif_shader import compare, frame_file, inspect


class GifShaderTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.source = self.root / "input.gif"
        self.matte = (0, 0, 0)
        black = Image.new("RGB", (2, 1))
        red = black.copy()
        red.putpixel((0, 0), (200, 0, 0))
        black.save(self.source, save_all=True, append_images=[red], duration=[50, 150], loop=0)

    def test_inspect_uses_each_frames_delay(self):
        output = self.root / "analysis"
        inspect(self.source, output, self.matte)
        data = json.loads((output / "measurements.json").read_text())
        self.assertEqual((data["width"], data["height"], data["frame_count"]), (2, 1, 2))
        self.assertEqual(data["loop_ms"], 200)
        self.assertEqual([frame["sample_seconds"] for frame in data["frames"]], [0.025, 0.125])
        self.assertEqual([frame["source_duration_ms"] for frame in data["frames"]], [50, 150])
        self.assertEqual(data["frames"][1]["motion_centroid_xy"], [0.5, 0.5])
        self.assertTrue((output / "contact.png").is_file())

    def test_compare_weights_error_by_delay_and_reports_crop(self):
        exports = self.root / "exports"
        exports.mkdir()
        for index in range(2):
            Image.new("RGB", (2, 1)).save(frame_file(exports, index))
        report = self.root / "compare.json"
        compare(self.source, exports, report, self.matte, region=(0, 0, 1, 1))
        result = json.loads(report.read_text())
        self.assertEqual(result["duration_weighted_rgb_mae_255"], 25.0)
        self.assertEqual(result["duration_weighted_region_rgb_mae_255"], 50.0)
        self.assertEqual(result["worst_frame_index"], 1)
        self.assertEqual(result["frames"][1]["rgb_mae_255"], 33.3333)

    def test_compare_rejects_different_size(self):
        Image.new("RGB", (1, 1)).save(frame_file(self.root, 0))
        with self.assertRaisesRegex(ValueError, "must be a PNG at 2x1"):
            compare(self.source, self.root, self.root / "compare.json", self.matte, region=None)


if __name__ == "__main__":
    unittest.main()
