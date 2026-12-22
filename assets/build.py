"""Draws the dithered banner from a detail of Michelangelo's The Creation of Adam (public domain).
Needs numpy, scipy and Pillow: python assets/build.py"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = Path(__file__).parent
W, H, SCALE = 460, 156, 4


def dither(value):
    """Atkinson dithering."""
    v = np.pad(value.astype(float), ((0, 2), (1, 2)))
    out = np.zeros(value.shape, bool)
    for y in range(value.shape[0]):
        for x in range(value.shape[1]):
            old = v[y, x + 1]
            out[y, x] = old > 0.5
            e = (old - out[y, x]) / 8
            for dy, dx in ((0, 1), (0, 2), (1, -1), (1, 0), (1, 1), (2, 0)):
                v[y + dy, x + 1 + dx] += e
    return out


rgb = np.asarray(Image.open(HERE / "hands-source.jpg").convert("RGB")).astype(float)
soft = nd.gaussian_filter(rgb, (3, 3, 0))
warm = soft[..., 0] - soft[..., 2]                     # skin is warmer than the plaster
grey = nd.gaussian_filter(rgb @ [.299, .587, .114], 1.2)
mask = nd.binary_opening(warm > 25, iterations=4)
labels, count = nd.label(mask)
sizes = nd.sum(mask, labels, range(1, count + 1))
mask = np.isin(labels, np.argsort(sizes)[-2:] + 1)
mask = nd.binary_fill_holes(nd.binary_closing(np.pad(mask, 12, "edge"), iterations=6))[12:-12, 12:-12]
mask = nd.gaussian_filter(mask.astype(float), 2.5) > 0.5

# Shading: overall light plus local detail, so that the fingers stay readable.
weight = nd.gaussian_filter(mask.astype(float), 45) + 1e-6
local = nd.gaussian_filter(grey * mask, 45) / weight
lo, hi = np.percentile(grey[mask], [3, 97])
tone = np.clip((grey - lo) / (hi - lo), 0, 1) * 0.62 + np.clip((grey - local) / 85 + 0.5, 0, 1) * 0.38
tone = np.clip((tone - 0.12) / 0.8, 0, 1)

size = (W, round(rgb.shape[0] * W / rgb.shape[1]))
shrink = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize(size, Image.LANCZOS))
top = (H - size[1]) // 2 + 2
alpha, lum = np.zeros((H, W)), np.zeros((H, W))
alpha[top:top + size[1]] = shrink(mask) > 0.5
lum[top:top + size[1]] = np.clip(shrink(tone), 0, 1)
x = np.arange(W)
alpha *= np.clip(np.minimum(x + 1, W - x) / 26, 0, 1)   # the arms dissolve at the sides

# A window around the two fingers.
line = np.zeros((H, W), int)
x0, x1, y0, y1 = 166, 290, 14, 132
for r in (slice(y0 - 1, y0 + 11), slice(y1 - 1, y1 + 2)):
    line[r, x0 - 1:x1 + 2] = -1
for c in (slice(x0 - 1, x0 + 2), slice(x1 - 1, x1 + 2)):
    line[y0:y1 + 1, c] = -1
line[y0:y1 + 1, [x0, x1]] = 1
line[[y0, y0 + 10, y1], x0:x1 + 1] = 1
for i in range(3):
    b = x1 - 9 - i * 8
    line[y0 + 3:y0 + 8, b:b + 5] = 1
    line[y0 + 4:y0 + 7, b + 1:b + 4] = -1
line[y0 + 5, x0 + 5:x0 + 38] = 1

for theme, value, colour in (("dark", (lum * .70 + .17) * alpha, (240, 246, 252)), ("light", (.86 - lum * .74) * alpha, (31, 35, 40))):
    on = (dither(value) & (line == 0)) | (line == 1)
    px = np.zeros((H, W, 4), np.uint8)
    px[on] = (*colour, 255)
    Image.fromarray(px).resize((W * SCALE, H * SCALE), Image.NEAREST).quantize(4, method=Image.Quantize.FASTOCTREE).save(HERE / f"banner-{theme}.png", optimize=True)
