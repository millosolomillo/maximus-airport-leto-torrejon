"""Test plots of dry grass and low scrub along the main taxiway, between it and the runway, to choose one before using it on the rest of the
airfield, in LETO.xml.

Each plot sets a biome of our own, defined in PackageSources/vegetation/BiomeRules. The last two also lay a ground material, opaque and
transparent: MSFS plants grass where it detects the right kind of ground, and according to Asobo a material of grass forces it
(devsupport.flightsimulator.com/t/12279). The material is the green one of the SDK sample AirportKALO; that it is grass is a guess.
The "airfield" area of no_trees.json leaves the plots out. It can be run again: its polygons are replaced. Without --write it changes
nothing; --remove takes them away.

    python reference/tools/scrub.py [--xml PATH] [--write] [--remove]
"""
import argparse
import math
import re

from letoxml import XML_PATH
from no_trees import polygon
from twy_lights import KX, KY

TAG, FIRST_GROUP = "Scrub test", 9401
RUNWAY, BEARING = (40.4967460149193, -3.44587428999611), 43.38000106811523   # centre of the runway
ACROSS = (-285, -255)                                             # metres from the centre line; the taxiway is beyond -290
MATERIAL = "{43E7E61A-16BF-49B5-AA3F-BE7AD969B1FC}"
PLOTS = [("1", "LETO_pasto", 200, None),                          # name, biome, start in metres from the centre of the runway to the north-east,
         ("2", "LETO_matas", 245, None),                          # opacity of the material (0-255)
         ("3", "LETO_seco", 290, None),
         ("4 material", "LETO_pasto", 335, 255),
         ("5 clear material", "LETO_pasto", 380, 0)]
LENGTH = 40


def latlon(along, across):
    b = math.radians(BEARING)
    return (RUNWAY[0] + (along * math.cos(b) + across * math.sin(b)) / KY, RUNWAY[1] + (along * math.sin(b) - across * math.cos(b)) / KX)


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
    for k, (name, biome, start, opacity) in enumerate(PLOTS):
        extra = [("BiomeName", "E5FA1B20-BB2F-40D5-913B-480C547CC9B8", "STRING", biome)]
        if opacity is not None:
            extra += [("MaterialGUID", "CD28EFD0-D3F0-43B6-9F88-4E4707344A04", "GUID", MATERIAL),
                      ("MaterialOpacity", "591218A9-7B17-40CC-B38C-57A201A20C1D", "UINT8", opacity)]
        points = [latlon(a, x) for a, x in ((start, ACROSS[0]), (start + LENGTH, ACROSS[0]), (start + LENGTH, ACROSS[1]), (start, ACROSS[1]))]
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
