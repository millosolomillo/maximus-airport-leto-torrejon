"""Lights and ILS of runway 04-22 according to the AIP (AD 2.14, 2.19 and the ADC chart, AMDT 404/26).

    python3 reference/tools/runway_aids.py [--write]

- Runway lights: MEDIUM as the author had them (HIGH was too bright; the real ones are adjustable), last 900 m of the centreline coded in red.
- Approach lights of both ends: the simulator's ALSF1 without strobes, the closest to the CAT I of the AIP (RD 862/2009, 5.3.4.10-19):
  barrettes every 30 m up to 900 m and one crossbar at 300 m, as imagery and an old night video of 04 show. Its barrettes have 5 lights,
  really 4, and the few red lights next to the threshold are not real. The ADC chart draws the other CAT I system (Calvert).
  Barrettes made by hand for 04 (commit d376586) had 4 lights and more brightness by day, but were seen from behind too.
- Green wing bar of 22 (AIP): the green row of ALSF1 goes on beyond the runway edges, so none is drawn by hand.
- PAPI: distance to the threshold in the AIP (369 and 465 m), which is where the official 2009 orthophoto shows them. To the sides, each group
  where both the 2009 photo and recent imagery show its boxes: the first at 43.5-47 m from the centreline, the others every 9 m.
- PAPI of 04D (only that of its lights, by decision of the author): 4 units, only on the left, where recent imagery shows them. The simulator
  has no runway 04D, so each unit is a light row of two lamps with its own light preset, white above its angle and red below;
  they are always on. The box is the model the simulator uses for its own PAPI, one object per unit. A preset light aims along X, which is the left of the row's direction (seen in the simulator), and Y is up.
- ILS ITJA of runway 22 (localizer, glide slope and DME) defined here; that of the simulator is deleted (deleteAllILSs), so its
  navigation data for LETO is no longer updated by itself: check these numbers against each new AIP.
It can be run again; run it after twy_lights.py, which rewrites all the light rows.
"""
import math
import re
import sys

import letoxml
import runway

THR22_ELEV, GP_BEHIND, RDH = 617.7, 404, 16.8          # metres; reference datum height
GP_ALT = THR22_ELEV + RDH - GP_BEHIND * 0.0524078      # height from which 3 degrees gives that RDH; the AIP does not publish it

PAPI = {True: 369, False: 465}                        # metres from the threshold: runway 04, runway 22
# first box to the centreline (m), by end and side seen from the approach; 04 measured on a capture of the simulator over its 2009 photo,
# 22 on a recent image, both with the aiming points as ruler;
# biasX sets it some 1.3 m further out (measured in the simulator, with the
# taxiway edge lights as reference: 61.3 m for 60)
PAPI_SIDE = {("PRIMARY", "LEFT"): 45.0, ("PRIMARY", "RIGHT"): 44.6, ("SECONDARY", "LEFT"): 44.8, ("SECONDARY", "RIGHT"): 45.3}
BIAS = 1.3
BOX, BEHIND = "{6ECA826B-2FFC-4561-9572-68BFF41C3479}", .5      # model, and metres from PAPI_04D to its origin
# lamps in front of the two glasses of the box (m): to each side of its middle, height, and behind PAPI_04D; measured on a capture of the
# simulator (the glasses are some .4 to .6 behind it; the lamps go a little before them so that the box does not hide them)
GLASS, GLASS_HEIGHT, LAMP_BEHIND = .162, .755, .3
FIRST_GROUP = 6501                                     # groupIndex of the light rows of the PAPI of 04D
PAPI_04D = 1190.5                                      # metres from THR 04 (264.5 m from THR 04D): its boxes on both photos
HEADING_22 = 223.38
UNITS = {44.2: 3 + 30 / 60, 53.3: 3 + 10 / 60, 62.3: 2 + 50 / 60, 71.3: 2 + 30 / 60}      # metres to the left: angle, the highest next to the runway


def dms(d, m, s):
    return d + m / 60 + s / 3600


GP = f'lat="{dms(40, 30, 24.3):.8f}" lon="{-dms(3, 26, 7.1):.8f}"'
# course: that of the runway (223.38 true). The AIP gives the station variation, 1 W, and 224 magnetic.
# width: 210 m at the threshold, 4595 m away (ICAO); not published. Localizer altitude: estimated.
# heading: with 224.38 the needle was centred on 223.434 true and the runway, seen from the antenna, is at 223.363 (flight recorded in the simulator)
# bias of the DME: with the N; plain 0.23 did nothing in the simulator (the schema takes a distance, metres without suffix)
ILS = f'''<Ils lat="{dms(40, 28, 43.1):.8f}" lon="{-dms(3, 28, 5.8):.8f}" alt="597.0" heading="224.31" frequency="109.500" end="SECONDARY" range="25N" magvar="1.0" ident="ITJA" width="2.7" backCourse="FALSE" lsCategory="CAT1">
	<GlideSlope {GP} alt="{GP_ALT:.1f}" pitch="3.0" range="10N"/>
	<Dme {GP} alt="622.0" range="25N" bias="0.23N"/>
</Ils>'''


def put(tag, **values):
    for k, v in values.items():
        tag, n = re.subn(rf'\b{k}="[^"]*"', f'{k}="{v}"', tag)
        if not n:
            tag = re.sub(r"\s*/>$", f' {k}="{v}"/>', tag)
    return tag


def no_hand_made(s):
    """Remove the light rows, presets and light support that earlier versions of this tool wrote."""
    s = re.sub(r'[ \t]*<EdgeLights displayName="(?:APP|THR|04D) .*?</EdgeLights>\r?\n', "", s, flags=re.S)
    s = re.sub(r'[ \t]*<LightPreset name="(?:APP|THR|04D) .*?</LightPreset>\r?\n', "", s, flags=re.S)
    return re.sub(r'[ \t]*<LightSupport displayName="APP [^>]*/>\r?\n', "", s)


def papi_04d(s, nl):
    rows, presets = [], []
    for i, (t, angle) in enumerate(UNITS.items()):
        name, tan = f"04D PAPI {angle:.2f}", math.tan(math.radians(angle))
        rows += [f'\t\t\t<EdgeLights displayName="{name}" parentGroupID="1" groupIndex="{FIRST_GROUP + i}" preset="{name}" snapToVertices="TRUE">']
        rows += ['\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % runway.latlon((PAPI_04D + LAMP_BEHIND, t + d)) for d in (-GLASS, GLASS)] + ["\t\t\t</EdgeLights>"]
        presets += [f'\t\t<LightPreset name="{name}" phase="0.000000" mesh="{{00000000-0000-0000-0000-000000000000}}">']
        presets += [f'\t\t\t<Light relativePosition="0.000000 {GLASS_HEIGHT:.6f} 0.000000" direction="1.000000 0.000000 0.000000" direction2="{-g * tan:.6f} {g:.6f} 0.000000" '
                    f'type="ANGLEDIRECTIONAL" fade="NO_FADE" boostDayLight="TRUE" radius="1.000000" color="{rgb}" intensity="50.000000" '
                    'duration="0.000000" period="0.000000" phase="0.000000"/>' for g, rgb in ((1, "255 255 255"), (-1, "255 0 0"))]
        presets += ["\t\t</LightPreset>"]
    end = "\t\t</ApronEdgeLights>"
    assert s.count(end) == 1
    return s.replace(end, nl.join(rows + [end] + presets))


def boxes_04d(s, nl):
    s = re.sub(r'\t<SceneryObject displayName="04D PAPI .*?</SceneryObject>\r?\n', "", s, flags=re.S)
    new = ""
    for i, (t, angle) in enumerate(UNITS.items()):
        lat, lon = runway.latlon((PAPI_04D + BEHIND, t))
        new += (f'\t<SceneryObject displayName="04D PAPI {angle:.2f} box" groupIndex="{FIRST_GROUP + 10 + i}" lat="{lat:.14f}" lon="{lon:.14f}" alt="0.00000000000000" '
                f'pitch="0.000000" bank="0.000000" heading="{HEADING_22:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">{nl}'
                f'\t\t<LibraryObject name="{BOX}" scale="1.000000"/>{nl}\t</SceneryObject>{nl}')
    at = s.index("\t<SceneryObject ")
    return s[:at] + new + s[at:]


def main():
    s = open(letoxml.XML_PATH, newline="", encoding="utf-8").read()
    a = s.index("<Runway "); b = s.index("</Runway>", a)
    r, nl = s[a:b], "\r\n" if "\r\n" in s else "\n"
    r = re.sub(r"<Lights [^>]*/>", lambda m: put(m[0], center="MEDIUM", edge="MEDIUM", centerRed="TRUE"), r)
    r = re.sub(r"<ApproachLights [^>]*/>", lambda m: put(m[0], system="ALSF1", reil="TRUE", endLights="TRUE", offset="30.000000", spacing="30.000000"), r)
    def vasi(m):
        end, side = (re.search(rf'\b{k}="(\w+)"', m[0])[1] for k in ("end", "side"))
        return put(m[0], biasX=f"{PAPI_SIDE[end, side] - BIAS:.6f}", biasZ=f"{1829 - PAPI[end == 'PRIMARY']:.6f}")
    r = re.sub(r"<Vasi [^>]*/>", vasi, r)
    r = re.sub(r"[ \t]*<Ils .*?</Ils>\r?\n", "", r, flags=re.S)
    i = r.index("<RunwayStart "); i = r.rindex("\n", 0, i) + 1
    r = r[:i] + "".join("\t\t\t" + x + nl for x in ILS.split("\n")) + r[i:]
    s = papi_04d(no_hand_made(s[:a] + r + s[b:]), nl)
    s = boxes_04d(s, nl)
    s, n = re.subn(r'deleteAllILSs="\w+"', 'deleteAllILSs="TRUE"', s)
    assert n == 1
    print(f"glide slope at {GP_ALT:.1f} m")
    if "--write" in sys.argv:
        open(letoxml.XML_PATH, "w", newline="", encoding="utf-8").write(s)
        print("written")


if __name__ == "__main__":
    main()
