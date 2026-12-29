"""Place the buildings of the SAER (hangar, offices, the ones to the north), the Bo 105 of its entrance and the two EC135 of the hangar in LETO.xml.

They were measured on aerial imagery (Esri and the 2009 orthophoto) together with an aerial photo, in the same frame as saer.py: s along
the south edge of the apron, t to the north. The three buildings and the two EC135 are modelled about one point, so they share position and heading.
What goes around them (road, car parks, lawns, trees) is in saer_surroundings.py.
The apron, its stands and its lines are the author's and stay as they are. RAISE is what each one goes up over the ground.

The ground: the simulator's own rises 0.4 m from the doors of the hangar to its back wall and came out through the floor, so two soft
terrain Rectangles level it. The airport lowers all the ground around here, and does so after them: a Rectangle written level comes out
SINK lower, less to the north and more the higher it is. SINK comes from 169 points measured with SimConnect with and without that
lowering (9 cm at most from the fit; 4 cm on the Rectangles when fitted to the untouched ground alone), and each Rectangle is written as
a ramp that undoes it. Now and then, in DevMode, that lowering is missing and the whole area, apron included, stands 0.8 to
1.6 m higher: measurements taken then (apron at 610.9 m instead of 609.3 m) are of no use. No forceElevation: it ignores the lowering and
left the hangar on a step. They start behind the doors, so the apron keeps its ground, and LEVEL is that of the apron there.
Models: blender/leto_saer.blend. It can be run again: what it wrote before is replaced.

    python reference/tools/saer_buildings.py [--xml PATH] [--write]
"""
import argparse
import math
import re
import uuid

from letoxml import XML_PATH

TAG = "SAER building"
ORIGIN, BEARING = (40.499759946234434, -3.4515196041116822), 47.080814      # as saer.py
KX, KY = 111320 * math.cos(math.radians(40.5)), 111132

# model, s, t, how much it is turned in that frame, RAISE
RAISE, YARD = 0.12, 0.02                                  # floors over the terrace, level with the pavements; what stands on the asphalt
PLACES = [("LETO_SAER_Hangar", 120.0, 202.0, 0, RAISE), ("LETO_SAER_Oficinas", 120.0, 202.0, 0, RAISE), ("LETO_SAER_Norte", 120.0, 202.0, 0, YARD),
          ("LETO_SAER_Bo105", 59.9, 263.9, -82, YARD + 0.08),  # over the gravel, which is in the model of the north
          ("LETO_SAER_EC135M", 120.0, 202.0, 0, RAISE), ("LETO_SAER_EC135V", 120.0, 202.0, 0, RAISE)]
SURFACE = "{47D48287-3ADE-4FC5-8BEC-B6B36901E612}"        # as saer_ground.py
LEVEL = 609.30                                            # ground wanted: the apron has 609.29 to 609.35 m at the doors
SINK = (-1.065, 0.00718, -0.1434)                         # what the airport adds to the ground: at t = 225 m and 610 m, per metre of t, per metre of altitude
TERRACE = [("soft 1", 9163, -6.0, 216.0, 186.0, 283.0, 12.0, 0), ("soft 2", 9164, 14.0, 200.0, 186.5, 262.0, 6.0, 1)]      # name, index, s from and to, t from and to, falloff, priority

def latlon(s, t):
    b = math.radians(BEARING)
    return ORIGIN[0] + (s * math.cos(b) + t * math.sin(b)) / KY, ORIGIN[1] + (s * math.sin(b) - t * math.cos(b)) / KX


def guid(name):
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + name)).upper() + "}"


def altitude(t):
    """what has to be written at t for the ground to come out at LEVEL"""
    return 610 + (LEVEL - 610 - SINK[0] - SINK[1] * (t - 225)) / (1 + SINK[2])


def ground():
    for name, index, s0, s1, t0, t1, falloff, priority in TERRACE:
        (la, lo), (la2, lo2) = latlon((s0 + s1) / 2, t0), latlon((s0 + s1) / 2, t1)
        yield (f'\t<Rectangle displayName="{TAG} ground {name}" groupIndex="{index}" width="{s1 - s0:.6f}" falloff="{falloff:.6f}" surface="{SURFACE}"'
               f' priority="{priority}" precision="TRUE" forceElevation="FALSE" latitude="{la:.14f}" longitude="{lo:.14f}" altitude="{altitude(t0):.6f}"'
               f' latitude2="{la2:.14f}" longitude2="{lo2:.14f}" altitude2="{altitude(t1):.6f}"/>\n')


def insert(s):
    s = re.sub(rf'\t<Rectangle displayName="{TAG} ground [^>]*?(/>|>.*?</Rectangle>)\n', "", s, flags=re.S)
    assert not any(f'groupIndex="{p[1]}"' in s for p in TERRACE) and s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", "".join(ground()) + "\t<Airport ", 1)
    s = re.sub(rf'\t<SceneryObject displayName="{TAG} .*?</SceneryObject>\n', "", s, flags=re.S)
    objects = "".join('\t<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="%.14f" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="FALSE" snapToNormal="FALSE">\n'
                      '\t\t<LibraryObject name="%s" scale="1.000000"/>\n\t</SceneryObject>\n' % (TAG, name, *latlon(x, y), up, (BEARING + 90 - turn) % 360, guid(name)) for name, x, y, turn, up in PLACES)
    mark = '\t<SceneryObject displayName="LETO_QRA"'
    assert s.count(mark) == 1, mark
    return s.replace(mark, objects + mark)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s = insert(raw.replace("\r\n", "\n"))
    for name, x, y, turn, up in PLACES:
        print(name, "%.7f %.7f" % latlon(x, y), "heading %.2f" % ((BEARING + 90 - turn) % 360))
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
