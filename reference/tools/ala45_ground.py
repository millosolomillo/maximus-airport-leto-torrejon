"""Take away the lump of ground under the flat-roofed building of Ala 45 (number 13 of its plan, 40.48588, -3.44782), with a terrain Rectangle in LETO.xml.

The lump is the building: its roof was left in the ground model of the IGN (603.5 m, and 599 m around it, 2 m grid), and the simulator has
the same. The ground around has an even slope, that the patch follows: PLANE, fitted to that model from 1 to 15 m off the building, and
raised to the heights measured in the simulator, 599.6 to 600.3 m. The edges fade into it over FALLOFF, without forceElevation, that cuts them.
The ground comes out lower than written that way (1.3 to 2 m at the SAER apron, see saer_ground.py): RAISE is there so that no pit is
left; it has to be corrected with what it gives in the simulator. It can be run again.

    python reference/tools/ala45_ground.py [--xml PATH] [--write]
"""
import argparse
import re

from letoxml import XML_PATH
from runway import HALF, latlon
from saer_ground import SURFACE

NAME, INDEX = "Ground - Ala 45 building", 9163
A0, A1, X0, X1 = -1029.5, -955.0, -738.0, -683.0         # the lump, in metres from the centre of the runway (to the north-east, to the north-west)
FALLOFF = 8.0
MIDDLE, SLOPE = 599.95, 0.011                            # ground wanted in the middle, and metres it goes up per metre to the north-east
RAISE = 1.5


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t<Rectangle displayName="{NAME}"[^>]*/>\r?\n', "", s)
    assert f'groupIndex="{INDEX}"' not in s and s.count("\t<Airport ") == 1
    (la, lo), (la2, lo2) = (latlon((HALF + q, (X0 + X1) / 2)) for q in (A0, A1))
    z, z2 = (MIDDLE + RAISE + SLOPE * side * (A1 - A0) / 2 for side in (-1, 1))
    new = (f'\t<Rectangle displayName="{NAME}" groupIndex="{INDEX}" width="{X1 - X0:.6f}" falloff="{FALLOFF:.6f}" surface="{SURFACE}"'
           f' priority="0" precision="TRUE" forceElevation="FALSE" latitude="{la:.14f}" longitude="{lo:.14f}" altitude="{z:.6f}"'
           f' latitude2="{la2:.14f}" longitude2="{lo2:.14f}" altitude2="{z2:.6f}"/>')
    s = s.replace("\t<Airport ", new + nl + "\t<Airport ", 1)
    print(new.strip())
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
