"""Place the 18 runway distance remaining signs of distance_signs.json as MSFS taxiway signs.

They use the "location" type (yellow on black), as the real ones. The white box and large number need a 3D model. With
justification LEFT the face looks 90 degrees to the right of "heading" (seen in the simulator). A sign has a minimum width
and aligns its text to the left, so the number goes between two spaces ("_") to be centred. It can be run again: its signs
are replaced.

    python reference/tools/distance_signs.py [--xml PATH] [--write]
"""
import argparse
import json
import os
import re

from letoxml import XML_PATH

TAG = "Distance"
FIRST_GROUP = 9301
SIZE = "SIZE5"                                          # the largest; MSFS does not give the size in metres


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(os.path.join(os.path.dirname(__file__), "..", "distance_signs.json"), encoding="utf-8") as fh:
        signs = json.load(fh)["signs"]
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t\t<TaxiwaySign displayName="{TAG} [^>]*/>\r?\n', "", s)
    body = "".join(
        f'\t\t<TaxiwaySign displayName="{TAG} {g["runway"]} - {g["number"]}" parentGroupID="1" groupIndex="{FIRST_GROUP + i}" lat="{g["lat"]:.14f}" '
        f'lon="{g["lon"]:.14f}" heading="{(g["faces"] - 90) % 360:.6f}" label="l_{g["number"]}_" justification="LEFT" size="{SIZE}"/>{nl}' for i, g in enumerate(signs))
    print(f"{len(signs)} signs")
    if a.write:
        end = "\t\t</LightPreset>" + nl
        i = s.rindex(end) + len(end)
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s[:i] + body + s[i:])


if __name__ == "__main__":
    main()
