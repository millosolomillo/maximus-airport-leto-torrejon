"""Place the alert hangar at the end of C7 (the northern QRA) with its equipment in LETO.xml.

One concrete building with two open bays. Its size comes from the ENAIRE outline (50.4 x 27.0 m, front to 268.4 degrees). It stands between the two slabs already
drawn there: the front on the edge of the platform, the exhaust frames on the slabs behind, and the axis of each bay on its painted line. The ground, the lines
and the taxi points are the author's and stay as they are; the light poles are another model.
In a frame of its own: s along the front to the north, t to the platform (west). Models: blender/leto_qra_norte.blend. It can be run again: what it wrote before is replaced.

    python reference/tools/qra_north.py [--xml PATH] [--write]
"""
import argparse
import math
import re
import uuid

from letoxml import XML_PATH

TAG = "QRA norte"
CENTRE, FRONT = (40.50575787, -3.43043462), 268.4
KX, KY = 84650, 111050

# model, s, t, turn from the front, snap to the slope
PLACES = [("LETO_QRA_Norte", 0, 0, 180, False), ("LETO_QRA_Norte_Equipo", 0, 0, 180, False), ("LETO_Generador", 4.2, 15.4, 88, True), ("LETO_Generador", .4, 15.6, 93, True)]


def latlon(s, t):
    f = math.radians(FRONT)
    n = f + math.pi / 2
    return CENTRE[0] + (s * math.cos(n) + t * math.cos(f)) / KY, CENTRE[1] + (s * math.sin(n) + t * math.sin(f)) / KX


def guid(name):
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + name)).upper() + "}"


def insert(s):
    s = re.sub(rf'\t<SceneryObject displayName="{TAG} .*?</SceneryObject>\n', "", s, flags=re.S)
    objects = "".join('\t<SceneryObject displayName="%s %d %s" lat="%.14f" lon="%.14f" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="%s">\n'
                      '\t\t<LibraryObject name="%s" scale="1.000000"/>\n\t</SceneryObject>\n' % (TAG, i, name, *latlon(x, y), (FRONT + turn) % 360, "TRUE" if snap else "FALSE", guid(name)) for i, (name, x, y, turn, snap) in enumerate(PLACES, 1))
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
    for name, x, y, turn, _ in PLACES:
        print(name, "%.7f %.7f" % latlon(x, y), "heading %.2f" % ((FRONT + turn) % 360))
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
