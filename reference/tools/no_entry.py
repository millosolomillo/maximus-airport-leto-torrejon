"""NO ENTRY signs painted on the ground of C5 and C7, in LETO.xml: white letters on red with a white frame, a little worn (RD 862/2009, 5.2.16.7).

Places, size and which way they read, from recent aerial imagery; colours and frame, from the author. C5 has two, on both sides of its crossing
with C61 and C62, and C7 two at its crossing with C62: one is read towards the runway and the other coming from it. They are small aprons. The centre line of the taxiway is painted by the simulator
over everything, so its path is cut in three and the piece under the sign has no line. It can be run again.

    python reference/tools/no_entry.py [--xml PATH] [--write]
"""
import argparse
import math
import random
import re

from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from hold_lines import RUNWAY, BEARING, latlon
from letoxml import XML_PATH
from twy_lights import KX, KY

# name, middle in metres from the centre of the runway (north-east, north-west), top of the letters towards the runway (1) or away (-1),
# path under it, towards the runway or away (start, end), as they are once the signs before it are in. The sign is centred on our centre line and square to it
SIGNS = [("C5", (641.9, -178.2), 1, ("325", "714")),
         ("C7 to runway", (1520.4, -158.9), 1, ("715", "25")),
         ("C7 from runway", (1553.4, -192.1), -1, ("25", "23")),
         ("C5 from runway", (673.6, -210.0), -1, ("325", "1080"))]
LONG, DEEP, FRAME = 11.2, 4.0, .2
HIGH, WIDE, STROKE, PITCH = 2.9, .92, .28, 1.27                              # letters
STONE, DARK = "{5F176ECE-1D3C-4F09-90E6-767E651D5FDA}", "{27C94335-87AB-4FBE-98FE-B16997A362BE}"
# surface, tint, opacity. The simulator shows STONE some 1.35 times brighter than its tint (README). There is no worn paint among the materials: the
# wear is bare pavement seen through the paint and scuffs of wheels, drawn at random, always the same
RED, WHITE = (STONE, (128, 56, 50), 225), (STONE, (176, 172, 165), 220)
BARE, SCUFF = (STONE, (126, 120, 108), 165), (DARK, (52, 48, 46), 45)
TAG, FIRST_GROUP, MORE = "No entry", 9451, 11101                       # the numbers after the third sign belong to others: the rest go on from MORE
W, H = (WIDE - STROKE) / 2, (HIGH - STROKE) / 2                             # half the size of the letter, to the middle of the stroke
C = .22                                                                     # cut corners of the round letters
LETTERS = {
    "N": [[(-W, -HIGH / 2), (-W, HIGH / 2)], [(W, -HIGH / 2), (W, HIGH / 2)], [(-W, H), (W, -H)]],
    "O": [[(-W, 0), (-W, H - C), (-W + C, H), (W - C, H), (W, H - C), (W, -H + C), (W - C, -H), (-W + C, -H), (-W, -H + C), (-W, 0)]],
    "E": [[(WIDE / 2, H), (-W, H), (-W, -H), (WIDE / 2, -H)], [(-W, 0), (WIDE / 2 - .12, 0)]],
    "P": [[(-W, -HIGH / 2), (-W, H), (W - C, H), (W, H - C), (W, C), (W - C, 0), (-W, 0)]],
    "S": [[(W, H - .35), (W, H - C), (W - C, H), (-W + C, H), (-W, H - C), (-W, C), (-W + C, 0), (W - C, 0), (W, -C), (W, -H + C), (W - C, -H), (-W + C, -H), (-W, -H + C), (-W, -H + .35)]],
    "T": [[(-WIDE / 2, H), (WIDE / 2, H)], [(0, H), (0, -HIGH / 2)]],
    "R": [[(-W, -HIGH / 2), (-W, H), (W - C, H), (W, H - C), (W, .15 + C), (W - C, .15), (-W, .15)], [(-.05, .15), (W, -HIGH / 2)]],
    "Y": [[(-W, HIGH / 2), (0, .1), (W, HIGH / 2)], [(0, .1), (0, -HIGH / 2)]]}


def letters(label):
    """Polygons without holes, centred, with the top towards +y."""
    out = []
    for i, c in enumerate(label):
        if c == " ":
            continue
        x0 = (i - (len(label) - 1) / 2) * PITCH
        g = unary_union([LineString(q).buffer(STROKE / 2, cap_style="flat", join_style="mitre", mitre_limit=1.5) for q in LETTERS[c]])
        g = g.intersection(box(-WIDE / 2, -HIGH / 2, WIDE / 2, HIGH / 2))
        parts = [g] if not any(q.interiors for q in getattr(g, "geoms", [g])) else [g.intersection(box(-1, -9, .01, 9)), g.intersection(box(-.01, -9, 1, 9))]
        out += [[(x + x0, y) for x, y in q.simplify(.004).exterior.coords[:-1]] for p in parts for q in getattr(p, "geoms", [p]) if q.area > .005]
    return out


def wear(seed):
    """Streaks along the taxiway, each group joined by a line 6 mm wide so that it is one shape: (look, priority, points)."""
    rnd = random.Random(seed)
    x, y = LONG / 2 - .02, DEEP / 2 - .02
    out = []
    for level, look, count, wide, long in ((-1.45, BARE, 75, (.02, .07), (.05, .6)), (-.75, BARE, 60, (.02, .06), (.05, .8)), (0, BARE, 60, (.02, .06), (.05, .8)),
                                           (.75, BARE, 60, (.02, .06), (.05, .8)), (1.45, BARE, 75, (.02, .07), (.05, .6)), (.1, SCUFF, 14, (.05, .22), (.6, 1.95))):
        shapes = [box(-x, level - .003, x, level + .003)]
        for _ in range(count):
            c, w = rnd.uniform(-x + .1, x - .1), rnd.uniform(*wide) / 2
            up, down = rnd.uniform(*long), rnd.uniform(*long)
            shapes.append(Polygon([(c - w, level), (c - w * .7, level + up * .7), (c, level + up), (c + w * .8, level + up * .6), (c + w, level),
                                   (c + w * .6, level - down * .6), (c - w * .1, level - down), (c - w * .8, level - down * .7)]))
        g = unary_union(shapes).intersection(box(-x, -y, x, y))
        g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
        out.append((look, 13, list(Polygon(g.exterior).simplify(.003).exterior.coords[:-1])))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t*<Apron displayName="{TAG} .*?</Apron>\r?\n', "", s, flags=re.S)
    pattern = re.search(r'<Apron displayName="Hold line C5 stop bar"[^>]*>', s).group(0)
    body, group, count = "", FIRST_GROUP, 0

    def rectangle(x, y):
        return [(-x, -y), (x, -y), (x, y), (-x, y)]

    shapes = [("frame", WHITE, 10, rectangle(LONG / 2, DEEP / 2)), ("ground", RED, 11, rectangle(LONG / 2 - FRAME, DEEP / 2 - FRAME))]
    shapes += [("letter", WHITE, 12, p) for p in letters("NO ENTRY")]
    for k, (name, middle, top, path) in enumerate(SIGNS):
        group = MORE if k == 3 else group
        p, q = node(s, path[0]), node(s, path[1])
        size = math.dist(p, q)
        ax, ay = (q[0] - p[0]) / size, (q[1] - p[1]) / size
        along = (middle[0] - p[0]) * ax + (middle[1] - p[1]) * ay
        x0, y0 = p[0] + ax * along, p[1] + ay * along
        turn = top if ay > 0 else -top                                      # the runway is to the north-west
        ux, uy = ax * turn, ay * turn
        worn = [("wear", *w) for w in wear(name)]
        for what, (surface, colour, opacity), priority, points in shapes + worn:
            head = pattern
            for key, value in (("displayName", f"{TAG} {name} {what}"), ("groupIndex", group), ("surface", surface), ("priority", priority), ("opacity", opacity)):
                head = re.sub(rf'\b{key}="[^"]*"', f'{key}="{value}"', head)
            group, count = group + 1, count + 1
            body += "\t\t\t" + head + nl + '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>' % colour + nl
            for x, y in points:
                body += '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(x0 + x * uy + y * ux, y0 - x * ux + y * uy) + nl
            body += "\t\t\t</Apron>" + nl
        s = cut_line(s, nl, name, (x0, y0), path)
    assert s.count("\t\t</Aprons>") == 1
    s = s.replace("\t\t</Aprons>", body + "\t\t</Aprons>")
    print(f"{count} aprons, {len(SIGNS)} signs")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


def node(s, index):
    b = math.radians(BEARING)
    m = re.search(rf'<TaxiwayPoint [^>]*\bindex="{index}"[^>]*\blat="([^"]*)" lon="([^"]*)"', s)
    n, e = (float(m.group(1)) - RUNWAY[0]) * KY, (float(m.group(2)) - RUNWAY[1]) * KX
    return n * math.cos(b) + e * math.sin(b), n * math.sin(b) - e * math.cos(b)


def cut_line(s, nl, name, middle, path, half=DEEP / 2 + .3):
    """Two nodes at the edges of the sign (half its size from the middle), and the path between them without centre line."""
    old = re.search(rf'\t*<TaxiwayPath (?=[^>]*\bstart="{path[0]}")(?=[^>]*\bend="{path[1]}")[^>]*/>\r?\n', s)
    if not old:                                                             # already cut
        return s
    p, q = node(s, path[0]), node(s, path[1])
    size = math.dist(p, q)
    u = (q[0] - p[0]) / size, (q[1] - p[1]) / size
    along = (middle[0] - p[0]) * u[0] + (middle[1] - p[1]) * u[1]
    first = 1 + max(int(i) for i in re.findall(r'<Taxiway(?:Point|Parking) [^>]*\bindex="(\d+)"', s))         # points and stands share the numbers
    group = 1 + max(int(i) for i in re.findall(r'<Taxiway(?:Point|Path|Parking) [^>]*groupIndex="(\d+)"', s))
    points = ""
    for k, d in enumerate((along - half, along + half)):
        lat, lon = latlon(p[0] + u[0] * d, p[1] + u[1] * d)
        points += f'\t\t<TaxiwayPoint parentGroupID="1" groupIndex="{group + k}" index="{first + k}" type="NORMAL" orientation="FORWARD" lat="{lat:.14f}" lon="{lon:.14f}"/>{nl}'
    pieces = ""
    for k, (start, end) in enumerate(((path[0], first), (first, first + 1), (first + 1, path[1]))):
        t = re.sub(r'\bend="\d+"', f'end="{end}"', re.sub(r'\bstart="\d+"', f'start="{start}"', old.group(0)))
        if k:
            t = re.sub(r'groupIndex="\d+"', f'groupIndex="{group + 1 + k}"', t)
        pieces += t.replace('centerLine="TRUE"', 'centerLine="FALSE"') if k == 1 else t
    s = s.replace(old.group(0), pieces)
    last = list(re.finditer(r'\t*<TaxiwayPoint [^>]*/>\r?\n', s))[-1].end()
    return s[:last] + points + s[last:]


if __name__ == "__main__":
    main()
