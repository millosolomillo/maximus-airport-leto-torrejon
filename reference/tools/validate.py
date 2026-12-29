#!/usr/bin/env python3
"""Validate LETO.xml against ENAIRE / AIP reference data and check the taxi network.

Usage: python reference/tools/validate.py [path/to/LETO.xml]
Exit code 1 if an ERROR is found (WARN/INFO do not fail).
"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from letoxml import Local, fl, load_xml, runway_geometry, load_enaire, enaire_thresholds, XML_PATH

AIP_TRUE_HDG = 43.40          # AD 2.12, RWY 04 GEO bearing (geodesic THR-THR: 43.379)
TOL_THR = 3.0                 # m
TOL_HOLD = 5.0                # m
PATTERN = {"primaryPattern": "RIGHT", "secondaryPattern": "LEFT"}   # VFR circuit east of RWY

errors = 0


def report(level, msg):
    global errors
    errors += level == "ERROR"
    print(f"[{level:5}] {msg}")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else XML_PATH
    _, apt = load_xml(path)
    loc = Local(fl(apt, "lat"), fl(apt, "lon"))
    thr = enaire_thresholds()
    t04, t22 = thr["04"][:2], thr["22"][:2]
    true_hdg = loc.bearing(t04, t22)

    # ---------- unique ids
    gidx = collections.Counter(e.get("groupIndex") for e in apt.iter() if e.get("groupIndex") is not None and e.get("parentGroupID") == "1")
    dup = [k for k, v in gidx.items() if v > 1]
    report("WARN" if dup else "OK", f"duplicate groupIndex inside airport: {dup[:15]}{'…' if len(dup) > 15 else ''}")
    for tag in ("TaxiwayPoint", "TaxiwayParking"):
        idx = collections.Counter(e.get("index") for e in apt.findall(tag))
        d = [k for k, v in idx.items() if v > 1]
        report("ERROR" if d else "OK", f"duplicate {tag} index: {d}")
    shared = [int(e.get("index")) for t in ("TaxiwayPoint", "TaxiwayParking") for e in apt.findall(t)]
    ok = sorted(shared) == list(range(len(shared)))
    report("OK" if ok else "ERROR", f"point+parking indices form one contiguous range 0..{len(shared) - 1}: {ok}")

    # ---------- runway
    rwy = apt.find("Runway")
    g = runway_geometry(rwy, loc)
    d04, d22 = loc.dist(g["primary"], t04), loc.dist(g["secondary"], t22)
    report("OK" if max(d04, d22) <= TOL_THR else "ERROR", f"runway ends vs ENAIRE thresholds: 04 {d04:.1f} m, 22 {d22:.1f} m")
    report("OK" if abs(g["heading"] - true_hdg) < 0.02 else "WARN", f"runway heading {g['heading']:.3f} (THR-THR {true_hdg:.3f}, AIP {AIP_TRUE_HDG})")
    for st in rwy.findall("RunwayStart"):
        exp = true_hdg if st.get("end") == "PRIMARY" else (true_hdg + 180) % 360
        along, across = loc.along_across(g["center"], g["heading"], (fl(st, "lat"), fl(st, "lon")))
        ok = abs((fl(st, "heading") - exp + 180) % 360 - 180) < 0.1 and abs(across) < 1
        report("OK" if ok else "ERROR", f"RunwayStart {st.get('end')}: heading {fl(st, 'heading'):.2f} (exp {exp:.2f}), {abs(across):.1f} m off centreline")
    for k, v in PATTERN.items():
        report("OK" if rwy.get(k) == v else "ERROR", f"{k} = {rwy.get(k)} (AIP: {v})")

    # ---------- PAPI
    papi = {}
    for f in load_enaire("papi.geojson")["features"]:
        pts = [(la, lo) for lo, la in f["geometry"]["coordinates"]]
        a = sum(loc.along_across(t04, true_hdg, p)[0] for p in pts) / len(pts)
        papi[round(a)] = pts
    half = g["length"] / 2
    for v in rwy.findall("Vasi"):
        from04 = half - fl(v, "biasZ") if v.get("end") == "PRIMARY" else half + fl(v, "biasZ")
        near = min(papi, key=lambda a: abs(a - from04))
        report("OK" if abs(near - from04) < 10 else "WARN", f"Vasi {v.get('end')}/{v.get('side')}: {from04:.0f} m from THR 04 (ENAIRE PAPI at {near} m)")
    xml_papi = {round(half - fl(v, 'biasZ')) if v.get('end') == 'PRIMARY' else round(half + fl(v, 'biasZ')) for v in rwy.findall('Vasi')}
    for a in papi:
        if not any(abs(a - x) < 10 for x in xml_papi):
            report("WARN", f"ENAIRE PAPI at {a} m from THR 04 has no Vasi in the XML")

    # ---------- holding positions
    pts = {int(p.get("index")): p for p in apt.findall("TaxiwayPoint")}
    holds = [(i, (fl(p, "lat"), fl(p, "lon"))) for i, p in pts.items() if "HOLD" in p.get("type")]
    for f in load_enaire("holding_positions.geojson")["features"]:
        lo, la = f["geometry"]["coordinates"]
        i, q = min(holds, key=lambda h: loc.dist(h[1], (la, lo)))
        d = loc.dist(q, (la, lo))
        report("OK" if d <= TOL_HOLD else "WARN", f"hold {f['properties']['DESIGNATOR']:5}: nearest XML hold #{i} at {d:.1f} m")

    # ---------- helipads
    needed = ("number", "designator", "lat", "lon", "alt", "heading")                          # the compiler asks for all of them
    bad = [k for e in apt.findall("Start") for k in needed if e.get(k) is None]
    report("ERROR" if bad else "OK", f"helipad starts without: {bad}")
    for f in load_enaire("tlof_helipads.geojson")["features"]:
        ring = f["geometry"]["coordinates"][0]
        c = (sum(p[1] for p in ring) / len(ring), sum(p[0] for p in ring) / len(ring))
        d = min((loc.dist(c, (fl(h, "lat"), fl(h, "lon"))) for h in apt.findall("Helipad")), default=1e9)
        report("OK" if d < 5 else "WARN", f"TLOF {c[0]:.5f},{c[1]:.5f}: nearest XML helipad at {d:.0f} m")

    # ---------- taxi network
    pks = {int(p.get("index")): p for p in apt.findall("TaxiwayParking")}
    paths = apt.findall("TaxiwayPath")
    deg = collections.Counter()
    missing = []
    for p in paths:
        s, e, park = int(p.get("start")), int(p.get("end")), p.get("type") == "PARKING"
        if s not in pts or e not in (pks if park else pts):
            missing.append((s, e))
        deg[("pt", s)] += 1
        deg[("pk" if park else "pt", e)] += 1
    report("ERROR" if missing else "OK", f"paths referencing missing nodes: {missing[:10]}")
    orphans = [i for i in pts if deg[("pt", i)] == 0] + [f"P{i}" for i in pks if deg[("pk", i)] == 0]
    report("WARN" if orphans else "OK", f"unconnected points/parkings: {orphans[:20]}")
    seen = collections.Counter((min(p.get("start"), p.get("end")), max(p.get("start"), p.get("end")), p.get("type")) for p in paths)
    dups = [k for k, v in seen.items() if v > 1]
    report("WARN" if dups else "OK", f"duplicate paths: {dups}")
    # a parking must hang off PARKING paths only: a TAXI path through its stand is a stray link
    en = {i: loc.en(fl(p, "lat"), fl(p, "lon")) for i, p in pts.items()}
    segs = [(int(p.get("start")), int(p.get("end"))) for p in paths if p.get("type") == "TAXI"]

    def seg_dist(c, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = max(0, min(1, ((c[0] - a[0]) * dx + (c[1] - a[1]) * dy) / l2)) if l2 else 0
        return ((a[0] + t * dx - c[0]) ** 2 + (a[1] + t * dy - c[1]) ** 2) ** 0.5

    through = [(s, e, f"{p.get('name')}-{p.get('number')}") for p in pks.values() for s, e in segs
               if seg_dist(loc.en(fl(p, "lat"), fl(p, "lon")), en[s], en[e]) < fl(p, "radius")]
    report("WARN" if through else "OK", f"taxi paths crossing a parking stand: {through}")
    # two TAXI paths lying on top of each other = duplicated, unconnected lane
    overlap = []
    for i, (a, b) in enumerate(segs):
        for c, d in segs[i + 1:]:
            (ax, ay), (bx, by), (cx, cy), (dx, dy) = en[a], en[b], en[c], en[d]
            if min(ax, bx) > max(cx, dx) or max(ax, bx) < min(cx, dx) or min(ay, by) > max(cy, dy) or max(ay, by) < min(cy, dy):
                continue
            l1 = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            l2 = ((dx - cx) ** 2 + (dy - cy) ** 2) ** 0.5
            if l1 < 5 or l2 < 5:
                continue
            ux, uy = (bx - ax) / l1, (by - ay) / l1
            o1, o2 = ((cx - ax) * -uy + (cy - ay) * ux), ((dx - ax) * -uy + (dy - ay) * ux)
            t1, t2 = sorted(((cx - ax) * ux + (cy - ay) * uy, (dx - ax) * ux + (dy - ay) * uy))
            if abs(o1) < 1 and abs(o2) < 1 and min(t2, l1) - max(t1, 0) > 5:
                overlap.append(((a, b), (c, d)))
    report("WARN" if overlap else "OK", f"overlapping taxi paths (duplicated lanes): {len(overlap)} {overlap[:4]}")
    names = {t.get("index"): t.get("name") for t in apt.findall("TaxiName")}
    unnamed = sum(1 for p in paths if p.get("type") == "TAXI" and not names.get(p.get("name"), ""))
    report("INFO", f"TAXI paths without name: {unnamed} / {sum(1 for p in paths if p.get('type') == 'TAXI')}; names: {sorted(set(names.values()) - {''})}")
    report("INFO", f"{len(pts)} points, {len(pks)} parkings, {len(paths)} paths, {len(apt.find('Aprons'))} aprons")
    print(f"\n{errors} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
