"""Add the polygons that keep the simulator's own trees off the airfield (reference/no_trees.json).

Each one has vegetation scale and density 0 and a higher layer than the author's polygon. Those in "cleared" also remove the
simulator's buildings, with the same attributes as the author's polygon. Those in "no rocks" only remove the rocks. It can be run again: its polygons are replaced.

    python reference/tools/no_trees.py [--xml PATH] [--write]
"""
import argparse
import json
import os
import re
import uuid

from letoxml import XML_PATH

TAG = "No trees"
TAG_CLEARED = "Cleared"
TAG_ROCKS = "No rocks"
FIRST_GROUP = 9001
FIRST_GROUP_CLEARED = 9101
FIRST_GROUP_ROCKS = 9151
LAYER = 10
ALTITUDE = 608.8          # as the author's polygon; the polygons do not flatten anything


BUILDINGS = [("ExcludeDetectedBuildings", "5C1A2387-1F07-47DF-A569-962CF6258E55", "UINT8", 1),
             ("ExcludeOSMBuildings", "F3C2635D-9F2F-458F-8663-90B3837BED09", "UINT8", 1),
             ("ExcludeMSBuildings", "F78A3074-8AD5-4B8B-92C4-C1C948BB7AA5", "UINT8", 1),
             ("ExcludeTIN", "18B58CBF-AE02-4A19-8AA9-3809E8E73400", "UINT8", 1)]

NO_VEGETATION = [("VegetationScale", "6A043F59-E6F2-4117-A2E4-D510E7317C29", "UINT32", 0),
                 ("VegetationDensity", "41EFF715-C392-4B31-A457-50A504353A90", "UINT32", 0)]
NO_ROCKS = [("AffectRocks", "F60DBBC7-DE6F-4FEA-BE7E-AFB1D73D57E7", "UINT8", 1),
            ("ExcludeRocks", "F104723A-D6D1-4B2E-9B44-ACCD8AB372DC", "UINT8", 1)]


def polygon(name, points, group, nl, tag=TAG, extra=NO_VEGETATION):
    guid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"leto/{tag}/{name}")).upper()
    attributes = [("UniqueGUID", "359C73E8-06BE-4FB2-ABCB-EC942F7761D0", "GUID", "{%s}" % guid), *extra,
                  ("Layer", "9E2B4C3E-7D84-453F-9DCC-B6498FF46703", "UINT32", LAYER)]
    out = [f'\t<Polygon version="0.5.0" displayName="{tag} - {name}" groupIndex="{group}" altitude="{ALTITUDE:.6f}">']
    out += [f'\t\t<Attribute name="{n}" guid="{{{g}}}" type="{t}" value="{v}"/>' for n, g, t, v in attributes]
    out += ['\t\t<Vertex lat="%.14f" lon="%.14f"/>' % tuple(p) for p in points]
    return nl.join(out + ["\t</Polygon>", ""])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(os.path.join(os.path.dirname(__file__), "..", "no_trees.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    areas, cleared, rocks = data["areas"], data["cleared"], data["no rocks"]
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    s = re.sub(rf'\t<Polygon [^>]*displayName="(?:{TAG}|{TAG_CLEARED}|{TAG_ROCKS}) - .*?</Polygon>\r?\n', "", s, flags=re.S)
    nl = "\r\n" if "\r\n" in s else "\n"
    body = "".join(polygon(n, p, FIRST_GROUP + i, nl) for i, (n, p) in enumerate(areas.items()))
    body += "".join(polygon(n, p, FIRST_GROUP_CLEARED + i, nl, TAG_CLEARED, BUILDINGS + NO_VEGETATION) for i, (n, p) in enumerate(cleared.items()))
    body += "".join(polygon(n, p, FIRST_GROUP_ROCKS + i, nl, TAG_ROCKS, NO_ROCKS) for i, (n, p) in enumerate(rocks.items()))
    print(f"{len(areas)} areas without trees, {len(cleared)} without trees or buildings, {len(rocks)} without rocks")
    if a.write:
        assert s.count("\t<Airport ") == 1
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s.replace("\t<Airport ", body + "\t<Airport ", 1))


if __name__ == "__main__":
    main()
