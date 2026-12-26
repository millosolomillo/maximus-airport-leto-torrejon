"""Give the SAER apron (PE9) an even slope with one terrain Rectangle, in LETO.xml.

The simulator's own ground has a trench across the apron, 64 to 75 m from its south edge, about 10 m wide and 0.3 m deep, and a raised
patch in the middle of the south half. The heights were measured in MSFS 2024 with an aircraft taxiing over the whole apron (610 points);
the slope is the straight line that fits them best without the trench: 606.99 m at the south edge and 1.27 % up to the north-west.
The largest change is 0.5 m, at the south-west corner. The Rectangle covers the pavement and 2 m around it, and FALLOFF joins it to the
ground outside. Without surface and forceElevation the simulator ignores it (the editor shows "Enable Terraforming" off): both are
written as the editor saves them when it is on. It can be run again.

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
SOUTH, SLOPE = 606.991, 0.01268                    # height at the south edge, metres per metre
FALLOFF = 20.0
SURFACE = "{47D48287-3ADE-4FC5-8BEC-B6B36901E612}"       # the one the editor writes, and the SDK's own sample has


def latlon(s, t):
    b = math.radians(BEARING)
    return (ORIGIN[0] + (s * math.cos(b) + t * math.sin(b)) / KY, ORIGIN[1] + (s * math.sin(b) - t * math.cos(b)) / KX)


def rectangle():
    s = (S0 + S1) / 2
    (la, lo), (la2, lo2) = latlon(s, T0), latlon(s, T1)
    return (f'\t<Rectangle displayName="{NAME}" groupIndex="{INDEX}" width="{S1 - S0:.6f}" falloff="{FALLOFF:.6f}" surface="{SURFACE}"'
            f' priority="0" precision="TRUE" forceElevation="TRUE"'
            f' latitude="{la:.14f}" longitude="{lo:.14f}" altitude="{SOUTH + SLOPE * T0:.6f}"'
            f' latitude2="{la2:.14f}" longitude2="{lo2:.14f}" altitude2="{SOUTH + SLOPE * T1:.6f}"/>')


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
