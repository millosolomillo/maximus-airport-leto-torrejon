"""Draw the disused pavement south-west of THR 04 in LETO.xml: the old runway from 449 m on and the old parking of the business jets.

The AIP does not show either of them any more, so there are no taxiways, parkings, lights or signs here: only aprons, which hide the aeroplanes
of the ground photo and give a hard surface. The old runway has its closed crosses and, on the taxiway that leads to it, the NO ENTRY of reality.

Everything was measured on recent aerial imagery, fitted to the ground photo to about 1 m, except the plates 15 to 2, that were measured on the
photo (2009). Numbers read on imagery: 28, 29, 30 and 31 are upside down, and 11 to 27; the others follow from the photo, where the row ends at 1.
The small dark plates of the loop cannot be read and are drawn as they are seen, three dark blocks. The wear is random, always the same.

Metres: a along the runway from its centre (positive to the north-east), x across (positive to the north-west). To keep the number of aprons low,
things that look the same are one shape, joined by lines 6 mm wide. It can be run again: what it wrote before is replaced.

    python reference/tools/old_area.py [--xml PATH] [--write]
"""
import argparse
import math
import random

from shapely.affinity import scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

import no_entry
from letoxml import XML_PATH
from runway import HALF, HEADING, latlon
from saer import clean, insert, text

TAG, FIRST_GROUP = "OLD", 9801
JOIN = .003                                                         # half the width of the lines that join shapes
STONE, DARK = ("5F176ECE", 17.010002), ("27C94335", 18.01)
TAXIWAY = 114, 111, 104                                            # worn concrete of C2, C3, C4, C6 and C61 to C63, all alike in the imagery: fitted on captures, between the runway and the clean concrete
# the simulator shows both surfaces brighter than their tint; tints fitted to the first part of the old runway, already seen in the simulator
BASE, TONE, JOINT, MARK, WORN, PLATE, FRAME, SCUFF = range(-45, -37)


def look(surface, rgb, level, opacity=255, falloff=0):
    return (*surface, rgb, level, opacity, falloff)


def one(shape):
    """A single polygon without holes out of any shape: parts joined, and holes opened, by lines 6 mm wide."""
    parts = [Polygon(p) if isinstance(p, list) else p for p in (shape if isinstance(shape, list) else [shape])]
    g = unary_union(parts)
    parts = sorted((p for p in getattr(g, "geoms", [g]) if p.area > .003), key=lambda p: p.bounds[0])
    done, rest = parts[0], parts[1:]
    while rest:
        k = min(range(len(rest)), key=lambda i: done.distance(rest[i]))
        p, q = nearest_points(done, rest[k])
        size = max(p.distance(q), 1e-6)
        ux, uy = (q.x - p.x) / size * .02, (q.y - p.y) / size * .02
        done = unary_union([done, rest.pop(k), LineString([(p.x - ux, p.y - uy), (q.x + ux, q.y + uy)]).buffer(JOIN, cap_style="flat")])
        done = max(getattr(done, "geoms", [done]), key=lambda s: s.area)
    while done.interiors:
        hole = Polygon(done.interiors[0])
        others = unary_union([LineString(done.exterior.coords)] + [LineString(r.coords) for r in done.interiors[1:]])
        p, q = nearest_points(hole, others)
        size = max(p.distance(q), 1e-6)
        ux, uy = (q.x - p.x) / size * .02, (q.y - p.y) / size * .02
        done = done.difference(LineString([(p.x - ux, p.y - uy), (q.x + ux, q.y + uy)]).buffer(JOIN, cap_style="flat"))
        done = max(getattr(done, "geoms", [done]), key=lambda s: s.area)
    out = done.simplify(.004)
    assert out.is_valid and out.geom_type == "Polygon" and not out.interiors
    return [tuple(p) for p in out.exterior.coords[:-1]]


def each(name, style, shapes, gap=2.5):
    """One apron for each group of shapes that are closer than this: a joining line would be seen."""
    g = unary_union([Polygon(p) if isinstance(p, list) else p for p in shapes])
    parts = list(getattr(g, "geoms", [g]))
    zones = unary_union([p.buffer(gap / 2) for p in parts])
    return [(name, style, one([p for p in parts if z.intersects(p)])) for z in getattr(zones, "geoms", [zones])]


def line(points, wide):
    return LineString(points).buffer(wide / 2, cap_style="flat", join_style="mitre")


def streaks(rnd, zone, count, wide, long, along=False):
    """Chips and scuffs inside a rectangle, as in the NO ENTRY signs: rows of streaks, each on a joining line. `along`: streaks in the direction of a."""
    a0, x0, a1, x1 = zone.bounds
    turned = (lambda p: (p[1], p[0])) if along else (lambda p: p)
    if along:
        a0, x0, a1, x1 = x0, a0, x1, a1
    rows = max(1, round((x1 - x0) / 1.05))
    parts = [Polygon([turned(p) for p in ((a0 + .01, x0), (a0 + .01 + 2 * JOIN, x0), (a0 + .01 + 2 * JOIN, x1), (a0 + .01, x1))])]
    for k in range(rows):
        at = x0 + (k + .5) * (x1 - x0) / rows
        parts.append(Polygon([turned(p) for p in ((a0, at - JOIN), (a1, at - JOIN), (a1, at + JOIN), (a0, at + JOIN))]))
        for _ in range(count):
            c, w, up, down = rnd.uniform(a0, a1), rnd.uniform(*wide) / 2, rnd.uniform(*long), rnd.uniform(*long)
            parts.append(Polygon([turned(p) for p in ((c - w, at + up * .3), (c + w * .3, at + up), (c + w, at - down * .3), (c - w * .3, at - down))]))
    return unary_union(parts).intersection(zone)


def stripes(rnd, name, zones, count):
    """Long faint stripes, light and dark, so that the pavement is not flat: two shapes."""
    out = []
    for rgb, opacity in (((166, 160, 146), 34), ((84, 79, 72), 34)):
        parts = []
        for zone in zones:
            a0, x0, a1, x1 = zone
            for _ in range(count):
                size, w = rnd.uniform(.15, .6) * (a1 - a0), rnd.uniform(.5, 2.2)
                a, x = rnd.uniform(a0, a1 - size), rnd.uniform(x0 + 1.5, x1 - 1.5)
                parts.append(Polygon([(a, x), (a + size * .4, x - w * .6), (a + size, x), (a + size * .6, x + w * .6)]))
        out.append((name, look(STONE, rgb, TONE, opacity), one(parts)))
    return out


def slabs(rnd, name, zones, level, opacity=30):
    """Slabs of another tone: dark ones and light ones, a shape of each. zones: (a from, a to, x limits of the lanes, share of slabs, how dark)"""
    dark, light = [], []
    for a0, a1, lanes, share, bias in zones:
        for x0, x1 in zip(lanes, lanes[1:]):
            at = a0
            while at < a1 - 1:
                size = min(rnd.choice((3.8, 5.7, 7.6, 11.4)), a1 - at)
                if rnd.random() < share:
                    cut = rnd.choice((0, 0, .35, .5)) * (x1 - x0)
                    (dark if rnd.random() < bias else light).append(box(at, x0 + cut, at + size, x1))
                at += size
    return ([(name, look(STONE, (74, 69, 62), level, opacity), q) for q in shapes(dark)]
            + [(name, look(STONE, (176, 169, 148), level, opacity), q) for q in shapes(light)])


def shapes(parts, most=70):
    """Groups of neighbours, each as one shape, so that none has too many points."""
    parts = sorted(parts, key=lambda p: p.bounds[0])
    n = max(1, math.ceil(len(parts) / most))
    return [one(parts[len(parts) * k // n:len(parts) * (k + 1) // n]) for k in range(n)]


def blob(rnd, a, x, long, wide, n=9):
    return Polygon([(a + long / 2 * math.cos(2 * math.pi * k / n) * rnd.uniform(.55, 1.1), x + wide / 2 * math.sin(2 * math.pi * k / n) * rnd.uniform(.55, 1.1))
                    for k in range(n)]).buffer(0)


def stains(rnd, zones):
    """zones: (a from, x from, a to, x to, how many, length, width)"""
    return [blob(rnd, rnd.uniform(a0, a1), rnd.uniform(x0, x1), rnd.uniform(.4, 1) * size, rnd.uniform(.4, 1) * wide) for a0, x0, a1, x1, n, size, wide in zones for _ in range(n)]


def soft(name, surface, rgb, level, opacity, blobs, most=40):
    """Stains that fade towards their edge, as one inside another. A soft edge (falloff) would widen the lines that join them: seen in the simulator."""
    return [(name, look(surface, rgb, level, round(opacity * .58)), q) for size in (1, .62) for q in shapes([scale(b, size, size) for b in blobs], most)]


def crack(rnd, a, x, long, across=True, wide=.05):
    pts, d = [(a, x)], 0
    while d < long:
        step = rnd.uniform(.5, 1.3)
        d += step
        side = rnd.uniform(-.35, .35)
        a, x = (a + side, x + step) if across else (a + step, x + side)
        pts.append((a, x))
    return LineString(pts).buffer(wide / 2 * rnd.uniform(.7, 1.5), cap_style="flat", join_style="mitre", mitre_limit=2)


def broken(rnd, a0, a1, x, share, wide=(.03, .13)):
    """A joint along the runway that is seen in pieces."""
    out, at = [], a0
    while at < a1 - .5:
        size = min(rnd.uniform(1.5, 14), a1 - at)
        if rnd.random() < share:
            w = rnd.uniform(*wide)
            out.append(Polygon([(at, x - .02), (at + size * .3, x - w), (at + size * .7, x - w * .6), (at + size, x - .02), (at + size, x + .02),
                                (at + size * .6, x + w), (at + size * .2, x + w * .5), (at, x + .02)]))
        at += size
    return out


def rough(points, rnd, by=.45, step=7):
    """The same outline with an uneven edge, as where grass eats the pavement."""
    out = []
    for p, q in zip(points, points[1:] + points[:1]):
        n = max(1, round(math.dist(p, q) / step))
        nx, ny = (q[1] - p[1]) / math.dist(p, q), (p[0] - q[0]) / math.dist(p, q)
        for k in range(n):
            d = rnd.uniform(-by, by) if k else 0
            out.append((p[0] + (q[0] - p[0]) * k / n + nx * d, p[1] + (q[1] - p[1]) * k / n + ny * d))
    return out


def fray(points, rnd, by=.6):
    """An uneven edge like the one water leaves: big and small waves."""
    return rough([p for p in rough(points, rnd, by, 2.2)], rnd, by * .35, .9)


def damp(name, surface, rgb, zones, rnd, levels, opacity, step, by):
    """Zones of earth, one inside another so that they fade: no soft edge, that would widen the cuts."""
    out = []
    for k, level in enumerate(levels):
        inside = [p for z in zones for p in getattr(Polygon(z).buffer(-step * k), "geoms", [Polygon(z).buffer(-step * k)]) if p.area > .15]
        for p in inside:
            q = Polygon(fray(list(p.simplify(.05).exterior.coords[:-1]), rnd, min(by, p.area ** .5 * .12))).buffer(0)
            out.append((name, look(surface, rgb, level, opacity), one(max(getattr(q, "geoms", [q]), key=lambda s: s.area))))
    return out


def weeds(rnd, share=1, big=1):
    """Uneven clumps along the joints, as seen from above. The plants themselves will be 3D."""
    out = []
    for path, cover, size in WEEDS:
        path, at = LineString(path), 0
        while at < path.length:
            thick = rnd.uniform(.25, 1.25) * size * big                 # a stretch with plants, thicker or thinner, then a gap
            end = at + rnd.uniform(.8, 3.2) * size
            while at < min(end, path.length):
                p, s = path.interpolate(at), thick * rnd.uniform(.5, 1.1)
                out.append(blob(rnd, p.x + rnd.gauss(0, .17) * size, p.y + rnd.gauss(0, .17) * size, s, s * rnd.uniform(.4, 1.1), 6))
                at += max(.12, s * rnd.uniform(.4, .8))
            at += rnd.expovariate(1) * (1.02 - cover * share) * 3 * size
    return out


def earth():
    rnd = random.Random(89)
    out = damp("parking sand", STONE, (148, 140, 114), [SAND, SAND_NORTH], rnd, (TONE, TONE, JOINT), 85, 1.1, .9)
    out += each("parking pale slab", look(STONE, (158, 150, 127), MARK, 225), [Polygon(q) for q in PALE_SLABS], .05)
    out += damp("parking damp earth", STONE, (108, 96, 69), DAMP, rnd, (MARK, WORN, PLATE), 98, .4, .7)
    band = Polygon(DAMP[0]).buffer(-.3)
    wet = [q for b in stains(rnd, [(-3525, -298, -3500, -243, 150, 4.5, 2.6), (-3500, -298, -3451, -284, 110, 5, 2)])
           for q in [b.intersection(band)] if q.geom_type == "Polygon" and q.area > .3]
    out += [("parking wet earth", look(STONE, rgb, FRAME, 58), q) for rgb, part in (((80, 69, 49), wet[::2]), ((138, 126, 98), wet[1::2])) for q in shapes(part, 45)]
    out += [("parking weeds", look(DARK, (66, 58, 32), FRAME, 105), q) for q in shapes(weeds(rnd, .8, 1.7), 110)]
    return out + [("parking weeds", look(DARK, (24, 19, 8), SCUFF, 215), q) for q in shapes(weeds(rnd), 110)]


def turn(side, low, a=180, b=270, step=6):
    """The bend of the old taxiway: radius where it goes to the runway and where it goes along it."""
    n = round(abs(b - a) / step)
    out = []
    for k in range(n + 1):
        t = math.radians(a + (b - a) * k / n)
        r = side + (low - side) * (a + (b - a) * k / n - 180) / 90
        out.append((BEND[0] + r * math.cos(t), BEND[1] + r * math.sin(t)))
    return out


BEND = (-3480, -250)
EAST = -2790                                                        # goes under the end of our C6
JOINT_04 = -HALF - 448.9                                            # where the part drawn by runway_wear.py ends
ISLAND = [(-3514, -266), (-3512, -256), (-3505, -248), (-3498, -243.5), (-3478, -242.5), (-3463, -243.5), (-3457.5, -250), (-3456.5, -262),
          (-3456.8, -278), (-3459, -285), (-3465, -289.5), (-3482, -290), (-3497, -286.5), (-3508, -279.5)]
# Earth on the loop, all of it seen on imagery: dry sand around the island, a damp band on it, pale slabs to the south and weeds in the joints
SAND = [(-3533, -234), (-3520, -233), (-3500, -234.5), (-3480, -235), (-3462, -236), (-3456, -241), (-3453.5, -249), (-3453, -262), (-3452.5, -278),
        (-3456.5, -278), (-3456.5, -262), (-3457.5, -250), (-3463, -243.8), (-3478, -242.8), (-3498, -243.8), (-3505, -248), (-3512, -256), (-3514, -266),
        (-3508, -279.5), (-3497, -286.5), (-3482, -290), (-3465, -289.5), (-3459, -285), (-3451, -286), (-3450, -296.5), (-3459, -299), (-3466, -301),
        (-3474, -302.5), (-3480, -303.5), (-3491, -303), (-3502, -300), (-3512, -294.5), (-3521, -288), (-3529, -279), (-3535, -268), (-3538.5, -256),
        (-3539.5, -246), (-3539, -238)]
SAND_NORTH = [(-3531, -204), (-3526, -204.5), (-3517, -206.6), (-3500, -207.2), (-3466, -207.4), (-3466, -209), (-3476, -211), (-3486, -214.5), (-3496, -216.6),
              (-3508, -215.8), (-3517, -216), (-3522, -213.5), (-3528, -209.5)]
DAMP = [[(-3500, -243.3), (-3505, -242.8), (-3508, -245), (-3513, -249), (-3518, -253), (-3521, -259), (-3522.5, -266), (-3524, -272), (-3525.6, -273.5),
         (-3522, -278), (-3518, -282), (-3514, -286), (-3510, -290.2), (-3505, -292.5), (-3498, -296), (-3488, -297.6), (-3478, -297.4), (-3468, -296.3),
         (-3461, -293.8), (-3458, -295.4), (-3451.5, -296), (-3450.3, -291.5), (-3453, -286.5), (-3456, -284.3), (-3459, -287), (-3463, -291.5),
         (-3473, -293), (-3484, -293), (-3496, -290.6), (-3508.6, -287), (-3513, -280.5), (-3516, -275), (-3517.2, -268), (-3516, -262), (-3512.8, -257),
         (-3507, -251), (-3502, -246.6)],
        [(-3498, -243.5), (-3491, -242.7), (-3484, -242.2), (-3472, -242.3), (-3466, -243), (-3461, -243.2), (-3457.6, -246.5), (-3455.6, -251), (-3455, -256),
         (-3456.8, -257), (-3457.8, -250), (-3463, -244), (-3478, -243)],
        [(-3456.3, -262), (-3452.3, -262), (-3452.3, -267), (-3453.6, -272.5), (-3456, -274)], [(-3452.6, -273.8), (-3449.2, -273), (-3449, -276.6), (-3452.4, -278)],
        [(-3530, -204.2), (-3526, -204.5), (-3517, -206.6), (-3500, -207.2), (-3487, -207.4), (-3487, -208.6), (-3496, -209), (-3508, -209.6), (-3517, -209.7),
         (-3524, -208.7), (-3528, -207.4)],
        [(-3521.6, -210.6), (-3518.7, -210.6), (-3517.3, -215.3), (-3519.6, -214.6)], [(-3516, -211.4), (-3510.8, -211), (-3511, -213.6), (-3514.5, -213)],
        [(-3508.5, -211.2), (-3504.8, -211), (-3505, -212.6), (-3500, -214), (-3505.5, -214)],
        [(-3540, -232), (-3537, -231.4), (-3537.4, -235.6), (-3539, -234.4)], [(-3536.4, -230.3), (-3533.8, -230.4), (-3534, -233.6), (-3533.8, -236.8), (-3535.4, -236.6)],
        [(-3529, -231.8), (-3525.5, -231.4), (-3523.8, -232.1), (-3527, -232.5)], [(-3529.6, -235.4), (-3526.8, -235.1), (-3527.6, -236.3), (-3529.4, -236.4)],
        [(-3530.5, -242.4), (-3529.2, -241.6), (-3529.6, -244), (-3530.4, -244.6)], [(-3530.6, -247), (-3529.5, -246.8), (-3529.6, -249.3), (-3530.8, -249.2)],
        [(-3461, -243.4), (-3457.5, -242.8), (-3456.8, -244.6), (-3455.2, -247.4), (-3457.4, -247.4)],
        [(-3420, -275.2), (-3416, -272.8), (-3411.5, -275.3), (-3414, -278.2), (-3418, -278)], [(-3418, -281), (-3413, -279.5), (-3411, -281), (-3416, -283.5)],
        [(-3382, -276), (-3380, -274.3), (-3378, -276), (-3380, -277.3)]]
PALE_SLABS = [[(-3509.8, -291.3), (-3502.3, -295.3), (-3503.4, -298.1), (-3510.7, -294.1)], [(-3508.2, -285.7), (-3504, -287.8), (-3504, -288.6), (-3508.2, -286.9)],
              [(-3500.2, -295.1), (-3492.5, -297.9), (-3486.6, -298.5), (-3480.1, -298.5), (-3480.1, -302.9), (-3490.8, -301.6), (-3496.3, -300.6), (-3501.7, -298.9)]]
# weeds: along these lines, how much of the line they cover, their size
WEEDS = [([(-3509.6, -279.5), (-3508.9, -283), (-3509, -289.5)], .95, 1), ([(-3497, -286.3), (-3497.6, -289.4), (-3496.6, -292)], .95, 1.1),
         ([(-3507.5, -290.2), (-3501, -293), (-3497, -294.7), (-3490, -296.3), (-3482.5, -297.2)], .75, .6), ([(-3475, -297), (-3469, -295), (-3465, -292.3), (-3462.7, -290.3)], .95, .5),
         ([(-3503, -287.3), (-3499.5, -289)], .85, .7), ([(-3492, -290.3), (-3486, -291.2), (-3480, -291.9)], .7, .5), ([(-3494.8, -291.4), (-3493, -293), (-3490.5, -293.4)], .8, .8),
         ([(-3489.5, -293.4), (-3488, -293.6)], 1, 1.5), ([(-3486.4, -293.8), (-3476.8, -294.2)], .95, 1.7), ([(-3473.5, -291.8), (-3464, -291.6)], .4, .6),
         ([(-3512, -290.6), (-3510.4, -291.4)], .7, .9), ([(-3510.8, -294.6), (-3509.3, -290.5)], .8, .3), ([(-3502.8, -295.6), (-3501.6, -297.2)], 1, 1.1),
         ([(-3502.1, -300), (-3501.7, -296)], .9, .4), ([(-3510.4, -294.8), (-3503.6, -298.6)], .6, .5), ([(-3491.8, -299.3), (-3491.2, -301)], 1, 1), ([(-3490.8, -303), (-3491, -299)], .7, .25),
         ([(-3480.4, -299.2), (-3480, -301.6)], 1, 1.1), ([(-3479.8, -304), (-3479.5, -295)], .8, .3), ([(-3474.8, -300.4), (-3473.5, -301.7)], 1, .8),
         ([(-3468.6, -295.4), (-3468, -296.8)], 1, .9), ([(-3464, -296.2), (-3461, -294.8)], .7, .8), ([(-3471, -300), (-3466, -298)], .4, .5), ([(-3484, -299), (-3484, -302.5)], .5, .3),
         ([(-3500, -300.4), (-3493, -301.4)], .3, .4), ([(-3506, -240.6), (-3486, -240.8)], .4, .55), ([(-3484, -240.7), (-3460, -240.9)], .55, .6), ([(-3498.6, -237.8), (-3497.6, -240.4)], .9, .7),
         ([(-3493, -237.2), (-3485.6, -236.6)], .5, .5), ([(-3477, -237), (-3473.5, -239.8)], .9, .8), ([(-3529.8, -250), (-3529.6, -254), (-3528.4, -257.3)], .8, .6),
         ([(-3527, -239.8), (-3513, -240.2)], .4, .5), ([(-3511, -239.4), (-3508.4, -239.2)], .7, .8), ([(-3521.8, -264), (-3522, -269)], .6, .6), ([(-3520, -252.5), (-3514, -247.8)], .4, .5),
         ([(-3515, -278.6), (-3513.8, -279.4)], 1, .8), ([(-3516.4, -281), (-3509.6, -282.5)], .3, .4), ([(-3509.6, -206.6), (-3509.6, -212.6)], .8, .6), ([(-3505, -213.6), (-3493.5, -214.6)], .6, .5),
         ([(-3526, -205.4), (-3519, -209.6)], .5, .6), ([(-3515.8, -211.4), (-3514.2, -214.6)], .6, .3), ([(-3457.5, -293.6), (-3456.4, -292.6)], 1, .8), ([(-3448.9, -272), (-3448.9, -279)], .5, .4),
         ([(-3418.5, -276), (-3412.5, -276.4)], .35, .6), ([(-3417, -281.4), (-3412.5, -281)], .35, .6)]

RUNWAY_OUTLINE = [(-3590, -30), (-3576, -30), (-3545, -30), (-3470, -30), (-3258, -30), (-2760, -30.5), (-2600, -31.5), (-2420, -32), (-2411, -41), (-2402, -48),
                  (-2394, -50), (-2362, -50), (-2350, -41), (-2338, -32.6), (JOINT_04 + 8, -32.6), (JOINT_04 + 8, 33), (-2400, 32.7), (-2600, 32), (-2760, 31),
                  (-3258, 31), (-3560, 31), (-3590, 30.3)]
CORNER = [(-3578, -28), (-3578, -64), (-3526.5, -64), (-3513, -63), (-3500, -60), (-3493, -56.5), (-3485, -49.5), (-3476, -40), (-3470, -31), (-3469, -29)]
# connector, bend and row of stands; the loop is cut in two through the island
LOOP_NORTH = [(-3578, -60), (-3578, -262), (-3514, -266), (-3512, -256), (-3505, -248), (-3498, -243.5), (-3478, -242.5), (-3463, -243.5), (-3457.5, -250),
              (-3456.5, -266), (-3347.5, -266), (-3348, -240), (-3350, -230), (-3355, -220), (-3363, -212.5), (-3374, -208), (-3400, -207.4), (-3500, -207),
              (-3521, -205.5), (-3526.5, -199), (-3526.5, -60)]
LOOP_SOUTH = turn(98, 90.5) + [(EAST, -340.5), (EAST, -297), (-2846, -292), (-2920, -291.5), (-3000, -291.5), (-3135, -290.5), (-3300, -290.6),
              (-3322, -293), (-3333, -293.5), (-3340, -292), (-3346, -285), (-3348, -278), (-3347.5, -262), (-3456.5, -262), (-3456.8, -278), (-3459, -285),
              (-3465, -289.5), (-3482, -290), (-3497, -286.5), (-3508, -279.5), (-3514, -266), (-3517, -250)]

PLATES = ([(27 - k, a) for k, a in enumerate((-3436.7, -3413.6, -3390.5, -3367.4, -3334, -3313.7, -3293.4, -3272, -3251.6, -3231.2, -3210.8, -3190.6, -3170, -3149.4,
                                              -3129.3, -3108.8, -3088.3, -3067.6, -3047, -3026.5, -3006, -2985, -2962, -2935.7, -2909.5, -2883.5, -2857.2))])
TURNED = [(28, -3436.4), (29, -3413.4), (30, -3390.2), (31, -3367)]
ROW, UPPER = -319.8, -231.1
WIDE, HIGH, SIDE, END = 3.0, 4.2, .22, .42                          # plate and its frame
SMALL = [(a, -263.2) for a in (-3434, -3411, -3387.8, -3364.6)] + [(a, -281.2) for a in (-3439, -3392.8, -3369.7)]
STANDS = (-3436.6, -3413.5, -3390.4, -3367.2)
SIGN = (-3557.9, -66.1)                                             # NO ENTRY, read when going to the old runway


SLAB_CROSS = (-3868.6, -3814.7, -3753.9, -3692.9, -3632.2, -3591.8)     # end of the slabs and joints across
SLAB_JOINTS = (25.8, 21.8, 17.8, 13.8, 9.8, 5.8, 2, -2.2, -6.4, -10.6, -14.7, -18.8, -22.8, -26.9)     # joints along


def runway(rnd):
    asphalt, pale = (76, 78, 75), (150, 148, 138)
    out = [("runway shoulders", look(STONE, (127, 122, 107), BASE), rough(RUNWAY_OUTLINE, rnd)),
           ("runway corner", look(STONE, (144, 140, 122), BASE), CORNER),
           ("runway slabs", look(STONE, (137, 131, 114), BASE), rough([(-3869, -30), (-3588, -30), (-3588, 30.3), (-3869, 30)], rnd)),
           ("runway concrete", look(STONE, (144, 140, 122), TONE, 255, .4), [(-3587, -29.3), (-3258.2, -29.3), (-3258.2, 30.3), (-3587, 30.3)]),
           ("runway asphalt", look(DARK, asphalt, TONE), [(-3258.3, -21.3), (JOINT_04, -21.3), (JOINT_04, 21.3), (-3258.3, 21.3)])]
    out += stripes(rnd, "runway stripe", [(-3868, -29, -3580, 29), (-3570, -28, -3262, 28), (-3250, -20, -2280, 20)], 7)
    for up in (1, -1):
        out.append(("runway edge line", look(STONE, (186, 182, 168), MARK, 165), [(-3526.5, up * 21.5), (JOINT_04, up * 21.5), (JOINT_04, up * 22.3), (-3526.5, up * 22.3)]))
        x = sorted((up * 10, up * 19))
        out.append(("runway erased", look(DARK, (66, 60, 70), JOINT, 95), [(-3165, x[0]), (-3115, x[0]), (-3115, x[1]), (-3165, x[1])]))

    def chevron(tip, w=1.35):
        return [(tip, 0), (tip - 22.6, 22.6), (tip - 22.6 - w, 22.6), (tip - w, 0), (tip - 22.6 - w, -22.6), (tip - 22.6, -22.6)]

    out += [("runway chevron", look(STONE, (222, 211, 122), MARK), chevron(t)) for t in (-2388, -2358, -2327.6, -2297.5)]
    gone = [Polygon(chevron(t, .7)).intersection(box(-4000, -20.5, 0, 20.5)) for t in (-2418, -2448, -2478.5, -2508.5, -2538.5, -2568.5, -2598.5, -2629, -2659)]
    out.append(("runway erased chevrons", look(DARK, (34, 34, 34), JOINT, 150), one(gone)))
    out += each("runway old dashes", look(STONE, pale, JOINT, 95), [box(a, -.2, a + 30, .2) for a in (-2651, -2590.5, -2530, -2470)] + [box(-2664, -9.4, -2641, -8.9)])
    dark = [box(a, -.4, a + 30, .4) for a in (-3136, -3076, -3016, -2956, -2896, -2831.5)] + [box(-2813.5, 9.6, -2788.5, 10.8), box(-2813.5, -10.4, -2788.5, -9.2)]
    out += each("runway erased dashes", look(DARK, (34, 34, 34), JOINT, 150), dark + [box(-2969, 12.6, -2944, 13.4), box(-2969, -10.8, -2944, -10)])
    out += each("runway old dashes", look(STONE, (176, 173, 158), JOINT, 130), [box(a, -.35, a + size, .35) for a, size in ((-3494, 30.5), (-3433, 23), (-3372, 28), (-3311, 42))])
    out += each("runway erased bars", look(DARK, (58, 53, 46), JOINT, 200), [box(-3263.8, x - .75, -3259, x + .75) for x in (16.4, 13.2, 10, -10, -13.5, -17)])
    out.append(("runway VOR cable", look(STONE, (176, 171, 158), MARK, 200), [(-3231, -9.5), (-3230, -9.5), (-3230.2, -22), (-3231.2, -22)]))

    for (a, x), size, opacity in (((-2783, -.4), 1.6, 245), ((-3084, -.9), 1.6, 235), ((-3382.4, -1), 1.6, 110)):
        out.append(("runway closed", look(STONE, (186, 183, 171), MARK, opacity), one([line([(a - 17.8, x - 7.4), (a + 17.8, x + 7.4)], size),
                                                                                     line([(a - 17.8, x + 7.4), (a + 17.8, x - 7.4)], size)])))
    out.append(("runway slab", look(STONE, (135, 131, 119), JOINT), [(-2759, 31), (-2755.6, 31), (-2752.8, -30.5), (-2756.2, -30.5)]))
    out.append(("runway net barrier", look(DARK, (92, 84, 74), MARK, 235), [(-2765.7, -13.8), (-2761.8, -13.8), (-2761.8, 14.4), (-2765.7, 14.4)]))
    rows = [box(a, x, a + 1.05, x + .95) for a in (-2765.1, -2763.4) for x in (-13.3 + 1.6 * k for k in range(17))]
    out.append(("runway net barrier", look(STONE, (152, 132, 120), WORN, 180), one(rows)))
    out.append(("runway net barrier", look(DARK, (48, 44, 38), MARK, 170), [(-2766.2, -13.8), (-2766, -13.8), (-2766, -30), (-2766.2, -30)]))
    out.append(("runway trench", look(STONE, (178, 172, 156), MARK, 225), [(-2857.6, 33), (-2856.7, 33), (-2856.2, -31.5), (-2857.1, -31.5)]))
    spill = [box(-2857 + rnd.uniform(-2.6, 1.6), x, -2857 + rnd.uniform(1.8, 3.2), x + rnd.uniform(.4, 2.2)) for x in (-20.4, -17.6, -14, -8, -4, -.6, 3.4, 5.2, 14, 18.8)]
    out.append(("runway trench spill", look(STONE, (150, 146, 134), JOINT, 90), one([box(-2857.4, -20.5, -2856.4, 21)] + spill)))
    discs = [Point(-3110.5, x).buffer(1.15, 5) for x in (18.6, 11.1, 3.6, -3.9, -11.4, -18.9)]
    out.append(("runway old cable discs", look(STONE, (178, 172, 112), MARK, 170), one(discs + [box(-3110.62, -21, -3110.38, 21)])))

    middle = (21.2, 17.5, 13.9, 10.2, 6.6, 2.9, -2.6, -6.3, -10, -13.6, -17.4, -21.1)
    out.append(("runway old threshold", look(STONE, (176, 174, 161), MARK, 215), one([box(-3557.6, x - .95, -3527.2, x + .95) for x in middle])))
    bare = []                                                       # four bars are almost gone at their east end; the rest only have a few chips
    for x, n, few in zip(middle, (0, 0, 3, 3, 0, 0, 0, 0, 0, 0, 6, 5), (4, 7, 10, 10, 3, 9, 3, 12, 12, 12, 16, 14)):
        for _ in range(few):
            a, y = rnd.uniform(-3556, -3529), x + rnd.uniform(-.8, .8)
            bare.append(blob(rnd, a, y, rnd.uniform(.4, 2.2), rnd.uniform(.15, .6)).intersection(box(-3557.6, x - .95, -3527.2, x + .95)))
        if n:
            bare.append(streaks(rnd, box(-3541, x - .9, -3527.3, x + .9), n, (.15, .7), (.15, 1.4), True))
            bare.append(streaks(rnd, box(-3551, x - .9, -3541, x + .9), 1, (.15, .6), (.15, 1), True))
    out += [("runway old threshold wear", look(STONE, (108, 102, 88), WORN, 165), q) for q in shapes(bare, 34)]
    out += each("runway old number", look(STONE, (170, 167, 155), MARK, 200), [box(-3515.2, 1.8, -3505.6, 4.8), box(-3515.2, -4.6, -3505.6, -1.5)])
    out += each("runway old number erased", look(DARK, (52, 46, 38), WORN, 220), [box(-3513.2, 2.6, -3507.4, 4), box(-3513.2, -3.6, -3510, -1.6), box(-3508.4, -4.4, -3507.6, -2.2)], 1.2)
    # joints of the oldest slabs. In reality they show because weeds grow in them: that is for plants (SLAB_JOINTS, SLAB_CROSS), only the joint is drawn
    for k, (a, b) in enumerate(zip(SLAB_CROSS, SLAB_CROSS[1:])):
        shift = max(0, k - 2) * .35 + .05
        part = [box(b - .06, -29.6, b + .06, 2)]
        for x in SLAB_JOINTS:
            part += [box(a + .3, x + shift - .02, b, x + shift + .02)] + broken(rnd, a + .3, b, x + shift, .95 if x < 3 else .8 if k < 1 else .45, (.04, .19) if k < 2 else (.03, .13))
        for _ in range(12 if k < 4 else 4):                         # cracks from joint to joint
            n = rnd.choice((6, 7, 8, 9, 10, 11, 12, 13, 2, 0))
            part.append(crack(rnd, rnd.uniform(a + 2, b - 2), SLAB_JOINTS[n] + shift, rnd.choice((1.5, 3.4, 3.4)), wide=.09))
        out.append(("runway slab joints", look(DARK, (40, 37, 30), JOINT, 170), one(part)))
    lanes = (-30, -22.5, -15.2, -7.5, .2, 7.8, 15.6, 22.3, 30)
    out += slabs(rnd, "runway worn slab", [(-3868, -3592, (-30, -22.8, -14.7, -6.4, 2, 9.8, 17.8, 25.8, 30), .32, .55)], TONE)
    out += slabs(rnd, "runway worn slab", [(-3576, -3262, lanes, .3, .5), (-3526, -3262, (7.8, 11.5, 15.6, 22.3), .42, .85), (-3576, -3532, (-60, -52, -44, -37, -30), .35, .5)], JOINT, 36)
    grey = stains(rnd, [(-3795, 8, -3690, 27, 9, 34, 12), (-3700, 4, -3600, 24, 6, 26, 9), (-3590, -28, -3572, 28, 6, 9, 14)])
    out += soft("runway stain", STONE, (100, 95, 92), TONE, 62, grey)
    dusty = stains(rnd, [(-3842, -2, -3824, 11, 5, 14, 7), (-3865, -28, -3600, -20, 9, 22, 5), (-3570, 23, -3270, 29, 10, 26, 4)])
    out += soft("runway dust", STONE, (164, 155, 128), TONE, 95, dusty)
    dirty = stains(rnd, [(-3520, 8.5, -3265, 15.5, 34, 5, 4), (-3525, 16, -3270, 28, 16, 5, 3), (-3520, -28, -3270, -8, 16, 6, 3)])
    out += soft("runway stain", DARK, (62, 57, 48), JOINT, 60, dirty)
    seams = [q for x in lanes[1:-1] for q in [box(-3570, x - .02, -3258.5, x + .02)] + broken(rnd, -3570, -3258.5, x, .5, (.03, .08))]
    out += [("runway seams", look(DARK, (48, 45, 38), JOINT, 110), q) for q in shapes(seams, 110)]

    # asphalt, a little lighter towards the edges: strips of the paving machine, seams, patches along the seam at 10.5 m, earth blown over the edges
    for x0, x1, rgb, opacity in ((13, 21.2, (88, 85, 74), 45), (-21.2, -14, (92, 88, 76), 70), (-9.5, 7.5, (64, 68, 68), 60), (7.5, 10.4, (92, 90, 80), 60)):
        out.append(("runway asphalt strip", look(DARK, rgb, JOINT, opacity, .5), [(-3258, x0), (JOINT_04, x0), (JOINT_04, x1), (-3258, x1)]))
    seams = [q for x in (17.4, 13.6, 10.6, 4, -3.6, -10.9, -17) for q in [box(-3258, x - .015, JOINT_04, x + .015)] + broken(rnd, -3258, JOINT_04, x, .45, (.03, .1))]
    seams += [crack(rnd, rnd.uniform(-3250, -2300), -21, 42, wide=.05) for _ in range(7)]
    seams += [crack(rnd, rnd.uniform(-3250, -2300), rnd.choice((-17, -10.9, -3.6, 4)), rnd.uniform(4, 11), wide=.05) for _ in range(12)]
    out += [("runway seams", look(DARK, (22, 22, 22), JOINT, 95), q) for q in shapes(seams, 90)]
    spots = [blob(rnd, a, x + rnd.uniform(-.2, .2), rnd.uniform(.4, 3), rnd.uniform(.25, .6)) for x, n in ((10.7, 80), (17.4, 20), (-10, 26), (-17.2, 16))
             for a in (rnd.uniform(-3250, -2300) for _ in range(n))]
    out += [("runway asphalt patches", look(DARK, (24, 23, 23), JOINT, 165), q) for q in shapes(spots, 60)]
    pale = [Polygon([(a, x), (a + size * .4, x - w), (a + size, x), (a + size * .6, x + w)]) for _ in range(46)
            for a, x, size, w in ((rnd.uniform(-3250, -2340), rnd.uniform(-19, 19), rnd.uniform(12, 60), rnd.uniform(.08, .45)),)]
    out += [("runway asphalt worn", look(STONE, (118, 114, 106), JOINT, 70), q) for q in shapes(pale, 46)]
    for up in (1, -1):
        edge, at = [], -3258
        while at < JOINT_04:
            edge.append((at, up * (21.3 - rnd.uniform(.05, 1.5) * rnd.random())))
            at += rnd.uniform(2, 9)
        out.append(("runway blown earth", look(STONE, (134, 124, 102), JOINT, 120, .5), [(-3258, up * 21.6)] + edge + [(JOINT_04, up * 21.3), (JOINT_04, up * 21.6)]))
    out += each("runway slab joints", look(DARK, (40, 37, 30), JOINT, 130), [box(-3588.1, -5, -3587.9, 29.5), line([(-3588, 17.6), (-3582, 19.5)], .2),
                                                                         line([(-3579.8, -10), (-3579.4, 16)], .12), line([(-3571.2, -13), (-3571, 28)], .15)])
    fan = [[(-3520, -37), (-3513, -39), (-3506, -58), (-3513, -61)], [(-3499, -32), (-3494, -33), (-3490, -46), (-3496, -54)]]
    out += each("runway stain", look(STONE, (100, 95, 92), TONE, 70, .3), fan, 1)
    out.append(("runway corner joint", look(DARK, (44, 40, 30), JOINT, 150), one([line([(-3530, -61), (-3528, -53), (-3522, -45), (-3514, -37.5), (-3503, -31.5)], .3)])))
    curves = [line([(-3541, -61), (-3538, -52.5), (-3531, -44), (-3522, -37)], .5), line([(-3552, -57), (-3550, -43), (-3546, -32), (-3540, -23)], .3)]
    out += each("runway old curve", look(STONE, (178, 174, 160), MARK, 95), curves)
    out.append(("runway old limit line", look(STONE, (178, 174, 160), MARK, 130), [(-3565, -61.8), (-3539.5, -61.8), (-3539.5, -61.3), (-3565, -61.3)]))
    return out


def parking(rnd):
    grey, yellowish, sand = (131, 126, 110), (141, 136, 114), (112, 100, 72)
    out = [("parking north", look(STONE, grey, BASE), LOOP_NORTH),
           ("parking south", look(STONE, grey, BASE), LOOP_SOUTH),
           ("parking concrete", look(STONE, yellowish, TONE, 215, .3), [(-3449, -214.2), (-3385, -214.2), (-3375, -216.5), (-3365, -222), (-3358, -231), (-3355, -241),
                                                                       (-3355, -283), (-3449, -286)]),
           ("parking lane", look(STONE, (124, 119, 104), TONE, 140, 1.2), [(EAST, -306)] + turn(61, 56, 270, 180) + [(-3541, -64), (-3557, -64)] + turn(77, 76)
            + [(EAST, -326)]),
           ("parking lane", look(STONE, (124, 119, 104), TONE, 140, 1.2), [(-3535, -216), (-3449, -216), (-3449, -236), (-3535, -236)]),
           ("parking edge", look(STONE, (142, 136, 119), TONE, 130, .8), [(EAST, -299), (EAST, -305.5), (-3345, -305.5), (-3318, -299)])]
    out += stripes(rnd, "parking stripe", [(-3330, -338, -2800, -300), (-3445, -300, -3345, -216)], 8)
    joints = []
    for r1, r2, x, wide in ((85.6, 85.7, -335.7, .3), (81, 80.7, -330.7, .18), (76.3, 75.6, -325.6, .22)):
        joints.append(line([(-3480 - r1, -64 if r1 > 85 else -215)] + turn(r1, r2) + [(-2848, x)], wide))
    joints.append(line([(-3330, -305.8), (-2848, -305.8)], .2))
    joints += [box(a - .07, x0, a + .07, x1) for _, a in PLATES for x0, x1 in ((-325.6, ROW - HIGH / 2), (ROW + HIGH / 2, -304))]
    out.append(("parking joints", look(DARK, (50, 47, 36), JOINT, 120), one(joints)))
    lanes = (-340, -335.6, -330.7, -325.6)
    out += slabs(rnd, "parking worn slab", [(-3440, -2850, lanes, .3, .5), (-3440, -2850, (-325.6, -316, -311.5, -305.8), .2, .5), (-3318, -2850, (-305.8, -299), .4, .3)], TONE, 30)
    out += slabs(rnd, "parking worn slab", [(-3448, -3357, (-302, -298, -294, -290.5, -286.5, -279, -271, -263.5, -256.5, -248.5, -241.5, -233, -226, -218), .34, .6)], JOINT, 32)
    seams = [q for x, a in ((-309, -3345), (-311.6, -3440), (-313.8, -3440), (-328.3, -3440)) for q in [box(a, x - .015, -2850, x + .015)] + broken(rnd, a, -2850, x, .5, (.03, .1))]
    seams += broken(rnd, -3440, -2850, -335.7, .7, (.08, .22))
    out += [("parking seams", look(DARK, (46, 43, 34), JOINT, 115), q) for q in shapes(seams, 110)]
    loose = [crack(rnd, rnd.uniform(-3310, -2860), -305, rnd.uniform(2, 6)) for _ in range(34)] + [crack(rnd, rnd.uniform(-3440, -2860), -330.5, rnd.uniform(2, 5)) for _ in range(34)]
    loose += [crack(rnd, rnd.uniform(-3440, -3360), rnd.uniform(-301, -288), rnd.uniform(3, 9), rnd.random() < .5, .08) for _ in range(24)]
    loose += [box(-3449, x - .03, -3356, x + .03) for x in (-302.2, -298, -294.3, -290.5, -286.8, -279.3, -248.5, -241.6)]
    loose += [crack(rnd, -3575 + rnd.uniform(0, 8), rnd.uniform(-240, -70), rnd.uniform(3, 10), False) for _ in range(12)]
    loose += [line([(-3449, -302.2), (-3449, -241.6)], .06), line([(-3356, -302.2), (-3356, -241.6)], .06), line([(-3400, -305.8), (-2848, -305.8)], .04),
              line([(-3440, -330.7), (-2848, -330.7)], .04), line([(-3565.7, -64), (-3565.7, -250)], .04)]
    for zone in (box(-3600, -400, -3520, 0), box(-3452, -304, -3350, -200), box(-3452, -400, -3100, -304), box(-3100, -400, -2800, -304)):
        part = [q.intersection(zone) for q in loose if q.intersects(zone)]
        out.append(("parking cracks", look(DARK, (44, 40, 30), JOINT, 125), one(part)))
    dirty = stains(rnd, [(-3440, -325, -2860, -307, 34, 9, 2.5), (-3448, -300, -3358, -218, 22, 8, 4), (-3570, -300, -3536, -70, 14, 5, 12), (-3530, -238, -3452, -212, 9, 9, 4)])
    out += soft("parking stain", DARK, (66, 60, 50), JOINT, 42, dirty)
    holes = [blob(rnd, a, x, rnd.uniform(.6, 1.8), rnd.uniform(.5, 1.3)) for a, x in ((-3299, -301.5), (-3238, -301.3), (-3239, -331.8), (-3179, -331.9),
                                                                                    (-3424, -249), (-3512, -325.5))]
    out += each("parking holes", look(DARK, (50, 42, 26), WORN, 175), holes)
    marks = [line([(-3537, -225.7), (-3366, -225.7)], .2)] + [box(a - .08, x0, a + .08, x1) for a in STANDS for x0, x1 in ((-241, UPPER - HIGH / 2), (UPPER + HIGH / 2, -225.7))]
    for a in STANDS:
        marks += [box(a - .08, -261.5, a + .08, -254.5), box(a - 3.5, -261.7, a + 3.5, -261.45)]
    for a in STANDS[:1] + STANDS[2:]:
        marks += [box(a - .08, -290, a + .08, -282.5), box(a - 3.5, -282.7, a + 3.5, -282.45)]
    out += each("parking stand lines", look(DARK, (50, 47, 36), JOINT, 135), marks)
    faded = []
    for a in (-3444.3, -3427.5, -3410.3, -3393, -3375.8, -3358.6):          # marks of older stands: half discs, bends and lines
        faded.append(Polygon([(a + 4.8 * math.cos(math.radians(t)), -247.6 + 4.8 * math.sin(math.radians(t))) for t in range(0, 181, 12)]))
        faded += [line([(a, -248), (a, -267.5)], .4), line([(a, -248), (a - 5, -262)], .3)]
        way = [(a - 14 + 14 * math.cos(math.radians(t)), -242.5 + 16.5 * math.sin(math.radians(t))) for t in range(0, 91, 9)]
        faded.append(line(way[:6] if a < -3440 else way, .35))
    out.append(("parking faded marks", look(STONE, (178, 174, 156), MARK, 105), one(faded)))
    # the edge of the row, eaten by grass today, was pavement in 2009: drawn to its old edge to hide the aeroplanes, with a tone of earth
    out.append(("parking verge", look(STONE, sand, TONE, 95, 1), [(-2850, -299), (-2850, -291.5), (-3135, -290.3), (-3300, -290.3), (-3336, -293.6)]))
    out.append(("parking verge", look(STONE, sand, TONE, 95, 1.5), [(-3533.5, -68), (-3526.5, -68), (-3526.5, -197), (-3532, -197)]))
    out += [("parking hidden aeroplane", look(STONE, GROUND, BASE - 1, 255, 2.5), p) for p in
            ([(-3528, -99), (-3528, -139), (-3519, -138), (-3517.5, -120), (-3519, -100)], [(-3581, -97.5), (-3577, -97.5), (-3577, -107.5), (-3581, -107.5)],
             [(-3154, -292), (-3139, -292), (-3140, -288), (-3153, -288)])]
    out += earth()
    for _ in range(170):                                            # keeps the wear of the plates as the author has already seen it
        rnd.random()
    out.append(("parking trench", look(STONE, (170, 164, 148), MARK, 200), [(-2864.2, -291), (-2863.6, -291), (-2863.6, -340), (-2864.2, -340)]))
    out.append(("parking trench", look(STONE, (146, 140, 126), JOINT, 170, .2), [(-2848.4, -294), (-2845, -294), (-2845, -340), (-2848.4, -340)]))
    out += plates(rnd, grey)
    # small plates of the loop, unreadable on imagery
    blocks = [box(a + d - .27, x - .5, a + d + .27, x + .5) for a, x in SMALL for d in (-.68, 0, .68)]
    out += each("parking small plates", look(DARK, (34, 31, 18), MARK, 215), blocks)
    return out


GROUND = (74, 61, 44)                                               # tint that gives the brown of the ground photo there


def plates(rnd, grey):
    """The plates of a row are one shape, joined under the dark line of each stand and the one that goes along the row."""
    out, scuffs = [], []
    lower, upper = [(n, a, ROW, 1) for n, a in PLATES], [(n, a, UPPER, -1) for n, a in TURNED]
    for row in [lower[k:k + 9] for k in range(0, len(lower), 9)] + [upper]:
        along = -325.55 if row[0][3] > 0 else -225.7
        joins = [box(row[0][1] - JOIN, along - JOIN, row[-1][1] + JOIN, along + JOIN)]
        joins += [box(a - JOIN, *sorted((along, x - up * (HIGH / 2 - .02)))[:1], a + JOIN, sorted((along, x - up * (HIGH / 2 - .02)))[1]) for _, a, x, up in row]
        yellow, dark = list(joins), list(joins)
        for number, a, x, up in row:
            whole = box(a - WIDE / 2, x - HIGH / 2, a + WIDE / 2, x + HIGH / 2)
            inside = box(a - WIDE / 2 + SIDE, x - HIGH / 2 + END, a + WIDE / 2 - SIDE, x + HIGH / 2 - END)
            yellow.append(whole)
            dark += [whole.difference(inside)] + [scale(Polygon(p), xfact=.74, origin=(a, x)) for p in text(str(number), (a, x), (0, up), 2.1)]
            scuffs.append(streaks(rnd, whole, 9, (.05, .17), (.08, .75)))
        out.append((f"parking plates {row[-1][0]}-{row[0][0]}", look(STONE, (184, 172, 108), PLATE, 225), one(yellow)))
        out.append((f"parking numbers {row[-1][0]}-{row[0][0]}", look(DARK, (30, 27, 16), FRAME, 195), one(dark)))
    for g in [scuffs[k:k + 3] for k in range(0, len(PLATES), 3)] + [scuffs[len(PLATES):len(PLATES) + 2], scuffs[len(PLATES) + 2:]]:
        out.append(("parking plate wear", look(STONE, grey, SCUFF, 200), one(g)))
    return out


def sign(rnd):
    a, x = SIGN
    k = .965                                                        # a little smaller than those of C5 and C7
    frame = box(-5.6 * k, -2 * k, 5.6 * k, 2 * k)
    put = lambda q: translate(q, a, x)
    out = [("NO ENTRY ground", look(STONE, (138, 98, 86), MARK, 200), one(put(frame)))]
    out.append(("NO ENTRY letters", look(STONE, (174, 168, 156), PLATE, 190), one([put(Polygon([(p * k, q * k) for p, q in s])) for s in no_entry.letters("NO ENTRY")])))
    out.append(("NO ENTRY wear", look(STONE, (131, 126, 110), FRAME, 185), one([streaks(rnd, put(frame), 26, (.05, .24), (.1, .9))])))
    return out


def aprons():
    out = runway(random.Random(449)) + parking(random.Random(31)) + sign(random.Random(4))
    for name, style, p in out:
        shape = Polygon(p)
        assert shape.is_valid
        if style[-1]:                                               # soft edge: no thin joining lines
            assert shape.buffer(-.02).geom_type == "Polygon", name
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    flat = aprons()
    marks = s[s.index("<PaintedElements>"):s.index("</PaintedElements>")]
    s = insert(clean(s, TAG), nl, TAG, FIRST_GROUP, HEADING, lambda p: latlon((p[0] + HALF, p[1])), flat, [])
    s = s[:s.index("<PaintedElements>")] + marks + s[s.index("</PaintedElements>"):]                      # insert() adds an empty line there
    print(f"{len(flat)} aprons, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
