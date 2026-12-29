"""Complete the taxiways of LETO.xml: missing shoulders, missing or wrong taxi paths, transparent paths.

The pavement of the taxiways is drawn with <Apron> objects and the taxi paths are transparent. This script adds the
shoulders that had no apron, 1 m under the existing pavement so there is no seam. Where recent aerial imagery shows a
width other than ENAIRE's, the measured width is used: SHOULDERS gives it in metres from the ENAIRE taxiway edge.
Run once, then run saer.py, twy_lights.py, as the lights follow the new edge of the pavement, and twy_edge_lines.py.

The simulator turns an apron texture anticlockwise: joints along a street of bearing B need heading = 360 - B (measured
on a screenshot of C62, C61, C4 and C5). The aprons first taken from ENAIRE had heading = B, so they are corrected here.

    python reference/tools/taxiways.py [--xml PATH] [--write]
"""
import argparse, math, re

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

from letoxml import XML_PATH, Local, fl, load_xml, runway_geometry
from twy_lights import KX, KY, LAT0, LON0, layer

TAG = "TWY shoulder"
FIRST_GROUP = 3101
OVERLAP = 1.0
GAP = 3.0
# surface, tiling, heading, rgb (None = no tint): all of them already used next to each place


def along(bearing):
    return math.radians(360 - bearing)


GREY = {k: ("{8361", 36.01, along(b), (v, v, v)) for k, b, v in (("C62", 43.3, 132), ("C61", 133.3, 135))}
SLAB = ("{1451", 20.01, 5.532694, None)
C9 = ("{5F17", 17.010002, along(87.2), (123, 123, 123))
C9_BEND = ("{5F17", 17.010002, along(133), (123, 123, 123))
C2 = ("{5F17", 18.0, 5.515241, (155, 155, 155))
C4 = ("{8361", 32.01, 5.515241, (132, 132, 132))
C5 = ("{76E7", 42.0, 1.605703, (116, 116, 116))
C6 = ("{BAD8", 51.010002, 3.944444, (139, 139, 128))
# name, surface, from, to (points near the taxiway edge), widths at even steps between both
SHOULDERS = [
    ("C62 NW", GREY["C62"], (40.50035, -3.43860), (40.50500, -3.43300), [10.6]),
    ("C62 SE", GREY["C62"], (40.50025, -3.43836), (40.50520, -3.43205), [11.7]),
    ("C9 N", C9, (40.50078, -3.45030), (40.50112, -3.44320), [8.3, 8.8, 9.8]),
    ("C9 N bend", C9_BEND, (40.50112, -3.44320), (40.50062, -3.44205), [9.8, 6.7, 3.6, 3.6, 3.6, 3.6, 3.6, 1.6, 0.2]),
    ("C9 S", C9, (40.50056, -3.45000), (40.50085, -3.44360), [2.9, 2.2, 1.4]),
    ("C6 S NW", SLAB, (40.48205, -3.45945), (40.47928, -3.46262), [10.8]),
    ("C6 S SE", SLAB, (40.48200, -3.45895), (40.47975, -3.46160), [9.5]),
    ("C6 S SE end", SLAB, (40.47900, -3.46245), (40.47653, -3.46562), [14.7]),
]
# ENAIRE polygons that the scenery lacks: name, surface, layer type, designators, lat/lon box, extra metres
OFFICIAL = [
    ("C62", GREY["C62"], "SHOULDER", ("C62",), (40.4999, -3.4396, 40.5071, -3.4290), 0),
    ("C61 E", GREY["C61"], "SHOULDER", ("C6", "C61"), (40.4966, -3.4386, 40.4982, -3.4368), 1.5),
    ("C2 corner", C2, "SHOULDER", ("C2", "C6"), (40.48555, -3.45495, 40.48606, -3.45465), 0),
    ("C5 N", C5, "NORMAL", ("C5",), (40.4995, -3.4418, 40.5007, -3.4360), 0),
    ("C6 S strip", C6, "NORMAL", ("C6",), (40.4785, -3.4635, 40.4827, -3.4580), 0),
    ("C6 S end", SLAB, "SHOULDER", ("C6",), (40.4755, -3.4680, 40.47925, -3.4628), 0),
]

# shoulder of C6 south that ENAIRE lacks and imagery shows
FILL = [
    ("SE at the cross street", SLAB, [(40.479307, -3.462192), (40.479890, -3.461471), (40.479794, -3.461337), (40.479211, -3.462059)]),
    ("NW at the cross street", SLAB, [(40.479097, -3.462813), (40.479307, -3.462554), (40.479374, -3.462648), (40.479164, -3.462907)]),
    ("NW at C1", SLAB, [(40.481881, -3.459333), (40.482104, -3.459058), (40.482172, -3.459153), (40.481949, -3.459428)]),
    ("SE to the apron", SLAB, [(40.481864, -3.459004), (40.482924, -3.457707), (40.482832, -3.457577), (40.481772, -3.458874)]),
]

# old pavement read on imagery: name, bearing of the joints, tint, priority, outline. The triangle C4-C5-C61 is an abandoned
# stand with a curved north rim; the corner C4-C6 is dark asphalt that continues the strip along C6 and covers part of C4.
OLD = [
    ("platform", "{BAD8", 51.010002, 44, (124, 119, 108), -22, [
        (40.499447, -3.440459), (40.499445, -3.440380), (40.499452, -3.440237), (40.499454, -3.440093),
        (40.499456, -3.439950), (40.499458, -3.439835), (40.499452, -3.439749), (40.499438, -3.439663),
        (40.499418, -3.439577), (40.499391, -3.439491), (40.499365, -3.439419), (40.499330, -3.439347),
        (40.499298, -3.439283), (40.499257, -3.439227), (40.499248, -3.439201), (40.498505, -3.439198),
        (40.498518, -3.439226), (40.499447, -3.440481)]),
    ("platform worn band", "{BAD8", 51.010002, 44, (113, 109, 104), -21, [
        (40.499402, -3.440380), (40.499391, -3.440280), (40.499303, -3.440151), (40.499161, -3.439950),
        (40.499030, -3.439763), (40.498898, -3.439577), (40.498767, -3.439405), (40.498680, -3.439290),
        (40.498614, -3.439198), (40.498505, -3.439198), (40.498518, -3.439226)]),
    ("platform rim", "{BAD8", 51.010002, 89, (114, 109, 100), -20, [
        (40.499502, -3.440553), (40.499501, -3.440380), (40.499505, -3.440237), (40.499511, -3.440093),
        (40.499517, -3.439950), (40.499517, -3.439807), (40.499511, -3.439720), (40.499498, -3.439634),
        (40.499476, -3.439548), (40.499445, -3.439462), (40.499410, -3.439376), (40.499374, -3.439304),
        (40.499334, -3.439254), (40.499287, -3.439215), (40.499281, -3.439187), (40.499205, -3.439175),
        (40.499205, -3.439227), (40.499257, -3.439227), (40.499298, -3.439283), (40.499330, -3.439347),
        (40.499365, -3.439419), (40.499391, -3.439491), (40.499418, -3.439577), (40.499438, -3.439663),
        (40.499452, -3.439749), (40.499458, -3.439835), (40.499456, -3.439950), (40.499454, -3.440093),
        (40.499452, -3.440237), (40.499445, -3.440380), (40.499447, -3.440459), (40.499447, -3.440481)]),
    ("platform slabs", "{BAD8", 51.010002, 44, (118, 113, 104), -20, [
        (40.499704, -3.440818), (40.499704, -3.440642), (40.499629, -3.440524), (40.499626, -3.440459),
        (40.499501, -3.440363), (40.499501, -3.440553)]),
    ("platform joint", "{8361", 36.01, 89, (40, 38, 34), -19, [
        (40.499450, -3.440459), (40.499447, -3.440380), (40.499454, -3.440237), (40.499456, -3.440093),
        (40.499458, -3.439950), (40.499461, -3.439835), (40.499454, -3.439749), (40.499440, -3.439663),
        (40.499420, -3.439577), (40.499393, -3.439491), (40.499368, -3.439419), (40.499333, -3.439347),
        (40.499300, -3.439283), (40.499259, -3.439227), (40.499255, -3.439227), (40.499295, -3.439283),
        (40.499328, -3.439347), (40.499363, -3.439419), (40.499388, -3.439491), (40.499416, -3.439577),
        (40.499435, -3.439663), (40.499450, -3.439749), (40.499456, -3.439835), (40.499454, -3.439950),
        (40.499452, -3.440093), (40.499450, -3.440237), (40.499443, -3.440380), (40.499445, -3.440459)]),
    ("platform joint 2", "{8361", 36.01, 89, (40, 38, 34), -19, [
        (40.499478, -3.440438), (40.499480, -3.440237), (40.499486, -3.440022), (40.499488, -3.439807),
        (40.499481, -3.439720), (40.499467, -3.439634), (40.499446, -3.439548), (40.499417, -3.439462),
        (40.499382, -3.439376), (40.499347, -3.439304), (40.499303, -3.439247), (40.499300, -3.439250),
        (40.499344, -3.439307), (40.499379, -3.439379), (40.499414, -3.439465), (40.499443, -3.439551),
        (40.499464, -3.439637), (40.499478, -3.439720), (40.499485, -3.439807), (40.499482, -3.440022),
        (40.499477, -3.440237), (40.499475, -3.440438)]),
    ("platform yellow 1", "{8361", 36.01, 44, (140, 139, 108), -18, [
        (40.499224, -3.439742), (40.499254, -3.439720), (40.499270, -3.439685), (40.499274, -3.439642),
        (40.499265, -3.439599), (40.499243, -3.439570), (40.499216, -3.439555), (40.499188, -3.439560)]),
    ("platform yellow 2", "{8361", 36.01, 44, (140, 139, 108), -18, [
        (40.499123, -3.439581), (40.499150, -3.439563), (40.499166, -3.439534), (40.499172, -3.439494),
        (40.499163, -3.439455), (40.499141, -3.439426), (40.499112, -3.439408), (40.499087, -3.439408)]),
    ("platform yellow 3", "{8361", 36.01, 44, (140, 139, 108), -18, [
        (40.499021, -3.439441), (40.499048, -3.439419), (40.499063, -3.439388), (40.499066, -3.439347),
        (40.499055, -3.439304), (40.499030, -3.439276), (40.498999, -3.439261), (40.498973, -3.439269)]),
    ("platform yellow 4", "{8361", 36.01, 44, (140, 139, 108), -18, [
        (40.498915, -3.439297), (40.498942, -3.439283), (40.498955, -3.439261), (40.498953, -3.439221),
        (40.498904, -3.439218)]),
    ("corner C4-C6", "{1451", 18.01, 10, None, 0, [
        (40.498276, -3.439694), (40.498351, -3.439606), (40.498337, -3.439574), (40.498293, -3.439511),
        (40.498246, -3.439463), (40.498193, -3.439420), (40.498136, -3.439383), (40.498076, -3.439356),
        (40.498027, -3.439346), (40.497987, -3.439346), (40.497938, -3.439356), (40.497905, -3.439372),
        (40.497871, -3.439404), (40.497826, -3.439436), (40.497959, -3.439628), (40.498009, -3.439601),
        (40.498070, -3.439580), (40.498132, -3.439583), (40.498185, -3.439606), (40.498218, -3.439633),
        (40.498250, -3.439665)]),
]

# C7, C63 and the apron of the north-east hangar, read on imagery fitted to the official ortophoto (every image agrees within
# 0.3 m, and the runway edge with the scenery's): asphalt up to the grass and slabs on top, which end in steps. The slabs of C7
# end at the yellow lines. The first two replace the outlines that came from ENAIRE, 0.5 to 1.8 m off and turned 0.8 degrees.
JUNCTION = {
    "C7 (ENAIRE)": (("{BAD8", 51.010002, along(88.3), (139, 139, 128)), -3, [
        (40.505907, -3.434108), (40.505894, -3.434061), (40.505883, -3.434072), (40.505871, -3.434081),
        (40.505858, -3.434085), (40.505844, -3.434086), (40.505831, -3.434084), (40.505818, -3.434079),
        (40.505806, -3.434070), (40.505796, -3.434058), (40.505788, -3.434044), (40.505783, -3.434028),
        (40.505779, -3.433993), (40.505779, -3.433940), (40.505787, -3.433708), (40.505790, -3.433530),
        (40.505797, -3.433244), (40.505802, -3.432950), (40.505812, -3.432569), (40.505608, -3.432557),
        (40.505590, -3.433354), (40.505587, -3.433533), (40.505575, -3.434088), (40.505567, -3.434320),
        (40.505551, -3.434372), (40.505536, -3.434430), (40.505516, -3.434488), (40.505492, -3.434534),
        (40.505475, -3.434627)]),
    "C63 (ENAIRE)": (("{BAD8", 51.010002, along(34.5), (139, 139, 128)), -3, [
        (40.506295, -3.431224), (40.506320, -3.431193), (40.506493, -3.430985), (40.506517, -3.431023),
        (40.506540, -3.430993), (40.506682, -3.430822), (40.506703, -3.430854), (40.506753, -3.430795),
        (40.506871, -3.430664), (40.506904, -3.430654), (40.507076, -3.430900), (40.507061, -3.430917),
        (40.507039, -3.430890), (40.507005, -3.430920), (40.506950, -3.430983), (40.506873, -3.431088),
        (40.506851, -3.431052), (40.506796, -3.431107), (40.506756, -3.431155), (40.506686, -3.431253),
        (40.506662, -3.431221), (40.506625, -3.431260), (40.506560, -3.431344), (40.506498, -3.431422),
        (40.506475, -3.431385), (40.506439, -3.431425), (40.506413, -3.431379), (40.506332, -3.431278)]),
    "hangar slabs": (("{BAD8", 51.010002, along(88.3), (139, 139, 128)), -3, [
        (40.505841, -3.431349), (40.505842, -3.431303), (40.505894, -3.431306), (40.505896, -3.431261),
        (40.505937, -3.431263), (40.505939, -3.431217), (40.505984, -3.431220), (40.505985, -3.431170),
        (40.506032, -3.431173), (40.506034, -3.431123), (40.506074, -3.431126), (40.506076, -3.431077),
        (40.506120, -3.431080), (40.506130, -3.430602), (40.506015, -3.430599), (40.505529, -3.430588),
        (40.505374, -3.430580), (40.505361, -3.431052), (40.505403, -3.431054), (40.505402, -3.431099),
        (40.505448, -3.431102), (40.505446, -3.431149), (40.505491, -3.431152), (40.505489, -3.431198),
        (40.505536, -3.431200), (40.505535, -3.431245), (40.505590, -3.431248), (40.505588, -3.431297),
        (40.505627, -3.431299), (40.505625, -3.431337)]),
    "slabs behind the hangar": (("{BAD8", 51.010002, along(88.3), (139, 139, 128)), -3, [
        (40.505990, -3.430264), (40.505996, -3.430104), (40.505825, -3.430094), (40.505823, -3.430148),
        (40.505724, -3.430142), (40.505726, -3.430089), (40.505546, -3.430078), (40.505540, -3.430238)]),
    "asphalt C63": (("{8361", 36.01, along(34.5), (132, 132, 132)), -15, [
        (40.505935, -3.432076), (40.505958, -3.432030), (40.505923, -3.432109), (40.505949, -3.432054),
        (40.505979, -3.432007), (40.506013, -3.431968), (40.506198, -3.431801), (40.506383, -3.431632),
        (40.506569, -3.431465), (40.506756, -3.431301), (40.506943, -3.431135), (40.507131, -3.430974),
        (40.507219, -3.430892), (40.506954, -3.430480), (40.506937, -3.430499), (40.506822, -3.430593),
        (40.506709, -3.430690), (40.506561, -3.430824), (40.506412, -3.430957), (40.506263, -3.431089),
        (40.506113, -3.431221), (40.506130, -3.431212), (40.506056, -3.431278), (40.506000, -3.431323),
        (40.505945, -3.431358), (40.505919, -3.431369), (40.505840, -3.431378), (40.505823, -3.431998)]),
    "asphalt C7": (("{8361", 36.01, along(88.3), (132, 132, 132)), -16, [
        (40.505952, -3.434111), (40.505947, -3.434010), (40.505912, -3.433972), (40.505893, -3.433983),
        (40.505876, -3.433976), (40.505862, -3.433940), (40.505861, -3.433834), (40.505869, -3.433538),
        (40.505877, -3.433184), (40.505882, -3.432889), (40.505891, -3.432570), (40.505894, -3.432416),
        (40.505897, -3.432239), (40.505904, -3.432157), (40.505923, -3.432099), (40.505958, -3.432030),
        (40.505978, -3.431984), (40.505919, -3.431369), (40.505907, -3.431350), (40.505924, -3.431318),
        (40.505958, -3.431285), (40.506002, -3.431252), (40.506049, -3.431207), (40.506100, -3.431163),
        (40.506142, -3.431123), (40.506175, -3.431090), (40.506187, -3.431061), (40.506190, -3.430979),
        (40.506185, -3.430919), (40.506195, -3.430813), (40.506201, -3.430591), (40.506209, -3.430288),
        (40.506193, -3.430263), (40.506190, -3.430229), (40.506100, -3.430219), (40.505992, -3.430222),
        (40.505996, -3.430104), (40.505825, -3.430094), (40.505823, -3.430148), (40.505724, -3.430142),
        (40.505726, -3.430089), (40.505546, -3.430078), (40.505537, -3.430206), (40.505361, -3.430198),
        (40.505325, -3.430214), (40.505315, -3.430302), (40.505309, -3.430540), (40.505308, -3.430668),
        (40.505305, -3.430904), (40.505304, -3.431044), (40.505323, -3.431083), (40.505358, -3.431120),
        (40.505402, -3.431158), (40.505450, -3.431202), (40.505493, -3.431246), (40.505532, -3.431296),
        (40.505558, -3.431323), (40.505553, -3.431510), (40.505546, -3.431651), (40.505527, -3.431721),
        (40.505489, -3.431778), (40.505442, -3.431829), (40.505421, -3.432543), (40.505456, -3.432509),
        (40.505483, -3.432502), (40.505505, -3.432506), (40.505523, -3.432525), (40.505530, -3.432549),
        (40.505529, -3.432691), (40.505524, -3.433046), (40.505516, -3.433400), (40.505510, -3.433636),
        (40.505505, -3.433931), (40.505497, -3.434108), (40.505486, -3.434226), (40.505471, -3.434343),
        (40.505449, -3.434460), (40.505419, -3.434553), (40.505385, -3.434634), (40.505337, -3.434714),
        (40.505334, -3.434809)]),
}

# bearing of the joints in the aprons taken from ENAIRE; C9 and C81 are cut at their bend: (point, bearings each side)
BEARING = {"C62 (ENAIRE)": 43.3, "C8 (ENAIRE)": 133.4,
           "PE7 (ENAIRE)": 43.3, "C81-APN (ENAIRE)": 148}
BENDS = {"C9 (ENAIRE)": ((40.50098, -3.44335), 87.2, 133), "C81 (ENAIRE)": ((40.48848, -3.46362), 105, 60)}

# north-east stub, traced on imagery: ENAIRE's outline had a step at the neck of the round stand and a wrong plane stand.
# The end next to the apron keeps the first 9 and the last 2 vertices of the old outline.
STUB_MAIN = [(40.498401, -3.433841), (40.498506, -3.433708), (40.498600, -3.433597), (40.498675, -3.433511),
             (40.498746, -3.433412), (40.498819, -3.433313), (40.498890, -3.433215), (40.498937, -3.433166),
             (40.499003, -3.433104), (40.499059, -3.433072), (40.499115, -3.433062), (40.499190, -3.433062),
             (40.499265, -3.433062), (40.499340, -3.433055), (40.499406, -3.433030), (40.499475, -3.432986),
             (40.499532, -3.432931), (40.499580, -3.432857), (40.499618, -3.432759), (40.499640, -3.432660),
             (40.499646, -3.432561), (40.499638, -3.432463), (40.499614, -3.432364), (40.499577, -3.432285),
             (40.499528, -3.432216), (40.499472, -3.432155), (40.499406, -3.432105), (40.499340, -3.432076),
             (40.499275, -3.432068), (40.499200, -3.432073), (40.499125, -3.432098), (40.499059, -3.432137),
             (40.499007, -3.432192), (40.498960, -3.432261), (40.498924, -3.432327), (40.498900, -3.432413),
             (40.498888, -3.432512), (40.498885, -3.432611), (40.498883, -3.432709), (40.498868, -3.432783),
             (40.498843, -3.432857), (40.498812, -3.432919), (40.498772, -3.432981), (40.498725, -3.433037),
             (40.498690, -3.433084), (40.498446, -3.433412), (40.498407, -3.433461), (40.498350, -3.433518),
             (40.498230, -3.433671), (40.498140, -3.433794), (40.498056, -3.433905)]
STUB_ARM = [(40.498690, -3.433084), (40.498688, -3.432759), (40.498692, -3.432561), (40.498697, -3.432438),
            (40.498714, -3.432339), (40.498740, -3.432280), (40.498647, -3.432192), (40.498587, -3.432123),
            (40.498542, -3.432189), (40.498519, -3.432142), (40.498489, -3.432081), (40.498478, -3.432007),
            (40.498482, -3.431933), (40.498504, -3.431866), (40.498538, -3.431827), (40.498431, -3.431684),
            (40.498373, -3.431735), (40.498332, -3.431822), (40.498311, -3.431933), (40.498309, -3.432031),
            (40.498320, -3.432105), (40.498350, -3.432216), (40.498393, -3.432339), (40.498437, -3.432463),
            (40.498472, -3.432574), (40.498487, -3.432665), (40.498489, -3.432857), (40.498483, -3.433178),
            (40.498480, -3.433326), (40.498446, -3.433412)]
STUB_PAD = [(40.498740, -3.432280), (40.498787, -3.432295), (40.498843, -3.432315), (40.498947, -3.432216),
            (40.499091, -3.432019), (40.499063, -3.431957), (40.499063, -3.431859), (40.499078, -3.431802),
            (40.498984, -3.431681), (40.498956, -3.431691), (40.498872, -3.431691), (40.498830, -3.431642),
            (40.498755, -3.431711), (40.498675, -3.431834), (40.498587, -3.431945), (40.498594, -3.431982),
            (40.498633, -3.432051), (40.498587, -3.432123), (40.498647, -3.432192)]


def to_xy(lat, lon):
    return (lon - LON0) * KX, (lat - LAT0) * KY


def latlon(p):
    return p[1] / KY + LAT0, p[0] / KX + LON0


def strip(rings, a, b, widths):
    """Band from OVERLAP inside to `widths` outside the taxiway edge between a and b."""
    p, q = Point(to_xy(*a)), Point(to_xy(*b))
    r = min(rings, key=lambda g: g.distance(p) + g.distance(q))
    s, t = sorted((r.project(p), r.project(q)))
    line = substring(r, s, t)
    if t - s > r.length / 2:                                     # the short way round crosses the start of the ring
        line = LineString(list(substring(r, t, r.length).coords) + list(substring(r, 0, s).coords)[1:])
    if Point(line.coords[0]).distance(p) > Point(line.coords[-1]).distance(p):
        line = LineString(line.coords[::-1])
    n = max(8, int(line.length / 3))
    at = np.linspace(0, line.length, n)
    mid = np.array([line.interpolate(v).coords[0] for v in at])
    d = np.array([np.subtract(line.interpolate(min(line.length, v + 3)).coords[0],
                              line.interpolate(max(0, v - 3)).coords[0]) for v in at])
    d /= np.linalg.norm(d, axis=1)[:, None]
    nv = np.stack([d[:, 1], -d[:, 0]], 1)
    body = Polygon(r)
    if body.contains(Point(mid[n // 2] + 2 * nv[n // 2])):
        nv = -nv
    w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(widths)), widths) if len(widths) > 1 else np.full(n, widths[0])
    return Polygon(np.concatenate([mid - nv * OVERLAP, (mid + nv * w[:, None])[::-1]])).buffer(0)


def polygons(g):
    return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and not q.is_empty]


def runway_area(apt):
    loc = Local(fl(apt, "lat"), fl(apt, "lon"))                  # the scenery's runway: ENAIRE's edge is 2 m off
    shapes = [runway_geometry(r, loc) for r in apt.findall("Runway")]
    return unary_union([Polygon([to_xy(*p) for p in o]).buffer(0)
                        for g in shapes for o in [g["outline"]] + [q for _, _, q in g["pads"]]]).buffer(-.1)


def new_aprons(apt):
    old = [Polygon([to_xy(fl(v, "lat"), fl(v, "lon")) for v in a.findall("Vertex")]).buffer(0)
           for a in apt.iter("Apron") if len(a.findall("Vertex")) > 2 and a.get("displayName") not in JUNCTION]
    junction = {k: Polygon([to_xy(*p) for p in v[-1]]) for k, v in JUNCTION.items()}
    old += junction.values()
    paved = unary_union(old).buffer(.05)
    runway = runway_area(apt)
    twy = layer("taxiway_elements", lambda p: p["TYPE"] == "NORMAL").buffer(.05)
    rings = [q.exterior for q in polygons(twy)]
    rings += [r for q in polygons(twy) for r in q.interiors]
    wanted = {}

    def want(key, surf, g):
        wanted.setdefault(key, [surf, []])[1].append(g)

    for name, surf, a, b, w in SHOULDERS:
        want("C6 S" if surf is SLAB else "C9 bend" if surf is C9_BEND else name.split(" ")[0], surf, strip(rings, a, b, w))
    for name, surf, kind, des, (la0, lo0, la1, lo1), extra in OFFICIAL:
        g = layer("taxiway_elements", lambda p: p["DESIGNATOR"] in des and p["TYPE"] == kind)
        g = g.intersection(box(*to_xy(la0, lo0), *to_xy(la1, lo1))).buffer(extra)
        want("C6 S" if name == "C6 S end" else name, surf, g)
    for name, surf, pts in FILL:
        want("C6 S", surf, Polygon([to_xy(*p) for p in pts]))
    new, done = {}, paved.union(runway).union(Polygon([to_xy(*p) for p in OLD[-1][-1]]))
    for name, (surf, parts) in sorted(wanted.items(), key=lambda kv: kv[0] == "C62"):
        new[name] = unary_union(parts).difference(done)
        done = done.union(new[name])
    # close the narrow gaps left between two pieces of pavement, and round the inner corners
    for q in polygons(done.buffer(GAP).buffer(-GAP).difference(done.buffer(.02))):
        near = max(new, key=lambda k: new[k].intersection(q.buffer(.3)).area)
        if new[near].intersection(q.buffer(.3)).area > .2:
            new[near] = unary_union([new[near], q.buffer(.05)])
    out, under = [], paved
    for i, (name, g) in enumerate(new.items()):
        g = g.difference(under).buffer(-.3, join_style=2).buffer(.3, join_style=2)
        for q in polygons(g):
            if q.area < 12:
                continue
            full = q.buffer(OVERLAP, join_style=2, mitre_limit=2).intersection(q.union(under)).buffer(0)  # tuck it under
            full = max(polygons(full), key=lambda x: x.area)
            full = Polygon(full.exterior, [h for h in full.interiors if Polygon(h).area > 1])
            full = max(polygons(full.buffer(.1).buffer(-.2).buffer(.1).simplify(.05).buffer(0)), key=lambda x: x.area)
            out += [(name, wanted[name][0], -4 - i, c) for c in no_holes(full)]
        under = under.union(g)
    for name, surf, tiling, bearing, rgb, prio, pts in OLD:
        out.append(("Old " + name, (surf, tiling, along(bearing), rgb), prio, Polygon([to_xy(*p) for p in pts])))
    for name, (surf, prio, _) in JUNCTION.items():
        if "ENAIRE" not in name:
            out += [(name, surf, prio, q) for q in polygons(junction[name].difference(runway)) if q.area > 5]
    return out


def no_holes(g):
    """<Apron> has no holes: cut the polygon through each of them."""
    if not g.interiors:
        return [g]
    c = Polygon(g.interiors[0]).centroid
    x0, y0, x1, y1 = g.bounds
    halves = [g.intersection(box(x0 - 1, y0 - 1, c.x + .2, y1 + 1)), g.intersection(box(c.x - .2, y0 - 1, x1 + 1, y1 + 1))]
    return [k for h in halves for q in polygons(h) if q.area > 5 for k in no_holes(q)]


def centred(points, pavement):
    """Move hand-placed points to the middle of the pavement, across their own direction."""
    P = [np.array(to_xy(*p)) for p in points]
    out = []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
        cut = LineString([p - n * 25, p + n * 25]).intersection(pavement)
        cut = [c for c in getattr(cut, "geoms", [cut]) if c.length > 5 and c.distance(Point(p)) < 6]
        out.append(cut[0].interpolate(.5, normalized=True).coords[0] if cut and cut[0].length < 40 else tuple(p))
    return out


def routes(apt):
    """New nodes and paths: [(points in metres, name index, width, start node, end node, painted)], moved nodes."""
    ap = {}
    for a in apt.iter("Apron"):
        ap.setdefault(a.get("displayName"), []).append(
            Polygon([to_xy(fl(v, "lat"), fl(v, "lon")) for v in a.findall("Vertex")]).buffer(0))
    node = {p.get("index"): to_xy(fl(p, "lat"), fl(p, "lon")) for p in apt.findall("TaxiwayPoint")}
    c6 = layer("taxiway_elements", lambda p: p["DESIGNATOR"] == "C6" and p["TYPE"] == "NORMAL")
    stub = unary_union(ap["STUB (ENAIRE)"])
    west = centred([(40.488476, -3.463513), (40.488501, -3.463748), (40.488564, -3.464037),
                                 (40.488655, -3.464471), (40.488743, -3.464905), (40.488812, -3.465231),
                                 (40.488845, -3.465484), (40.488832, -3.465665), (40.488771, -3.465791),
                                 (40.488688, -3.465853)], north(C81_AREA).buffer(0))
    south = centred([(40.47880, -3.46290), (40.47800, -3.46385), (40.47740, -3.46455)], c6)
    # the stub is straight from the apron to the round stand
    s = centred([(40.49752, -3.43490), (40.49790, -3.43440), (40.49835, -3.43380), (40.49862, -3.43340)], stub)
    s += [to_xy(40.49888, -3.43302), to_xy(40.49926, -3.43257)]
    moved = {"426": west[0], "427": to_xy(40.48846, -3.46607)}
    # C81 between C8 and its bend: the centreline ran up to 2.7 m from the middle
    middle = lambda points: centred([latlon(p) for p in LineString(north(points).exterior.coords[:-1]).coords], north(C81_AREA).buffer(0))
    moved |= dict(zip(("429", "424", "425", "454"), middle([(-1390.7, 477), (-1393.2, 477.7), (-1549.6, 522), (-1603, 538)])))
    # C8 ran askew, 1.5 m from the middle at PE7
    moved |= dict(zip(("4", "434", "431", "0"), north([(-1348.7, 437.2), (-1348.7, 439.7), (-1348.7, 503.1), (-1348.7, 506.2)]).exterior.coords))
    bend = middle([(-1603, 538), (-1628, 546), (-1652, 551), (-1671, 557), (-1684.3, 564)])[1:-1]
    straight = middle([(-1393.2, 477.7), (-1430, 488.5), (-1470, 499.8), (-1510, 511.5), (-1549.6, 522)])[1:-1]
    # C7: its centreline ran 1 degree askew, up to 5 m from the middle; the old paint on imagery is midway between the lines
    moved |= {"22": to_xy(40.5056614, -3.4346974),
              "715": to_xy(40.5057013, -3.4329366),
              "25": to_xy(40.5057248, -3.4318974),
              "23": to_xy(40.5057573, -3.4304602)}
    # holding bay 22: the centreline ran on top of the edge line; on imagery it turns 3.5 m inside it
    moved |= {"415": to_xy(40.5096105, -3.4286240),
              "408": to_xy(40.5096060, -3.4285678),
              "405": to_xy(40.5095808, -3.4285243),
              "368": to_xy(40.5093580, -3.4282169),
              "423": to_xy(40.5093114, -3.4281625),
              "369": to_xy(40.5092798, -3.4281530),
              "403": to_xy(40.5092439, -3.4281634)}
    # 634 stopped 5 m short of the lane behind the shelters: bring it onto the lane 800-817
    a, b, p, q = (np.array(node[k]) for k in ("636", "634", "800", "817"))
    u, v = b - a, q - p
    t = ((p[0] - a[0]) * v[1] - (p[1] - a[1]) * v[0]) / (u[0] * v[1] - u[1] * v[0])
    moved["634"] = tuple(a + u * t)
    join = [to_xy(40.49680, -3.43577), to_xy(40.49648, -3.43622), to_xy(40.49630, -3.43652)]
    return dict(west=west[1:], bend=bend, straight=straight, south=south, stub=s, join=join, moved=moved)



# C8: its two sides out to the edge lines and their curves to the runway; ENAIRE cuts the curves short
C8_SIDES = ([(40.4881441, -3.4574499), (40.4881257, -3.4574726), (40.4881072, -3.4574468), (40.4880592, -3.4573974),
              (40.4880088, -3.4573722), (40.4879574, -3.4573594), (40.4879096, -3.4573619), (40.4878608, -3.4573785),
              (40.4878058, -3.4574191), (40.4877947, -3.4574036), (40.4879615, -3.4571966)],
             [(40.4900818, -3.4597941), (40.4900994, -3.4597722), (40.4882864, -3.4572570), (40.4882435, -3.4571802),
              (40.4882237, -3.4571201), (40.4882137, -3.4570512), (40.4882152, -3.4569828), (40.4882253, -3.4569263),
              (40.4882606, -3.4568549), (40.4882494, -3.4568394), (40.4880924, -3.4570343)])
# Surface 753613C7 looks like a see-through wear layer (seen in the simulator on C8): the author always lays it on top of
# another apron. This ENAIRE apron has it straight on the terrain, so it gets the author's concrete below.
# South end of C6, as on imagery. PE8 and C6 beside it are one pavement, so both take the author's C6 material and PE8 goes
# out to the edge of its pavement. APN-S is concrete like the big platform, with the joints along each leg.
C6_LOOK = ("A37F836F", 19.010002, (132, 132, 132), 43.0)
SLABS = ("BAD86A97", 51.010002, (139, 139, 128))
PE8_AREA = [(40.4764288, -3.4657328), (40.4766169, -3.4659938), (40.4766496, -3.4660443), (40.4766862, -3.4660899), (40.4767266, -3.4661340),
    (40.4767710, -3.4661733), (40.4768187, -3.4662084), (40.4768690, -3.4662404), (40.4769219, -3.4662674), (40.4769769, -3.4662886),
    (40.4770339, -3.4663058), (40.4770916, -3.4663187), (40.4771500, -3.4663259), (40.4772099, -3.4663281), (40.4772685, -3.4663252),
    (40.4773273, -3.4663173), (40.4773856, -3.4663036), (40.4774420, -3.4662856), (40.4774966, -3.4662634), (40.4775488, -3.4662360),
    (40.4775992, -3.4662045), (40.4776464, -3.4661686), (40.4776900, -3.4661276), (40.4777304, -3.4660839), (40.4785509, -3.4650676),
    (40.4786161, -3.4649689), (40.4786731, -3.4648656), (40.4787200, -3.4647570), (40.4787568, -3.4646447), (40.4787834, -3.4645304),
    (40.4787999, -3.4644140), (40.4788063, -3.4642955), (40.4788018, -3.4641775), (40.4787864, -3.4640600), (40.4787602, -3.4639445),
    (40.4787244, -3.4638329), (40.4786783, -3.4637242), (40.4786182, -3.4636117), (40.4785257, -3.4635021), (40.4766197, -3.4658585),
    (40.4764818, -3.4656671)]
APN_S_SHORT = [(40.4782353, -3.4614021), (40.4789920, -3.4624520), (40.4792479, -3.4621346), (40.4791996, -3.4620676), (40.4791609, -3.4620929),
    (40.4791153, -3.4621071), (40.4790677, -3.4621012), (40.4790249, -3.4620763), (40.4789869, -3.4620356), (40.4785785, -3.4614690),
    (40.4785560, -3.4614189), (40.4785439, -3.4613574), (40.4785393, -3.4612737), (40.4785394, -3.4611793), (40.4785438, -3.4610958),
    (40.4785540, -3.4610344), (40.4785819, -3.4609802), (40.4785788, -3.4609759)]
APN_S_LONG = [(40.4782384, -3.4614064), (40.4801417, -3.4590500), (40.4799932, -3.4588456), (40.4780905, -3.4612012)]
APN_S_PATCH = [(40.4789536, -3.4626135), (40.4790412, -3.4625048), (40.4789435, -3.4623691), (40.4788583, -3.4624813)]      # hole in the shoulder beside APN-S
# holding bay 22, far end: corner and south-east edge of the slabs, end of the stop bar and of the hold line
# North side (INTA), measured on recent imagery: metres along the runway bearing from NORTH_O and to the left of it
NORTH_O, NORTH_B = (40.4960, -3.4450), 43.4
C81_AREA = [
    (-1361.2, 442.9), (-1364.3, 450.7), (-1370, 457.9), (-1378.6, 463.6), (-1388.6, 466.9), (-1408.6, 471.4), (-1431.4, 477.1),
    (-1452.9, 483.2), (-1474, 489), (-1495.7, 495.6), (-1520, 502.9), (-1543, 509.6), (-1560, 514.5), (-1580, 521), (-1600, 528),
    (-1626, 535.7), (-1650.8, 541.5), (-1672.3, 547.7), (-1687.7, 554.6), (-1696.2, 561.5), (-1703.5, 573), (-1712.3, 589.5),
    (-1721.5, 604.6), (-1727, 613.5), (-1732, 622.8), (-1737.7, 632), (-1743.8, 642), (-1750, 652.8), (-1762.2, 674.4),
    (-1774.4, 694.4), (-1780, 704.4), (-1786.7, 714.5), (-1794.4, 720.4), (-1802.2, 722), (-1808.9, 720), (-1812, 716.5),
    (-1814, 720), (-1808, 743.8), (-1806, 743.2), (-1793.3, 741.1), (-1783.3, 736.7), (-1773.3, 728.9), (-1766.7, 722.2),
    (-1756.7, 706.7), (-1745.5, 686), (-1735.4, 667), (-1726, 650), (-1720, 639.2), (-1709.2, 619.8), (-1696.9, 596.2),
    (-1689.2, 581.5), (-1681.5, 572.5), (-1669.2, 565.9), (-1653.8, 560.5), (-1632.3, 556.2), (-1623, 555.5), (-1550.8, 534),
    (-1540, 531.2), (-1530, 528.3), (-1491.4, 516.4), (-1460, 507.1), (-1431.4, 499.6), (-1408.6, 493.6), (-1395.7, 489.7),
    (-1385.7, 488.1), (-1377.1, 489.1), (-1368.6, 493.4), (-1361.2, 499.7)]
C81_BRANCH = [                                                  # to the apron of the INTA hangar, which the author drew
    (-1632.3, 555), (-1623, 555.5), (-1613.8, 557.4), (-1604.6, 563), (-1599.2, 569.2), (-1595.4, 576.2), (-1590, 597.7),
    (-1585.4, 614.6), (-1578.5, 640.8), (-1570, 663.8), (-1568.6, 680), (-1568.3, 686.7), (-1572, 697.3), (-1579.5, 709.8),
    (-1576, 716), (-1521, 701.5), (-1522.5, 694), (-1531.5, 690.8), (-1544.2, 680), (-1548, 666.5), (-1554.6, 645.4), (-1561.5, 622.3),
    (-1570, 597.7), (-1576.6, 573), (-1577.2, 560.8), (-1575.4, 553), (-1569.2, 545.4), (-1560, 537.8), (-1550.8, 534),
    (-1551, 531), (-1632, 552)]
C81_STAND = [(-1852.5, 757), (-1806.1, 743.3), (-1811, 719), (-1813.3, 714.4), (-1820.6, 687.8), (-1823.9, 679.4), (-1870, 691.1)]
C81_PAD = [(-1746, 683), (-1742.5, 684.5), (-1727.5, 692), (-1719.5, 677.5), (-1733.5, 669.5), (-1737, 667.5)]      # before a small hangar
PE7_AREA = [(-1375, 637.9), (-1193.6, 634), (-1192.9, 578.6), (-1195.7, 510), (-1311.4, 512.1), (-1320, 510), (-1327, 505.7),
            (-1331.4, 501.4), (-1334.3, 495.7), (-1335.3, 489), (-1361.2, 489), (-1361.2, 499.7), (-1362, 503.6), (-1367.9, 511),
            (-1374.3, 514.3), (-1377.1, 515), (-1377.1, 530), (-1376.4, 572.9)]
C8_TOP = 489.5                                                  # C8 ends here, where it opens into PE7
C8_ASPHALT = ("27C94335", 18.01, (91, 94, 96), -2)              # dark asphalt of C2, also at the runway end of C8
C8_ASPHALT_TOP = 169.3
C81_BRANCH_BEARING = 151
# last curve of C81: an apron cannot bend its texture and wedges showed their cuts, so it is one piece without streaks (the
# author's surface of the hangar apron), from a cut across the end of the straight part up to the stand
C81_CURVE = [(-1800.5, 705.5), (-1766, 724.2), (-1740, 760), (-1840, 760), (-1840, 700), (-1812, 700)]
C81_CURVE_LOOK, C81_CURVE_BEARING = ("85D02B2B", 35, None, -3), 58
HANGAR_APRON, HANGAR_BEARING = 331, 58.6                        # the author's apron of the INTA hangar: its texture was at 0
BAY_SLABS = [(40.5091738, -3.4278926), (40.5081382, -3.4291659),
             (40.5072088, -3.4303011), (40.5069808, -3.4305693), (40.5096979, -3.4286196)]
BAY_BAR = [(40.5095955, -3.4284914), (40.5096104, -3.4285120)]
BAY_HOLD = (40.5096030, -3.4285017)


def stub_shapes(old):
    """Strip with the round stand, arm and plane stand; the later ones reach a little under the earlier ones."""
    main = Polygon(old[:9] + [to_xy(*p) for p in STUB_MAIN] + old[-2:]).buffer(0)
    arm = Polygon([to_xy(*p) for p in STUB_ARM]).buffer(0)
    pad = Polygon([to_xy(*p) for p in STUB_PAD]).buffer(0)
    pad = pad.union(pad.buffer(OVERLAP).intersection(arm))
    arm = arm.union(arm.buffer(OVERLAP).intersection(main))
    return main, max(polygons(arm), key=lambda g: g.area), max(polygons(pad), key=lambda g: g.area)


def holding_bay_22(s, nl):
    """The user's slabs, stop bar and hold line ran up to 3.5 m past the edge line at the far end: end them where imagery does."""
    def edit(tag, group, change):
        nonlocal s
        pat = rf'(\t*<{tag} [^>]*groupIndex="{group}"[^>]*>.*?)((?:\t*<Vertex [^>]*/>\r?\n)+)'
        m = re.search(pat, s, re.S)
        assert m and m[1].count(f"<{tag} ") == 1, group
        lines = m[2].splitlines(keepends=True)
        tab = re.match(r"\t*", lines[0])[0]
        out = change(lines, lambda p: tab + '<Vertex lat="%.14f" lon="%.14f"/>' % p + nl)
        s = s[:m.start(2)] + "".join(out) + s[m.end(2):]

    def slabs(v, line):
        assert len(v) == 28
        return [line(p) for p in BAY_SLABS[:-1]] + v[1:-1] + [line(BAY_SLABS[-1])]

    edit("Apron", 356, slabs)
    edit("Apron", 333, lambda v, line: [v[0], line(BAY_BAR[0]), line(BAY_BAR[1]), v[3]])
    edit("PaintedLine", 358, lambda v, line: [v[0], line(BAY_HOLD)])
    return s


def north(points):
    a, (x, y) = math.radians(NORTH_B), to_xy(*NORTH_O)
    return Polygon([(x + s * math.sin(a) - t * math.cos(a), y + s * math.cos(a) + t * math.sin(a)) for s, t in points])


def turn_textures(s, nl, runway):
    """Align the joints of the aprons taken from ENAIRE; cut C9 and C81 at their bend so each leg has its own."""
    group = max(int(g) for g in re.findall(r'groupIndex="(\d+)"', s)) + 1000

    def head(block, bearing):
        return re.sub(r'(<Apron [^>]*heading=")[^"]*', lambda m: "%s%.6f" % (m[1], along(bearing)), block, count=1)

    def shape(block, g):
        lead, tail = re.match(r"(.*?)(?:\t*<Vertex [^>]*/>\r?\n)+(.*)", block, re.S).groups()
        return lead + "".join('\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(v) + nl for v in g.exterior.coords[:-1]) + tail

    def dress(block, surf, til, rgb, **attrs):
        guid = re.search(r'surface="(\{%s[^"]*)"' % surf, s)[1]
        for k, v in dict(attrs, surface=guid, tiling="%.6f" % til).items():
            block = re.sub(r'(\b%s=")[^"]*' % k, lambda m: m[1] + str(v), block, count=1)
        block = re.sub(r'\s*<Coloration [^>]*/>', "", block)
        colour = nl + '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>' % rgb if rgb else ""
        return re.sub(r'(<Apron [^>]*>)', lambda m: m[1] + colour, block, count=1)

    def layer_of(block, name, look, g):
        nonlocal group
        *look, prio = look
        block = dress(block, *look, displayName=name, groupIndex=group, priority=prio)
        group += 1
        return shape(block, g)

    def south(name, block):
        area = lambda pts: Polygon([to_xy(*p) for p in pts])
        if name == "C6 (ENAIRE)":
            return head(dress(block, *C6_LOOK[:3]), C6_LOOK[3])
        if name == "PE8 (ENAIRE)":
            return shape(head(dress(block, *C6_LOOK[:3]), C6_LOOK[3]),
                         Polygon([to_xy(float(a), float(b)) for a, b in re.findall(r'<Vertex lat="([^"]*)" lon="([^"]*)"', block)])
                         .buffer(0).union(area(PE8_AREA).buffer(0)).buffer(.5).buffer(-.5))
        block = dress(block, *SLABS)
        if 'groupIndex="1555"' in block:                         # strip along the big platform
            return head(block, 134)
        return (shape(head(block, 133.4), area(APN_S_SHORT))
                + layer_of(head(block, 43.4), name, (*SLABS, -3), area(APN_S_LONG))
                + layer_of(head(block, 43.0), "TWY shoulder C6 S patch", ("145118E4", 20.01, None, -11), area(APN_S_PATCH)))

    def fix(m):
        nonlocal group
        name = m[1]
        if name.startswith("STUB"):
            old = [to_xy(float(a), float(b)) for a, b in re.findall(r'<Vertex lat="([^"]*)" lon="([^"]*)"', m[0])]
            main, arm, pad = stub_shapes(old)
            if 'priority="-2"' in m[0]:
                return shape(head(m[0], 43.4), main)
            extra = m[0].replace('"STUB (ENAIRE)"', '"STUB plane stand"').replace('priority="-3"', 'priority="-4"')
            extra, group = re.sub(r'groupIndex="\d+"', f'groupIndex="{group}"', extra, count=1), group + 1
            return shape(head(m[0], 89), arm) + shape(head(extra, 43.4), pad)
        if name in JUNCTION:
            surf, _, pts = JUNCTION[name]
            q = max(polygons(Polygon([to_xy(*p) for p in pts]).difference(runway)), key=lambda g: g.area)
            return shape(re.sub(r'(heading=")[^"]*', lambda h: "%s%.6f" % (h[1], surf[2]), m[0], count=1), q)
        if name in ("C6 (ENAIRE)", "PE8 (ENAIRE)", "APN-S (ENAIRE)"):
            return south(name, m[0])
        if name == "C8 (ENAIRE)":
            g = Polygon([to_xy(float(a), float(b)) for a, b in re.findall(r'<Vertex lat="([^"]*)" lon="([^"]*)"', m[0])]).buffer(0)
            g = g.union(unary_union([Polygon([to_xy(*p) for p in q]) for q in C8_SIDES])).difference(runway)
            g = max(polygons(g), key=lambda q: q.area).intersection(north([(-1500, 0), (-1200, 0), (-1200, C8_TOP), (-1500, C8_TOP)]))
            end = g.intersection(north([(-1500, 0), (-1200, 0), (-1200, C8_ASPHALT_TOP), (-1500, C8_ASPHALT_TOP)]))
            return (shape(head(dress(m[0], *SLABS), BEARING[name]), g)
                    + layer_of(head(m[0], NORTH_B), "C8 asphalt", C8_ASPHALT, max(polygons(end), key=lambda q: q.area)))
        if name in ("PE7 (ENAIRE)", "C81-APN (ENAIRE)"):
            return shape(head(dress(m[0], *SLABS), BEARING[name]), north(PE7_AREA if name.startswith("PE7") else C81_STAND))
        if name in BEARING:
            return head(m[0], BEARING[name])
        if name not in BENDS:
            return m[0]
        at, west, east = BENDS[name]
        g = Polygon([to_xy(float(a), float(b)) for a, b in re.findall(r'<Vertex lat="([^"]*)" lon="([^"]*)"', m[0])]).buffer(0)
        if name == "C81 (ENAIRE)":
            g = north(C81_AREA).buffer(0)
        x, y = to_xy(*at)
        a = math.radians((west + east) / 2)                      # the cut runs across the mean direction
        d, n = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        c, far = np.array([x, y]), 3000
        half = Polygon([c - n * far - d * .3, c + n * far - d * .3, c + n * far + d * far, c - n * far + d * far])
        sides = [(east, g.intersection(half)), (west, g.difference(half.buffer(-.6)))]
        if name == "C81 (ENAIRE)":
            curve = max(polygons(g.intersection(north(C81_CURVE))), key=lambda q: q.area)
            sides[1] = (west, sides[1][1].difference(north(C81_CURVE).buffer(-.3)))
        out = []
        for i, (bearing, q) in enumerate(sides):
            for q in polygons(q):
                if q.area < 5:
                    continue
                b = head(m[0], bearing)
                if out:
                    b, group = re.sub(r'groupIndex="\d+"', f'groupIndex="{group}"', b, count=1), group + 1
                out.append(shape(b, q))
        if name == "C81 (ENAIRE)":
            out.append(layer_of(head(m[0], C81_BRANCH_BEARING), "C81 INTA branch", (*C6_LOOK[:3], -4), north(C81_BRANCH)))
            out.append(layer_of(head(m[0], C81_CURVE_BEARING), "C81 last curve", C81_CURVE_LOOK, curve))
            out.append(layer_of(head(m[0], 17), "C81 hangar pad", (*SLABS, -4), north(C81_PAD)))
        return "".join(out)

    s, n = re.subn(r'(<Apron [^>]*groupIndex="%d"[^>]*?heading=")[^"]*' % HANGAR_APRON, lambda m: "%s%.6f" % (m[1], along(HANGAR_BEARING)), s)
    assert n == 1
    return re.sub(r'\t\t\t<Apron displayName="([^"]*\(ENAIRE\))".*?</Apron>\r?\n', fix, s, flags=re.S)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    _, apt = load_xml(a.xml)
    if any((e.get("displayName") or "").startswith(TAG) for e in apt.iter("Apron")):
        raise SystemExit("already applied")
    guid = {e.get("surface")[:5]: e.get("surface") for e in apt.iter("Apron")}
    aprons, r = new_aprons(apt), routes(apt)
    for name, _, _, g in aprons:
        print(f"{name:12} {g.area:7.0f} m2 {len(g.exterior.coords):4} vertices")
    drawn = sum(t.get("drawSurface") == "TRUE" for t in apt.findall("TaxiwayPath"))
    print(f"{len(aprons)} aprons, {sum(g.area for *_, g in aprons):.0f} m2; {drawn} drawn paths")
    if not a.write:
        return

    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    group = FIRST_GROUP
    body = []
    for name, (surf, til, head, rgb), prio, g in aprons:
        name = name if name.startswith(("Old", *JUNCTION)) else f"{TAG} {name}"
        body.append(f'\t\t\t<Apron displayName="{name}" parentGroupID="1" groupIndex="{group}" surface="{guid[surf]}" '
                    f'drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" priority="{prio}" '
                    f'tiling="{til:.6f}" heading="{head:.6f}" falloff="0.000000" opacity="255" groundMerging="FALSE" '
                    f'excludeVegetationAround="TRUE" excludeVegetationInside="TRUE" isRectangle="FALSE">')
        if rgb:
            body.append('\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>' % rgb)
        body += ['\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(c) for c in g.exterior.coords[:-1]]
        body.append("\t\t\t</Apron>")
        group += 1
    s = turn_textures(s, nl, runway_area(apt))
    s = holding_bay_22(s, nl)
    s, k = re.subn(r"\t\t</Aprons>", lambda m: nl.join(body) + nl + m[0], s)
    assert k == 1

    free = max(int(p.get("index")) for p in apt.findall("TaxiwayPoint")) + 1
    points, paths = [], []

    def point(xy):
        nonlocal free, group
        points.append(f'\t\t<TaxiwayPoint parentGroupID="1" groupIndex="{group}" index="{free}" type="NORMAL" '
                      'orientation="FORWARD" lat="%.14f" lon="%.14f"/>' % latlon(xy))
        free, group = free + 1, group + 1
        return str(free - 1)

    def path(p, q, name, width, painted=True):
        nonlocal group
        paths.append(f'\t\t<TaxiwayPath parentGroupID="1" groupIndex="{group}" type="TAXI" '
                     f'surface="{{052FEFB1-11E3-4951-B5C4-D93CE253FD9E}}" centerLine="{"TRUE" if painted else "FALSE"}" '
                     f'start="{p}" end="{q}" width="{width:.6f}" weightLimit="0" name="{name}" drawSurface="FALSE" '
                     f'drawDetail="TRUE" groundMerging="FALSE" excludeVegetationAround="TRUE" excludeVegetationInside="TRUE"/>')
        group += 1

    def chain(first, pts, last, name, width, painted=True):
        for xy in pts:
            n = point(xy)
            path(first, n, name, width, painted)
            first = n
        if last:
            path(first, last, name, width, painted)
        return first

    for i, xy in r["moved"].items():
        s, k = re.subn(rf'(<TaxiwayPoint [^>]*index="{i}" [^>]*lat=")[^"]*(" lon=")[^"]*"',
                       lambda m: "%s%.14f%s%.14f\"" % (m[1], latlon(xy)[0], m[2], latlon(xy)[1]), s)
        assert k == 1, i
    # C81 west: 426 is now the bend; the old straight path 426-427 becomes the way along the asphalt
    s, k = re.subn(r'\t\t<TaxiwayPath [^>]*type="TAXI"[^>]*start="426" end="427"[^>]*/>\r?\n', "", s)
    assert k == 1
    chain("426", r["west"], "427", 12, 18)
    for p, q, key, width in (("424", "425", "straight", 20), ("454", "426", "bend", 24)):
        s, k = re.subn(rf'\t\t<TaxiwayPath [^>]*type="TAXI"[^>]*start="{p}" end="{q}"[^>]*/>\r?\n', "", s)
        assert k == 1
        chain(p, r[key], q, 12, width)
    chain("21", r["south"], None, 6, 24)
    n = chain("855", r["join"][::-1], None, 0, 20, painted=False)
    chain(n, r["stub"], None, 0, 20, painted=False)               # no line painted on imagery
    # the lane 800-817 now passes through 634
    m = re.search(r'\t\t<TaxiwayPath [^>]*start="800" end="817"[^>]*/>\r?\n', s)
    g1 = re.search(r'groupIndex="(\d+)"', m[0])[1]
    s = s.replace(m[0], m[0].replace('end="817"', 'end="634"')
                  + m[0].replace('start="800"', 'start="634"').replace(f'groupIndex="{g1}"', f'groupIndex="{group}"'))
    group += 1

    s, off = re.subn(r'<TaxiwayPath [^>]*drawSurface="TRUE"[^>]*/>',
                     lambda m: m[0].replace('drawSurface="TRUE"', 'drawSurface="FALSE"'), s)
    last = s.rindex("<TaxiwayPoint ")
    cut = s.index(nl, last) + len(nl)
    s = s[:cut] + nl.join(points) + nl + s[cut:]
    last = s.rindex("<TaxiwayPath ")
    cut = s.index(nl, last) + len(nl)
    s = s[:cut] + nl.join(paths) + nl + s[cut:]
    with open(a.xml, "w", encoding="utf-8", newline="") as fh:
        fh.write(s)
    print(f"written: {len(aprons)} aprons, {len(points)} nodes, {len(paths) + 1} paths added, {len(r['moved'])} nodes moved, {off} paths made transparent")


if __name__ == "__main__":
    main()
