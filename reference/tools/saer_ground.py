"""Give the SAER apron (PE9) an even slope with one terrain Rectangle, in LETO.xml.

The simulator's own ground has a trench across the apron, 64 to 75 m from its south edge, about 10 m wide and 0.3 m deep, and a raised
patch in the middle of the south half. The heights were measured in MSFS 2024 with an aircraft taxiing over the whole apron (610 points).
The slope starts at the height the ground has where C9 comes in, so there is no step there, and is the straight line that then fits the
north half best. It is within 0.2 m of the ground at every edge but the south-west one (up to 0.7 m above it), where nothing taxies. The
Rectangle covers the pavement and 2 m around it, and FALLOFF joins it to the ground outside: with forceElevation it is a sharp cut
instead (SDK, Rectangle Objects). Without surface nor forceElevation the simulator ignored it. It can be run again.

    python reference/tools/saer_ground.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from letoxml import XML_PATH
from saer import BEARING, ORIGIN
from twy_lights import KX, KY

NAME, INDEX = "Ground - SAER", 9161
S0, S1, T0, T1 = -2.0, 202.0, -2.0, 180.0          # metres along the south edge (north-east), and from it to the north-west
START, SLOPE = 607.21, 0.01087                     # height at T0, that of the ground on C9; metres per metre
FALLOFF = 20.0
SURFACE = "{47D48287-3ADE-4FC5-8BEC-B6B36901E612}"       # the one the editor writes, and the SDK's own sample has


def latlon(s, t):
    b = math.radians(BEARING)
    return (ORIGIN[0] + (s * math.cos(b) + t * math.sin(b)) / KY, ORIGIN[1] + (s * math.sin(b) - t * math.cos(b)) / KX)


def rectangle():
    s = (S0 + S1) / 2
    (la, lo), (la2, lo2) = latlon(s, T0), latlon(s, T1)
    return (f'\t<Rectangle displayName="{NAME}" groupIndex="{INDEX}" width="{S1 - S0:.6f}" falloff="{FALLOFF:.6f}" surface="{SURFACE}"'
            f' priority="0" precision="TRUE" forceElevation="FALSE"'
            f' latitude="{la:.14f}" longitude="{lo:.14f}" altitude="{START:.6f}"'
            f' latitude2="{la2:.14f}" longitude2="{lo2:.14f}" altitude2="{START + SLOPE * (T1 - T0):.6f}"/>')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t<Rectangle displayName="{NAME}"[^>]*?(/>|>.*?</Rectangle>)\r?\n', "", s, flags=re.S)
    assert f'groupIndex="{INDEX}"' not in s and s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", rectangle() + nl + "\t<Airport ", 1)
    print(rectangle().strip())
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
