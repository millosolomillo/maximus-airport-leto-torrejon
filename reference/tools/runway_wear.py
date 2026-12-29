"""Wear of runway 04-22, drawn by runway.py under (and a little over) the hand-painted marks.

Where each thing lies was measured on recent imagery; the single tyre marks are drawn at random, always the same, as many in
each place as the ground is dark there. They are as wide at their ends as in the middle, and only fade. The runway
material of the simulator already has small cracks, so only the regular joints are drawn.
Metres: s along the runway from THR 04, t to the left. Everything here is a see-through apron (opacity, soft edges) except the
concrete of the 04 end (that of the 22 end is the author's), the shoulders and the old runway next to THR 04. The simulator
rolls on the ground photo as on earth, and a nearly invisible apron does not change that, so that part is drawn.
The simulator bakes aprons into the terrain texture (about 4 cm per pixel), so their number should not cost frames, but the
baking is not free: the tyre marks of a stretch are one simple shape, joined by lines 6 mm wide.
"""
import math
import random

from shapely.geometry import LineString, Polygon
from shapely.ops import nearest_points, unary_union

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
# rubber: faint soft bands that overlap, so that it grows towards the touchdown zone; most of the dark comes from the tyre marks. s from, s to, half width, opacity, soft edge
BANDS = [(175, 660, 8, 22, 4), (260, 560, 6.5, 14, 4), (2150, 3509, 8.5, 14, 5), (2480, 3509, 8.5, 26, 4), (2660, 3509, 8, 30, 4),
         (2790, 3509, 7, 30, 4), (3080, 3509, 4.5, 36, 3), (3509, 3640, 3.6, 26, 2.5), (3509, 3570, 2.6, 28, 2)]
# tyre marks: how much darker than the sides of the runway (%) the ground is, every 100 m from THR 04, in strips 2 m wide from 14 m to the right of the centre to 14 m to the left.
# Read on imagery, without the tones of the asphalt and the paint
DARKER = {100: (0, 0, 0, 0, 0, 0, 2, 6, 4, 0, 0, 0, 0, 0), 200: (0, 0, 0, 7, 11, 16, 20, 23, 20, 21, 9, 0, 0, 0), 300: (0, 0, 2, 17, 23, 27, 27, 25, 30, 31, 13, 0, 0, 0),
          400: (3, 5, 8, 17, 22, 26, 26, 25, 24, 27, 14, 4, 2, 2), 500: (3, 6, 12, 19, 21, 21, 22, 23, 22, 22, 14, 5, 3, 2), 600: (0, 0, 2, 15, 16, 22, 24, 25, 26, 19, 7, 0, 0, 0),
          700: (0, 0, 2, 14, 17, 20, 20, 19, 24, 22, 5, 0, 0, 0), 900: (0, 0, 1, 10, 16, 16, 19, 20, 25, 22, 6, 1, 0, 0), 1100: (0, 0, 0, 6, 8, 5, 8, 11, 16, 13, 2, 0, 0, 0),
          1500: (0, 0, 2, 8, 6, 4, 6, 8, 18, 14, 3, 0, 0, 0), 2300: (0, 0, 2, 8, 8, 9, 12, 13, 12, 14, 8, 2, 0, 0), 2500: (0, 0, 3, 12, 11, 12, 15, 18, 22, 28, 14, 5, 3, 0),
          2600: (0, 0, 8, 23, 20, 18, 24, 27, 32, 37, 24, 12, 6, 2), 2700: (0, 2, 15, 24, 24, 30, 32, 35, 37, 36, 28, 16, 8, 4), 2800: (0, 8, 27, 37, 39, 43, 44, 44, 46, 43, 36, 20, 12, 3),
          2900: (0, 4, 30, 42, 45, 45, 45, 45, 48, 46, 38, 21, 12, 2), 3000: (0, 9, 32, 43, 47, 51, 50, 47, 49, 46, 38, 20, 12, 1), 3100: (0, 2, 22, 38, 44, 48, 48, 46, 48, 40, 30, 17, 8, 0),
          3200: (1, 5, 20, 26, 34, 44, 45, 45, 44, 32, 17, 14, 12, 4), 3300: (2, 1, 15, 20, 31, 43, 46, 46, 37, 26, 15, 14, 12, 4), 3400: (0, 0, 5, 14, 23, 44, 44, 45, 34, 17, 5, 6, 8, 3),
          3500: (0, 0, 0, 0, 3, 21, 28, 29, 5, 0, 0, 0, 0, 0)}
MARKS_IN = [(178, 660), (660, 1500), (1500, 2360), (2360, 2700), (2700, 2900), (2900, 3100), (3100, 3300), (3300, 3509), (3511, 3650)]      # stretches with their own shapes
GROUND = (178, 3509), (3511, 3660)                                  # a mark stays on its pavement
PER_DARK = .135                                                      # marks side by side for each 1 % of darkness of a strip
WIDTH = .15, .36                                                    # tyres of the aeroplanes seen here are from 20 cm wide (Falcon 900) to 51 (C-130), and touch the ground with a little less
WHEELS = .7, 1.15                                                   # metres between the two marks of a pair of wheels
FADE = 0, .16                                                       # each mark is laid twice, the second time this much shorter at both ends


def blunt(s, t, long, wide):
    """A faint stripe as wide at its ends as in the middle."""
    return rect(s, s + long, t - wide * .35, t + wide * .35)


def single(parts):
    """One outline for shapes that touch or are joined; None if it would have a hole."""
    g = unary_union([Polygon(p) if isinstance(p, list) else p for p in parts])
    if g.geom_type != "Polygon" or g.interiors or not g.is_valid:
        return None
    return [(round(x, 3), round(y, 3)) for x, y in g.simplify(.004).exterior.coords[:-1]]


def dark(s, k):
    """How dark strip k is at s, between the places where it was read."""
    if s > 3509:
        return DARKER[3500][k] * max(0, 1 - (s - 3509) / 160)
    at = [a for a in DARKER if a < 3500]
    s = max(at[0], min(at[-1], s - 50))
    a, b = max(q for q in at if q <= s), min(q for q in at if q >= s)
    return DARKER[a][k] if a == b else DARKER[a][k] + (DARKER[b][k] - DARKER[a][k]) * (s - a) / (b - a)


def tyres(rnd, s0, s1):
    """The marks of a stretch: (s from, s to, t at both ends, width). Many come in pairs, as the wheels of a leg do."""
    low, high = next(g for g in GROUND if g[0] <= s0 < g[1])
    out = []
    for k in range(14):
        s = s0
        while s < s1:
            step = min(25, s1 - s)
            due = dark(s + step / 2, k) * PER_DARK * step / 46          # they are 34 m long on average, and one of three is a pair
            for _ in range(int(due) + (rnd.random() < due % 1)):
                long = min(rnd.choice((rnd.uniform(9, 26), rnd.uniform(18, 48), rnd.uniform(35, 80))), (high - low) * .6)
                a = s + rnd.uniform(0, step) - long / 2
                if not low < a < a + long < high:
                    a = rnd.uniform(max(low, a - 40), min(high - long, a + 40)) if max(low, a - 40) < min(high - long, a + 40) else low
                t, lean, wide = -14 + 2 * k + rnd.uniform(0, 2), rnd.gauss(0, .09), rnd.uniform(*WIDTH)
                out.append((a, a + long, t - lean, t + lean, wide))
                if rnd.random() < .35:
                    w = rnd.uniform(*WHEELS) * rnd.choice((-1, 1))
                    out.append((a + rnd.uniform(0, 1.5), a + long - rnd.uniform(0, 3), t - lean + w, t + lean + w, wide * rnd.uniform(.85, 1.1)))
            s += step
    return out


def stray(rnd, s0, s1):
    """The few long faint marks outside the dark strip, some of them in small bunches."""
    out, s = [], s0
    while s < s1 - 40:
        t = rnd.choice((-1, 1)) * rnd.uniform(9.5, 26)
        for _ in range(rnd.choice((1, 1, 2, 3))):
            long, lean = rnd.uniform(30, 110), rnd.gauss(0, .12)
            a = rnd.uniform(max(178, s - 10), min(3509 - long, s + 25))
            out.append((a, a + long, t - lean, t + lean, rnd.uniform(*WIDTH)))
            t += rnd.uniform(.5, 1.3)
        s += rnd.uniform(14, 34)
    return [m for m in out if abs(m[2]) < 27.5 and abs(m[3]) < 27.5]


def fading(marks, name, rgb, level, opacity):
    """These marks as aprons: two layers, the upper one shorter, so that the ends fade and have no point."""
    out = []
    for cut in FADE:
        shapes = []
        for a, b, t0, t1, wide in marks:
            ends = [(a + (b - a) * f, t0 + (t1 - t0) * f) for f in (cut, 1 - cut)]
            shapes.append(LineString(ends).buffer(wide / 2, cap_style="flat"))
        out.append((name, look(DARK, rgb, level, opacity), one(shapes)))
    return out


def one(shapes):
    """A single polygon without holes: parts joined, and holes opened, by lines 6 mm wide."""
    def lane(p, q):
        size = max(p.distance(q), 1e-6)
        x, y = (q.x - p.x) / size * .02, (q.y - p.y) / size * .02
        return LineString([(p.x - x, p.y - y), (q.x + x, q.y + y)]).buffer(.003, cap_style="flat")

    g = unary_union(shapes)
    rest = sorted(getattr(g, "geoms", [g]), key=lambda q: q.bounds[0])
    parts, links = [rest.pop(0)], []
    near = [(parts[0].distance(q), 0) for q in rest]
    while rest:
        k = min(range(len(rest)), key=lambda i: near[i][0])
        new, (_, to) = rest.pop(k), near.pop(k)
        links.append(lane(*nearest_points(parts[to], new)))
        parts.append(new)
        near = [min(old, (new.distance(q), len(parts) - 1)) for old, q in zip(near, rest)]
    done = unary_union(parts + links)
    while done.interiors:
        hole = Polygon(done.interiors[0])
        others = unary_union([LineString(done.exterior.coords)] + [LineString(q.coords) for q in done.interiors[1:]])
        done = done.difference(lane(*nearest_points(hole, others)))
        done = max(getattr(done, "geoms", [done]), key=lambda q: q.area)
    out = done.simplify(.004)
    assert out.is_valid and out.geom_type == "Polygon" and not out.interiors
    return [tuple(q) for q in out.exterior.coords[:-1]]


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
        out.append(("old runway stripe", look(STONE, rgb, -29, op, .3), blunt(s, t, size, w)))
    out += [("tone " + name, look(DARK, rgb, 5, op), rect(a, b, c, d)) for name, a, b, c, d, rgb, op in TONES]

    # the author's slab beyond THR 22, a little less pink
    out.append(("slab 22 tone", look(STONE, (150, 141, 120), 3, 80), rect(3660, 3982.5, -31, 32)))

    for a, b in ((151, 1800), (1800, 3507)):                       # long stripes of the paving machine
        for k in range(20):
            size = rnd.uniform(200, 700)
            s, t, w = rnd.uniform(a, max(a + 1, b - size)), rnd.uniform(-28, 28), rnd.uniform(.6, 3)
            t = max(-EDGE + w / 2, min(EDGE - w / 2, t))
            rgb, op = ((186, 180, 172), rnd.randint(16, 34)) if rnd.random() < .5 else ((60, 57, 60), rnd.randint(16, 38))
            out.append(("stripe", look(DARK if rgb[0] < 100 else STONE, rgb, 6, op, .3), blunt(s, t, min(size, b - s), w)))
    for t, w, op in ((22.2, .3, 170), (-21.6, .22, 120)):
        out.append(("long joint", look(DARK, (26, 26, 24), 8, op), rect(573, 2346, t - w / 2, t + w / 2)))
    out.append(("long joint", look(DARK, (30, 29, 30), 8, 130), rect(573, 2346, -6.06, -5.94)))

    out += [("rubber", look(DARK, (30, 30, 40), 7, op, soft), rect(a, b, -h, h)) for a, b, h, op, soft in BANDS]
    wheels = random.Random(2204)
    for a, b in MARKS_IN:
        found = tyres(wheels, a, b)
        wheels.shuffle(found)
        weak = .62 if 660 <= a < 2360 else 1                        # few aeroplanes touch down there
        for part, rgb, op in ((found[::2], (16, 16, 24), 68), (found[1::2], (22, 22, 30), 40)):          # half of them, fainter
            out += fading(part, "tyre marks", rgb, 8, round(op * weak))
    for a, b in ((178, 1300), (1300, 2420), (2420, 3509)):
        out += fading(stray(wheels, a, b), "tyre marks aside", (30, 30, 38), 8, 24)
    for k in range(22):
        s = 196 + 150 * k
        out.append(("joints", look(DARK, (24, 23, 26), 8, 150 if s < 2700 else 110), joints(rnd, s, s + 150)))
    for a, b, half, count, op in ((2700, 3509, .75, 50, 62), (3588, 3658, 3.2, 14, 50)):          # over the paint of the centreline and of the numbers
        found = []
        for _ in range(count):
            long, t, lean = min(rnd.uniform(18, 60), (b - a) * .6), rnd.uniform(-half, half), rnd.gauss(0, .06)
            s = rnd.uniform(a, b - long)
            found.append((s, s + long, t - lean, t + lean, rnd.uniform(*WIDTH) * .8))
        out += fading(found, "tyre marks on paint", (24, 24, 30), 15, op)
    return [q for q in out if q[2]]


if __name__ == "__main__":
    w = wear()
    print(len(w), "aprons,", sum(len(p) for _, _, p in w), "points")
