"""Test plots of low scrub in the field east of the SAER apron, to choose one before using it on the rest of the airfield, in LETO.xml.

Four of the simulator's biomes, one per row from south to north, each at two plant sizes (smaller next to the apron). The priority of a
polygon does not count for vegetation (SDK, Polygon Objects), so the "SAER" area of no_trees.json leaves these plots out. It can be run
again: its polygons are replaced. Without --write it changes nothing; --remove takes them away.

    python reference/tools/scrub.py [--xml PATH] [--write] [--remove]
"""
import argparse
import math
import re

from letoxml import XML_PATH
from no_trees import polygon
from saer import BEARING, ORIGIN
from twy_lights import KX, KY

TAG, FIRST_GROUP = "Scrub test", 9401
BIOMES = ["Steppe", "Semi-Desert", "Chaparral_Evergreen", "Moor"]
ROWS = [(40, 61), (64, 85), (88, 109), (112, 133)]                # metres from the south edge of the apron, to the north-west
COLUMNS = [((207, 229), 60), ((232, 254), 150)]                   # metres along that edge, to the north-east; plant scale, 255 = full size
DENSITY = 31                                                      # 100 %


def latlon(s, t):
    b = math.radians(BEARING)
    return (ORIGIN[0] + (s * math.cos(b) + t * math.sin(b)) / KY, ORIGIN[1] + (s * math.sin(b) - t * math.cos(b)) / KX)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--remove", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t<Polygon [^>]*displayName="{TAG} - .*?</Polygon>\r?\n', "", s, flags=re.S)
    body, k = "", 0
    for biome, (t0, t1) in zip(BIOMES, ROWS):
        for (s0, s1), scale in COLUMNS:
            extra = [("VegetationScale", "6A043F59-E6F2-4117-A2E4-D510E7317C29", "UINT32", scale),
                     ("VegetationDensity", "41EFF715-C392-4B31-A457-50A504353A90", "UINT32", DENSITY),
                     ("BiomeName", "E5FA1B20-BB2F-40D5-913B-480C547CC9B8", "STRING", biome)]
            points = [latlon(*p) for p in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]
            body += polygon(f"{biome} {round(100 * scale / 255)}%", points, FIRST_GROUP + k, nl, TAG, extra)
            k += 1
    if not a.remove:
        assert s.count("\t<Airport ") == 1
        s = s.replace("\t<Airport ", body + "\t<Airport ", 1)
    print("removed" if a.remove else f"{k} plots")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
