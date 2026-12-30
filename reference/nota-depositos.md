# Entrega: depósitos de combustible y campos entre pista y plataforma

30-12-2026. Dos cosas en un mismo trabajo:
- Los ocho puestos de combustible a lo largo de la pista, **en desuso**: recinto con equipos en 1, 2, 3 y 8, y losa vacía en 4 a 7.
- El suelo de los tres campos entre la pista y la plataforma, de la C1 a la C4: hierba, colores, caminos y firmes.

## Integración

Sin integrar: `LETO.xml` no va en la rama. Se escribe con `python reference/tools/depositos.py --write`, que se puede repetir; `--remove` lo quita y deja el archivo como estaba. `--solo puestos` o `--solo suelo` hace solo una parte. No toca nada más.
Añade 90 objetos, 26 trozos de hierba y 18 de firme, y ningún `Apron`. Las casetas de ladrillo y beis ya estaban (`par.py`).

## Qué es

Repostaje por tuberías enterradas, de los años 50: depósitos enterrados con su tapa y su respiradero, y un recinto con una bomba y un filtro por depósito. Se deduce por la forma y por los manuales de ese sistema (UFC 3-460-03); no hay documento que lo confirme para Torrejón. Que está en desuso lo dice el autor.

## Medidas

- **Medido** en la imagen aérea reciente y en una foto del puesto 2 hecha desde la plataforma (cámara resuelta con las casetas, 2 píxeles de error): sitio y planta de recintos, losas, tapas, postes y tubos curvos (estos, ±1 m); separación de 4,1 m entre depósitos; alturas de murete, tapas, postes y tubos (±15 cm), por la foto y por la sombra; el depósito tumbado y los tubos bajos del puesto 2.
- **Deducido**: qué es cada aparato; los postes de 3 y 8; que el recinto del 3 es como el del 2; las bocas tapadas de las losas vacías.
- **Inventado**: la forma fina de bombas, válvulas y tomas, los volantes rojos, las juntas del hormigón y dónde está cada mancha de óxido.
- **Suelo**: caminos, firmes y zonas de color situados a ojo sobre la imagen aérea reciente con una cuadrícula de 20 m; caminos, ±2 m; las rodadas, medidas en ella, ±0,5 m. El color está pintado por código: ningún píxel sale de una foto. El reparto fino de hierba, matas, grietas, parches y manchas de la losa es inventado. Los montículos de los depósitos van solo en color, sin relieve.
- **Lo que aclara el simulador**: 1,45 veces en la hierba y 1,55 en el hormigón claro, medido en una captura del 30-12-2026. Las texturas van oscurecidas a propósito.
- Terreno (modelo de 5 m del IGN): de 2 a 13 cm de desnivel bajo cada recinto, así que van a nivel.

## Modelo

| Triángulos por nivel | 0 | 1 | 2 | 3 | Veces |
|---|---|---|---|---|---|
| `LETO_JP_Equipos_4` | 9382 | 2926 | 798 | 266 | 2 |
| `LETO_JP_Equipos_3` | 4850 | 1686 | 526 | 155 | 2 |
| `LETO_JP_Losa` | 3260 | 256 | 16 |  | 4 |
| `LETO_JP_Tapa_Blanca` | 400 | 154 | 63 |  | 17 |
| `LETO_JP_Tapa_Gris` | 400 | 154 | 63 |  | 37 |
| `LETO_JP_Poste` | 164 | 40 |  |  | 22 |
| `LETO_JP_Cuello` | 488 | 140 | 52 |  | 6 |

- `LETO_JP_Campo_1` a `_26`: hierba, mallas proyectadas de 226 x 136 m como mucho, 134 triángulos en total.
- `LETO_JP_Firme_1` a `_18`: caminos, explanadas y rodadas, también proyectadas y por encima de la hierba, 3198 triángulos en total. Llevan el firme y, encima, una tira transparente con el borde roto.
- Texturas propias, dibujadas por código: `LETO_JP_Equipo`, `_Hormigon`, `_Firme` (baldosa de 12 m) de 2048; `_Borde_Malla` de 2048 x 1024; `_Losa` de 4096 x 2048, entera y sin repetir; y el mapa de color de los campos, `LETO_JP_Campo_Detalle_ALBD`, de 4096 (27 cm por píxel). Unos 85 millones de píxeles. La hierba es la común, `LETO_Naves_Hierba`, sin cambiarla.
- La hierba es opaca y tapa la foto del terreno en los tres campos. Llega 2,5 m por debajo de los pavimentos que ya había.
- El mapa de color multiplica a la hierba y al firme.
- Colisión solo en los recintos: murete y filas de aparatos.

Se rehace desde la raíz, con Blender 5.2 (o su módulo de Python) y `shapely`:
`atlas.py .` y `firmes.py .` (texturas, caminos y firmes), `monta.py .` (modelos) y `campo.py .` (hierba y mapa de color), todos en `blender/leto_depositos`; después, `python reference/tools/3d/texturas.py . LETO_JP`.
**Para corregir los colores**: las listas `BASE` y `COL` y el número `CLARO`, arriba en `campo.py`; después, `campo.py . mapa`.

## Estado

- `revisar.py` y `niveles.py`, todo bien. `rayos.py`, sin caras del revés en el nivel cercano; en los intermedios de los recintos, menos de 20 rayos de 86.000, en puntas de tubo.
- `validate.py` da 0 errores en una copia de `LETO.xml` con todo puesto.

**Visto en el simulador el 30-12-2026:** la primera versión del suelo se rechazó por borrosa y amarillenta. Esta es la segunda.

**Sin comprobar:** esta segunda versión no se ha compilado ni visto en el simulador. Falta ver los tonos, si la hierba tapa bien la foto del terreno, cómo apoyan los recintos, la colisión y los FPS antes y después.

**Se ven en la imagen aérea y no están:** dos casetas al norte del puesto 1 y otra junto al camino de ese campo, una junto al puesto 4, otra junto a la explanada de grava del campo grande, la caseta beis del puesto 1, la caja blanca de siete paneles del puesto 2 y las losas pequeñas repartidas cerca de la plataforma.
