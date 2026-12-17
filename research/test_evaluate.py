import json
import math
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from evaluate import compare, evaluate, load


class EvaluatorTests(unittest.TestCase):
    def test_identical(self):
        a = Image.new('RGBA', (2, 2), (10, 20, 30, 255))
        result = compare(a, a)
        self.assertTrue(result['identical_rgba'])
        self.assertIsNone(result['psnr_db'])
        json.dumps(result, allow_nan=False)

    def test_known_rgb_difference(self):
        a = Image.new('RGB', (1, 1), (0, 0, 0))
        b = Image.new('RGB', (1, 1), (30, 0, 0))
        result = compare(a, b)
        self.assertAlmostEqual(result['mae_0_255'], 10)
        self.assertAlmostEqual(result['rmse_0_255'], math.sqrt(300))
        self.assertFalse(result['identical_rgba'])

    def test_alpha_difference(self):
        a = Image.new('RGBA', (1, 1), (50, 50, 50, 255))
        b = Image.new('RGBA', (1, 1), (50, 50, 50, 0))
        result = compare(a, b)
        self.assertTrue(result['identical_rgb'])
        self.assertFalse(result['identical_rgba'])
        self.assertEqual(result['alpha_mae_0_255'], 255)

    def test_dimensions(self):
        with self.assertRaises(ValueError):
            compare(Image.new('RGB', (1, 1)), Image.new('RGB', (2, 1)))

    def test_incomplete_edit_pair(self):
        with self.assertRaises(ValueError):
            evaluate('a', 'b', 'c')

    def test_file_roundtrip_and_edit_pair(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory) / (str(i) + '.png') for i in range(4)]
            for i, path in enumerate(paths):
                Image.new('RGBA', (2, 2), (i * 10, 0, 0, 255)).save(path)
            self.assertEqual(load(paths[0]).mode, 'RGBA')
            result = evaluate(*paths)
            self.assertAlmostEqual(result['edit_comparison']['between_edits']['mae_0_255'], 10/3)
            self.assertIsNone(evaluate(*paths[:2])['edit_comparison'])

    def test_palette_transparency(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'palette.png'
            a = Image.new('P', (1, 1), 0)
            a.save(path, transparency=0)
            self.assertEqual(load(path).getpixel((0, 0))[3], 0)


if __name__ == '__main__':
    unittest.main()
