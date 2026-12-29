"""Place the simulator's own windsock at the three positions of ENAIRE (enaire/wdi.geojson).

"lighted" is on, but the default windsock ignores it in the simulator (ENAIRE gives them as not lit). Pole height and sock length are not published: the
simulator's defaults are kept. It can be run again: its windsocks are replaced.

    python reference/tools/windsocks.py [--xml PATH] [--write]
"""
import argparse
import json
import os
import re

from letoxml import XML_PATH

TAG = "Windsock"
FIRST_GROUP = 9201
NAMES = {204: "THR 22", 205: "THR 04", 206: "C8"}      # ENAIRE id: place


def windsock(name, lat, lon, group, nl):
    return nl.join([
        f'\t<SceneryObject displayName="{TAG} - {name}" groupIndex="{group}" lat="{lat:.14f}" lon="{lon:.14f}" alt="0.00000000000000" '
        'pitch="0.000000" bank="0.000000" heading="0.000000" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">',
        '\t\t<Windsock lighted="TRUE" containerTitle="Windsock"/>',
        "\t</SceneryObject>", ""])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(os.path.join(os.path.dirname(__file__), "..", "enaire", "wdi.geojson"), encoding="utf-8") as fh:
        places = [(NAMES[f["id"]], *f["geometry"]["coordinates"][:2]) for f in json.load(fh)["features"]]
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t<SceneryObject displayName="{TAG} - .*?</SceneryObject>\r?\n', "", s, flags=re.S)
    body = "".join(windsock(n, lat, lon, FIRST_GROUP + i, nl) for i, (n, lon, lat) in enumerate(places))
    print(f"{len(places)} windsocks")
    if a.write:
        assert s.count("\t<Polygon ") and s.count("</SceneryObject>")
        i = s.rindex("</SceneryObject>") + len("</SceneryObject>" + nl)
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s[:i] + body + s[i:])


if __name__ == "__main__":
    main()
