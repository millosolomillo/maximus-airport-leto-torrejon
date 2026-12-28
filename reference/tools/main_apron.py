"""Draw the pavement of the main (south) apron in LETO.xml: concrete up to its real edge, tone of the slabs, joints, asphalt shoulder and exits.

The outlines were measured on recent aerial imagery, used only as a reference and fitted to the ground photo to about 0.5 m. The slabs are 7.62 m
squares (25 ft) in a single grid. Their tone was measured one by one on the ground photo (Comunidad de Madrid 2009, CC BY 4.0), without the
aeroplanes parked that day, and is kept in main_apron_tone.txt: a row of slabs per line, from north to south, and a digit per slab, 0 dark to 6 pale,
3 being the plain concrete. `RECENT` corrects what has changed since then, read by eye on recent imagery. The joints that are open or broken
were found on that photo too (main_apron_joints.txt). Joints of the exits are drawn only where they could be measured.

Metres: a along the runway from its centre (positive to the north-east), x across (positive to the north-west). Slabs of the same tone are one
shape, joined by lines 6 mm wide. The aprons that were there before stay below. It can be run again: what it wrote before is replaced.

    python reference/tools/main_apron.py [--xml PATH] [--write]
"""
import argparse
import math
import os

from shapely import STRtree
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Polygon, box
from shapely.ops import nearest_points, unary_union

from letoxml import XML_PATH
from old_area import DARK, STONE, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert

TAG, FIRST_GROUP = "Main apron", 10501
BASE, ASPHALT, TONE, DARKER, DARKEST, JOINT, WEAR, ROAD = range(1, 9)        # the service road is painted from 11 on
TURNED = " across"                                                  # end of the name of what has its grain across the apron
SLAB, A0, X0, K0 = 7.62, 3.0, -343.0, -276                          # a corner of the grid, and first slab of each line of the file
EDGE = -639.5                                                       # south edge of the concrete
BROKEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main_apron_joints.txt")
TONES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main_apron_tone.txt")
COLOUR = [(124, 115, 106), (130, 121, 111), (135, 126, 116), (140, 131, 121), (146, 137, 126), (152, 143, 132), (159, 156, 149)]
PLAIN = 3


def curve(a, x, r, start, end, steps=6):
    """Arc with its centre at (a, x); degrees, 0 to the north-east and 90 to the north-west."""
    return [(a + r * math.cos(math.radians(start + (end - start) * k / steps)), x + r * math.sin(math.radians(start + (end - start) * k / steps))) for k in range(steps + 1)]


# the apron, clockwise from its north-west step
APRON = ([(-2109, -457.5), (-1811, -457.5), (-1811, -450), (-1803.5, -450), (-1803.5, -442), (-1795.7, -442), (-1795.7, -434.5), (-1788, -434.5), (-1788, -350.5),
          (-1796, -350.5), (-1796, -343), (-1803.5, -343), (-1803.5, -339.6), (521.5, -339.6), (521.5, -488), (523.5, -495), (528, -500), (536, -502.7), (681, -502.7)]
         + [(681, -600)] + curve(697, -600, 16, 180, 270) + [(852.5, -616), (852.5, EDGE), (-2103, EDGE)] + curve(-2109, -486, 6, 0, 90, 4))
# concrete from there to the hangars and yards; it runs into the apron
EXITS = [
    [(-2093, -639), (-2058, -639), (-2058, -665), (-2093, -672)],
    [(-1910, -639), (-1872, -639), (-1872, -675), (-1910, -675)],
    [(-1620, -639), (-1562, -639), (-1567.5, -645), (-1568, -672), (-1620, -672)],
    [(-1540, -651.5), (-1533, -651.5), (-1533, -712), (-1540, -712)],
    [(-1529, -639), (-1437, -639), (-1440.5, -644), (-1442, -651), (-1442, -675), (-1517.5, -675), (-1519, -651), (-1522.5, -644)],
    [(-1404, -639), (-1368, -639), (-1373.5, -644), (-1377, -650), (-1378, -660), (-1378, -676), (-1395, -676), (-1395, -660), (-1396, -650), (-1399, -644)],
    [(-1242, -639), (-1220.5, -639), (-1220.5, -676), (-1242, -676)],
    [(-1182, -639), (-1158.5, -639), (-1158.5, -676), (-1182, -676)],
    [(-1131, -639), (-1095.5, -639), (-1100.5, -644), (-1103, -650), (-1104, -660), (-1104, -676), (-1125, -676), (-1125, -655), (-1126.5, -646)],
    [(-1056, -646.5), (-1045, -646.5), (-1048, -651), (-1048, -672), (-1052, -672), (-1052, -651)],
    [(-1004, -646.5), (-993.8, -646.5), (-993.8, -681), (-1007, -681), (-1007, -668), (-1002, -660), (-1002, -651)],
    [(-966.5, -646.5), (-962, -646.5), (-962, -667.5), (-956, -667.5), (-956, -678), (-966, -678)],
    [(-930, -646.5), (-912, -646.5), (-917.5, -652), (-917.5, -672), (-925.5, -672), (-925.5, -652)],
    [(-880, -646.5), (-874, -646.5), (-874, -712), (-879, -712)],
    [(-861, -639), (-819, -639), (-819, -676), (-852, -676), (-852, -657), (-854, -648), (-857, -643)],
    [(-778, -639), (-742, -639), (-747, -644), (-750, -650), (-751, -657), (-751, -676), (-766, -676), (-766, -657), (-768, -649), (-772, -643)],
    [(-687, -639), (-650, -639), (-655, -643), (-659, -650), (-660, -657), (-660, -676), (-676, -676), (-676, -657), (-677.5, -649), (-681, -643)],
    [(-566, -639), (-531, -639), (-537, -644), (-538.5, -650), (-538.5, -664), (-560, -664), (-560, -648), (-562, -643)],
    [(-453, -639), (-411, -639), (-417.5, -643), (-423, -650), (-436, -652), (-440, -649), (-445, -643)],
    [(-480, -646), (-440, -646), (-440, -665), (-480, -665)],
    [(-485, -646), (-480.5, -646), (-480.5, -712), (-485, -712)],
    [(-376, -639), (-337, -639), (-343, -643), (-347, -650), (-348, -657), (-348, -668), (-364, -668), (-364, -657), (-366, -650), (-370, -643)],
    [(-273, -639), (-233, -639), (-238, -643), (-240, -648), (-240, -676), (-279, -676), (-266, -650), (-268, -644)],
    [(-188, -639), (-150, -639), (-150, -676), (-192, -676), (-191, -670), (-179, -657), (-179, -647), (-183, -642)],
    [(298.4, -639), (337.8, -639), (337.8, -676), (298.4, -676)],
    [(374, -639), (419, -639), (412, -644), (408, -651), (407, -659), (407, -675), (410, -683), (416, -689), (424, -692), (424, -712), (384.5, -712), (384.5, -658), (382.5, -649), (379, -643)],
    [(479, -639), (589, -639), (582, -643), (576, -650), (574, -658), (574, -674), (577, -683), (583, -689), (591, -692), (591, -712), (484, -712), (484, -690), (490, -685),
     (494, -676), (494, -657), (491, -648), (486, -642)],
    [(645, -639), (694, -639), (687, -643), (682.5, -649), (681, -657), (681, -712), (647, -712), (647, -692), (654, -687), (658.5, -677), (659, -657), (656, -648), (651, -642)],
    [(829, -639), (849, -639), (844.5, -643), (843, -648), (843, -700), (836, -700), (836, -648), (834, -643)]]
# yards and lanes of another concrete: tone, outline
YARDS = [
    (2, [(-2033, EDGE), (-1932, EDGE), (-1932, -680), (-2033, -680)]),
    (1, [(-819, EDGE), (-798.3, EDGE), (-798.3, -645), (-819, -645)]),
    (5, [(-819, -645), (-798.3, -645), (-798.3, -650.2), (-819, -650.2)]),
    (1, [(-819, -650.2), (-798.3, -650.2), (-798.3, -712), (-812, -712), (-812, -676), (-819, -676)]),
    (2, [(-231, -645.5), (-211, -645.5), (-204, -654), (-204, -700), (-231, -700)]),
    (1, [(-126, -645.8), (-112, -645.8), (-112, -712), (-126, -712)]),
    (2, [(163, -645.7), (229, -645.7), (226, -659), (163, -659)]),
    (3, [(-97, -645.8), (-55, -645.8), (-55, -681), (-97, -681)]),
    (6, [(246.5, EDGE), (262, EDGE), (262, -712), (246.5, -712)])]
# asphalt: shoulder between the exits and roads that come from the base
BLACK = [
    [(-1828, EDGE), (-1819, EDGE), (-1819.5, -678), (-1827.5, -678)],
    [(-1766, EDGE), (-1745, EDGE), (-1750, -642), (-1753, -646), (-1754, -651), (-1754, -671), (-1751, -676), (-1690, -677), (-1688, -672), (-1688, -646), (-1692, EDGE),
     (-1672, EDGE), (-1677, -643), (-1679, -648), (-1679, -684), (-1769, -684), (-1769, -667), (-1765, -659)],
    [(-1647, EDGE), (-1630, EDGE), (-1630, -658), (-1647, -658)],
    [(-1545, EDGE), (-1529, EDGE), (-1533, -645), (-1533, -652), (-1540, -652), (-1541, -646)],
    [(-1437, EDGE), (-1404, EDGE), (-1399, -644), (-1397.5, -647), (-1441.5, -647), (-1440.5, -644)],
    [(-1368, EDGE), (-1242, EDGE), (-1242, -647), (-1300, -647), (-1304.5, -650), (-1306, -655), (-1306, -712), (-1314, -712), (-1314, -655), (-1316, -650), (-1321, -647), (-1376, -647),
     (-1373.5, -644)],
    [(-1220.5, EDGE), (-1182, EDGE), (-1182, -647), (-1220.5, -647)],
    [(-1158.5, EDGE), (-1131, EDGE), (-1126.5, -646), (-1126.3, -647), (-1158.5, -647)],
    [(-1095.5, EDGE), (-861, EDGE), (-857, -643), (-854, -647.3), (-1102, -647.3), (-1100.5, -644)],
    [(-798.3, EDGE), (-778, EDGE), (-772, -643), (-768, -649), (-766, -657), (-766, -676), (-771, -676), (-771, -659), (-773, -652), (-777, -648), (-783, -646), (-798.3, -646)],
    [(-742, EDGE), (-687, EDGE), (-681, -643), (-677.5, -649), (-676, -657), (-676, -676), (-679.5, -676), (-680, -656), (-682.5, -650), (-688, -646), (-740, -646), (-745, -649),
     (-747.5, -655), (-748, -676), (-751, -676), (-751, -657), (-750, -650), (-747, -644)],
    [(-650, EDGE), (-566, EDGE), (-562, -643), (-560, -646), (-595, -646), (-603, -649), (-607, -654), (-608.5, -662), (-608.5, -712), (-618.5, -712), (-618.5, -655), (-622, -649), (-628, -646),
     (-649, -646), (-654, -648), (-656.5, -653), (-657, -676), (-660, -676), (-660, -657), (-659, -650), (-655, -643)],
    [(-531, EDGE), (-453, EDGE), (-445, -643), (-441, -646), (-538, -646), (-537, -644)],
    [(-411, EDGE), (-376, EDGE), (-370, -643), (-366, -650), (-364, -657), (-364, -668), (-367, -668), (-367.5, -657), (-370, -651), (-375, -646.5), (-381, -645.8), (-420, -646), (-417.5, -643)],
    [(-337, EDGE), (-273, EDGE), (-268, -644), (-266.5, -649), (-267.5, -651), (-271, -647), (-276, -645.5), (-337, -645.5), (-342, -648), (-345, -653), (-345.5, -668), (-348, -668), (-348, -657), (-347, -650), (-343, -643)],
    [(-233, EDGE), (-188, EDGE), (-183, -642), (-180, -645.7), (-239, -645.7), (-238, -643)],
    [(-150, EDGE), (246.5, EDGE), (246.5, -645.8), (-24, -645.8), (-32, -650), (-36, -657), (-37, -664), (-37, -712), (-45.5, -712), (-45.5, -660), (-48, -652), (-54, -645.8), (-150, -645.8)],
    [(713, EDGE), (733.5, EDGE), (729.5, -642.5), (728, -648), (728, -696), (720, -696), (720, -648), (717.5, -642.5)]]
# asphalt round the two islands of grass in front of the last hangars: outer edge and grass
ISLANDS = [([(419, EDGE), (479, EDGE), (486, -642), (491, -648), (494, -657), (494, -676), (490, -685), (484, -690), (477, -692), (477, -684), (424, -684), (424, -692), (416, -689), (410, -683),
             (407, -675), (407, -659), (408, -651), (412, -644)],
            [(417, -646.5), (482, -646.5), (487, -649), (489.5, -654), (489.5, -668), (487, -674), (481, -678), (418, -677), (412, -675), (410, -670), (410, -655), (412.5, -649)]),
           ([(589, EDGE), (645, EDGE), (651, -642), (656, -648), (659, -657), (658.5, -677), (654, -687), (647, -692), (645, -692), (645, -684), (591, -684), (591, -692), (583, -689), (577, -683),
             (574, -674), (574, -658), (576, -650), (582, -643)],
            [(585, -647), (646, -647), (651, -650), (653.5, -656), (653.5, -668), (651, -674), (645, -677), (585, -677), (579, -674), (577, -668), (577, -656), (579.5, -650)])]
# since 2009: slabs that are darker or paler now, as (a from, a to, x from, x to, tones up or down), and slabs with a tone of their own now
RECENT = [(-1770, -1647, -505, -365, -1), (-1015, -690, -427, -411, -2), (-890, -690, -565, -434, -1)]
NOW = [(-738, -668, -625, -609, 1), (-1762, -1746, -443, -419, 6), (-1318, -1308, -468, -458, 5), (-1290, -1280, -476, -450, 5), (-1318, -1308, -530, -520, 5), (-1290, -1280, -543, -534, 5)]
# exits and yards poured along the apron, and the others towards the base: so go their joints and the grain of the concrete
EXIT_TONE = {14: 5, 15: 5, 16: 5, 17: 3, 19: 2, 22: 3, 23: 3, 24: 1, 25: 3, 26: 3, 27: 2}             # the others, 4
ALONG, YARDS_ALONG = (0, 1, 4, 17, 18, 19), (4, 6)
GONE = [(-1400, 100, -640, -340), (550, 570, -515, -503)]           # pale in 2009 and not any more
# joints of the exits where they can be measured: one across, and one along when it is seen
EXIT_JOINTS = [(EXITS[6], -1229.9, -652.2), (EXITS[22], -251.2, -649.4), (EXITS[24], 305.6, -646.4), (EXITS[25], 389.8, None), (EXITS[27], 668.4, None)]


def tones():
    """Tone of each slab, as {(k, row): 0 to 6}."""
    with open(TONES, encoding="ascii") as fh:
        rows = [line.strip() for line in fh if line.strip() and not line.startswith("#")]
    out = {(k, r): int(c) for r, row in enumerate(rows) for k, c in enumerate(row) if c != "."}
    for (k, r), t in out.items():
        a, x = A0 + SLAB * (K0 + k + .5), X0 - SLAB * (r + .5)
        if t == 6 and any(a0 < a < a1 and x0 < x < x1 for a0, a1, x0, x1 in GONE):
            t = 4
        for a0, a1, x0, x1, by in RECENT:
            if a0 < a < a1 and x0 < x < x1 and t < 6:
                t = max(0, t + by)
        for a0, a1, x0, x1, tone in NOW:
            if a0 < a < a1 and x0 < x < x1:
                t = tone
        out[k, r] = t
    calm = dict(out)                                                # a lone slab does not stand out more than a tone
    for (k, r), t in out.items():
        near = sorted(out[c] for c in ((k - 1, r), (k + 1, r), (k, r - 1), (k, r + 1)) if out.get(c, 6) < 6)
        if near and t < 6 and min(abs(t - n) for n in near) >= 2:
            calm[k, r] = near[len(near) // 2] + (1 if t > near[len(near) // 2] else -1)
    return calm


def cells(chosen):
    return [box(A0 + SLAB * (K0 + k), X0 - SLAB * (r + 1), A0 + SLAB * (K0 + k + 1), X0 - SLAB * r) for k, r in chosen]


def round_off(points, sharp=52):
    """Cut the blunt corners of an outline, so that its curves look round; the square ones stay."""
    out, n = [], len(points)
    for k, (a, x) in enumerate(points):
        (pa, px), (na, nx) = points[k - 1], points[(k + 1) % n]
        turn = abs((math.degrees(math.atan2(nx - x, na - a) - math.atan2(x - px, a - pa)) + 180) % 360 - 180)
        if 7 < turn < sharp:
            out += [(a + (oa - a) * f, x + (ox - x) * f) for oa, ox in ((pa, px), (na, nx)) for f in (min(.25, 2 / math.hypot(oa - a, ox - x)),)]
        else:
            out.append((a, x))
    return out


def whole(shape, least=.5):
    """A single polygon without holes out of many parts, like one() but quick: every part is joined to its nearest, and every hole opened towards the north."""
    shape = shape.buffer(-.004, join_style="mitre")                 # slabs that only touch at a corner become separate parts
    parts = [Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > least]) for p in getattr(shape, "geoms", [shape]) if p.area > least]
    tree, group, links = STRtree(parts), list(range(len(parts))), []

    def root(i):
        while group[i] != i:
            group[i] = group[group[i]]
            i = group[i]
        return i

    pairs, reach = [], 10
    while len({root(i) for i in range(len(parts))}) > 1:
        i, j = tree.query(parts, predicate="dwithin", distance=reach)
        pairs = sorted((parts[a].distance(parts[b]), a, b) for a, b in zip(i.tolist(), j.tolist()) if a < b and root(a) != root(b))
        for _, a, b in pairs:
            if root(a) != root(b):
                group[root(a)] = root(b)
                p, q = nearest_points(parts[a], parts[b])
                size = max(p.distance(q), 1e-6)
                ux, uy = (q.x - p.x) / size * .02, (q.y - p.y) / size * .02
                links.append(LineString([(p.x - ux, p.y - uy), (q.x + ux, q.y + uy)]).buffer(.003, cap_style="flat"))
        reach *= 4
    g = unary_union(parts + links)
    for _ in range(4):
        g = max(getattr(g, "geoms", [g]), key=lambda s: s.area)
        if not g.interiors:
            break
        rings, slits = LineString(g.exterior.coords).union(MultiLineString([r.coords for r in g.interiors])), []
        for ring in g.interiors:
            top = max(ring.coords, key=lambda c: c[1])
            a = min((c[0] for c in ring.coords if abs(c[1] - top[1]) < .01)) + .05
            up = LineString([(a, top[1] + .01), (a, top[1] + 400)]).intersection(rings)
            to = up.bounds[1] if not up.is_empty else top[1] + .05
            slits.append(box(a - .003, top[1] - .02, a + .003, to + .02))
        g = g.difference(unary_union(slits))
    out = g.simplify(.004)
    assert out.is_valid and out.geom_type == "Polygon" and not out.interiors
    return [tuple(p) for p in out.exterior.coords[:-1]]


def bands(name, style, parts, inside, long=230):
    """One shape for each stretch of the apron."""
    ground = unary_union(parts).intersection(inside)
    a0, _, a1, _ = ground.bounds
    n, out = math.ceil((a1 - a0) / long), []
    for i in range(n):
        g = ground.intersection(box(a0 + (a1 - a0) * i / n, -720, a0 + (a1 - a0) * (i + 1) / n, -330))
        parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1]
        if parts:
            out.append((name, style, whole(MultiPolygon(parts))))
    return out


def joints(inside):
    """All the joints of a stretch as one shape: those along the apron joined by those across it.
    No darker than those of C5: from far the simulator keeps the ground on a grid of 3.6 m, and there strong joints turn into slanted streaks."""
    out = []
    edges = [-2109, -1788, -1400, -1000, -600, -200, 180, 521.5, 852.5]
    for a0, a1 in zip(edges, edges[1:]):
        for level, wide, opacity, odd in ((JOINT, .11, 72, 0), (JOINT, .16, 80, 1)):
            along = [box(a0, X0 - SLAB * r - wide / 2, a1, X0 - SLAB * r + wide / 2) for r in range(39) if (r * 7 % 5 in (1, 3)) == bool(odd)]
            k0, k1 = math.ceil((a0 - A0) / SLAB), math.floor((a1 - A0) / SLAB)
            across = [box(A0 + SLAB * k - wide / 2, EDGE, A0 + SLAB * k + wide / 2, -339.6) for k in range(k0, k1 + 1) if (k * 5 % 7 in (0, 3)) == bool(odd)]
            for kind, lines in (("along", along), ("across", across)):
                g = unary_union(lines).intersection(inside)
                parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .2]
                if parts:
                    out.append(("joints " + kind, look(DARK, (62, 53, 43), level, opacity), one(parts)))
    with open(BROKEN, encoding="ascii") as fh:
        rows = [line.split() for line in fh if line[0] in "HV"]
    broken = []
    for kind, *v in rows:
        at, start, long, wide = map(float, v)
        side = (at - wide / 2, start, at + wide / 2, start + long)
        broken.append(box(*side) if kind == "V" else box(side[1], side[0], side[3], side[2]))
    broken = [p for p in broken if inside.contains(p)]
    broken.sort(key=lambda p: p.bounds[0])
    n = 10
    out += [("broken joints", look(DARK, (50, 45, 33), WEAR, 165), whole(unary_union(broken[len(broken) * i // n:len(broken) * (i + 1) // n]), .05)) for i in range(n)]
    for shape, a, x in EXIT_JOINTS:
        zone = Polygon(shape).intersection(box(-2200, -712, 900, EDGE)).buffer(-.05)
        lines = [box(a + SLAB * k - .06, -712, a + SLAB * k + .06, EDGE) for k in range(-6, 7)] + ([box(-2200, x + SLAB * k - .06, 900, x + SLAB * k + .06) for k in range(-12, 3)] if x else [])
        out.append(("exit joints", look(DARK, (62, 53, 43), JOINT, 80), whole(unary_union(lines).intersection(zone), .05)))
    return out


def aprons():
    apron = Polygon(APRON)
    colour = COLOUR
    out = [("concrete", look(STONE, colour[PLAIN], BASE), one(apron))]
    base = box(-2200, -720, 900, EDGE)
    black = [Polygon(round_off(p)) for p in BLACK] + [Polygon(round_off(o), [round_off(g)]) for o, g in ISLANDS]
    exits = [Polygon(round_off(p)).intersection(base).buffer(0) for p in EXITS]
    yards = unary_union([Polygon(p) for _, p in YARDS])
    closed = unary_union(exits + black + [apron, yards]).buffer(.7).buffer(-.7)
    for k, p in enumerate(exits):                                   # it goes 3 m under the asphalt beside it, and fills the slits between them
        taken = unary_union([q for j, q in enumerate(exits) if j != k] + [yards])
        g = p.union(p.buffer(3).intersection(closed).intersection(base).difference(taken)).buffer(.01).buffer(-.01)
        g = max(getattr(g, "geoms", [g]), key=lambda q: q.area).simplify(.02)
        exits[k] = g
        out.append(("exit" if k in ALONG else "exit" + TURNED, look(STONE, colour[EXIT_TONE.get(k, 4)], BASE), one(g)))
    out += [("yard" if k in YARDS_ALONG else "yard" + TURNED, look(STONE, colour[t], ASPHALT if t == 6 else BASE), one(Polygon(p))) for k, (t, p) in enumerate(YARDS)]
    out.append(("road", look(STONE, (140, 131, 121), ROAD), [(-2093, EDGE), (852.5, EDGE), (852.5, -628.7), (-2093, -628.7)]))
    asphalt = look(DARK, (124, 122, 123), ASPHALT)
    for k, p in enumerate(black):                                   # the shoulder is laid along the apron, the roads and the sides of the islands across
        across = p if k in (0, 2, 3, len(BLACK) - 1) else p.intersection(unary_union([box(-2200, -676.5, 900, -647.5), box(-1500, -720, 300, -647.5)]))
        for name, g in (("asphalt", p.difference(across)), ("asphalt" + TURNED, across)):
            style = look(DARK, (115, 112, 112), ASPHALT) if name.endswith(TURNED) and p is not black[len(BLACK) - 1] else asphalt       # it looks lighter when turned
            out += [(name, style, one(q)) for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > .5]
    middle = unary_union(black).buffer(-1.5).intersection(box(-2100, -643.18, 852, -642.92))
    parts = [p for p in getattr(middle, "geoms", [middle]) if p.area > 1]
    out += [("asphalt joint", look(DARK, (40, 34, 34), TONE, 245), one(p)) for p in parts]
    # each tone lies on the milder one of its side, so that no gap can be seen between them
    tone = tones()
    for level, limit, down in ((TONE, 2, 1), (DARKER, 1, 1), (DARKEST, 0, 1), (TONE, 4, 0), (DARKER, 5, 0), (DARKER, 6, 0)):
        chosen = [c for c, t in tone.items() if (t <= limit if down else t == 6 if limit == 6 else limit <= t < 6)]
        out += bands("slabs %d" % limit, look(STONE, colour[limit], level), cells(chosen), apron)
    out += joints(apron)
    for name, style, p in out:
        assert Polygon(p).is_valid, name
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
    s, place = clean(s, TAG), lambda p: latlon((p[0] + HALF, p[1]))
    along, across = [f for f in flat if not f[0].endswith(TURNED)], [f for f in flat if f[0].endswith(TURNED)]
    s = insert(s, nl, TAG, FIRST_GROUP, HEADING, place, along, [])
    s = insert(s, nl, TAG, FIRST_GROUP + len(along), HEADING + 270, place, across, [])
    s = s[:s.index("<PaintedElements>")] + marks + s[s.index("</PaintedElements>"):]                      # insert() adds an empty line there
    print(f"{len(flat)} aprons, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
