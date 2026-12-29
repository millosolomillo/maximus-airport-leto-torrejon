"""Take off the grass what C5 had over it in LETO.xml: up to 2.5 m along its north side, by the runway and past the crossing with C62, and 2 m along the
south side past that crossing.

It cuts the author's apron of C5 (group 17) and the shoulders added to the north of it (3112) and to C62 (3115); taxiways_east.py draws the concrete with the shape of them, so
it has to be run after this one. The edges are read on recent aerial imagery, used only as a reference. It can be run again: what is cut stays cut.

Metres: u and v of C5, as in `taxiways_east.py`.

    python reference/tools/c5_edges.py [--xml PATH] [--write]
"""
import argparse
import re

from shapely.geometry import Polygon
from shapely.ops import unary_union

from c6 import outline
from letoxml import XML_PATH
from runway import HALF, latlon
from taxiways_east import C5

APRONS = 17, 3112, 3115
GRASS = [[(-178.2, 16.9), (-176, 15.5), (-173, 14.7), (-161.5, 14.7), (-151.8, 15.2), (-151.3, 16), (-150.5, 16.6), (-150, 30), (-178.2, 30)],
         [(53.9, 17.15), (116, 17.95), (126, 19.3), (137, 21), (146, 22.9), (153, 28.8), (153, 32), (64.5, 32), (57.65, 23.35)],
         [(42.4, -6.1), (60, -5.8), (100, -5.4), (116, -5.2), (126, -6.2), (137, -7.8), (145, -9.1), (149, -11.8), (149, -20), (42.4, -20)]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    grass = unary_union([C5.shape(Polygon(g)) for g in GRASS])
    for group in APRONS:
        old = re.search(r'<Apron [^>]*groupIndex="%d".*?</Apron\s*>' % group, s, re.S)[0]
        corners = outline(s, group)
        lines = re.findall(r"[^\n]*<Vertex [^\n]*\n", old)
        ground = Polygon(corners).buffer(0)
        off = ground.intersection(grass).area
        if off < 1:
            print(f"{group}: nothing over the grass")
            continue
        assert len(lines) == len(corners) and "".join(lines) in old and s.count(old) == 1 and not re.search(r"spline", "".join(lines))
        left = ground.difference(grass)
        left = max(getattr(left, "geoms", [left]), key=lambda g: g.area)
        new = ""
        for a0, x0 in left.exterior.coords[:-1]:                                    # the corners that stay keep their text
            k = min(range(len(corners)), key=lambda i: abs(corners[i][0] - a0) + abs(corners[i][1] - x0))
            same = abs(corners[k][0] - a0) + abs(corners[k][1] - x0) < .002
            new += lines[k] if same else re.sub(r'lat="[^"]*" lon="[^"]*"', 'lat="%.14f" lon="%.14f"' % latlon((HALF + a0, x0)), lines[0])
        s = s.replace(old, old.replace("".join(lines), new))
        print(f"{group}: {off:.0f} m2 off the grass, {len(corners)} corners before and {len(left.exterior.coords) - 1} now")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
