"""Wear of runway 04-22, drawn by runway.py under (and a little over) the hand-painted marks.

Where each thing lies was measured on recent imagery; the single streaks are drawn at random, always the same. The runway
material of the simulator already has small cracks, so only the regular joints are drawn.
Metres: s along the runway from THR 04, t to the left. Everything here is a see-through apron (opacity, soft edges) except the
concrete of the 04 end (that of the 22 end is the author's), the shoulders and the old runway next to THR 04. The simulator
rolls on the ground photo as on earth, and a nearly invisible apron does not change that, so that part is drawn.
The simulator bakes aprons into the terrain texture (about 4 cm per pixel), so their number should not cost frames, but the
baking is not free: the streaks of a stretch are one simple shape, joined by lines 2 cm wide.
"""
import math
import random

from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

ABOVE = 1000000000
EDGE = 29.1                         # inner side of the edge lines
JOIN = .01
DARK, STONE = ("27C94335", 18.01), ("5F176ECE", 17.010002)


def look(surface, rgb, level, opacity=255, falloff=0):
    return (*surface, rgb, ABOVE + level if level > 0 else level, opacity, falloff)


def rect(s0, s1, t0, t1):
    return [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]


# The simulator shows STONE about 1.39/1.34/1.31 times as bright as its tint (measured on a view of the old runway), so these
# tints are the colours of the imagery divided by that. The concrete is plain: imagery shows no slabs at 04.
CONCRETE = look(STONE, (143, 142, 128), 4)
# lanes of the concrete, on imagery: t from, t to, colour
LANES = [(24.5, EDGE, (130, 128, 114)), (15, 24.5, (137, 136, 123)), (8.6, 12.9, (134, 133, 118)), (-8, 8.6, (146, 146, 136)),
         (-24.5, -20.5, (136, 134, 121)), (-EDGE, -24.5, (130, 128, 114))]
C1 = (151, 149, 141)               # tint that gives the brightness of taxiway C1 in the simulator
# side (1 = left), s from, s to, colour; at the entry of C1 the concrete goes on up to the runway
SHOULDER = [(1, 2, 151, (90, 86, 84)), (-1, .5, 83.5, C1), (-1, 83.5, 151, (92, 88, 85)),
            (1, 151, 2360, (66, 64, 70)), (-1, 151, 2360, (66, 64, 70)), (1, 2360, 3509, (104, 100, 98)), (-1, 2360, 3509, (104, 100, 98))]
# old runway beyond THR 04: its first 449 m are drawn (there the pavement changes); the rest is the photo with an undrawn apron
OLD, OLD_COLOUR, OLD_WIDTH = -448.9, (121, 118, 107), (-32.6, 33)

# name, s from, s to, t from, t to, colour, opacity
TONES = [("dark asphalt", 151, 173.5, -EDGE, EDGE, (60, 57, 66), 55), ("dark asphalt", 151, 573, -EDGE, EDGE, (72, 68, 80), 50),
         ("dark side", 1799, 2346, 6.3, EDGE, (62, 60, 66), 55), ("dark side", 1799, 1830, -EDGE, -19, (62, 60, 66), 40),
         ("patch", 2040, 2044.8, -EDGE, EDGE, (58, 56, 60), 110), ("patch C4", 2346.6, 2358.8, -EDGE, EDGE, (58, 55, 62), 105),
         ("dark asphalt", 2358.8, 3509, -EDGE, EDGE, (72, 68, 76), 38)]
# rubber: bands that overlap, so that it grows towards the touchdown zone; s from, s to, half width, opacity, soft edge
BANDS = [(175, 660, 8.5, 38, 3), (260, 560, 6.5, 26, 3), (2150, 3509, 9, 24, 4), (2480, 3509, 9, 44, 3), (2660, 3509, 8.8, 52, 3),
         (2790, 3509, 7.5, 52, 3), (3080, 3509, 4.5, 60, 2), (3509, 3640, 3.6, 42, 2), (3509, 3570, 2.6, 46, 1.5)]
# streaks: s from, s to, half width, how many every 50 m at the start and at the end, opacity
STREAKS = [(178, 660, 8, 10, 8, 120), (660, 2360, 6, 2, 2, 90), (2360, 2700, 8.5, 5, 14, 115), (2700, 3509, 8.8, 20, 20, 145),
           (3511, 3650, 3.6, 34, 9, 165), (3511, 3640, 9, 5, 3, 110)]


def sliver(s, t, long, wide):
    return [(s, t), (s + long * .4, t - wide * .6), (s + long, t), (s + long * .6, t + wide * .6)]


def single(parts):
    """One outline for shapes that touch or are joined; None if it would have a hole."""
    g = unary_union([Polygon(p) if isinstance(p, list) else p for p in parts])
    if g.geom_type != "Polygon" or g.interiors or not g.is_valid:
        return None
    return [(round(x, 3), round(y, 3)) for x, y in g.simplify(.004).exterior.coords[:-1]]


def comb(rnd, s0, s1, half, n, wide=(.15, .55), long=(9, 38), limits=None):
    """Streaks from one side of the runway centre to the other; each starts beside the one before, wandering along s0 to s1."""
    low, high = limits or (s0, s1)
    parts, last, shape = [], None, None
    s = rnd.uniform(s0, s1 - long[0])
    step = 2 * half / n
    for k in range(n):
        size = rnd.uniform(*long)
        if last:                                                # it shares at least 2 m with the last one, to join them there
            s = rnd.uniform(last[1] - size + 5, last[2] - 5)
        s = max(low, min(high - size, s))
        t = -half + (k + rnd.uniform(.25, .75)) * step
        t *= .6 + .4 * abs(t) / half                            # denser near the centreline
        new = [sliver(s, t, size, min(rnd.uniform(*wide), step * .4))]
        if last:
            x, y = max(s, last[1]) + 2.5, min(s + size, last[2]) - 2.5
            if x > y:
                continue
            x = rnd.uniform(x, y)
            new.append(LineString([(x, last[0]), (x, t)]).buffer(JOIN, cap_style="flat"))
        trial = single(parts + new)
        if trial:
            parts, shape, last = parts + new, trial, (t, s, s + size)
    return shape


def joints(rnd, s0, s1):
    """Joints across the central strip, most of them every 15 m, and the long one on its north side."""
    parts, s = [LineString([(s0, 6.3), (s1, 6.3)]).buffer(.05, cap_style="flat")], s0 + rnd.uniform(1, 4)
    while s < s1 - .5:
        parts.append(LineString([(s, 6.3), (s, rnd.choice([-5.9, -5.9, .8, -1.5]))]).buffer(.05, cap_style="flat"))
        s += 15.1 * rnd.choice((1, 1, 1, .5))
    return single(parts)


def wear():
    """[(name, look, points)]"""
    rnd = random.Random(422)
    out = [("concrete 04", CONCRETE, rect(-.2, 151, -EDGE, EDGE))]
    out += [("concrete lane", look(STONE, rgb, 5, 215, .4), rect(0, 151, a, b)) for a, b, rgb in LANES]
    out.append(("light patch", look(STONE, (124, 119, 109), 6), rect(151, 173.3, -EDGE, -17.7)))
    out += [("shoulder", look(STONE if b <= 151 else DARK, rgb, -40), rect(a, b, *sorted((g * 29.5, g * 34)))) for g, a, b, rgb in SHOULDER]
    # the runway's own asphalt shows 1.5 m outside the edge line: covered where C1 comes in
    out.append(("shoulder C1", look(STONE, C1, 4), rect(.5, 83.5, -33, -29.95)))
    out += [("old runway", look(STONE, OLD_COLOUR, -30), rect(OLD, -.1, *OLD_WIDTH)),
            ("old runway hard", look(STONE, OLD_COLOUR, -50), rect(-1450, OLD, *OLD_WIDTH))]
    old = random.Random(449)                                       # its own dice: the rest of the wear stays as it was
    for k in range(18):
        size, w = old.uniform(80, 300), old.uniform(.5, 2.4)
        s, t = old.uniform(OLD, -.1 - size), old.uniform(-31, 31)
        rgb, op = ((158, 153, 143), old.randint(18, 40)) if k % 2 else ((84, 79, 72), old.randint(18, 45))
        out.append(("old runway stripe", look(STONE, rgb, -29, op, .3), sliver(s, t, size, w)))
    out += [("tone " + name, look(DARK, rgb, 5, op), rect(a, b, c, d)) for name, a, b, c, d, rgb, op in TONES]

    # the author's slab beyond THR 22, a little less pink
    out.append(("slab 22 tone", look(STONE, (150, 141, 120), 3, 80), rect(3660, 3982.5, -31, 32)))

    for a, b in ((151, 1800), (1800, 3507)):                       # long stripes of the paving machine
        for k in range(20):
            size = rnd.uniform(200, 700)
            s, t, w = rnd.uniform(a, max(a + 1, b - size)), rnd.uniform(-28, 28), rnd.uniform(.6, 3)
            t = max(-EDGE + w / 2, min(EDGE - w / 2, t))
            rgb, op = ((186, 180, 172), rnd.randint(16, 34)) if rnd.random() < .5 else ((60, 57, 60), rnd.randint(16, 38))
            out.append(("stripe", look(DARK if rgb[0] < 100 else STONE, rgb, 6, op, .3), sliver(s, t, min(size, b - s), w)))
    for t, w, op in ((22.2, .3, 170), (-21.6, .22, 120)):
        out.append(("long joint", look(DARK, (26, 26, 24), 8, op), rect(573, 2346, t - w / 2, t + w / 2)))
    out.append(("long joint", look(DARK, (30, 29, 30), 8, 130), rect(573, 2346, -6.06, -5.94)))

    out += [("rubber", look(DARK, (30, 30, 40), 7, op, soft), rect(a, b, -h, h)) for a, b, h, op, soft in BANDS]
    for a, b, h, n0, n1, op in STREAKS:
        n = max(1, round((n0 + n1) / 2 * (b - a) / 50 / 12))         # shapes of 12 streaks
        for k in range(n):
            f = (k + .5) / n                                        # closer together where there are more streaks
            f = f if n0 == n1 else (math.sqrt(n0 ** 2 + (n1 ** 2 - n0 ** 2) * f) - n0) / (n1 - n0)
            s = a + (b - a) * f + rnd.uniform(-9, 9)
            out.append(("streaks", look(DARK, (16, 16, 24), 8, op), comb(rnd, s - 12, s + 12, h, 12, limits=(a, b))))
    for k in range(22):
        s = 196 + 150 * k
        out.append(("joints", look(DARK, (24, 23, 26), 8, 150 if s < 2700 else 110), joints(rnd, s, s + 150)))
    for k in range(8):                                             # rubber over the centreline
        s = 2700 + 101 * k
        out.append(("rubber on marks", look(DARK, (22, 22, 30), 15, 150 if k > 2 else 100), comb(rnd, s, s + 101, .75, 6, (.15, .35), (25, 60))))
    out.append(("rubber on marks", look(DARK, (26, 25, 30), 15, 110), comb(rnd, 3588, 3658, 3.2, 10, (.1, .3), (8, 30))))
    return [q for q in out if q[2]]


if __name__ == "__main__":
    w = wear()
    print(len(w), "aprons,", sum(len(p) for _, _, p in w), "points")
