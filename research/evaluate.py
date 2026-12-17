"""Measure visual changes in artist-authorized editing experiments, offline."""
import argparse
import json
import math
from pathlib import Path
from PIL import Image, ImageChops, ImageOps


def load(path):
    with Image.open(path) as image:
        return ImageOps.exif_transpose(image).convert('RGBA')


def channel_metrics(hist):
    n = sum(hist)
    mae = sum((i % 256) * count for i, count in enumerate(hist)) / n
    mse = sum((i % 256) ** 2 * count for i, count in enumerate(hist)) / n
    return {'mae_0_255': mae, 'rmse_0_255': math.sqrt(mse),
            'psnr_db': None if mse == 0 else 10 * math.log10(255 ** 2 / mse)}


def compare(a, b):
    if a.size != b.size:
        raise ValueError('Images must have matching decoded dimensions; do not silently resize.')
    hist = ImageChops.difference(a.convert('RGBA'), b.convert('RGBA')).histogram()
    rgb = channel_metrics(hist[:768])
    alpha = channel_metrics(hist[768:])
    return {'size': list(a.size), **rgb, 'identical_rgb': rgb['rmse_0_255'] == 0,
            'alpha_mae_0_255': alpha['mae_0_255'],
            'identical_rgba': rgb['rmse_0_255'] == 0 and alpha['rmse_0_255'] == 0}

def evaluate(original, candidate, original_edit=None, candidate_edit=None):
    if (original_edit is None) != (candidate_edit is None):
        raise ValueError('Provide both edited images or neither.')
    a, b = load(original), load(candidate)
    report = {'input_fidelity': compare(a, b), 'edit_comparison': None,
              'interpretation': 'Pixel metrics alone do not establish editing protection or AI invisibility.'}
    if original_edit is not None:
        c, d = load(original_edit), load(candidate_edit)
        report['edit_comparison'] = {'original_to_edit': compare(a, c),
                                     'candidate_to_edit': compare(b, d),
                                     'between_edits': compare(c, d)}
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('original', type=Path)
    p.add_argument('candidate', type=Path)
    p.add_argument('--original-edit', type=Path)
    p.add_argument('--candidate-edit', type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(evaluate(args.original, args.candidate, args.original_edit, args.candidate_edit), indent=2, allow_nan=False))
    except (ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == '__main__':
    main()
