# Entrega: depósitos de combustible y campos entre pista y plataforma

30-12-2026. Dos cosas en un mismo trabajo:
- Los ocho puestos de combustible a lo largo de la pista, **en desuso**: recinto con equipos en 1, 2, 3 y 8, y una losa rota y a ras de suelo, sin equipos, en 4 a 7.
- El suelo de los tres campos entre la pista y la plataforma, de la C1 a la C4: hierba, colores, caminos y firmes.

## Integración

Sin integrar: `LETO.xml` no va en la rama. Se escribe con `python reference/tools/depositos.py --write`, que se puede repetir; `--remove` lo quita y deja el archivo como estaba. `--solo puestos` o `--solo suelo` hace solo una parte. No toca nada más.
Añade 86 objetos, 46 mallas de hierba y tierra, 57 de firmes, bordes y losas, 3 polígonos (uno por campo) y ningún `Apron`. Las casetas de ladrillo y beis ya estaban (`par.py`).

## Qué es

Repostaje por tuberías enterradas, de los años 50: depósitos enterrados con su tapa y su respiradero, y un recinto con una bomba y un filtro por depósito. Se deduce por la forma y por los manuales de ese sistema (UFC 3-460-03); no hay documento que lo confirme para Torrejón. Que está en desuso lo dice el autor.

## Medidas

- **Medido** en la imagen aérea reciente y en una foto del puesto 2 hecha desde la plataforma (cámara resuelta con las casetas, 2 píxeles de error): sitio y planta de recintos, losas, tapas, postes y tubos curvos (estos, ±1 m); separación de 4,1 m entre depósitos; alturas de murete, tapas, postes y tubos (±15 cm), por la foto y por la sombra; el depósito tumbado y los tubos bajos del puesto 2.
- **Deducido**: qué es cada aparato; los postes de 3 y 8; que el recinto del 3 es como el del 2. En las losas vacías no se distingue ningún equipo: solo pavimento gris roto y huecos oscuros, así que no llevan nada.
- **Inventado**: la forma fina de bombas, válvulas y tomas, los volantes rojos, las juntas del hormigón y dónde está cada mancha de óxido.
- **Suelo**: caminos y firmes situados a ojo sobre la imagen aérea reciente; ±2 m. El tono de cada celda de 3 m está leído en ella y apuntado con letras (`campo_tonos.txt`), con una paleta de 44 colores. El dibujo está pintado por código: ningún píxel sale de una foto. Las rodadas sueltas y el sendero del campo oeste se siguen a ±2 m. El reparto fino de hierba, matas, grietas, parches y manchas de la losa es inventado. Los montículos de los depósitos van solo en color, sin relieve.
- **Lo que cambia el simulador el color**: medido canal a canal en dos capturas de la tercera versión, una de cerca (puesto 5) y otra desde el aire (`NEUTRO` y `POT`). El mapa se pinta ya compensado, por eso visto suelto parece azulado.
- **Tono de los caminos**: en la imagen aérea el camino viejo y la calle de rodaje son casi iguales. En la tercera versión la calle salía (218, 203, 196) y el camino (118, 112, 90). En la cuarta quedó pasado de blanco (240, 232, 220), así que en la quinta el firme va un 12 % más oscuro; falta verlo.
- **Verde**: de cerca y a media altura casa con la imagen; desde muy arriba la bruma del simulador lo vuelve gris azulado. Solo se ha aclarado un 2-5 %: subirlo más lo estropea de cerca.
- **Corrección de la sexta versión** (`LUZ`): en una captura desde el aire de la quinta, el campo oeste salía verdoso y un 13 % oscuro respecto a lo previsto. Se corrige a medias, porque de cerca el simulador lo enseña más claro.
- **Remates**: abanico corto en la calle de rodaje, chaflanes en la T y losas de las tapas, medidos en el puesto 6 y repetidos en los demás (deducido). El tramo de asfalto nuevo y casi negro del camino que cruza hasta la pista, y la explanada junto al PAR, se ven en la imagen.
- Terreno (modelo de 5 m del IGN): de 2 a 13 cm de desnivel bajo cada recinto, así que van a nivel.

## Modelo

| Triángulos por nivel | 0 | 1 | 2 | 3 | Veces |
|---|---|---|---|---|---|
| `LETO_JP_Equipos_4` | 9382 | 2926 | 798 | 266 | 2 |
| `LETO_JP_Equipos_3` | 4850 | 1686 | 526 | 155 | 2 |
| `LETO_JP_Tapa_Blanca` | 400 | 154 | 63 |  | 17 |
| `LETO_JP_Tapa_Gris` | 400 | 154 | 63 |  | 37 |
| `LETO_JP_Poste` | 164 | 40 |  |  | 22 |
| `LETO_JP_Cuello` | 488 | 140 | 52 |  | 6 |

- **Todo el suelo son mallas proyectadas, una por tipo de suelo.** El tipo va en el atributo `surface` de cada `ProjectedMesh`. Sin él, el simulador tomaba todo por asfalto y no ponía hierba (visto por el autor el 30-12-2026):

| Mallas | `surface` | Qué son |
|---|---|---|
| `LETO_JP_Campo_*` | `GRASS` | hierba |
| `LETO_JP_Tierra_*` | `DIRT` | rodadas, sendas, calvas, suelo pisado entre casetas y junto a las arquetas |
| `LETO_JP_Firme_*` | `ASPHALT`, `CONCRETE`, `GRAVEL` | caminos; losas y explanadas de hormigón; la "pera" y el camino ancho de grava |
| (dentro de `Firme`) | `DIRT` | bordes rotos y rodadas, por encima de lo demás |

- **Bandas estriadas en los caminos** (vistas en la tercera versión): el relieve fino del terreno de MSFS 2024 deforma las mallas proyectadas que no son asfalto ni hormigón. Se quita con un `Polygon` por campo con `ExcludeSecondaryHeightmap`, que es el arreglo que da Asobo. No aplana ni quita nada más.
- La hierba está recortada debajo de los firmes, de la tierra y **de las soleras** del PAR, las casetas y los recintos (`soleras()` en `campo_datos.py`), con `CONCRETE` debajo. En la cuarta versión salía césped a través de la losa del PAR.
- Triángulos en total: 6569 en hierba y tierra, 8984 en firmes. Mallas de 226 x 148 m como mucho.
- Las rodadas llevan huellas hundidas, reborde y piedras en el mapa de normales. Es relieve de luz con algo de sombra pintada: una malla proyectada no tiene volumen.
- Texturas propias, dibujadas por código: `LETO_JP_Equipo`, `_Hormigon`, `_Firme` (baldosa de 12 m) de 2048; `_Asfalto`, el de la calzada nueva y oscura (baldosa de 4 m), de 1024, con malla propia para que el borde salga limpio; `_Borde_Malla` de 2048 x 1024; `_Losa_Malla` de 4096 x 2048, entera y con el borde transparente; y el mapa de color de los campos, `LETO_JP_Campo_Detalle_ALBD`, de 4096 (27 cm por píxel). Unos 88 millones de píxeles. La hierba es la común, `LETO_Naves_Hierba`, sin cambiarla.
- La hierba es opaca y tapa la foto del terreno en los tres campos. Llega 2,5 m por debajo de los pavimentos que ya había.
- El mapa de color multiplica a la hierba y al firme.
- Colisión solo en los recintos: murete y filas de aparatos.

Se rehace desde la raíz, con Blender 5.2 (o su módulo de Python) y `shapely`:
`atlas.py .` y `firmes.py .` (texturas, caminos y firmes), `monta.py .` (modelos) y `campo.py .` (hierba, tierra y mapa de color), todos en `blender/leto_depositos`; después, `python reference/tools/3d/texturas.py . LETO_JP`.
**Para corregir los colores**: las tablas `PALETA`, `LUZ`, `COL` y `FIRME`, arriba en `campo.py`, y las letras de `campo_tonos.txt`; después, `campo.py . mapa`.

## Estado

- `revisar.py` y `niveles.py`, todo bien. `rayos.py`, sin caras del revés en el nivel cercano; en los intermedios de los recintos, menos de 20 rayos de 86.000, en puntas de tubo.
- `validate.py` da 0 errores en una copia de `LETO.xml` con todo puesto.

**Visto en el simulador el 30-12-2026:** la primera versión del suelo se rechazó por borrosa y amarillenta. La segunda gustó más, pero salió oscura, con caminos que no acababan, tapones inventados en las losas vacías y todo clasificado como asfalto. La tercera arregló eso y ya saca hierba, pero no seguía las zonas de color, los caminos salían oscuros y no llegaban bien a los objetos, y había bandas estriadas. La cuarta acertó con las zonas y en sus capturas ya no se ven las bandas; salió césped en la losa del PAR, el camino oscuro pixelado y los demás pasados de blanco. De la quinta, el autor pidió hacer bien los caminos del campo oeste. Esta es la sexta: caminos de ese campo con sus dos huellas, ramal, sendero y rodadas sueltas, y los tonos de los tres campos leídos de nuevo.

**Sin comprobar:** esta sexta versión no se ha compilado ni visto en el simulador. Falta ver que no salga césped en las losas, si `DIRT` y `GRAVEL` cambian el rodaje, los tonos nuevos, la colisión y los FPS antes y después, sobre todo con la hierba.

**Se ven en la imagen aérea y no están:** dos casetas al norte del puesto 1 y otra al final del ramal de tierra de ese campo, una junto al puesto 4, otra junto a la explanada de grava del campo grande, la caseta beis del puesto 1, la caja blanca de siete paneles del puesto 2 y las losas pequeñas repartidas cerca de la plataforma.
