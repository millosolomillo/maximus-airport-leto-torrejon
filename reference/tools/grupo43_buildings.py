"""Place the hangar of the 43 Grupo with its Canadair, both office buildings and the sign of the base in LETO.xml.

They were measured on aerial imagery (Esri and the 2009 orthophoto), the hangar and the aircraft also on a photo taken in front of the doors and the sign on another
one, in a frame of their own: s along the front of the hangar to the north-east, t to the apron (north-west). The Canadair shares the point of the hangar, so that
its wheels stand on that floor whatever the ground does. The apron, its stands and its lines are the author's and stay as they are.

RAISE is what each one goes up over the ground at its own point. The ground was measured in the simulator every 2 m: under the hangar it falls 0.6 m from the doors
to the back and its highest place is 0.18 m over the point of the hangar, so the floor goes 0.09 m above that; the ramp at the doors, the steps and the ramps of
the side doors were modelled down to the ground in front of each one, and the walls go 1.3 m down. The offices, the terminal and the sign stand on their pavement or
lawn (grupo43_surroundings.py). Models: blender/leto_43grupo.blend. It can be run again: what it wrote before is replaced.

    python reference/tools/grupo43_buildings.py [--xml PATH] [--write]
"""
import argparse
import math
import re
import uuid

from letoxml import XML_PATH

TAG = "43 Grupo"
ORIGIN, BEARING = (40.480047777454516, -3.455205009063162), 43.0
KX, KY = 111320 * math.cos(math.radians(40.5)), 111132

# model, s, t, heading, RAISE
FRONT = BEARING + 90
PLACES = [("LETO_43_Hangar", 0.0, 0.0, FRONT, 0.254), ("LETO_43_Canadair", 0.0, 0.0, FRONT, 0.254),
          ("LETO_43_Oficinas", 48.5, -1.8, FRONT, 0.13), ("LETO_43_Terminal", 226.5, 14.5, FRONT, 0.03),    # their feet: the roofs of the picture lean 0.4 m per metre to the north-east
          ("LETO_43_Cartel", 195.72, 51.1, 358.85, 0.11)]


def latlon(s, t):
    b = math.radians(BEARING)
    return ORIGIN[0] + (s * math.cos(b) + t * math.sin(b)) / KY, ORIGIN[1] + (s * math.sin(b) - t * math.cos(b)) / KX


def guid(name):
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + name)).upper() + "}"


def insert(s):
    s = re.sub(rf'\t<SceneryObject displayName="{TAG} .*?</SceneryObject>\n', "", s, flags=re.S)
    objects = "".join('\t<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="%.14f" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="FALSE" snapToNormal="FALSE">\n'
                      '\t\t<LibraryObject name="%s" scale="1.000000"/>\n\t</SceneryObject>\n' % (TAG, name, *latlon(x, y), up, heading, guid(name)) for name, x, y, heading, up in PLACES)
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
    for name, x, y, heading, up in PLACES:
        print(name, "%.7f %.7f" % latlon(x, y), "heading %.2f" % heading)
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
