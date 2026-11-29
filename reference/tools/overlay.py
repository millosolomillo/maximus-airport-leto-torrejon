#!/usr/bin/env python3
"""Draw the scenery XML (and ENAIRE reference data) over satellite imagery.

Usage:
  python reference/tools/overlay.py OUT.png --bbox S W N E [--zoom 17] [--xml PATH] [--no-enaire] [--labels]
  python reference/tools/overlay.py OUT.png --preset thr04|thr22|full|north|...

Imagery: Esri World Imagery tiles, cached in reference/.cache (not committed).
Legend:  XML runway = yellow, blast pads = orange, taxi paths = cyan (RUNWAY type white,
         PARKING type green), hold-short points = red, PAPI = orange rings, runway starts = white arrows, parkings = lime circles,
         aprons = blue outline, helipad = magenta.
         ENAIRE: taxiway polygons = dashed violet, apron polygons = dashed white, --gaps: red = official pavement with no XML apron, holding positions = magenta X,
         thresholds = red triangle, PAPI = yellow squares, TLOF = magenta square.
"""
import argparse, io, math, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from letoxml import Local, fl, load_xml, runway_geometry, load_enaire, ROOT

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

CACHE = os.path.join(ROOT, "reference", ".cache", "tiles")
TILE_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
PRESETS = {
    "full": ((40.476, -3.468, 40.514, -3.424), 15),
    "thr04": ((40.4800, -3.4660, 40.4885, -3.4540), 17),
    "thr22": ((40.5045, -3.4365, 40.5125, -3.4255), 17),
    "south": ((40.4760, -3.4680, 40.4920, -3.4460), 16),
    "mid": ((40.4840, -3.4590, 40.5000, -3.4370), 16),
    "north": ((40.4950, -3.4560, 40.5110, -3.4280), 16),
}


def px(lat, lon, z):
    n = 256 * 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def tile(z, x, y):
    p = os.path.join(CACHE, str(z), str(x), f"{y}.jpg")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        req = urllib.request.Request(TILE_URL.format(z=z, x=x, y=y), headers={"User-Agent": "scenery-overlay/1.0"})
        with open(p, "wb") as fh:
            fh.write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(p).convert("RGB")


def mosaic(s, w, n, e, z):
    x0, y0 = px(n, w, z)
    x1, y1 = px(s, e, z)
    tx0, ty0, tx1, ty1 = int(x0 // 256), int(y0 // 256), int(x1 // 256), int(y1 // 256)
    img = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256))
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            img.paste(tile(z, tx, ty), ((tx - tx0) * 256, (ty - ty0) * 256))
    ox, oy = tx0 * 256, ty0 * 256
    img = img.crop((int(x0 - ox), int(y0 - oy), int(x1 - ox), int(y1 - oy)))
    return img, (x0, y0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--bbox", nargs=4, type=float, metavar=("S", "W", "N", "E"))
    ap.add_argument("--preset", choices=PRESETS)
    ap.add_argument("--zoom", type=int)
    ap.add_argument("--xml")
    ap.add_argument("--no-enaire", action="store_true")
    ap.add_argument("--labels", action="store_true", help="label taxi point indices / parking numbers")
    ap.add_argument("--names", action="store_true", help="colour TAXI paths by taxiway name")
    ap.add_argument("--gaps", action="store_true", help="fill ENAIRE apron/taxiway areas not covered by XML aprons (needs shapely)")
    a = ap.parse_args()
    bbox, z = PRESETS[a.preset] if a.preset else (a.bbox, 17)
    z = a.zoom or z
    s, w, n, e = bbox
    img, (ox, oy) = mosaic(s, w, n, e, z)
    P = lambda lat, lon: (px(lat, lon, z)[0] - ox, px(lat, lon, z)[1] - oy)

    def poly(ax, pts, **kw):
        xs, ys = zip(*[P(*p) for p in pts + pts[:1]])
        ax.plot(xs, ys, **kw)

    dpi = 100
    fig = plt.figure(figsize=(img.width / dpi, img.height / dpi), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img)
    ax.set_xlim(0, img.width)
    ax.set_ylim(img.height, 0)
    ax.axis("off")
    lw = max(0.6, 2 ** (z - 16))

    _, apt = load_xml(a.xml) if a.xml else load_xml()
    loc = Local(fl(apt, "lat"), fl(apt, "lon"))
    for apr in apt.iter("Apron"):
        pts = [(fl(v, "lat"), fl(v, "lon")) for v in apr.findall("Vertex")]
        if pts:
            poly(ax, pts, color="#3b82f6", lw=lw * 0.8)
    for rwy in apt.findall("Runway"):
        g = runway_geometry(rwy, loc)
        poly(ax, g["outline"], color="yellow", lw=lw)
        for tag, end, pts in g["pads"]:
            poly(ax, pts, color="orange", lw=lw)
        xs, ys = zip(P(*g["primary"]), P(*g["secondary"]))
        ax.plot(xs, ys, color="yellow", lw=lw * 0.5, ls="--")
        lat, lon, h, L = g["center"][0], g["center"][1], g["heading"], g["length"]
        for v in rwy.findall("Vasi"):
            prim = v.get("end") == "PRIMARY"
            along = -fl(v, "biasZ") if prim else fl(v, "biasZ")
            left = (v.get("side") == "LEFT") == prim
            sp = fl(v, "spacing")
            for k in range(4):
                lat_ = fl(v, "biasX") + (k - 1.5) * sp
                x, y = P(*loc.offset(lat, lon, h, along, -lat_ if left else lat_))
                ax.plot(x, y, "o", ms=lw * 2.5, mfc="none", mec="orange", mew=lw * 0.8)
        for st in rwy.findall("RunwayStart"):
            x, y = P(fl(st, "lat"), fl(st, "lon"))
            hx, hy = P(*loc.offset(fl(st, "lat"), fl(st, "lon"), fl(st, "heading"), 60))
            ax.annotate("", (hx, hy), (x, y), arrowprops=dict(arrowstyle="->", color="white", lw=lw))
    pts = {int(p.get("index")): p for p in apt.findall("TaxiwayPoint")}
    pks = {int(p.get("index")): p for p in apt.findall("TaxiwayParking")}
    names = {int(t.get("index")): t.get("name") for t in apt.findall("TaxiName")}
    labelled = set()
    for path in apt.findall("TaxiwayPath"):
        t = path.get("type")
        a_ = pts.get(int(path.get("start")))
        b_ = (pks if t == "PARKING" else pts).get(int(path.get("end")))
        if a_ is None or b_ is None:
            continue
        c = {"RUNWAY": "white", "PARKING": "#22c55e"}.get(t, "cyan")
        (x1, y1), (x2, y2) = P(fl(a_, "lat"), fl(a_, "lon")), P(fl(b_, "lat"), fl(b_, "lon"))
        nm = names.get(int(path.get("name") or 0), "") if t == "TAXI" else ""
        if a.names and t == "TAXI":
            c = plt.cm.tab20(sorted(set(names.values())).index(nm) % 20) if nm else "#888888"
            if nm and nm not in labelled:
                labelled.add(nm)
                ax.text((x1 + x2) / 2, (y1 + y2) / 2, nm, color="white", fontsize=9, weight="bold",
                        bbox=dict(fc=c, ec="none", pad=1))
        ax.plot([x1, x2], [y1, y2], color=c, lw=lw * (1.2 if a.names else 0.7))
    for i, p in pts.items():
        x, y = P(fl(p, "lat"), fl(p, "lon"))
        if "HOLD" in p.get("type"):
            ax.plot(x, y, "o", ms=lw * 4, mfc="none", mec="red", mew=lw)
            ax.text(x + 4, y - 4, f"#{i}", color="red", fontsize=7)
        elif a.labels:
            ax.text(x + 2, y - 2, str(i), color="white", fontsize=5)
    for i, p in pks.items():
        lat, lon, r = fl(p, "lat"), fl(p, "lon"), fl(p, "radius")
        x, y = P(lat, lon)
        x2, _ = P(*loc.offset(lat, lon, 90, r))
        ax.add_patch(plt.Circle((x, y), abs(x2 - x), fill=False, color="lime", lw=lw * 0.6))
        hx, hy = P(*loc.offset(lat, lon, fl(p, "heading"), r))
        ax.plot([x, hx], [y, hy], color="lime", lw=lw * 0.6)
        if a.labels:
            ax.text(x, y, f"{p.get('name')[:2]}{p.get('number')}", color="lime", fontsize=6, ha="center")
    for hp in apt.findall("Helipad"):
        lat, lon, h = fl(hp, "lat"), fl(hp, "lon"), fl(hp, "heading")
        L, W = fl(hp, "length"), fl(hp, "width")
        poly(ax, [loc.offset(lat, lon, h, sa * L / 2, sr * W / 2) for sa, sr in ((-1, -1), (1, -1), (1, 1), (-1, 1))], color="magenta", lw=lw)

    if not a.no_enaire:
        for f in load_enaire("taxiway_elements.geojson")["features"]:
            g = f["geometry"]
            rings = g["coordinates"] if g["type"] == "Polygon" else [r for pl in g["coordinates"] for r in pl]
            for ring in rings[:1] if g["type"] == "Polygon" else rings:
                poly(ax, [(la, lo) for lo, la in ring], color="#c084fc", lw=lw * 0.6, ls="--")
            if f["properties"].get("TYPE") == "NORMAL":
                lo = sum(c[0] for c in rings[0]) / len(rings[0]); la = sum(c[1] for c in rings[0]) / len(rings[0])
                x, y = P(la, lo)
                ax.text(x, y, f["properties"]["DESIGNATOR"], color="#e9d5ff", fontsize=8, weight="bold")
        for f in load_enaire("apron_elements.geojson")["features"]:
            g = f["geometry"]
            rings = [g["coordinates"][0]] if g["type"] == "Polygon" else [pl[0] for pl in g["coordinates"]]
            for ring in rings:
                poly(ax, [(la, lo) for lo, la in ring], color="white", lw=lw * 0.8, ls=(0, (4, 3)))
        for f in load_enaire("holding_positions.geojson")["features"]:
            lo, la = f["geometry"]["coordinates"]
            x, y = P(la, lo)
            ax.plot(x, y, "x", ms=lw * 6, color="magenta", mew=lw * 1.2)
            ax.text(x + 5, y + 10, f["properties"]["DESIGNATOR"], color="magenta", fontsize=7)
        for f in load_enaire("thresholds.geojson")["features"]:
            lo, la = f["geometry"]["coordinates"]
            x, y = P(la, lo)
            ax.plot(x, y, "^", ms=lw * 6, color="red")
        for f in load_enaire("papi.geojson")["features"]:
            for lo, la in f["geometry"]["coordinates"]:
                x, y = P(la, lo)
                ax.plot(x, y, "s", ms=lw * 2.5, color="yellow")
        for f in load_enaire("tlof_helipads.geojson")["features"]:
            g = f["geometry"]
            ring = g["coordinates"][0] if g["type"] == "Polygon" else g["coordinates"][0][0]
            poly(ax, [(la, lo) for lo, la in ring], color="magenta", lw=lw, ls=":")
    if a.gaps:
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        en = lambda la, lo: loc.en(la, lo)
        cover = unary_union([Polygon([en(fl(v, "lat"), fl(v, "lon")) for v in apr.findall("Vertex")]).buffer(0)
                             for apr in apt.iter("Apron") if len(apr.findall("Vertex")) >= 3])
        for fn in ("apron_elements.geojson", "taxiway_elements.geojson"):
            for f in load_enaire(fn)["features"]:
                if f["properties"].get("TYPE") == "SHOULDER":
                    continue
                g = f["geometry"]
                for pc in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
                    gap = Polygon([en(la, lo) for lo, la in pc[0]]).buffer(0).difference(cover)
                    for part in getattr(gap, "geoms", [gap]):
                        if part.is_empty or part.area < 150:
                            continue
                        xy = [P(*loc.ll(x, y)) for x, y in part.exterior.coords]
                        ax.fill([q[0] for q in xy], [q[1] for q in xy], color="red", alpha=0.45, lw=0)
    fig.savefig(a.out, dpi=dpi)
    print(a.out, img.size)


if __name__ == "__main__":
    main()
