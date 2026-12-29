"""Put the edge lights of the south-west part of C6 on the bases seen on recent aerial imagery, used only as a reference, in LETO.xml.

They stand about every 60 m, and every 10.6 m opposite the entrance of the south apron: Annex 14, 5.3.18.3, asks for at most 60 m on a straight and
less on a curve. Long slabs (of signs, it seems) and pits with a hole get no light. The south-east side had none. Metres: a along the runway from its
centre (positive to the north-east), x across (positive to the north-west). It can be run again; run it after `twy_lights.py` and before `c6.py`.

    python reference/tools/c6_lights.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from letoxml import XML_PATH
from runway import HALF, HEADING, latlon

NAME, GROUP = "TWY edge C6 SE", 3021
EVERY_60 = (-2271, -2210.5, -2150, -2089.7, -2029.3, -1969.2)
NORTH_WEST = [(a, -301.3) for a in (-2452.2, -2410.7, -2400.2, -2389.5, -2379, -2368.2, -2357.6, -2346.9, -2303.6, *EVERY_60)]
SOUTH_EAST = [(a, -332) for a in (-2754.5, -2694.2, -2633.7, -2573.5, -2513.2, -2452.2)] + [(a, -331.6) for a in (-2304, *EVERY_60, -1908.8, -1848.3)]


def place(la, lo):
    (la0, lo0), h = latlon((HALF, 0)), math.radians(HEADING)
    e, n = (float(lo) - lo0) * 84771.9, (float(la) - la0) * 111044.2
    return e * math.sin(h) + n * math.cos(h), n * math.sin(h) - e * math.cos(h)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(r'\t*<EdgeLights displayName="%s".*?</EdgeLights\s*>\r?\n' % NAME, "", s, flags=re.S)
    assert f'groupIndex="{GROUP}"' not in s
    vertex = lambda p: '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>%s' % (*latlon((p[0] + HALF, p[1])), nl)
    row = re.search(r'(<EdgeLights displayName="TWY edge 1" [^>]*>\r?\n)(.*?)(\t*</EdgeLights\s*>\r?\n)', s, re.S)
    before, after = [], []
    for text in re.findall(r"[^\n]*\n", row[2]):
        along, across = place(*re.search(r'lat="([^"]*)" lon="([^"]*)"', text).groups())
        if across < -320 or (-2460 < along < -1960 and across < -300):              # by the platform there was one on the other side, without a base
            continue
        (before if along < -2460 else after).append(text)
    new = row[1] + "".join(before + [vertex(p) for p in NORTH_WEST] + after) + row[3]
    new += f'\t\t\t<EdgeLights displayName="{NAME}" parentGroupID="1" groupIndex="{GROUP}" snapToVertices="TRUE">{nl}' + "".join(map(vertex, SOUTH_EAST)) + row[3]
    s = s[:row.start()] + new + s[row.end():]
    print(f"{len(NORTH_WEST)} lights to the north-west, {len(SOUTH_EAST)} to the south-east, {len(before) + len(after)} more in the row as they were")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
