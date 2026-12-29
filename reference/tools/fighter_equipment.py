"""Place ground equipment beside some of the fighter shelters in LETO.xml: towed power units, and chocks, cones and two military
vehicles of the simulator.

It is decoration: nothing shows which shelters have it in reality. The power units stand in the gap between two shelters and the
chocks and cones in the line of legs, out of the way of the aircraft. CHOCKS and CONE are objects of the library of the simulator. Its only
power unit we could name is a lorry, so the towed one is our model, blender/leto_generador.blend.
It can be run again: what it wrote before is replaced. Run it after fighter_shelters.py.

    python reference/tools/fighter_equipment.py [--xml PATH] [--write]
"""
import argparse
import re
import uuid

from fighter_shelters import ORIGIN, shelters
from letoxml import XML_PATH, Local

TAG = "Fighter equipment"
GPU, TRUCK, CAR = "LETO_Generador", "Microsoft_Truck_Military_01_Green", "Microsoft_Car_Military"
CHOCKS, CHOCKS2, CONE = "Navy_Chocks_Pack01", "Navy_Chocks_Pack02", "Cone_Long_Yellow"
LIBRARY = {GPU: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + GPU)).upper() + "}",
           CHOCKS: "{17FEF37D-10DB-4269-A3E4-F54C6EC4893B}", CHOCKS2: "{1CE35717-1AE4-401F-92D0-3896DD58F7AB}",
           CONE: "{EABADA82-B33B-4BB9-9DD5-DB609923770E}"}

# the legs stand every 3.04 m, 1.52 m from the middle; what, stand, metres along and to the right of the axis of its shelter, turn from the axis
PLACED = [(GPU, 2, 3.0, 9.35, 3), (GPU, 5, -1.5, 9.35, 178), (GPU, 7, 2.0, 9.35, -4), (GPU, 34, -2.0, -9.35, 2), (GPU, 38, 2.5, -9.35, 183),
          (GPU, 42, 3.0, 9.35, -2), (GPU, 46, 0.0, 9.35, 176),
          (CHOCKS, 1, 0.0, -7.45, 88), (CHOCKS2, 2, -3.0, 7.45, -86), (CHOCKS, 3, 0.0, 7.45, -92), (CHOCKS2, 6, 3.0, -7.45, 93),
          (CHOCKS, 8, -3.0, -7.45, 84), (CHOCKS, 33, 3.0, -7.45, 95), (CHOCKS2, 35, 0.0, 7.45, -88), (CHOCKS, 37, 0.0, -7.45, 90),
          (CHOCKS2, 40, 3.0, 7.45, -94), (CHOCKS, 43, 0.0, -7.45, 86), (CHOCKS, 45, -3.0, 7.45, -85), (CHOCKS2, 47, 0.0, 7.45, -90),
          (CONE, 1, 2.6, -7.45, 0), (CONE, 1, 3.5, -7.40, 0), (CONE, 4, 0.0, 7.45, 0), (CONE, 36, -2.6, -7.45, 0), (CONE, 36, -3.5, -7.52, 0),
          (CONE, 44, 0.0, 7.45, 0), (CONE, 48, 3.0, -7.45, 0),
          (TRUCK, 8, 1.0, 12.5, 2), (CAR, 40, -3.0, 11.5, 181)]


def places(path):
    """(what, lat, lon, heading)"""
    loc = Local(*ORIGIN)
    at = {n: (lat, lon, h) for n, lat, lon, h, _ in shelters(path)}
    return [(what, *loc.offset(*at[n], along, right), (at[n][2] + turn) % 360) for what, n, along, right, turn in PLACED]


def insert(s, placed):
    s = re.sub(rf'\t<SceneryObject displayName="{TAG} .*?</SceneryObject>\n', "", s, flags=re.S)
    objects = ""
    for i, (what, lat, lon, heading) in enumerate(placed, 1):
        item = f'<LibraryObject name="{LIBRARY[what]}" scale="1.000000"/>' if what in LIBRARY else f'<SimObject containerTitle="{what}" scale="1.000000"/>'
        objects += (f'\t<SceneryObject displayName="{TAG} {i} {what}" lat="{lat:.14f}" lon="{lon:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="{heading:.6f}" '
                    f'imageComplexity="NORMAL" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="{"TRUE" if what in LIBRARY else "FALSE"}">\n\t\t{item}\n\t</SceneryObject>\n')
    mark = '\t<SceneryObject displayName="LETO_QRA"'
    assert s.count(mark) == 1, mark
    return s.replace(mark, objects + mark)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s = insert(raw.replace("\r\n", "\n"), places(a.xml))
    print(f"{len(PLACED)} pieces of equipment")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
