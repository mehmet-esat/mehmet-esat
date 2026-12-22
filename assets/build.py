"""Draws the star charts used in README.md, once for each GitHub theme.

Run: python assets/build.py
"""
import math
import random
from pathlib import Path

OUT = Path(__file__).parent
THEMES = {
    "dark": dict(sky="#0f1f36", star="#f4ead3", line="#8fa9c9", grid="#24405f", frame="#4d6b8e", dust="#7e95b1"),
    "light": dict(sky="#eef2f5", star="#1c3150", line="#6d86a4", grid="#d3dde6", frame="#8ea3ba", dust="#9db0c4"),
}
# Each letter: its stars (x, y, size) and which of them are joined.
LETTERS = {
    "M": ([(0, 1, 3), (.06, 0, 5), (.5, .62, 3), (.95, .02, 4), (1, 1, 3)], [(0, 1), (1, 2), (2, 3), (3, 4)]),
    "E": ([(.92, .02, 3), (.02, 0, 4), (0, .5, 3), (.7, .47, 2.6), (.02, 1, 5), (.95, .97, 3)], [(0, 1), (1, 2), (2, 3), (2, 4), (4, 5)]),
    "H": ([(.02, 0, 4), (0, .5, 2.6), (.03, 1, 3), (1, .46, 3), (.97, 0, 3), (1, 1, 5)], [(0, 1), (1, 2), (1, 3), (4, 3), (3, 5)]),
    "T": ([(0, .03, 3), (.5, 0, 5), (1, .04, 3), (.52, .55, 2.4), (.5, 1, 4)], [(0, 1), (1, 2), (1, 3), (3, 4)]),
    "S": ([(.95, .12, 4), (.45, 0, 3), (.03, .24, 3), (.5, .49, 2.6), (.97, .74, 3), (.55, 1, 4), (.02, .88, 3)], [(i, i + 1) for i in range(6)]),
    "A": ([(0, 1, 4), (.22, .6, 2.6), (.5, 0, 5), (.78, .58, 2.6), (1, 1, 3)], [(0, 1), (1, 2), (2, 3), (3, 4), (1, 3)]),
}
# Outlines follow the usual stick figures; sizes follow how bright each star is.
FIGURES = {
    "lyra": ([(.40, .10, 7), (.62, .05, 3), (.55, .27, 3), (.75, .33, 3.4), (.66, .92, 4.6), (.45, .84, 4.4)],
             [(0, 1), (1, 2), (0, 2), (2, 3), (3, 4), (4, 5), (5, 2)]),
    "pyxis": ([(.68, .10, 3.6), (.52, .48, 5.4), (.38, .90, 4.6)], [(0, 1), (1, 2)]),
    "crater": ([(.10, .12, 3), (.24, .45, 3.4), (.44, .58, 5.4), (.66, .40, 4.6), (.92, .10, 3), (.40, .92, 4.8), (.72, .86, 3.6)],
               [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5), (5, 6), (6, 3)]),
}


def joined(stars, pairs, color, width, start=0.0, step=0.07):
    """Lines that stop just short of the stars, as on printed charts."""
    out = []
    for n, (a, b) in enumerate(pairs):
        (x1, y1, r1), (x2, y2, r2) = stars[a], stars[b]
        d = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / d, (y2 - y1) / d
        x1, y1, x2, y2 = x1 + ux * (r1 + 4), y1 + uy * (r1 + 4), x2 - ux * (r2 + 4), y2 - uy * (r2 + 4)
        out.append(f'<path class="l" style="animation-delay:{start + n * step:.2f}s" pathLength="1" '
                   f'd="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{color}" stroke-width="{width}"/>')
    return out


def dots(stars, color):
    return [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}"/>' for x, y, r in stars]


def chart(w, h, t, stars, body, seed, pole, rings, spokes, dust):
    rnd = random.Random(seed)
    px, py = pole
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" fill="none">',
         '<style>.l{stroke-linecap:round;stroke-dasharray:1;animation:d .7s ease-out backwards}'
         '@keyframes d{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}'
         '@media (prefers-reduced-motion:reduce){.l{animation:none}}</style>',
         f'<clipPath id="c"><rect x="14" y="14" width="{w - 28}" height="{h - 28}"/></clipPath>',
         f'<rect width="{w}" height="{h}" rx="6" fill="{t["sky"]}"/>', '<g clip-path="url(#c)">']
    o += [f'<circle cx="{px}" cy="{py}" r="{r}" stroke="{t["grid"]}"/>' for r in rings]
    for a in spokes:
        a = math.radians(a)
        o.append(f'<path d="M{px} {py}L{px + 3000 * math.cos(a):.0f} {py + 3000 * math.sin(a):.0f}" stroke="{t["grid"]}"/>')
    n = 0
    while n < dust:
        x, y = rnd.uniform(20, w - 20), rnd.uniform(20, h - 20)
        if min(math.hypot(x - a, y - b) for a, b, _ in stars) > 17:
            o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice([.7, .7, .9, 1.2, 1.6])}" fill="{t["dust"]}"/>')
            n += 1
    o += ['</g>', *body]
    # The ruled edge of a map sheet.
    o.append(f'<rect x="14" y="14" width="{w - 28}" height="{h - 28}" stroke="{t["frame"]}"/>')
    ticks = "".join(f"M{x} 9V14M{x} {h - 14}V{h - 9}" for x in range(34, w - 20, 20))
    ticks += "".join(f"M9 {y}H14M{w - 14} {y}H{w - 9}" for y in range(34, h - 20, 20))
    o.append(f'<path d="{ticks}" stroke="{t["frame"]}"/></svg>')
    return "\n".join(o) + "\n"


def name(text, t):
    w, h, lw, lh, gap, space = 1200, 320, 62, 118, 40, 46
    total = sum(space if c == " " else lw + gap for c in text) - gap
    x, stars, body, k = (w - total) / 2, [], [], 0
    rnd = random.Random(11)
    for c in text:
        if c == " ":
            x += space
            continue
        raw, pairs = LETTERS[c]
        y = (h - lh) / 2 + rnd.uniform(-9, 9)
        s = [(x + a * lw + rnd.uniform(-2.5, 2.5), y + b * lh + rnd.uniform(-2.5, 2.5), r) for a, b, r in raw]
        body += joined(s, pairs, t["line"], 1.9, start=k * .13) + dots(s, t["star"])
        stars += s
        x += lw + gap
        k += 1
    return chart(w, h, t, stars, body, 4, (600, -900), range(940, 1400, 75), range(45, 136, 6), 210)


def figure(key, t):
    w, h = 560, 360
    raw, pairs = FIGURES[key]
    s = [(150 + a * 260, 58 + b * 244, r * 1.25) for a, b, r in raw]
    body = joined(s, pairs, t["line"], 1.8, step=.12) + dots(s, t["star"])
    return chart(w, h, t, s, body, key, (280, -420), range(470, 900, 80), range(50, 131, 10), 70)


for theme, colors in THEMES.items():
    (OUT / f"name-{theme}.svg").write_text(name("MEHMET ESAT", colors), encoding="utf8", newline="\n")
    for key in FIGURES:
        (OUT / f"{key}-{theme}.svg").write_text(figure(key, colors), encoding="utf8", newline="\n")
