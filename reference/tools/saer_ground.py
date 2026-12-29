"""Fill the trench across the SAER apron (PE9) with two narrow terrain Rectangles, in LETO.xml. The rest of the ground is left alone.

The simulator's own ground has a trench 64 to 75 m from the south edge of the apron, about 10 m wide and 0.3 m deep, on both sides of
its middle. It was measured in MSFS 2024 with an aircraft taxiing over the whole apron. Each patch goes from one side of the trench to
the other at the mean height the ground has there, within 0.12 m on every pass measured, and FALLOFF joins it to the ground around.
Without surface nor forceElevation the simulator ignores a Rectangle; with forceElevation="TRUE" its edge is a sharp cut. One ramp for
the whole apron was tried before: it left a step where C9 comes in. Without
forceElevation the ground does not come out at the altitude written: 608.005 m gave 606.665 m and 609.345 m gave 607.52 m at the same
point, so the altitudes are worked out from those two builds. It can be run again.

    python reference/tools/saer_ground.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from letoxml import XML_PATH
from saer import BEARING, ORIGIN
from twy_lights import KX, KY

SURFACE = "{47D48287-3ADE-4FC5-8BEC-B6B36901E612}"       # the one the editor writes, and the SDK's own sample has
T0, T1, FALLOFF = 63.0, 78.0, 8.0                        # metres from the south edge of the apron, to the north-west
GAIN = 0.638                                             # metres the ground goes up per metre of altitude, from two builds measured in the sim
PATCHES = [                                              # name, index, from and to (metres along the south edge); at T0 and at T1: altitude in
    ("Ground - SAER W", 9161, -2.0, 108.0, (609.11, 607.37, 607.77), (609.40, 607.64, 608.06)),    # the last build, ground it gave, ground wanted
    ("Ground - SAER E", 9162, 133.0, 200.0, (609.24, 607.42, 607.90), (609.45, 607.635, 608.11)),
]


def latlon(s, t):
    b = math.radians(BEARING)
    return (ORIGIN[0] + (s * math.cos(b) + t * math.sin(b)) / KY, ORIGIN[1] + (s * math.sin(b) - t * math.cos(b)) / KX)


def altitude(asked, got, wanted):
    return asked + (wanted - got) / GAIN


def rectangle(name, index, s0, s1, z0, z1):
    (la, lo), (la2, lo2) = latlon((s0 + s1) / 2, T0), latlon((s0 + s1) / 2, T1)
    return (f'\t<Rectangle displayName="{name}" groupIndex="{index}" width="{s1 - s0:.6f}" falloff="{FALLOFF:.6f}" surface="{SURFACE}"'
            f' priority="0" precision="TRUE" forceElevation="FALSE" latitude="{la:.14f}" longitude="{lo:.14f}" altitude="{altitude(*z0):.6f}"'
            f' latitude2="{la2:.14f}" longitude2="{lo2:.14f}" altitude2="{altitude(*z1):.6f}"/>')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(r'\t<Rectangle displayName="Ground - SAER[^"]*"[^>]*?(/>|>.*?</Rectangle>)\r?\n', "", s, flags=re.S)
    assert not any(f'groupIndex="{p[1]}"' in s for p in PATCHES) and s.count("\t<Airport ") == 1
    new = [rectangle(*p) for p in PATCHES]
    s = s.replace("\t<Airport ", "".join(r + nl for r in new) + "\t<Airport ", 1)
    print("\n".join(r.strip() for r in new))
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
