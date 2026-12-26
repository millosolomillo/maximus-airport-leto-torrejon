"""Lights and ILS of runway 04-22 according to the AIP (AD 2.14, 2.19 and the ADC chart, AMDT 404/26).

    python3 reference/tools/runway_aids.py [--write]

- Runway lights: high intensity, last 900 m of the centreline coded in red.
- Approach lights: barrettes of 4 lights every 30 m up to 900 m on both ends, as light rows. The ADC chart draws a Calvert, but
  neither recent imagery nor the official 2009 orthophoto show its long bars. The crossbar of 30 m at 300 m
  is what the rules ask of every CAT I system (RD 862/2009, 5.3.4.10; it cannot be made out on the pale concrete); the extra
  bars at 150, 450, 600 and 750 m belong only to the system with single, double and triple lights (5.3.4.19). Green threshold lights and threshold identification lights are the
  simulator's. Beyond the slab of runway 22 the ground falls 12-17 m (IGN terrain model): a light support keeps them level.
- Runway 22 has a green wing bar (AIP).
- PAPI: distance to the threshold in the AIP (369 and 465 m), which is where the official 2009 orthophoto shows them.
- ILS ITJA of runway 22 (localizer, glide slope and DME) defined here; that of the simulator is deleted (deleteAllILSs), so its
  navigation data for LETO is no longer updated by itself: check these numbers against each new AIP.
It can be run again; run it after twy_lights.py, which rewrites all the light rows.
"""
import re
import sys

import letoxml
import runway

THR22_ELEV, GP_BEHIND, RDH = 617.7, 404, 16.8          # metres; reference datum height
GP_ALT = THR22_ELEV + RDH - GP_BEHIND * 0.0524078      # height from which 3 degrees gives that RDH; the AIP does not publish it

PAPI = {True: 369, False: 465}                        # metres from the threshold: runway 04, runway 22


FIRST_GROUP, LENGTH = 6501, 3658.0                     # groupIndex of the first light row; runway length
WHITE, GREEN = "APP white", "THR green"
# seen from every side: the SDK does not say which way direction 0 points. Intensity still to be adjusted in the simulator.
# Written as the editor saves it: numbers apart by spaces (the SDK page says commas, and the compiler rejects them).
PRESETS = {WHITE: ("255 244 222", 2000), GREEN: ("0 255 90", 1000)}
BARRETTE = (-2.25, -.75, .75, 2.25)
CROSSBAR = (4.5, 6.6, 8.7, 10.8, 12.9, 15)
SUPPORT = (3985, 4575, 44, 618.0)                      # s from, s to, width, altitude (level with the slab)


def dms(d, m, s):
    return d + m / 60 + s / 3600


GP = f'lat="{dms(40, 30, 24.3):.8f}" lon="{-dms(3, 26, 7.1):.8f}"'
# course: that of the runway (223.38 true). The AIP gives the station variation, 1 W, and 224 magnetic.
# width: 210 m at the threshold, 4595 m away (ICAO); not published. Localizer altitude: estimated.
ILS = f'''<Ils lat="{dms(40, 28, 43.1):.8f}" lon="{-dms(3, 28, 5.8):.8f}" alt="597.0" heading="224.38" frequency="109.500" end="SECONDARY" range="25N" magvar="1.0" ident="ITJA" width="2.7" backCourse="FALSE" lsCategory="CAT1">
	<GlideSlope {GP} alt="{GP_ALT:.1f}" pitch="3.0" range="10N"/>
	<Dme {GP} alt="622.0" range="25N" bias="0.23"/>
</Ils>'''


def put(tag, **values):
    for k, v in values.items():
        tag, n = re.subn(rf'\b{k}="[^"]*"', f'{k}="{v}"', tag)
        if not n:
            tag = re.sub(r"\s*/>$", f' {k}="{v}"/>', tag)
    return tag


def rows():
    """Light rows as (name, preset, points); points in metres from THR 04 along the runway and to its left."""
    out = []
    for end, s0, way in (("04", 0, -1), ("22", LENGTH, 1)):
        out += [(f"APP {end} barrettes", WHITE, [(s0 + way * 30 * k, t) for k in range(1, 31)]) for t in BARRETTE]
        out += [(f"APP {end} crossbar", WHITE, [(s0 + way * 300, g * t) for t in CROSSBAR]) for g in (1, -1)]
    return out + [("THR 22 wing bar", GREEN, [(LENGTH, g * (31 + 2.5 * k)) for k in range(5)]) for g in (1, -1)]


def lights(s, nl):
    s = re.sub(r'[ \t]*<EdgeLights displayName="(?:APP|THR) .*?</EdgeLights>\r?\n', "", s, flags=re.S)
    s = re.sub(r'[ \t]*<LightPreset name="(?:APP|THR) .*?</LightPreset>\r?\n', "", s, flags=re.S)
    s = re.sub(r'[ \t]*<LightSupport displayName="APP [^>]*/>\r?\n', "", s)
    body = []
    for i, (name, preset, pts) in enumerate(rows()):
        body.append(f'\t\t\t<EdgeLights displayName="{name}" parentGroupID="1" groupIndex="{FIRST_GROUP + i}" preset="{preset}" snapToVertices="TRUE">')
        body += ['\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % runway.latlon(p) for p in pts] + ["\t\t\t</EdgeLights>"]
    after = ["\t\t</ApronEdgeLights>"]
    for name, (rgb, cd) in PRESETS.items():
        after += [f'\t\t<LightPreset name="{name}" phase="0.000000" mesh="{{00000000-0000-0000-0000-000000000000}}">',
                  '\t\t\t<Light relativePosition="0.000000 1.000000 0.000000" direction="0.000000 0.000000 1.000000" direction2="0.000000 0.000000 1.000000" '
                  f'type="OMNIDIRECTIONAL" fade="NO_FADE" boostDayLight="TRUE" radius="1.000000" color="{rgb}" intensity="{cd:.6f}" '
                  'duration="0.000000" period="0.000000" phase="0.000000"/>',
                  "\t\t</LightPreset>"]
    a, b, width, alt = SUPPORT
    lat, lon = runway.latlon(((a + b) / 2, 0))
    after.append(f'\t\t<LightSupport displayName="APP 22 masts" parentGroupID="1" groupIndex="{FIRST_GROUP + len(rows())}" latitude="{lat:.14f}" longitude="{lon:.14f}" '
                 f'altitude="{alt}" altitude2="{alt}" heading="{runway.HEADING}" width="{width}" length="{b - a}" excludeLights="FALSE" excludeLightObjects="FALSE"/>')
    assert s.count("\t\t</ApronEdgeLights>") == 1
    return s.replace("\t\t</ApronEdgeLights>", nl.join(body + after))


def main():
    s = open(letoxml.XML_PATH, newline="", encoding="utf-8").read()
    a = s.index("<Runway "); b = s.index("</Runway>", a)
    r, nl = s[a:b], "\r\n" if "\r\n" in s else "\n"
    r = re.sub(r"<Lights [^>]*/>", lambda m: put(m[0], center="HIGH", edge="HIGH", centerRed="TRUE"), r)
    r = re.sub(r"<ApproachLights [^>]*/>", lambda m: put(m[0], system="NONE", reil="TRUE", endLights="TRUE", offset="30.000000", spacing="30.000000"), r)
    r = re.sub(r"<Vasi [^>]*/>", lambda m: put(m[0], biasZ=f"{1829 - PAPI['PRIMARY' in m[0]]:.6f}"), r)
    r = re.sub(r"[ \t]*<Ils .*?</Ils>\r?\n", "", r, flags=re.S)
    i = r.index("<RunwayStart "); i = r.rindex("\n", 0, i) + 1
    r = r[:i] + "".join("\t\t\t" + x + nl for x in ILS.split("\n")) + r[i:]
    s = lights(s[:a] + r + s[b:], nl)
    s, n = re.subn(r'deleteAllILSs="\w+"', 'deleteAllILSs="TRUE"', s)
    assert n == 1
    print(f"glide slope at {GP_ALT:.1f} m")
    if "--write" in sys.argv:
        open(letoxml.XML_PATH, "w", newline="", encoding="utf-8").write(s)
        print("written")


if __name__ == "__main__":
    main()
