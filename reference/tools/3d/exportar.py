"""Exporta un objeto de Blender a PackageSources/ModelLib con las extensiones de MSFS 2024.

blender -b --factory-startup OBJETO.blend --python exportar.py -- REPO LETO_Objeto 50,20,5,0

Mallas del .blend: LETO_Objeto_LOD00, _LOD01... y, si hay colision, COL_LETO_Objeto. Un material por juego de texturas:
  LETO_Objeto_Parte          opaco, con _ALBD, _COMP y _NORM
  LETO_Objeto_Parte_LED      igual, y ademas _EMIS; solo se enciende de noche
  LETO_Objeto_Parte_Cristal  cristal, sin texturas
  LETO_Objeto_Parte__Tono    las texturas de LETO_Objeto_Parte con otro color: el de la propiedad "tinte" del material
  (propiedades del material: brillo = fuerza de lo que luce, 1800 si no se dice; relieve = de quien toma _COMP y _NORM; detalle y detalle_uv = mapa de detalle _ALBD y vueltas por cada una de la textura)
  LETO_Objeto_Malla          malla de alambre: como el opaco, con la transparencia de _ALBD (mezcla, para que de lejos se desvanezca y no parpadee)
  LETO_Objeto_Hojas          hojas recortadas con la transparencia de _ALBD (corte, sin mezcla: barato y se ordena bien)
  LETO_Objeto_Colision       invisible, solo en COL_
Los focos (SPOT) del .blend se exportan como luces que alumbran de verdad; propiedades opcionales msfs_intensity, msfs_color y msfs_flare (destello visible de lejos) y objeto (si el .blend tiene varios modelos, a cual pertenece). El frente del modelo es -Y.
"""
import bpy, json, math, os, sys, uuid
from mathutils import Vector

repo, name, sizes = sys.argv[sys.argv.index("--") + 1:][:3]
sizes = sizes.split(",")
out = os.path.join(repo, "PackageSources", "ModelLib", name)
LIGHT = {"color": [1, .88, .74], "intensity": 3500, "day_night_cycle": True, "cone_angle": 125, "has_symmetry": False,
         "flash_frequency": 0, "flash_duration": .2, "flash_phase": 0, "rotation_phase": 0, "rotation_speed": 0,
         "random_phase": False, "flare_enabled": False, "flare_only": False}


def material(mat, tex):
    m = {"alphaMode": "OPAQUE", "doubleSided": False, "emissiveFactor": [0, 0, 0], "extras": {}, "name": mat}
    if mat.endswith("_Colision"):
        m["extensions"] = {"ASOBO_material_invisible": {"enabled": True}, "ASOBO_tags": {"tags": ["Collision"]}}
        m["pbrMetallicRoughness"] = {"baseColorFactor": [1, 1, 1, 1], "metallicFactor": 1, "roughnessFactor": 1}
    elif mat.endswith("_Cristal"):
        m["alphaMode"] = "BLEND"
        m["extensions"] = {"ASOBO_material_glass_v2": {"glassWidth": 0}}
        m["pbrMetallicRoughness"] = {"baseColorFactor": [.85, .9, .92, .16], "metallicFactor": 0, "roughnessFactor": .04}
    else:
        full, mat = mat, mat.split("__")[0]
        tinte = [*(round(x, 4) for x in bpy.data.materials[full].get("tinte", (1, 1, 1))), 1]
        rel = bpy.data.materials[full].get("relieve", mat); comp = tex(rel + "_COMP")
        m["normalTexture"] = {**tex(rel + "_NORM"), "scale": 1}
        m["occlusionTexture"] = comp
        m["pbrMetallicRoughness"] = {"baseColorFactor": tinte, "baseColorTexture": tex(mat + "_ALBD"), "metallicFactor": 1,
                                     "metallicRoughnessTexture": comp, "roughnessFactor": 1}
        if bpy.data.materials[full].get("detalle"):
            m["extensions"] = {"ASOBO_material_detail_map": {"detailColorTexture": tex(bpy.data.materials[full]["detalle"] + "_ALBD"), "UVScale": round(bpy.data.materials[full]["detalle_uv"], 6), "blendThreshold": .001}}
        if mat.endswith("_Malla"):
            m["alphaMode"] = "BLEND"
        if mat.endswith(("_Hojas", "_Plantas")):
            m.update(alphaMode="MASK", alphaCutoff=.4)
        if mat.endswith("_LED"):
            m.update(emissiveFactor=[bpy.data.materials[full].get("brillo", 1800)] * 3, emissiveTexture=tex(mat + "_EMIS"),
                     extensions={"ASOBO_material_day_night_switch": {"enabled": True}})
    return m


def patch(path, level):
    g = json.load(open(path, encoding="utf-8"))
    images = []

    def tex(k):
        if k not in images:
            images.append(k)
        return {"index": images.index(k)}

    g["materials"] = [material(m["name"], tex) for m in g["materials"]]
    g["images"] = [{"mimeType": "image/png", "name": k + ".png", "uri": f"../texture/{k}.png"} for k in images]
    g["textures"] = [{"sampler": 0, "source": i} for i in range(len(images))]
    g["samplers"] = [{"magFilter": 9729, "minFilter": 9987}]
    for n in g["nodes"]:
        n["name"] = f"{'COL_' if n['name'].startswith('COL') else ''}{name}_LOD{level:02d}"
    for o in sorted((o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SPOT" and o.get("objeto", name) == name), key=lambda o: o.name):
        p, d = o.matrix_world.translation, o.matrix_world.to_3x3() @ Vector((0, 0, -1))
        q = Vector((0, 0, 1)).rotation_difference(Vector((d.x, d.z, -d.y)).normalized())
        g["scenes"][0]["nodes"].append(len(g["nodes"]))
        g["nodes"].append({"name": f"{name}_{o.name}", "translation": [p.x, p.z, -p.y], "rotation": [q.x, q.y, q.z, q.w],
                           "extensions": {"ASOBO_street_light": {**LIGHT, "intensity": o.get("msfs_intensity", LIGHT["intensity"]),
                                                                        "color": list(o.get("msfs_color", LIGHT["color"])), "flare_enabled": bool(o.get("msfs_flare", False)), "cone_angle": round(math.degrees(o.data.spot_size), 1)}}})
    for n in g["nodes"]:
        n.setdefault("extensions", {})["ASOBO_unique_id"] = {"id": n["name"]}
    g["asset"]["extensions"] = {"ASOBO_normal_map_convention": {"tangent_space_convention": "DirectX"}}
    if not images:
        for k in ("images", "textures", "samplers"):
            g.pop(k)
    used = set()

    def walk(x):
        if isinstance(x, dict):
            used.update(x.get("extensions", {}))
            [walk(v) for v in x.values()]
        elif isinstance(x, list):
            [walk(v) for v in x]

    walk(g)
    g["extensionsUsed"] = sorted(used)
    json.dump(g, open(path, "w", encoding="utf-8"), indent=1)


os.makedirs(out, exist_ok=True)
for level in range(len(sizes)):
    for o in bpy.data.objects:
        o.hide_set(False)
        o.select_set(o.name in (f"{name}_LOD{level:02d}", "COL_" + name))
    assert f"{name}_LOD{level:02d}" in bpy.data.objects, f"falta la malla {name}_LOD{level:02d}"
    path = os.path.join(out, f"{name}_LOD{level:02d}.gltf")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE", use_selection=True, export_yup=True, export_apply=True,
                              export_materials="EXPORT", export_image_format="NONE", export_animations=False)
    patch(path, level)
guid = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + name)).upper() + "}"
lods = "".join(f'\t\t<LOD minSize="{s}" ModelFile="{name}_LOD{i:02d}.gltf"/>\n' for i, s in enumerate(sizes))
with open(os.path.join(out, name + ".xml"), "w", encoding="utf-8", newline="\n") as f:
    f.write(f'<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo version="1.1" guid="{guid}">\n\t<LODS>\n{lods}\t</LODS>\n</ModelInfo>\n')
print("EXPORTADO", name, guid)
