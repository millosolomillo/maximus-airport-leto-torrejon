"""Paint the SAER apron (PE9) in LETO.xml: lighter concrete, stands, taxi and road lines, and the yellow plates.

Everything was measured on recent aerial imagery, in metres from the south-west corner of the apron: s along its south edge,
t to the north. The numbers are the author's reading of the imagery: helicopters 1 to 8, aeroplanes 9 to 11. Plates with a
point give the first and last stand to that side, one above the other as seen by an arriving pilot, with an arrow between.
The AIP (AD 2.16) gives yellow taxi lines up to the stands and a helipad on the apron, but imagery shows nothing painted there:
the author's helipad keeps working at its official position without surface or marking.
Taxi lines are DEFAULT and the edge is EDGE_LINE_SOLID, as on C9 (both yellow); stands and road are EDGE_SERVICE_SOLID and
SERVICE_DASHED (white). The simulator bends a line between its points, so a line with corners is painted as separate
straight lines. The plates and dark squares are small aprons.
It can be run again: what it wrote before is replaced.

    python reference/tools/saer.py [--xml PATH] [--write]
"""
import argparse
import math
import re

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.geometry import box as box_
from shapely.ops import unary_union

from letoxml import XML_PATH
from twy_lights import KX, KY, LAT0, LON0

TAG = "SAER"
FIRST_GROUP = 5001
ORIGIN, BEARING = (40.499759946234434, -3.4515196041116822), 47.080814

# surface, tiling, colour, priority (the author's asphalt under it all has 0)
CONCRETE = ("5F176ECE", 17.010002, (123, 123, 123), 1)          # as C9
DARK = ("27C94335", 18.01, (70, 70, 72), 2)
BLACK = ("5F176ECE", 17.010002, (12, 12, 12), 3)
YELLOW = ("5F176ECE", 17.010002, (214, 186, 62), 4)

CONCRETE_AREA = [(-.1, -.2), (174.9, -.2), (175.7, 72.2), (175.2, 76.4), (48.7, 76.4), (48.4, 161.7), (13.4, 161.9), (13.6, 76), (-.1, 76)]
CORNER = [(136, 1), (138, -.2), (143, -1.6), (149, -6), (155, -11), (161.2, -16.4), (170, -14), (166, 1)]      # south side of the way in from C9
SQUARES = [[(37, 28.9), (41.9, 28.9), (41.8, 34.2), (37.1, 34.2)], [(31.7, 126.1), (42, 126.1), (41.8, 138.2), (31.5, 138.2)],
           [(27.3, 143), (34.2, 145.2), (32.6, 152.2), (26.1, 151.2)]]

COLUMNS = [(83.5, 111.2, 97.4, 92.3), (135.5, 163.1, 149.4, 154.5)]        # helicopter stands: sides, circle centre, T bar
ROWS = [64.8, 92.3, 119.7, 147.5]
ROW_LINES = [78.8, 106.2, 133.8]
RADIUS, BAR = 8.7, 2.1
SMALL = (114.5, 132.1)                                                    # plates beside each helicopter stand
PLANES = [0, 52.5, 104.5]                                                 # aeroplane stands: the same loop three times
LOOP = [(31.8, 20.9), (28.7, 23), (26.7, 26.3), (26, 29.3), (26.5, 33.3), (28, 36.3), (30.7, 38.3), (35.3, 39.9), (38, 41), (40.5, 42.2)]
LARGE = 61.8

HELIPAD = re.compile(r'<Helipad [^>]*lat="40\.500708[^>]*>')                  # the author's, at the position of the AIP
# plates with one pointed side
SIGNS = [("1", "<", "4", (0, 1)), ("5", ">", "8", (0, 1)), ("10", ">", "11", (-1, 0)),          # texts and direction of travel
         ("1", ">", "8", (-.762, .647)), ("9", "<", "11", (-.762, .647))]
POINTED = [
    [(119.8, 36.2), (122.4, 36.2), (122.4, 46.4), (119.8, 46.4), (118.6, 41.2)],
    [(124.6, 36.2), (127.2, 36.2), (128.6, 41.2), (127.2, 46.4), (124.6, 46.4)],
    [(82.6, 23.8), (92.6, 23.8), (92.6, 26.5), (88.2, 27.4), (82.6, 26.5)],
    [(167.4, -2.6), (174.7, -8.8), (176.3, -7.2), (172.6, -2.9), (168.8, -1)],
    [(164.3, -6.4), (166.8, -10.6), (171.4, -12.5), (172.9, -10.9), (165.9, -5)]]


def arc(x, y, rx, ry, a, b):
    n = max(2, round(abs(b - a) / 20))
    return [(x + rx * math.cos(math.radians(a + (b - a) * k / n)), y + ry * math.sin(math.radians(a + (b - a) * k / n))) for k in range(n + 1)]


# strokes of each character: 1 high, .56 wide, from the centre; STROKE is their width
STROKE = .15
GLYPHS = {
    "0": [arc(0, .16, .21, .26, 0, 180) + arc(0, -.16, .21, .26, 180, 360) + [(.21, .16)]],
    "1": [[(-.13, .28), (.02, .42), (.02, -.5)]],
    "2": [arc(0, .2, .21, .22, 170, -30) + [(-.2, -.42), (.28, -.42)]],
    "3": [arc(0, .21, .2, .21, 160, -90) + arc(0, -.21, .21, .21, 90, -160)],
    "4": [[(.1, -.5), (.1, .42), (-.24, -.16), (.29, -.16)]],
    "5": [[(.24, .42), (-.17, .42), (-.2, .04)] + arc(0, -.15, .21, .27, 125, -150)],
    "6": [arc(0, .16, .21, .26, 40, 180) + [(-.21, -.18)], arc(0, -.18, .21, .24, 0, 360)],
    "7": [[(-.27, .42), (.2, .42), (-.08, -.5)]],
    "8": [arc(0, .21, .18, .21, 0, 360), arc(0, -.2, .21, .22, 0, 360)],
    "9": [arc(0, .18, .21, .24, 0, 360), [(.21, .18)] + arc(0, -.16, .21, .26, 0, -140)],
    ">": [[(-.42, 0), (.36, 0)], [(.1, .27), (.4, 0), (.1, -.27)]],
    "<": [[(.42, 0), (-.36, 0)], [(-.1, .27), (-.4, 0), (-.1, -.27)]]}


def text(label, centre, up, high):
    """Polygons without holes of a label centred at a point, with its top towards `up`."""
    size = math.hypot(*up)
    ux, uy = up[0] / size, up[1] / size
    out = []
    for i, c in enumerate(label):
        x0 = (i - (len(label) - 1) / 2) * (.5 if label == "11" else .68)
        g = unary_union([LineString(q).buffer(STROKE / 2, cap_style="flat", join_style="mitre", mitre_limit=2) for q in GLYPHS[c]])
        halves = [g] if not any(q.interiors for q in getattr(g, "geoms", [g])) else [
            g.intersection(box_(-1, -1, .01, 1)), g.intersection(box_(-.01, -1, 1, 1))]
        for h in halves:
            for q in getattr(h, "geoms", [h]):
                if q.area > .002:
                    pts = [((x + x0) * high, y * high) for x, y in q.simplify(.004).exterior.coords[:-1]]
                    out.append([(centre[0] + x * uy + y * ux, centre[1] - x * ux + y * uy) for x, y in pts])
    return out


TAXI = "DEFAULT"
TYPES = {"stands west": "EDGE_SERVICE_SOLID", "stands heli": "EDGE_SERVICE_SOLID", "stand circle": TAXI, "stand bar": TAXI,
         "stand lead line": TAXI, "lead-in": TAXI, "taxi line": TAXI, "edge": "EDGE_LINE_SOLID", "road": "EDGE_SERVICE_SOLID",
         "road centre": "SERVICE_DASHED"}


def arrow(s, t, way):
    """Head of an arrow painted on a line, pointing to larger (+1) or smaller (-1) s."""
    return [[(s - way * 1.3, t + 1), (s, t)], [(s - way * 1.3, t - 1), (s, t)]]


def smooth(points, soft=1.6):
    """The same line without corners: a point every metre in the curves and every 5 m where it is straight."""
    line = LineString(points)
    n = round(line.length / .25)
    p = np.array([line.interpolate(k / n, normalized=True).coords[0] for k in range(n + 1)])
    pad = 40
    a = p[0] + (p[0] - p[1]) * np.arange(pad, 0, -1)[:, None]
    b = p[-1] + (p[-1] - p[-2]) * np.arange(1, pad + 1)[:, None]
    q = np.vstack([a, p, b])
    x = np.arange(-pad, pad + 1) * line.length / n
    w = np.exp(-(x / soft) ** 2 / 2)
    q = np.stack([np.convolve(q[:, k], w / w.sum(), "valid") for k in (0, 1)], 1)
    keep = [0]
    for k in range(4, n, 4):
        u, v = q[k] - q[k - 4], q[min(k + 4, n)] - q[k]
        turn = abs(math.atan2(u[0] * v[1] - u[1] * v[0], u @ v))
        if turn > .004 or k - keep[-1] >= 20:
            keep.append(k)
    return [tuple(q[k]) for k in keep if n - k > 2] + [tuple(q[n])]


def lines():
    """[(name, type, points)]"""
    out = []

    def add(name, *paths):
        out.extend((name, TYPES[name], p) for p in paths)

    def curve(name, *paths):
        add(name, *map(smooth, paths))

    def straight(name, *corners):
        add(name, *([a, b] for a, b in zip(corners, corners[1:])))

    # aeroplane stands
    straight("stands west", (13.3, 5.4), (50.5, 5.4), (50, 162.4), (12.5, 162.5), (13.3, 5.4))
    straight("stands west", (13.3, 57.7), (50.3, 57.7))
    straight("stands west", (12.9, 110.2), (50.2, 110.2))
    for up in PLANES:
        t = 20.9 + up
        curve("lead-in", [(LARGE - 2.3, t)] + [(s, q + up) for s, q in LOOP] + [(56, 42.3 + up)])
        add("lead-in", *arrow(56, 42.3 + up, 1), *arrow(54.2, t, -1))
        if up:
            add("lead-in", [(67, t), (LARGE + 2.3, t)])

    # helicopter stands
    for left, right, centre, bar in COLUMNS:
        straight("stands heli", (left, 51), (right, 51), (right, 161.5), (left, 161.3), (left, 51))
        for t in ROW_LINES:
            straight("stands heli", (left, t), (right, t))
        for t in ROWS:
            add("stand circle", [(centre + RADIUS * math.cos(a), t + RADIUS * math.sin(a)) for a in (math.radians(6 * k) for k in range(61))])
            add("stand bar", [(bar, t - BAR), (bar, t + BAR)])
    (a, b), half = SMALL, 1.5
    for t in ROWS:
        add("stand lead line", [(COLUMNS[0][3], t), (a - half, t)], [(a + half, t), (b - half, t)], [(b + half, t), (COLUMNS[1][3], t)])

    # taxi lines
    entry = [(139.5, 18.9), (150.5, 9.9), (160.7, 1.2), (179.44, -14.42)]           # between the two plates, up to the last node of C9
    curve("taxi line", [(123.3, 147.5), (123.3, 35), (124.3, 32.3), (127, 28.8), (131.4, 25.4)] + entry)
    curve("taxi line", [(LARGE + 2.3, 20.9), (127, 20.9), (134, 20.3)] + entry[:2])
    curve("taxi line", [(67, 162), (67, 35.3), (68.3, 30.7), (71.3, 26.3), (75.3, 23), (80, 21.4), (85, 20.9), (95, 20.9)])
    add("taxi line", [(67, 40), (67, 20.9)])

    # edge of the apron, joining the edge lines of C9
    add("edge", [(1.6, 174), (1.6, 4.6)])
    curve("edge", [(1.6, 4.6), (138, 4.5), (142, 4.1), (145.5, 3), (149, .9), (152.5, -2), (156, -5.1), (159.9, -8.4)])
    curve("edge", [(171.3, 3.9), (170, 6.8), (169.4, 10.5), (169.3, 15), (169.3, 72), (169.7, 74.2), (171, 75.8), (173.5, 76.3), (196, 76.3)])
    add("edge", [(196, 76.3), (196.6, 174.3)], [(1.6, 174), (196.6, 174.3)])

    # service road
    curve("road", [(2.7, 163), (2.7, 9.5), (3.5, 7.4), (5.7, 6.5), (7.9, 7.4), (8.8, 9.5), (8.8, 160), (9.5, 161.8), (11, 162.9),
                   (13.5, 163.3), (50, 163.1), (66, 162.4), (83, 162), (177, 162.4), (179.4, 161.6), (180.7, 159), (183.6, 112),
                   (186.2, 80), (186.7, 73)])
    curve("road", [(8.6, 174), (9, 172), (10, 170.3), (12, 169.5), (55, 169.4), (75, 168.6), (110, 168.6), (175, 169), (178, 170.1),
                   (179.5, 172), (179.8, 174.2)])
    curve("road", [(186.6, 162.4), (189, 126), (192.3, 90), (194.2, 73)])
    add("road centre", [(5.8, 10), (5.6, 163)])
    add("road centre", [(12, 166.4), (50, 166.4), (75, 165.7), (90, 165.4), (130, 166), (177, 166)], [(183.8, 160), (186.2, 120), (190.3, 73)])
    return out


def box(s, t, w, h):
    return [(s - w / 2, t - h / 2), (s + w / 2, t - h / 2), (s + w / 2, t + h / 2), (s - w / 2, t + h / 2)]


def grown(p, by):
    return list(Polygon(p).buffer(by, join_style="mitre").exterior.coords)[:-1]


def aprons():
    """[(name, look, points)]"""
    plates = [box(LARGE, 20.9 + up, 3.5, 5.3) for up in PLANES] + [box(s, t, 2.2, 2) for t in ROWS for s in SMALL]
    plates += POINTED
    marks = []
    for i, up in enumerate(PLANES):
        marks += text(str(9 + i), (LARGE, 20.9 + up), (-1, 0), 2.3)
    for k, t in enumerate(ROWS):                                    # read when turning into the stand
        marks += text(str(1 + k), (SMALL[0], t), (-1, 0), 1.35) + text(str(5 + k), (SMALL[1], t), (1, 0), 1.35)
    for p, (first, way, last, (a, b)) in zip(POINTED, SIGNS):
        c = Polygon(p).centroid
        for label, along in ((first, 3.2), (way, 0), (last, -3.2)):
            marks += text(label, (c.x + a * along, c.y + b * along), (a, b), 1.9)
    return ([("corner", CONCRETE[:3] + (-6,), CORNER), ("concrete", CONCRETE, CONCRETE_AREA)] + [("dark square", DARK, p) for p in SQUARES]
            + [("plate border", BLACK, grown(p, .35)) for p in plates] + [("plate", YELLOW, p) for p in plates]
            + [("number", BLACK[:3] + (5,), p) for p in marks])


def latlon(p):
    a = math.radians(BEARING)
    x = (ORIGIN[1] - LON0) * KX + p[0] * math.sin(a) - p[1] * math.cos(a)
    y = (ORIGIN[0] - LAT0) * KY + p[0] * math.cos(a) + p[1] * math.sin(a)
    return LAT0 + y / KY, LON0 + x / KX


def insert(s, nl, tag, first, bearing, place, flat, painted):
    """Write these aprons and painted lines into the text of LETO.xml; `place` gives the latitude and longitude of a point."""
    used = {int(g) for g in re.findall(r'groupIndex="(\d+)"', s)}
    if used & set(range(first, first + len(flat) + len(painted))):
        raise SystemExit("group indices already in use")
    group = first
    vertices = lambda pts: ['\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % place(p) for p in pts]
    body, marks = [], []
    for name, (surf, til, rgb, prio, *soft), pts in flat:                   # soft: opacity (0-255) and width of the soft edge
        opacity, falloff = soft or (255, 0)
        guid = re.search(r'surface="(\{%s[^"]*)"' % surf, s)[1]
        body.append(f'\t\t\t<Apron displayName="{tag} {name}" parentGroupID="1" groupIndex="{group}" surface="{guid}" '
                    f'drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" priority="{prio}" '
                    f'tiling="{til:.6f}" heading="{math.radians(360 - bearing):.6f}" falloff="{falloff:.6f}" opacity="{opacity}" '
                    'groundMerging="FALSE" excludeVegetationAround="TRUE" excludeVegetationInside="TRUE" isRectangle="FALSE">')
        body.append('\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>' % rgb)
        body += vertices(pts) + ["\t\t\t</Apron>"]
        group += 1
    for name, kind, pts in painted:
        marks.append(f'\t\t\t<PaintedLine displayName="{tag} {name}" parentGroupID="1" groupIndex="{group}" '
                     f'type="{kind}" outlineType="NO_OUTLINE" trueAngle="NONE">')
        marks += vertices(pts) + ["\t\t\t</PaintedLine>"]
        group += 1
    for close, new in (("</Aprons>", body), ("</PaintedElements>", marks)):
        assert s.count(close) == 1
        at = s.rindex("\n", 0, s.index(close)) + 1
        s = s[:at] + nl.join(new) + nl + s[at:]
    return s


def clean(s, tag):
    return re.sub(r'\t*<(Apron|PaintedLine) displayName="%s .*?</\1\s*>\r?\n' % tag, "", s, flags=re.S)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = clean(s, TAG)
    s, n = HELIPAD.subn(lambda m: re.sub(r'transparent="\w+"', 'transparent="TRUE"', re.sub(r'type="\w+"', 'type="NONE"', m[0])), s)
    assert n == 1
    flat, painted = aprons(), lines()
    s = insert(s, nl, TAG, FIRST_GROUP, BEARING, latlon, flat, painted)
    print(f"{len(flat)} aprons, {len(painted)} lines")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
