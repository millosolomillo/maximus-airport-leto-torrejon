#!/usr/bin/env python3
"""Download LETO aerodrome reference data from ENAIRE (INSIGNIA AIRAC service).

Usage:  python reference/tools/fetch_enaire.py [output_dir]
Default output dir: reference/enaire
"""
import json, os, sys, urllib.parse, urllib.request

BASE = "https://servais.enaire.es/insigniads/rest/services/INSIGNIA_SRV/Aero_SRV_AIRAC_data_V3/FeatureServer"
BBOX = "-3.475,40.470,-3.415,40.520"          # lon/lat envelope around LETO
ADHP_GFID = "75AA39D1-FAFC-4F79-AC8F-20108E7A2347"   # LETO aerodrome id in ENAIRE
RWY_GFID = "0AD1A6BB-A47E-4BA3-A2AF-95FE1671E051"    # RWY 04/22

SPATIAL_LAYERS = {
    3: "aerodrome", 7: "thresholds", 8: "holding_positions", 13: "papi", 14: "hotspots",
    22: "runway_elements", 23: "taxiway_elements", 24: "apron_elements", 5: "beacon",
    10: "wdi", 19: "tlof_helipads", 20: "buildings", 43: "obstacles", 11: "anemometers",
    12: "rvr", 26: "equipment", 27: "navaids",
}
TABLES = {61: ("runway", f"PARENT_ADHP='{ADHP_GFID}'"), 62: ("runway_directions", f"PARENT_RWY='{RWY_GFID}'")}


def get(layer, params):
    url = f"{BASE}/{layer}/query?" + urllib.parse.urlencode(params)
    return urllib.request.urlopen(url, timeout=120).read()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "enaire")
    os.makedirs(out, exist_ok=True)
    for layer, name in SPATIAL_LAYERS.items():
        data = get(layer, dict(where="1=1", geometry=BBOX, geometryType="esriGeometryEnvelope", inSR=4326,
                               spatialRel="esriSpatialRelIntersects", outFields="*", outSR=4326, f="geojson"))
        obj = json.loads(data)
        with open(os.path.join(out, name + ".geojson"), "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False, indent=1)
        print(f"{name}: {len(obj.get('features', []))} features")
    for layer, (name, where) in TABLES.items():
        obj = json.loads(get(layer, dict(where=where, outFields="*", f="json")))
        rows = [f["attributes"] for f in obj.get("features", [])]
        with open(os.path.join(out, name + ".json"), "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=1)
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
