"""Give C3 the look it has now in LETO.xml. By the runway, pale concrete with a stepped edge against the greyer shoulder, the tone of its slabs, the
dirt along both edges, joints and dark streaks. From there to C6, the tone of the concrete, the two dark wheel tracks beside the centre line with
the pale band between them, and the dirt beside the edge lines. It goes over what `taxiways_c2_c4.py` draws, after it.

Read on recent aerial imagery, used only as a reference: the steps, the tones, the joints and the marks are where they are seen there; the hair streaks
of the dirt are filling. The outline of the taxiway was up to 3 m too wide over the grass to the south, 1 m short to the north, and the grass tip had a
corner: the author's apron of C3 is redrawn there. The painted lines are not touched.

Metres: u along C3 and v across it, as in `taxiways_c2_c4.py`. It can be run again: what it wrote before is replaced.

    python reference/tools/c3_exit.py [--xml PATH] [--write]
"""
import argparse
import random
import re

import numpy as np
from contourpy import contour_generator
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

from c6 import BEND, outline
from letoxml import XML_PATH
from old_area import DARK, STONE, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert
from taxiways_c2_c4 import TURN, along_c3, bent, c3_outline, curve, edge_line

SHADE = 60, 54, 47                                                  # of the dark marks
TAG, FIRST_GROUP, FLOOR = "TWY C3 exit", 11601, 6                   # above the aprons of taxiways_c2_c4.py there
PALE = 161, 156, 144                                                # clean slabs by the runway
REST, GREY, LESS = (136, 128, 120), (106, 98.5, 91), .122             # the concrete by C6, and the rest of C3 and its shoulders: measured on a capture against the runway, and a little less so that the lines stand out as there; how much darker that shows
DARKER = -190, -40                                                  # from where to where it goes from one to the other
ASPHALT = -34                                                       # x where the asphalt of the runway ends
WEST, EAST = 163.2, 402
# corners of the steps of the pale concrete, towards the south shoulder: where each starts and how far it goes
STEPS = [(213, -21.2), (262.9, -25.9), (287.9, -29.9), (308, -34), (322.9, -38), (337.5, -41.9), (352.9, -46), (362.7, -50), (372.4, -54.1), (382.9, -58.3), (392.3, -62.2)]
# edge of the taxiway beside the grass, and round the grass tip
SOUTH = [(-153.4, -34.2), (-140, -30.6), (-128, -28), (-118, -26.6), (-100, -26.3), (-60, -26.5), (-12, -26.8), (40, -27.2), (82, -27.5), (120, -28), (150, -28.4), (162.2, -28.7), (195, -29.3), (212, -30), (230, -31.4), (250, -33.5), (265, -35.5), (280, -37.5), (295, -39.9), (310, -43), (330, -47.7), (350, -53.2), (370, -60), (383, -65.5), (397.2, -70.1)]
NORTH = [(-215, 18.9), (-195, 19.2), (-106, 18.9), (-12, 18.7), (82, 18.4), (140, 17.8), (200, 17.4), (230, 17.1)]
TIP = [(237.4, 17.2), (241, 17.5), (244.3, 18.5), (246.8, 20), (248.2, 22.6), (248.3, 25.2), (247, 27.8), (244.4, 30.6)]
# light of the slabs by cells of 4 m by 1 m, from u 164 and v 17 down: 9 clean, two hundredths and a half less each
LIGHT_FROM, TONES = (164, 17), [
    "885555555545777555555555555555666666677777777777778887777999", "885555555545377755555555555556666666777777777777788877779998",
    "885555555545347775555555555566666667777777777777888777799988", "885555555545343777444444444666666677777777777778887777999888",
    "885555555545343377755555556666666777777777777788877779998888", "885555555545343347777777777766667777777777777888777799988888",
    "885555555545343345777777776666677777777777778887777999888888", "885555555545343345577788888888777777777777788877779998888888",
    "885555555545343345557778888887777777777777888777799988888886", "885555555545343345555777888877777777777778887777999888888866",
    "885555555545343345555477777777777777777788877779998888888666", "885555555545343345555467777777777777777888777799988888886669",
    "885555555545343345555466677676677777778887777999888888866699", "775555556655455445455476667666777777788877779998888888666999",
    "777777776766767777777777777777777777888777799988888886669999", "998888888888778888877878888888887778887777999888888866699999",
    "999999999999999999888878888888877788877779998888888666999999", "999999999999999999999888888889977888777799988888886669999999",
    "998899889889999999988888888898878887777999888888866699999999", "999999998999899999988888888878887777779998888888666999999999",
    "999999999999999999997788888878887777799988888886669999999999", "999999999999999999997788888888888777999888888866699999999999",
    "999989898888788787878888888888897779998888888666999999999999", "999999999999999999999988999999999999988888886669999999999999",
    "999999999999999999999999988999999999888888866699999999999998", "999999999999999999999999999989999998888888666999999999999988",
    "998888888888888899899999999999889998888886669999999999999888", "999988888888888889888898888898997898888866699999999999998888",
    "999988988888888888898888888998999978888666999999999999988888", "776667788888888989998888888988999998776669999999999999888888",
    "777776766677777778888888889998889999766699999999999998888888", "667766766676777777778889999999999999999999999999999988888888",
    "667766765566667777777787888889999999999999999999999888888888", "554444444444557777777777778789999999999999999999998888888888",
    "554444444444443456667777777778999999999999999999988888888888", "554444444455542101455666777778898999999999999999888888888888",
    "554444444555543213544455667677888899999999999998888888888888", "554444444444433455554545455667778888899999999988888888888888",
    "554444444444433455554545445567778888899999999888888888888888", "554444444444433455554542224565667788889999998888888888888888",
    "554444444444433455554533334445667778888899988888888888888888", "554444444444433455554333334433667677888899888888888888888886",
    "554444444444433455554444444332345667788889777888888888888866", "554444444444433455544444444332445677667888888888888888888666",
    "544444444444433455444444444335554356656778888888888888886666", "444444444444433454444444444344445334656778888888888888866666",
    "444444444444433444444444444444444332456677888888888888666666", "444444444444433444444444444444444333366567788888888886666666",
    "444444444444434444444444444444444333324566778888888866666667", "444444444444444444444444444444444222232456678888888666666677",
    "444444444444444444444444444444442222232245677888886666666777", "444444444444444444444444444444422222232446777688866666667775",
    "444444444444444444444444444444222222235553676677666666677755", "444444444444444444444444444442222222233334355576666666777555",
    "444444444444444444444444444422222222333334425476666667775554", "444444444444444444444444444222222223333334553456666677755544",
    "444444444444444444444444442222222233333335554456666777555444", "444444444444444444444444422222222333333355554455667775554444",
    "444444444444444444444444222222223333333555554436577755544445", "444444444444444444444442222222233333335555554422566555444455",
    "444444444444444444444422222222333333355555554333255554444555", "444444444444444444444222222223333333555555553333035544445554",
    "444444444444444444442222222233333335555555533333205444455544", "444444444444444444422222222333333355555555333333233666555444",
    "444444444444444444222222223333333555555553333333666335554444", "444444444444444442222222233333335555555533333336666455544444",
    "444444444444444422222222333333355555555333333355555344444444", "444444444444444222222223333333555555553333333555555774444444",
    "444444444444442222222233333335555555533333335555556664444444", "444444444444422222222333333355555555333333355555566664444444",
    "444444444444222222223333333555555553333333555555777775555444", "444444444442222222233333335555555533333335555557777775554445",
    "444444444422222222333333355555555333333355555577777774444455", "444444444222222223333333555555553333333555555777777744444555",
    "444444442222222233333335555555533333335555557777777444445555", "444444422222222333333355555555333333355555577777774444445555",
    "444444222222223333333555555553333333555555777777744444455555", "444442222222233333335555555533333335555557777777444444555555",
    "444422222222333333355555555333333355555577777774444445555555", "444222222223333333555555553333333555555777777744444455555555"]
# from C6 to the pale concrete: middle of the way, light by cells of 8 m by 1 m from u -200 and 23 m to the north of that middle (5 is the usual, two hundredths each)
CENTRE = [(-200, -4.3), (-150, -4.3), (-106, -4.35), (-60, -4.5), (-12, -4.95), (40, -5.35), (82, -5.6), (120, -6), (163, -6.25)]
WAY_FROM, WAY = (-200, 23), [
    "3344244434532344434333422342333232333443433446", "2344244434464344433223323344333343344344444544", "2344344444543454434344433454444344454454444554",
    "2344344444452555444344543464544444444554444554", "2346454445454343344344544454544445444554543441", "3344444445554344344456644454455445544565553453",
    "3444344445543344454556654565566565554566675654", "2345445455654454665556654565656666555777776766", "2335545445554454554444444344555544444446656665",
    "1234345334444343433332343333334433333334534654", "4444444444444444444444444444444444444444444444", "1133221123432213344333321144344456545455567567",
    "5555676655765665334455444334343355433454345466", "3444566556776776433455556434433555534333445566", "3445565655778677545566566543334444334444554455",
    "4455667777887656666666666554457654555435544358", "5555678777887656677777676765677766666555665557", "5555687766776556666665676755576666655346654457",
    "5567888766887676677767777766788766766677775448", "4556887766776566676666776655677666665566554345", "5566777656665556666666676555576666656677554456",
    "4555554433353444445455443434444443444331111324", "6688888888888876567778878888888878888656888888", "5567888887788887677778767888776578886678888888",
    "5344667654555443233344333443333344444112111224", "6678787778877665566666556565554455565666666667", "6688765456655544444555554544444565555445445457",
    "5565655557665555555555566766555666665455446457", "4444444456555655554555556655444555555556556446", "5444454455555544443444344443433445555455555446",
    "7554444455555544433333333333433444554455444457", "5443334445444544433333333223222323443344334435", "5443334444444433323322222222222333443223334345",
    "7544555564444444444444444447765776654444444444", "5543455667675556545556565444443444543345774773", "4443344466555555654444565434443433553344546534",
    "5543444566666565555545555444554444543354655541", "4433344556555555555444555444433444543445555444", "6633556665555555444444445434333434543345555445",
    "5533465655444554444444435444333433544344554344", "3433476545544555444444445543334433544443554446", "3433555445554444443333334334333333433343654347",
    "3443415445444443332333334233322233322233533347", "4444344454334332322233434333223333323244533257", "4344445665445574447745234331343221322676474444",
    "4445445554444444444444444444444444444444444235", "5344446644444444444444444444444444444444444444"]
# dark tracks: metres to the north of the middle, from, to, width, strength
TRACKS = [(1.3, -200, 163, .3, 1), (-1.4, -200, 163, .34, 1), (-3.2, -135, 160, .2, .6), (3.4, 20, 160, .16, .4), (6, -110, 158, .2, .45), (8.2, 60, 160, .2, .4), (-5.5, 100, 160, .16, .35), (1.3, 163, 170, .2, .6)]
# dirt without a clear edge: line, width, strength
GRIME = [([(163, -17.3), (159, -18.4), (155.8, -20.2), (153.6, -22.8), (152.2, -26.4)], .95, .85), ([(163.4, -17.5), (163.8, -22), (163.6, -27)], .5, .5), ([(159, 2), (159.6, -4), (159.2, -11)], 1.7, .42),
         ([(153, -6), (162, -6.4)], 1.1, .45)]
SEALED = [(-192.3, -15.9), (-180, -23.4), (-169.2, -30)]            # the thick sealed joint by C6
# joints seen: along, and across at the ends of the slabs
JOINTS = [[(164, 2.4), (253, 2)], [(253, 2), (290, 2)], [(243, -2), (292, -2)], [(243, -6), (303, -6.2)], [(255, -9.8), (286, -9.8)], [(285, -13.9), (322, -13.9)], [(279, -14.2), (322, -14.4)],
          [(278, -18.2), (322, -18.2)], [(295, -22.2), (332, -22.2)], [(313, -26.3), (337, -26.3)], [(337.5, -30.3), (344, -30.3)], [(243, -6), (243, -2)], [(287.4, -2.2), (287.4, 3)], [(303, -9.8), (303, -6.2)],
          [(285, -13.9), (285, -9.8)], [(292.5, -6), (292.5, -2)], [(307, -13.9), (307, -9.8)], [(322.6, -22.2), (322.6, -17.8)], [(332.6, -26.3), (332.6, -22)], [(337.4, -30.3), (337.4, -26.3)],
          [(352.5, -38.2), (352.5, -34.2)], [(341, -30), (341, -26.4)], [(357.5, -42), (357.5, -38)], [(363, -46), (363, -40)]]
# streaks seen across the dirt of the south side: line, width
SWEEPS = [([(281, -23), (300, -25.2), (315, -27.8), (330, -30.8), (345, -34)], .3), ([(300, -24.2), (313, -26.2), (325, -29.2), (336, -32.2)], .25), ([(256, -16.2), (275, -17.8), (290, -18.2)], .3),
          ([(262, -20.2), (280, -21.8), (296, -23.4)], .25), ([(306, -26), (322, -28.8), (338, -33), (352, -37)], .25), ([(226, -15.4), (244, -16.6), (262, -18.6)], .3), ([(290, -24.8), (308, -27.6), (326, -31.6)], .2),
          ([(176, -13), (200, -13.2), (222, -14)], .3), ([(180, 3), (206, 3.1), (238, 2.9)], .3), ([(190, 4.6), (214, 4.4), (246, 4.2)], .25)]
# dark line that runs in the middle, and the worst of the south edge
MIDDLE = [(163.4, -5.1), (190, -5.2), (215, -5.3), (240, -5.7), (260, -6.8), (280, -8.6), (300, -11), (314, -13), (321.5, -14.3)]
STAIN = [([(216, -18.6), (224, -18.8), (232, -18.9), (240, -19.2)], 1.3), ([(271, -23.4), (281, -24.6), (287, -25.4)], .8), ([(309, -31.6), (315, -32.6), (321, -33.4)], 1.2), ([(353, -43), (359, -44.4), (364, -45.8)], .9)]
MEND = [(284.4, -36.3), (285.3, -33.8), (287.2, -30.4)]              # dark curve on the shoulder


def tint(light):
    """The colour of the concrete with so much of its light: dirt takes a little more of the blue than of the red. Squared, as the simulator shows the root of a tone:
    measured on a capture, where a stronger bias looked reddish."""
    return tuple(round(c * light ** p) for c, p in zip(PALE, (1.7, 1.9, 2.05)))


def field(table, start, long, amount, seed, reach=3):
    """The table as a smooth surface, sharp across the way and softer along it; gives where it is over a value, as a shape."""
    rng = np.random.default_rng(seed)
    t = np.array([[int(c) for c in row] for row in table], float)
    down, along = t.shape
    step = long / 5
    u, v = np.arange(-8, long * along + 8, step), np.arange(-reach, down + reach, .25)
    at, row = np.clip((u - long / 2) / long, 0, along - 1.001), np.clip(np.floor(v), 0, down - 1).astype(int)
    k = at.astype(int)
    z = t[row][:, k] * (1 - at + k) + t[row][:, k + 1] * (at - k)
    waves = gaussian_filter(rng.standard_normal(z.shape), (1, 6))
    return u + start[0], start[1] - v, gaussian_filter(z, (1.2, 2.5)) + waves / waves.std() * amount


def over(u, v, z, value, least, put=bent, near=.1):
    z = z.copy()
    z[[0, -1], :] = z[:, [0, -1]] = -99
    solid = Polygon()
    for g in sorted((Polygon([put(a, b) for a, b in q]).simplify(near).buffer(0) for q in contour_generator(u, v, z).lines(value) if len(q) > 5), key=lambda g: -g.area):
        if g.area > least:
            solid = solid.symmetric_difference(g)
    return solid


def tidy(shape, least):
    """Its pieces without the small ones, nor the small holes."""
    return [Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > least]) for p in getattr(shape, "geoms", [shape]) if p.geom_type == "Polygon" and p.area > least]


def along_way(u, w):
    """Beside the middle of the way: metres along it and to its north."""
    return bent(u, w + float(np.interp(u, *zip(*CENTRE))))


def new_outline(s):
    """The apron of C3 with its edges redrawn between the grass and the runway."""
    old = Polygon(c3_outline(s)).buffer(0)
    top = [*NORTH, *curve(TIP)]
    more = Polygon([bent(*q) for q in [*top, (262, 20), (262, 10), (-215, 10)]]).buffer(0)
    grass = [Polygon([bent(*q) for q in [*top, (236, 60), (-215, 60)]]).buffer(0), Polygon([bent(*q) for q in [(-153.4, -90), *curve(SOUTH), (430, -90)]]).buffer(0)]
    g = old.union(more).difference(unary_union(grass)).intersection(box(-3000, -400, 3000, ASPHALT))
    g = max(getattr(g, "geoms", [g]), key=lambda p: p.area)
    new = Polygon(g.exterior).simplify(.02)
    return old if old.symmetric_difference(new).area < 1 else new


def redraw(s, ground):
    """Its corners, unless they are there already, for the author's apron, the only one without a group index, and for the concrete of taxiways_c2_c4.py over it."""
    every = re.findall(r"<Apron .*?</Apron\s*>", s, re.S)
    for old in [m for m in every if "groupIndex" not in m[:m.index(">")]] + [m for m in every if 'displayName="TWY C2-C4 C3 concrete"' in m]:
        shape = Polygon(outline(re.sub(r'<Apron (displayName="[^"]*" )?(parentGroupID="[^"]*" )?(groupIndex="[^"]*" )?', '<Apron groupIndex="0" ', old, count=1), 0)).buffer(0)
        if shape.symmetric_difference(ground).area < 1:
            continue
        lines = re.findall(r"[^\n]*<Vertex [^\n]*\n", old)
        like = next(t for t in lines if "spline" not in t)
        new = "".join(re.sub(r'lat="[^"]*" lon="[^"]*"', 'lat="%.14f" lon="%.14f"' % latlon((HALF + a, x)), like) for a, x in ground.exterior.coords[:-1])
        assert "".join(lines) in old and s.count(old) == 1
        s = s.replace(old, old.replace("".join(lines), new))
    return s


def fading(ways, rgb, opacity, name, area, level):
    """Streaks as wide at their ends as in the middle, where they only fade: the same one three times, each shorter."""
    out = []
    for n in range(3):
        bands = []
        for q, wide in ways:
            way = LineString([bent(*p) for p in curve(q)]) if len(q) > 2 else LineString([bent(*p) for p in q])
            cut = min(2.5 * n, way.length * .13 * n)
            bands.append(substring(way, cut, way.length - cut).buffer(wide / 2, cap_style="flat"))
        out.append((name, look(DARK, rgb, level + n, opacity), one(unary_union(bands).intersection(area))))
    return out


def worn(part, put, middle, light, colour, lines, bands, first, seed=12):
    """What a taxiway has on its concrete: its tone, a pale band under the centre line and dark dirt beside the lines, none of it even.

    `put` gives the place of a point from metres along the way and to the north of its middle; `light` is how pale it is, as u, w and a surface;
    `lines` are where the dirt is (metres to the north of the middle for each u, or nan), its width and its strength."""
    u, w, z = light
    lights = np.arange(.7, 1.09, .02)
    lights = lights[(lights > np.percentile(z, 1) - .02) & (lights < np.percentile(z, 99) + .02)]
    out = [("way", look(STONE, colour(lights[0]), first), one(part))]
    for k, least in enumerate(lights[1:], 1):
        pieces = tidy(over(u, w, z, least - .01, 4, put, .15).intersection(part), 3)
        if pieces:
            out.append((f"way {k}", look(STONE, colour(least), first + k), one(pieces)))
    level = first + len(lights)
    long, across = middle, np.arange(-24.5, 25, .1)
    rng = np.random.default_rng(seed)
    for q, wide in bands:
        z = np.exp(-((across[:, None] - q) / wide) ** 2 / 2) * (1 + .2 * noise_of(rng, (len(across), len(long)), 3, 5))
        for n, value in enumerate((.4, .68)):
            out.append(("pale band", look(STONE, (150, 145, 134), level + n, 74), one(tidy(over(long, across, z, value, .5, put, .05).intersection(part), .4))))
    z = np.zeros((len(across), len(long)))
    for where, wide, strong in lines:
        z = np.maximum(z, np.nan_to_num((strong(long)[None] if callable(strong) else strong) * np.exp(-((across[:, None] - where(long)[None]) / wide) ** 2 / 2)))
    z = z * (1 + .2 * noise_of(rng, z.shape, 2, 3) + .2 * noise_of(rng, z.shape, 4, 14))
    for n, value in enumerate((.34, .54, .76)):
        out.append(("tracks", look(DARK, SHADE, level + 2 + n, 62), one(tidy(over(long, across, z, value, .4, put, .04).intersection(part), .3))))
    return out, level + 5


def way(ground, north, south, at):
    """From C6 to the pale concrete."""
    part = Polygon([bent(-262, -60), bent(WEST, -60), bent(WEST, 40), bent(-262, 40)]).intersection(ground).intersection(box(-1300, -312.5, 0, 0)).difference(Polygon(BEND).buffer(.5))
    part = part.difference(Polygon([bent(-262, -60), bent(-154, -60), bent(-154, -29.5), bent(-262, -29.5)]))            # c6.py draws there
    part = max(getattr(part, "geoms", [part]), key=lambda g: g.area)
    u, w, z = field(WAY, WAY_FROM, 8, .3, 7, 16)
    z = (1 - LESS * np.clip((u - DARKER[0]) / (DARKER[1] - DARKER[0]), 0, 1)) * (1 + .026 * (z - 5))
    colour = lambda light: tuple(round(p + (q - p) * (1 - light) / LESS) for p, q in zip(REST, GREY))
    long = np.arange(-201, 172, 1.)
    middle = lambda x: np.interp(x, *zip(*CENTRE))
    inside = lambda q, a, b: (lambda x: np.where((x >= a) & (x <= b), q, np.nan))
    edge = lambda line, more: (lambda x: np.where(x >= line[0][0], np.array([at(line, p) for p in x]) - middle(x) + more, np.nan))
    lines = [(inside(q, a, b), wide, strong) for q, a, b, wide, strong in TRACKS]
    lines += [(edge(north, -.6), .5, .85), (edge(north, .55), .36, .7), (edge(south, .6), .52, .85), (edge(south, -.55), .36, .7)]
    out, level = worn(part, along_way, long, (u, w, z), colour, lines, [(-.05, .62)], 2 - FLOOR)
    area = part.union(Polygon([bent(WEST - .1, -40), bent(WEST + 9, -40), bent(WEST + 9, 40), bent(WEST - .1, 40)]).intersection(ground))
    # dirt without a shape
    rng = np.random.default_rng(13)
    fine, rows = np.arange(-200, 172, .25), np.arange(-30, 22, .25)
    z = np.zeros((len(rows), len(fine)))
    for q, wide, strong in GRIME:
        for a, b in curve(q, 40):
            i, j = np.searchsorted(fine, [a - 3 * wide, a + 3 * wide]), np.searchsorted(rows, [b - 3 * wide, b + 3 * wide])
            spot = strong * np.exp(-((fine[None, i[0]:i[1]] - a) ** 2 + (rows[j[0]:j[1], None] - b) ** 2) / wide ** 2 / 2)
            z[j[0]:j[1], i[0]:i[1]] = np.maximum(z[j[0]:j[1], i[0]:i[1]], spot)
    z = z * np.clip(1 + .38 * noise_of(rng, z.shape, 1.2, 1.6) + .34 * noise_of(rng, z.shape, 3.5, 5), .1, 2)
    for n, value in enumerate((.16, .3, .46, .64)):
        out.append(("grime", look(DARK, SHADE, level + n, 34), one(tidy(over(fine, rows, z, value, .12, bent, .06).intersection(area), .1))))
    out.append(("sealed joint", look(DARK, (44, 38, 36), level + 4, 215), one(LineString([bent(*q) for q in SEALED]).buffer(.36, cap_style="flat").difference(Polygon(BEND)))))
    return out


def noise_of(rng, shape, a, b):
    q = gaussian_filter(rng.standard_normal(shape), (a, b))
    return q / q.std()


def aprons(s, ground):
    rnd = random.Random(3)
    line = lambda name, keep: sorted((p for p in (along_c3(*q) for q in edge_line(s, name)) if keep(*p)), key=lambda p: p[0])
    north = [p for p in line("TWY edge line C2 NE - C3 W", lambda u, v: u > WEST and v < 25) if ground.buffer(3).contains(Point(bent(*p)))]
    south = [p for p in line("TWY edge line C3 E - C6 - C4 SW", lambda u, v: u > WEST and -75 < v < 0) if p[0] < 420]
    whole_north = [p for p in line("TWY edge line C2 NE - C3 W", lambda u, v: u < WEST + 20 and 0 < v < 25)]
    whole_south = [p for p in line("TWY edge line C3 E - C6 - C4 SW", lambda u, v: -157 < u < WEST + 20 and -26 < v < 0)]
    at = lambda edge, u: float(np.interp(u, *zip(*edge)))
    steps = [(WEST, at(south, WEST))] + [p for p in south if p[0] < STEPS[0][0]] + [(STEPS[0][0], at(south, STEPS[0][0]))]
    for (u, v), end in zip(STEPS, [q[0] for q in STEPS[1:]] + [EAST]):
        steps += [(u, v), (end, v)]
    shape = Polygon([bent(*q) for q in [(WEST, at(north, WEST)), *north, (north[-1][0], 40), (EAST, 40), *steps[::-1]]]).buffer(0).intersection(ground)
    shape = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
    beside = Polygon([bent(*q) for q in [(WEST, 40), (EAST + 8, 40), (EAST + 8, -85), (WEST, -85)]]).intersection(ground)
    out = way(ground, whole_north, whole_south, at)
    out += [("shoulders", look(STONE, tuple(round(c) for c in GREY), -1), one(beside)), ("concrete", look(STONE, tint(.7), 0), one(shape))]
    surface = field(TONES, LIGHT_FROM, 4, .22, 3)
    for k in range(1, 10):
        pieces = tidy(over(*surface, k - .5, 1.5).intersection(shape), 1.2)
        if pieces:
            out.append((f"slabs {k}", look(STONE, tint(.7 + .3 * k / 9), k), one(pieces)))
    thin = [LineString([bent(*p) for p in q]).buffer(rnd.uniform(.05, .09), cap_style="flat") for q in JOINTS]
    out.append(("joints", look(DARK, SHADE, 10, 70), one(unary_union(thin).intersection(shape))))
    # hair streaks of the dirt, along each edge
    hairs = []
    for _ in range(46):
        u, long, off = rnd.uniform(168, 372), rnd.uniform(9, 34), rnd.uniform(.4, 5.2)
        hairs.append(([(q, at(south, q) + off) for q in np.arange(u, min(u + long, 392), 4)] + [(min(u + long, 392), at(south, min(u + long, 392)) + off)], rnd.uniform(.1, .24)))
    for _ in range(12):
        u, off = rnd.uniform(166, 225), rnd.uniform(.4, 3.4)
        hairs.append(([(u, 6 - off), (u + rnd.uniform(9, 28), 5.8 - off)], rnd.uniform(.1, .24)))
    out += fading(hairs, SHADE, 26, "hair streaks", shape, 11)
    out += fading(SWEEPS, SHADE, 34, "streaks", shape, 14)
    out += fading(STAIN, SHADE, 22, "stains", shape, 17)
    # both edges gather dirt, not evenly
    rims = []
    for edge, side, end in ((north, 1, 262), (south, -1, 396)):
        u = WEST + .3
        while u < end - 3:
            stop = min(end, u + rnd.uniform(9, 30))
            rims.append(([(q, at(edge, q) + side * .35) for q in np.linspace(u, stop, 6)], rnd.uniform(.4, .8)))
            u = stop + rnd.uniform(-.5, 1.5)
    out.append(("edges", look(DARK, SHADE, 20, 120), one(unary_union([LineString([bent(*p) for p in q]).buffer(w / 2, cap_style="flat") for q, w in rims]).intersection(ground))))
    out.append(("middle line", look(DARK, SHADE, 20, 105), one(LineString([bent(*p) for p in curve(MIDDLE)]).buffer(.25, cap_style="flat").intersection(shape))))
    out.append(("mended crack", look(DARK, SHADE, 20, 95), one(LineString([bent(*p) for p in curve(MEND)]).buffer(.28, cap_style="flat").intersection(ground))))
    for name, _, p in out:
        assert Polygon(p).is_valid, name
    return [(name, (*style[:3], style[3] + FLOOR, *style[4:]), p) for name, style, p in out]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = clean(s, TAG)
    s = redraw(s, new_outline(s))
    ground = Polygon(c3_outline(s)).buffer(0)
    marks = s[s.index("<PaintedElements>"):s.index("</PaintedElements>")]
    flat = aprons(s, ground)
    s = insert(s, nl, TAG, FIRST_GROUP, HEADING - TURN, lambda p: latlon((p[0] + HALF, p[1])), flat, [])
    s = s[:s.index("<PaintedElements>")] + marks + s[s.index("</PaintedElements>"):]                      # insert() adds an empty line there
    print(f"{len(flat)} aprons, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
