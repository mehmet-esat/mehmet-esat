"""Draws the three small dithered objects of the profile: a globe, a computer and a phone.
Needs numpy and Pillow: python assets/objects.py"""
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
W, H, SCALE = 116, 100, 4
SUN = np.array([-.4, .7, .62]) / np.linalg.norm([-.4, .7, .62])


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


def save(name, lum, alpha, crisp=None):
    for theme, value, colour in (("dark", (lum * .8 + .12) * alpha, (240, 246, 252)), ("light", (.9 - lum * .8) * alpha, (31, 35, 40))):
        on = dither(value)
        if crisp is not None:                          # fine details are drawn without dithering
            mask, white = crisp
            on = np.where(mask, white if theme == "dark" else ~white, on)
        px = np.zeros((H, W, 4), np.uint8)
        px[on] = (*colour, 255)
        Image.fromarray(px).resize((W * SCALE, H * SCALE), Image.NEAREST).quantize(4, method=Image.Quantize.FASTOCTREE).save(HERE / f"{name}-{theme}.png", optimize=True)


def box(p, c, b, r):
    q = np.abs(p - np.array(c)) - (np.array(b) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def march(scene, eye, target, zoom):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    ro = np.array(eye, float)
    f = np.array(target) - ro
    f /= np.linalg.norm(f)
    s = np.cross(f, [0, 1, 0]); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    rd = ((xx - W / 2 + .5) / H)[..., None] * s + ((H / 2 - yy - .5) / H)[..., None] * u + zoom * f
    rd /= np.linalg.norm(rd, axis=-1, keepdims=True)
    t = np.full((H, W), 2.5)
    for _ in range(120):
        t += np.clip(scene(ro + rd * t[..., None]), -.2, .5) * .8
    p = ro + rd * t[..., None]
    hit = scene(p) < .015
    n = np.stack([scene(p + e) - scene(p - e) for e in np.eye(3) * .012], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    lum = (np.clip(n @ SUN, 0, 1) * .84 + .05) * np.clip(scene(p + n * .16) / .16, .3, 1)
    return p, hit, lum


def globe():
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    r = 45
    x, y = (xx - W / 2 + .5) / r, (H / 2 - yy - .5) / r
    d2 = x**2 + y**2
    z = np.sqrt(np.clip(1 - d2, 0, 1))
    n = np.stack([x, y, z], -1)
    a, b = np.radians(24), np.radians(-20)             # lean towards the viewer, then sideways
    rx = np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]])
    rz = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])
    q = n @ rz.T @ rx.T
    lat, lon = np.degrees(np.arcsin(np.clip(q[..., 1], -1, 1))), np.degrees(np.arctan2(q[..., 0], q[..., 2]))
    near = lambda v, step: np.abs((v + step / 2) % step - step / 2)
    width = 1.15 / r * 57.3 / np.clip(z, .3, 1)
    grid = (near(lat, 30) < width * .62) | ((near(lon, 30) * np.cos(np.radians(lat)) < width * .62) & (np.abs(lat) < 76))
    ball = d2 < 1
    save("globe", np.clip(n @ SUN, 0, 1) * .78 + .1 + .3 * np.clip(1 - z, 0, 1) ** 2, ball.astype(float), (ball & grid, np.zeros((H, W), bool)))


def computer():
    def scene(p):
        body = np.minimum(box(p, (0, .55, 0), (1.02, .86, .72), .09), box(p, (0, .55, -.8), (.74, .62, .4), .12))
        tube = np.maximum(np.linalg.norm(p - np.array([0, .62, -2.35]), axis=-1) - 3.03, box(p, (0, .62, .6), (.8, .6, .2), .1))
        body = np.minimum(np.maximum(body, -box(p, (0, .62, .78), (.8, .6, .17), .1)), tube)
        case = np.maximum(box(p, (0, -.78, 0), (1.22, .26, .9), .06), -box(p, (.55, -.74, .9), (.42, .035, .08), .01))
        return np.minimum.reduce([body, box(p, (0, -.42, 0), (.55, .13, .5), .05), case])

    p, hit, lum = march(scene, (-3.3, 2.3, 5.6), (0, .1, 0), 2.08)
    screen = hit & (np.abs(p[..., 0]) < .74) & (np.abs(p[..., 1] - .62) < .54) & (p[..., 2] > .55) & (p[..., 2] < .705)
    text = np.zeros((H, W), bool)
    for i, (indent, length) in enumerate(((0, .5), (1, .3), (1, .62), (2, .4), (0, .3))):
        x0, y = -.6 + indent * .16, .98 - i * .18
        text |= screen & (np.abs(p[..., 1] - y) < .038) & (p[..., 0] > x0) & (p[..., 0] < x0 + length * 1.25)
    # The screen is dark in both themes.
    lum[screen] = 0
    lum[text] = 1
    save("computer", lum, hit.astype(float), (screen, text))


def phone():
    a, b = np.radians(-30), np.radians(9)
    turn = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    lean = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])
    m = lean @ turn

    def scene(p):
        q = p @ m
        r = np.linalg.norm(np.maximum(np.abs(q[..., :2]) - np.array([.6, 1.32]), 0), axis=-1) - .2
        d = np.stack([r, np.abs(q[..., 2]) - .13], -1)
        shell = np.minimum(d.max(-1), 0) + np.linalg.norm(np.maximum(d, 0), axis=-1) - .025
        button = box(q, (.83, .45, 0), (.03, .24, .05), .02)
        return np.minimum(shell, button)

    p, hit, lum = march(scene, (0, .9, 6.6), (0, 0, 0), 1.86)
    q = p @ m
    x, y = q[..., 0], q[..., 1]
    screen = hit & (q[..., 2] > .13) & (np.linalg.norm(np.maximum(np.abs(np.stack([x, y], -1)) - np.array([.56, 1.28]), 0), axis=-1) < .13)
    on = np.zeros((H, W), bool)
    for i in range(3):
        for j in range(3):
            on |= (np.abs(x - (j - 1) * .4) < .13) & (np.abs(y - (.72 - i * .42)) < .13)
    on |= (np.abs(x) < .53) & (np.abs(y + .95) < .17)
    on |= (np.abs(x) < .17) & (np.abs(y - 1.18) < .045)
    save("phone", lum, hit.astype(float), (screen, screen & on))


globe(); computer(); phone()
