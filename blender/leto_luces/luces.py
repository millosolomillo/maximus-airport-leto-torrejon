"""Objetos que solo llevan el destello de las balizas rojas, para que se vean de lejos. python blender/leto_luces/luces.py   (desde la raiz; repetible)

La bombilla brilla con su material, pero mide 10 cm: a poca distancia ocupa menos de un pixel y desaparece. Aqui va el destello, en un objeto aparte
con un solo nivel. Cuatro triangulos de 2 cm enterrados a 100 m hacen que el simulador lo cuente como grande y no lo quite.
Los sitios salen de las bombillas del modelo ya exportado: si se mueven, se vuelve a pasar.
"""
import json, os, struct, uuid
import numpy as np

CD = 500                                                    # candelas: se ajusta a ojo en el simulador
COLOR = [1, .05, .02]
LEJOS, HONDO, LADO = 100, -5, .02
LIB = "PackageSources/ModelLib"


def bombillas(modelo):
    """Centro y altura de cada bombilla en el nivel 0, en ejes del glTF."""
    p = f"{LIB}/{modelo}/{modelo}_LOD00"
    g, b = json.load(open(p + ".gltf", encoding="utf-8")), open(p + ".bin", "rb").read()
    V = []
    for m in g["meshes"]:
        for q in m["primitives"]:
            if g["materials"][q["material"]]["name"].endswith("_LED"):
                a = g["accessors"][q["attributes"]["POSITION"]]; v = g["bufferViews"][a["bufferView"]]
                V += np.frombuffer(b, "<f4", a["count"] * 3, v.get("byteOffset", 0)).reshape(-1, 3).tolist()
    grupos = []
    for v in V:
        for c in grupos:
            if np.linalg.norm(np.subtract(v, c[0])) < .5:
                c.append(v); break
        else:
            grupos.append([v])
    return [(float((np.min(c, 0)[0] + np.max(c, 0)[0]) / 2), float(np.max(c, 0)[1]) + .03, float((np.min(c, 0)[2] + np.max(c, 0)[2]) / 2)) for c in grupos]


def objeto(nombre, modelo):
    P, N, T = [], [], []
    for x in (-LEJOS, LEJOS):
        for z in (-LEJOS, LEJOS):
            P += [(x, HONDO, z), (x, HONDO, z + LADO), (x + LADO, HONDO, z)]; N += [(0, 1, 0)] * 3; T += [(.5, .5), (.5, .51), (.51, .5)]
    trozos = [np.array(P, "<f4").tobytes(), np.array(N, "<f4").tobytes(), np.array(T, "<f4").tobytes(), np.arange(len(P), dtype="<u2").tobytes()]
    vistas, d = [], 0
    for i, t in enumerate(trozos):
        vistas.append({"buffer": 0, "byteLength": len(t), "byteOffset": d, "target": 34963 if i == 3 else 34962}); d += len(t)
    tex = [f"LETO_TACAN_Equipo_{k}" for k in ("COMP", "NORM", "ALBD")]
    base = nombre + "_LOD00"
    nodos = [{"mesh": 0, "name": base}]
    sitios = bombillas(modelo)
    for i, s in enumerate(sitios, 1):
        nodos.append({"name": f"{nombre}_{i:02d}", "translation": s, "rotation": [-.7071068, 0, 0, .7071068], "extensions": {"ASOBO_street_light": {
            "color": COLOR, "intensity": CD, "day_night_cycle": True, "cone_angle": 360, "has_symmetry": False, "flash_frequency": 0, "flash_duration": .2, "flash_phase": 0,
            "rotation_phase": 0, "rotation_speed": 0, "random_phase": False, "flare_enabled": True, "flare_only": True}}})
    for n in nodos:
        n.setdefault("extensions", {})["ASOBO_unique_id"] = {"id": n["name"]}
    g = {"asset": {"generator": "luces.py", "version": "2.0", "extensions": {"ASOBO_normal_map_convention": {"tangent_space_convention": "DirectX"}}},
         "extensionsUsed": ["ASOBO_normal_map_convention", "ASOBO_street_light", "ASOBO_unique_id"], "scene": 0, "scenes": [{"name": "Scene", "nodes": list(range(len(nodos)))}],
         "nodes": nodos, "meshes": [{"name": base, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
         "materials": [{"alphaMode": "OPAQUE", "doubleSided": False, "emissiveFactor": [0, 0, 0], "extras": {}, "name": "LETO_TACAN_Equipo", "normalTexture": {"index": 1, "scale": 1},
                        "occlusionTexture": {"index": 0}, "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "baseColorTexture": {"index": 2}, "metallicFactor": 1,
                                                                                    "metallicRoughnessTexture": {"index": 0}, "roughnessFactor": 1}}],
         "images": [{"mimeType": "image/png", "name": k + ".png", "uri": f"../texture/{k}.png"} for k in tex], "textures": [{"sampler": 0, "source": i} for i in range(3)],
         "samplers": [{"magFilter": 9729, "minFilter": 9987}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(P), "max": np.max(np.array(P, "<f4"), 0).tolist(), "min": np.min(np.array(P, "<f4"), 0).tolist(), "type": "VEC3"},
                       {"bufferView": 1, "componentType": 5126, "count": len(P), "type": "VEC3"}, {"bufferView": 2, "componentType": 5126, "count": len(P), "type": "VEC2"},
                       {"bufferView": 3, "componentType": 5123, "count": len(P), "type": "SCALAR"}],
         "bufferViews": vistas, "buffers": [{"byteLength": d, "uri": base + ".bin"}]}
    os.makedirs(f"{LIB}/{nombre}", exist_ok=True)
    open(f"{LIB}/{nombre}/{base}.bin", "wb").write(b"".join(trozos))
    json.dump(g, open(f"{LIB}/{nombre}/{base}.gltf", "w", encoding="utf-8", newline="\n"), indent=1)
    guid = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + nombre)).upper() + "}"
    open(f"{LIB}/{nombre}/{nombre}.xml", "w", encoding="utf-8", newline="\n").write(
        f'<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo version="1.1" guid="{guid}">\n\t<LODS>\n\t\t<LOD minSize="0" ModelFile="{base}.gltf"/>\n\t</LODS>\n</ModelInfo>\n')
    print(nombre, guid, [tuple(round(k, 3) for k in s) for s in sitios])


if __name__ == "__main__":
    objeto("LETO_PAR_Luces", "LETO_PAR")
    objeto("LETO_TACAN_Luces", "LETO_TACAN")
    objeto("LETO_ILS_LOC_Luces", "LETO_ILS_LOC")
    objeto("LETO_ILS_GP_Luces", "LETO_ILS_GP")
