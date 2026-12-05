import tempfile
import unittest
from pathlib import Path

from PIL import Image

from nanohex import NanoHexError, decode_image, encode_image


class NanoHexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_round_trip_preserves_quantized_pixels(self):
        source = self.root / "source.png"
        nhx = self.root / "image.nhx"
        output = self.root / "decoded.png"
        image = Image.new("RGB", (4, 3))
        image.putdata([
            (255, 0, 0), (255, 0, 0), (0, 255, 0), (0, 255, 0),
            (0, 0, 255), (0, 0, 255), (255, 255, 255), (255, 255, 255),
            (20, 20, 20), (20, 20, 20), (80, 80, 80), (80, 80, 80),
        ])
        image.save(source)
        encode_image(source, nhx, width=4, height=3, max_colors=6)
        decode_image(nhx, output)
        with Image.open(output) as decoded:
            self.assertEqual(decoded.size, (4, 3))
            self.assertEqual(decoded.tobytes(), image.tobytes())

    def test_existing_sample_decodes(self):
        sample = Path(__file__).parents[1] / "examples" / "test.nhx"
        output = self.root / "sample.png"
        decode_image(sample, output)
        with Image.open(output) as decoded:
            self.assertEqual(decoded.size, (8, 8))

    def test_scaled_decode(self):
        sample = Path(__file__).parents[1] / "examples" / "test.nhx"
        output = self.root / "scaled.png"
        decode_image(sample, output, scale=3)
        with Image.open(output) as decoded:
            self.assertEqual(decoded.size, (24, 24))

    def test_transparency_is_composited_onto_white(self):
        source = self.root / "transparent.png"
        nhx = self.root / "transparent.nhx"
        output = self.root / "transparent-decoded.png"
        image = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
        image.save(source)
        encode_image(source, nhx, width=1, height=1, max_colors=1)
        decode_image(nhx, output)
        with Image.open(output) as decoded:
            self.assertEqual(decoded.getpixel((0, 0)), (255, 255, 255))

    def test_rejects_bad_dimensions(self):
        source = self.root / "bad.nhx"
        source.write_text("@size\nh=2\nw=2\n\n@palette\n#FFFFFF\n\n@data\n0*2\n")
        with self.assertRaises(NanoHexError):
            decode_image(source, self.root / "bad.png")

    def test_supports_legacy_uncompressed_rows(self):
        source = self.root / "legacy.nhx"
        source.write_text("@size\nh=1\nw=4\n\n@palette\n#000000\n#FFFFFF\n\n@data\n0110\n")
        output = self.root / "legacy.png"
        decode_image(source, output)
        with Image.open(output) as decoded:
            self.assertEqual(decoded.tobytes(), bytes([0, 0, 0, 255, 255, 255, 255, 255, 255, 0, 0, 0]))


if __name__ == "__main__":
    unittest.main()
