"""Add the polygons that keep the simulator's own trees off the airfield (reference/no_trees.json).

Each one has vegetation scale and density 0 and a higher layer than the author's polygon. It can be run again: its polygons are replaced.

    python reference/tools/no_trees.py [--xml PATH] [--write]
"""
import argparse
import json
import os
import re
import uuid

from letoxml import XML_PATH

TAG = "No trees"
FIRST_GROUP = 9001
LAYER = 10
ALTITUDE = 608.8          # as the author's polygon; the polygons do not flatten anything


def polygon(name, points, group, nl):
    guid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"leto/{TAG}/{name}")).upper()
    attributes = [("UniqueGUID", "359C73E8-06BE-4FB2-ABCB-EC942F7761D0", "GUID", "{%s}" % guid),
                  ("VegetationScale", "6A043F59-E6F2-4117-A2E4-D510E7317C29", "UINT32", 0),
                  ("VegetationDensity", "41EFF715-C392-4B31-A457-50A504353A90", "UINT32", 0),
                  ("Layer", "9E2B4C3E-7D84-453F-9DCC-B6498FF46703", "UINT32", LAYER)]
    out = [f'\t<Polygon version="0.5.0" displayName="{TAG} - {name}" groupIndex="{group}" altitude="{ALTITUDE:.6f}">']
    out += [f'\t\t<Attribute name="{n}" guid="{{{g}}}" type="{t}" value="{v}"/>' for n, g, t, v in attributes]
    out += ['\t\t<Vertex lat="%.14f" lon="%.14f"/>' % tuple(p) for p in points]
    return nl.join(out + ["\t</Polygon>", ""])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(os.path.join(os.path.dirname(__file__), "..", "no_trees.json"), encoding="utf-8") as fh:
        areas = json.load(fh)["areas"]
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    s = re.sub(rf'\t<Polygon [^>]*displayName="{TAG} - .*?</Polygon>\r?\n', "", s, flags=re.S)
    nl = "\r\n" if "\r\n" in s else "\n"
    body = "".join(polygon(n, p, FIRST_GROUP + i, nl) for i, (n, p) in enumerate(areas.items()))
    print(f"{len(areas)} polygons, {sum(map(len, areas.values()))} vertices")
    if a.write:
        assert s.count("\t<Airport ") == 1
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s.replace("\t<Airport ", body + "\t<Airport ", 1))


if __name__ == "__main__":
    main()
