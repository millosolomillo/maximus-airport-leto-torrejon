"""Place the 24 shelters of the fighter apron in LETO.xml, one over each combat stand (numbers 1-8 and 33-48).

The stands and their taxi lines are the author's and stay as they are (up to 2 m from the painted lines): each shelter is
centred on its stand line and turned with it, so that aircraft pass between the legs. Along the line it stays where the real
one is. They lean with the apron, which falls up to 1.2 %: the ground was measured in MSFS 2024 under every leg, and as snapToNormal
did not turn them, the slope is in the model. SLOPES has the six of the models and VARIANT the one of each stand, within 2.5 cm of the
ground at every leg. Export the models again if SLOPES changes.
ROWS has the real shelters, measured on recent aerial imagery (Esri): three even rows of eight, in metres east and
north of ORIGIN. Model: blender/leto_caseta_caza.blend.
It can be run again: what it wrote before is replaced. Run it again if the stands move.

    python reference/tools/fighter_shelters.py [--xml PATH] [--write]
"""
import argparse
import math
import re
import uuid

from letoxml import XML_PATH, Local, load_xml

TAG = "Fighter shelter"
MODEL = "LETO_Caseta_Caza"
ORIGIN = 40.49609, -3.43877

# number of the first stand, first shelter, step, heading of the long axis (the runway, 30 degrees to each side)
ROWS = [(1, (-61.96, 65.33), (16.576, -15.726), 13.4),
        (33, (0.03, 130.54), (16.528, -15.810), 73.4),
        (41, (-115.09, 8.10), (16.590, -15.765), 73.4)]

# model: how much the ground rises to the right and towards the heading, in %
SLOPES = {1: (-0.37, 0.85), 2: (-0.10, 0.61), 3: (-1.05, 0.27), 4: (-0.66, 0.32), 5: (-0.74, -0.16), 6: (-0.41, 0.02)}
VARIANT = {1: 1, 2: 1, 3: 2, 4: 2, 5: 2, 6: 2, 7: 2, 8: 2,
           33: 3, 34: 3, 35: 3, 36: 4, 37: 4, 38: 4, 39: 4, 40: 4,
           41: 5, 42: 5, 43: 6, 44: 6, 45: 6, 46: 6, 47: 6, 48: 6}

# metres from the ground at the centre of each shelter to the plane of its legs
RAISE = {1: -0.003, 2: 0.004, 3: -0.002, 4: 0.018, 5: 0.0, 6: 0.021, 7: -0.001, 8: -0.006,
         33: 0.003, 34: -0.025, 35: 0.003, 36: 0.005, 37: -0.030, 38: -0.046, 39: 0.0, 40: -0.012,
         41: -0.003, 42: 0.004, 43: -0.008, 44: 0.008, 45: 0.026, 46: 0.020, 47: -0.002, 48: -0.011}

HALF = 10.7                                                      # from the centre of a shelter to its end arches


def guid(variant):
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"maximus-airport-leto-torrejon/{MODEL}_{variant}")).upper() + "}"


def real():
    """(stand, lat, lon, heading) of the real shelters"""
    loc = Local(*ORIGIN)
    return [(first + i, *loc.ll(e + i * de, n + i * dn), heading) for first, (e, n), (de, dn), heading in ROWS for i in range(8)]


def shelters(path):
    """(stand, lat, lon, heading) on the lines of the XML, and how far each line strays from the axis of its shelter"""
    loc = Local(*ORIGIN)
    airport = load_xml(path)[1]
    at = lambda p: (float(p.get("lat")), float(p.get("lon")))
    points = {int(p.get("index")): at(p) for p in airport.iter("TaxiwayPoint")}
    stands = [(int(p.get("number")), int(p.get("index")), at(p)) for p in airport.iter("TaxiwayParking") if p.get("type") == "RAMP_MIL_COMBAT"]
    ends = {}
    for t in airport.iter("TaxiwayPath"):
        if t.get("type") == "PARKING":
            ends.setdefault(int(t.get("end")), []).append(points[int(t.get("start"))])
    out = []
    for number, lat, lon, heading in real():
        distance, index, place = min((loc.dist((lat, lon), p), i, p) for n, i, p in stands if n == number)
        assert distance < 4 and len(ends[index]) == 2, number
        (a0, c0), (a1, c1), (a2, c2) = sorted(loc.along_across((lat, lon), heading, p) for p in (place, *ends[index]))
        assert a0 < -HALF < a1 < HALF < a2, number
        across = lambda a: c0 + (c1 - c0) * (a - a0) / (a1 - a0) if a < a1 else c1 + (c2 - c1) * (a - a1) / (a2 - a1)
        back, front = across(-HALF), across(HALF)
        bend = across(a1) - (back + front) / 2 - (front - back) * a1 / (2 * HALF)
        centre = loc.offset(lat, lon, heading, 0, (back + front) / 2 + bend / 2)
        out.append((number, *centre, heading + math.degrees(math.atan2(front - back, 2 * HALF)), abs(bend) / 2))
    return out


def insert(s, places):
    s = re.sub(rf'\t<SceneryObject displayName="{TAG} .*?</SceneryObject>\n', "", s, flags=re.S)
    objects = "".join('\t<SceneryObject displayName="%s %d" lat="%.14f" lon="%.14f" alt="%.14f" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="FALSE" snapToNormal="FALSE">\n'
                      '\t\t<LibraryObject name="%s" scale="1.000000"/>\n\t</SceneryObject>\n' % (TAG, *place[:3], RAISE[place[0]], place[3], guid(VARIANT[place[0]])) for place in places)
    mark = '\t<SceneryObject displayName="LETO_QRA"'
    assert s.count(mark) == 1, mark
    return s.replace(mark, objects + mark)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    places = shelters(a.xml)
    s = insert(raw.replace("\r\n", "\n"), places)
    loc = Local(*ORIGIN)
    print(f"{len(places)} shelters, lines within {max(p[4] for p in places):.2f} m of their axis; up to "
          f"{max(loc.dist(p[1:3], q[1:3]) for p, q in zip(places, real())):.2f} m and {max(abs(p[3] - q[3]) for p, q in zip(places, real())):.1f} degrees from the real ones")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
