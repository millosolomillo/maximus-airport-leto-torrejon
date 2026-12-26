"""Place the 18 runway distance remaining signs of distance_signs.json as MSFS taxiway signs.

MSFS has no white on black, so they use the "location" type (yellow on black), to be replaced by 3D models. "heading" is
taken to be where the face looks at with justification LEFT, as in published airports. It can be run again: its signs are
replaced.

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
        f'lon="{g["lon"]:.14f}" heading="{g["faces"]:.6f}" label="l{g["number"]}" justification="LEFT" size="{SIZE}"/>{nl}' for i, g in enumerate(signs))
    print(f"{len(signs)} signs")
    if a.write:
        end = "\t\t</LightPreset>" + nl
        i = s.rindex(end) + len(end)
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s[:i] + body + s[i:])


if __name__ == "__main__":
    main()
