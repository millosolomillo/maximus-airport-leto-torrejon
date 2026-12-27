"""Place the signs of the holding positions (taxi_signs.json) as MSFS taxiway signs.

Label: l[..] is yellow on black, m[..] white on red. With justification LEFT the face looks 90 degrees to the right of "heading" (seen in the
simulator with the distance signs). It can be run again: its signs are replaced.

    python reference/tools/taxi_signs.py [--xml PATH] [--write]
"""
import argparse
import json
import math
import os
import re

from hold_lines import BEARING, latlon
from letoxml import XML_PATH

TAG = "Hold sign"
FIRST_GROUP = 9331
SIZE = "SIZE3"                                          # the default of MSFS, which does not give the size in metres


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(os.path.join(os.path.dirname(__file__), "..", "taxi_signs.json"), encoding="utf-8") as fh:
        signs = json.load(fh)["signs"]
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t\t<TaxiwaySign displayName="{TAG} [^>]*/>\r?\n', "", s)
    body = ""
    for i, g in enumerate(signs):
        faces = BEARING - math.degrees(math.atan2(g["faces"][1], g["faces"][0]))
        lat, lon = latlon(g["a"], g["x"])
        body += (f'\t\t<TaxiwaySign displayName="{TAG} {g["name"]}" parentGroupID="1" groupIndex="{FIRST_GROUP + i}" lat="{lat:.14f}" lon="{lon:.14f}" '
                 f'heading="{(faces - 90) % 360:.6f}" label="{g["label"]}" justification="LEFT" size="{SIZE}"/>{nl}')
        print(f'{g["name"]:9} looks at {faces % 360:5.1f}  {g["label"]}')
    if a.write:
        end = "\t\t</LightPreset>" + nl
        i = s.rindex(end) + len(end)
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s[:i] + body + s[i:])


if __name__ == "__main__":
    main()
