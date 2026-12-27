"""Test plots of dry grass and low scrub in the field east of the SAER apron, to choose one before using it on the rest of the airfield, in LETO.xml.

Each plot only sets a biome of our own, defined in PackageSources/vegetation/BiomeRules. Three stand in the notch that the "SAER" area of
no_trees.json leaves for them; the fourth, south of the first and with its same biome, is inside that no-tree area, to see whether the notch
is needed at all. It can be run again: its polygons are replaced. Without --write it changes nothing; --remove takes them away.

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
PLOTS = [("LETO_pasto", "1", 207, 254, 40, 61),                   # biome, name, then metres along the south edge of the apron, to the
         ("LETO_matas", "2", 207, 254, 64, 85),                   # north-east, and metres from that edge, to the north-west
         ("LETO_seco", "3", 207, 254, 88, 109),
         ("LETO_pasto", "4 in no-tree area", 210, 254, 17, 36)]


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
    body = ""
    for k, (biome, name, s0, s1, t0, t1) in enumerate(PLOTS):
        extra = [("BiomeName", "E5FA1B20-BB2F-40D5-913B-480C547CC9B8", "STRING", biome)]
        points = [latlon(*p) for p in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]
        body += polygon(f"{name} {biome}", points, FIRST_GROUP + k, nl, TAG, extra)
    if not a.remove:
        assert s.count("\t<Airport ") == 1
        s = s.replace("\t<Airport ", body + "\t<Airport ", 1)
    print("removed" if a.remove else f"{len(PLOTS)} plots")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
