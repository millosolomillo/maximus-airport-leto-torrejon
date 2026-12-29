# Entrega: zona de naves junto a los refugios de los cazas  — parcela del museo del Ala 12 (así la llama el modelador; los modelos conservan el nombre LETO_Naves_*)

29-12-2026. 76 modelos (`LETO_Naves_*`): hangares, naves, oficinas, paneles solares, aparcamientos cubiertos, tubería, bordillos, jardín de los aviones, farolas, vallas, césped y árboles. Aparte, el suelo pintado: 635 dibujos en `LETO.xml`, y 118 vehículos del juego base.

**Compila sin errores y está visto en el simulador (29-12-2026), de día, al anochecer y de noche**, montado con las ramas de Marco y de Diego. Corregido en esas visitas: césped que no se dibujaba, hojas claras, farolas flojas, matas sobre el asfalto y faros de los coches encendidos de noche.

## Carretera y campo del oeste (añadidos el 29-12-2026)

- **Carretera:** rodea la zona por el oeste, el sur y el este. Arcenes de hierba a los lados, cortados en los cruces, para que los árboles que inventa el simulador no queden encima.
- **22 farolas en la carretera:** 18 en el tramo sur y 4 en el este, medidas por su sombra en la imagen aérea (±1 m). Es la misma `Farola` de las calles, un 20 % más grande: unos 10 m, deducidos de la sombra. En el tramo oeste no se ve ninguna, y no se ha puesto.
- **Campo:** 157 árboles y setos del láser del IGN, de hoja caduca según la foto aérea; la especie exacta, inventada. Las zanjas, el sendero y las losas de edificios que ya no existen, medidos en la imagen (±1 m). Las zanjas van pintadas, sin profundidad. La hierba alta, inventada.
- **Bandera de España** (`Mastil_Bandera`) en el mástil junto a la escultura y la cruz: 2,1 x 1,4 m, con el escudo a dos quintos del alto y su eje a un tercio del largo, legible por las dos caras. El mástil sale en las fotos; la bandera, su tamaño y que ondee son inventados, a petición del modelador. El escudo está dibujado desde cero con `4b_bandera.py`. Textura propia `LETO_Naves_Bandera` de 1024 px; triángulos por nivel: 122, 68, 24 y 10.
- La carretera y el campo reutilizan modelos y texturas que ya están en el paquete. Solo la bandera añade una textura.
- Compilado y visto en el simulador el 29-12-2026.

## De qué depende

Ya no usa nada del SAER de Diego: la hierba, las matas y sus texturas son propias. Solo hacen falta el grupo `modules` de `PackageDefinitions` (coches), que trae la rama `3d-modeling`, y las texturas `LETO_VOR_Malla_*` del VOR (vallas).

## Cómo integrarlo

**Ya integrado en `msfs2024`**: `python reference/tools/objetos_3d.py --write` lo vuelve a colocar todo. Lo que sigue queda como referencia.  Hace falta el grupo `modelLib` en `PackageDefinitions`, el mismo de `nota-torres-postes-luz.md`; solo puede haber uno. Después:

```
python reference/tools/naves.py --write
python reference/tools/naves_suelo.py --write
python reference/tools/naves_verde.py --write
python reference/tools/validate.py
```

Para `reference/README.md`:

| Script | Qué hace |
|---|---|
| `tools/naves.py` | Coloca la zona de naves junto a los refugios de los cazas (`--write`; se puede repetir). |
| `tools/naves_suelo.py` | Pinta el suelo de esa zona a partir de `naves_suelo.txt`, que va al lado (`--write`; `--remove` lo quita entero). |
| `tools/naves_verde.py` | Pone el césped, los árboles y los setos a partir de `naves_verde.txt` (`--write`; `--remove`). |
| `tools/naves_personas.py` | Pone tres operarios del juego base en las puertas de los dos hangares que dan a la plataforma (`--write`; `--remove`). |
| `tools/naves_coches.py`, `.cpp`, `.txt` | Compila `PackageSources/Modules/leto-naves-coches.wasm`, que pone los vehículos aparcados de día y los quita de noche. No toca `LETO.xml`. |

## Para Marco: edificios del simulador

Sin contar los bordillos, solo 25 de los 80 objetos caen enteros en una zona `cleared` de `no_trees.json` ("hangars and tower"). En el resto pueden salir edificios de MSFS encima. Este rectángulo los cubre todos:

```
40.490925, -3.437991
40.496800, -3.430772
40.498354, -3.432936
40.492478, -3.440155
```

Esas zonas quitan también los árboles del simulador, y aquí hay muchos árboles reales entre las naves.

## Modelos

El nombre de cada uno lleva delante `LETO_Naves_`. Los nombres son solo para distinguirlos: **no se sabe para qué sirve cada edificio**.

| Modelo | Qué es | Objetos | Triángulos por nivel | `minSize` |
|---|---|---|---|---|
| `Nave` | Nave de chapa | 4 | 2494 / 1286 / 188 / 132 | 70 / 30 / 10 / 0 |
| `Nave_Chapa` | La misma, con una franja de chapa rosada | 1 | 2502 / 1294 / 196 / 140 | 70 / 30 / 10 / 0 |
| `Nave_Clara` | La misma, de tejado claro con lucernarios | 1 | 2452 / 1262 / 216 / 132 | 70 / 30 / 10 / 0 |
| `Nave_Parches` | La misma, con remiendos rojizos | 1 | 2518 / 1310 / 212 / 156 | 70 / 30 / 10 / 0 |
| `Nave_Triple` | Tres naves pegadas | 1 | 3382 / 1946 / 344 / 224 | 80 / 35 / 12 / 0 |
| `Nave_Doble` | Dos naves pegadas | 1 | 2932 / 1610 / 260 / 172 | 80 / 35 / 12 / 0 |
| `Hangar_A` | Hangar grande, el del anejo de cubierta plana | 1 | 4412 / 3096 / 838 / 390 | 90 / 40 / 14 / 0 |
| `Hangar_B` | Hangar grande, el del anejo azul | 1 | 3628 / 2624 / 744 / 388 | 90 / 40 / 14 / 0 |
| `Hangar_Medio` | Hangar mediano con naves laterales | 2 | 2086 / 1464 / 368 / 182 | 80 / 35 / 12 / 0 |
| `Blanca` | Nave alta de dos plantas | 1 | 1742 / 1000 / 164 / 118 | 60 / 25 / 8 / 0 |
| `Patio` | Dos naves dentro de una tapia | 1 | 1776 / 1464 / 320 / 228 | 70 / 30 / 10 / 0 |
| `Taller` | Taller con portones | 1 | 2140 / 1440 / 358 / 242 | 70 / 30 / 10 / 0 |
| `Bloque` | Oficinas de dos plantas | 1 | 4088 / 2064 / 544 / 392 | 80 / 35 / 12 / 0 |
| `Comedor` | Edificio bajo de varios cuerpos | 1 | 4416 / 2660 / 720 / 508 | 80 / 35 / 12 / 0 |
| `Recinto` | Tres edificios con tapia junto a la carretera | 1 | 4284 / 2602 / 588 / 410 | 80 / 35 / 12 / 0 |
| `Mando` | Edificio en U con patio | 1 | 4950 / 3178 / 932 / 638 | 80 / 35 / 12 / 0 |
| `Oficina` | Oficina baja | 1 | 1850 / 1086 / 356 / 240 | 60 / 25 / 8 / 0 |
| `Garaje` | Cocheras con tapia | 1 | 2242 / 1626 / 572 / 390 | 70 / 30 / 10 / 0 |
| `Banco` | Nave con tubo de hormigón detrás | 1 | 2852 / 1664 / 406 / 316 | 80 / 35 / 12 / 0 |
| `Paneles` | Campo de paneles solares | 1 | 3600 / 2256 / 876 / 156 | 70 / 30 / 10 / 0 |
| `Enlace` | Pasillo entre dos naves | 1 | 266 / 182 / 48 / 28 | 50 / 20 / 6 / 0 |
| `Roja` | Caseta de tejado rojizo | 1 | 372 / 312 / 104 / 60 | 50 / 20 / 6 / 0 |
| `Almacen` | Caseta blanca alargada | 1 | 630 / 362 / 108 / 58 | 50 / 20 / 6 / 0 |
| `Deposito` | Construcción baja de cubierta plana | 1 | 1066 / 562 / 214 / 122 | 50 / 20 / 6 / 0 |
| `Trastero` | Caseta entre dos naves | 1 | 192 / 156 / 100 / 52 | 40 / 16 / 5 / 0 |
| `Modulo` | Módulo prefabricado | 5 | 182 / 158 / 94 / 38 | 40 / 16 / 5 / 0 |
| `Tuberia_Media` | Tubería, medio tramo | 1 | 456 / 180 / 104 / 16 | 40 / 15 / 4 / 0 |
| `Tuberia_Remate` | Tubería, final que entra en el suelo | 6 | 392 / 160 / 80 | 25 / 8 / 0 |
| `Tuberia` | Tubería, tramo recto | 10 | 716 / 240 / 134 / 16 | 40 / 15 / 4 / 0 |
| `Tuberia_Lira` | Tubería, tramo con lira | 10 | 1772 / 680 / 410 / 164 | 40 / 15 / 4 / 0 |
| `Marquesina` | Aparcamiento cubierto | 16 | 210 / 174 / 96 / 12 | 40 / 14 / 4 / 0 |
| `Marquesina_Azul` | Aparcamiento cubierto azul | 1 | 210 / 174 / 96 / 12 | 40 / 14 / 4 / 0 |
| `Control` | Caseta de entrada con cubierta | 1 | 216 / 168 / 98 | 50 / 18 / 0 |
| `Caseta` | Caseta pequeña | 1 | 438 / 282 / 120 / 70 | 50 / 20 / 6 / 0 |
| `Bordillo_1` a `Bordillo_6` | Bordillos de la calle central y los aparcamientos | 6 | 3360 / 2220 / 596 entre todos | 120 / 60 / 25 |

Los edificios, la tubería, el jardín, las farolas y las vallas suman 121.000 triángulos si todo se viera en el nivel más alto, 66.000 en el segundo, 22.000 en el tercero y 12.000 en el cuarto. Las plantas van aparte y se dibujan por instancias.

Todos comparten un solo juego de texturas: `Fachada` a 4096, `Cubierta` a 2048 y `Luz_LED` a 512. Los tejados de colores usan la misma textura con un tinte en el material. Son dibujos propios hechos con fórmulas; ninguna foto ni imagen aérea está en los archivos.

## Jardín, farolas, vallas y plantas (añadido el 29-12-2026)

| Modelo | Qué es | Puestos | Triángulos por nivel | `minSize` |
|---|---|---|---|---|
| `Jardin` | 14 mojones con cadena, escultura, cruz, flores y caja roja | 1 | 2208 / 942 / 325 / 215 | 60 / 22 / 8 / 1.2 |
| `Mastil` | Mástil blanco de 9 m | 2 | 66 / 40 / 8 / 6 | 35 / 12 / 4 / .8 |
| `Poste_Red` | Poste eléctrico de 11,5 m, sin cables | 1 | 108 / 64 / 56 / 24 | 40 / 15 / 5 / 1 |
| `Farola` | Farola de brazo curvo de 8,2 m, con luz | 18 | 198 / 96 / 38 / 26 | 35 / 14 / 5 / 1 |
| `Barrera` | Barrera de la entrada | 2 | 116 / 108 / 76 | 20 / 8 / 1.5 |
| `Valla_1` a `Valla_16` | Valla de malla de 2 m, 472 m en total | 16 | 6528 / 2808 / 920 entre todas | 50 / 18 / 3 |
| `Cesped_1` a `Cesped_8` | Césped proyectado sobre el terreno, 149.000 m² en ocho trozos. El simulador lo dibuja debajo de todos los pavimentos | 1 | 19 a 289 | 0 |
| `Cesped_9` a `Cesped_11` | Lo mismo en doce parterres pequeños que tienen pavimento debajo, 4.400 m². Con `drawOrder="APRON"`, se dibuja encima | 1 | 49 a 181 | 0 |
| `Boj` | Seto redondo | 16 | 360 / 160 / 64 | 14 / 5 / 1,2 |

Mata de hierba propia (`Pasto`, 256 / 112 / 40 triángulos): 1.145. Del juego base: 632 árboles y 94 matas (`reference/catalogo-plantas.md`). Ninguna mata sale del césped: se comprueba con su anchura. La mitad de lo pequeño solo sale con el detalle de escenario alto (`DENSE`).

- **Visto en fotos de 2026 hechas desde el suelo** (solo miradas): portones de los hangares en los extremos, cara a los aviones; cajones de ladrillo en las esquinas; techo curvo del `Hangar_A`; `Bloque` de ladrillo con franja de hormigón; todo lo del jardín.
- **Medido**: sitio y altura de los árboles, láser del IGN; pino, cipreses y poste del jardín, imagen aérea.
- **Deducido**: tamaños del jardín con el F-86 como regla, unos 0,3 m de margen; trazado de las vallas.
- **Deducido**: qué árboles son perennes y cuáles caducos, foto aérea de invierno (por color en las calles interiores, a mano en la primera línea). 40 árboles del láser se han quitado: en la foto actual ya no están. Altura de los puestos a mano, por su sombra o por el láser. Modelo de cada árbol: el que más se acerca a su alto (láser) y su copa.
- **Inventado**: especie exacta de cada árbol, matas y hierba, farolas de las calles (las cuatro del jardín salen de las fotos), barrera, número de mojones, facciones de la escultura, modelo y sentido de cada vehículo.
- **Vehículos**: 125 de los 176 vistos en la imagen de 2026 (todos los grandes y dos de cada tres coches, por los FPS). Son del juego base, llamados por su título. De noche encienden faros y pilotos y no hay atributo, variable ni evento que los apague (probado en el simulador), así que no van en `LETO.xml`: los pone el módulo `PackageSources/Modules/leto-naves-coches.wasm`, que los retira cuando el sol baja de 0,5° y los devuelve al amanecer cuando pasa de 1°. Solo existen con el avión a menos de 2,5 km. Sitios en `reference/tools/naves_coches.txt`, programa en `naves_coches.cpp`; `naves_coches.py` lo compila. **Necesita el grupo `modules` de `PackageDefinitions`, que trae la rama `3d-modeling`.** Posición y color, vistos; modelo y sentido, inventados. `CarParking` no compila en esta versión del SDK.
- FPS medidos en la versión final (29-12-2026, mediodía): 56 a 57 junto a los cazas y en las calles, 70 desde el aire. Sin coches: 58 a 61 y 72.
- **Árboles y matas:** 632 árboles (`<Tree>`) y 94 matas, todos del juego base, con 18 modelos distintos para que no se repitan. Medidas, códigos y cómo ponerlos en otras parcelas: `reference/catalogo-plantas.md`. Si es perenne o de hoja caduca se ha decidido con la foto aérea de invierno; en la primera línea, copa a copa. Cambian con la estación: en diciembre, los de hoja caduca salen pelados. Tienen colisión en el tronco. La altitud va en metros y tiene que ser la del terreno: con 0 no salen. Compilado y visto en el simulador el 29-12-2026: diciembre, finales de junio y noche. FPS en seis vistas de la plataforma: 56 a 60, como antes (entre 1,3 menos y 1,4 más). El cedro, el abeto y el olivo que hace de encina son deducidos: la foto solo dice que son perennes y su forma. Nuestros solo quedan los 16 setos redondos: el juego no trae setos recortados. Ya no hacen falta `LETO_Naves_Pino`, `_Cipres` ni `_Ciruelo`: apartados.
- **Hierba para todo el año:** la misma en todas las estaciones, campo ocre con manchas verdosas, a medio camino entre la imagen de verano de Marco y la de invierno de Google (las dos solo miradas). Textura propia `LETO_Naves_Hierba` de 6 m y encima un mapa de manchas de 288 m (`LETO_Naves_Hierba_Detalle`), hechas con fórmulas en `49_hierba.py`. El sitio de cada mancha es inventado.
- **Zonas con riego, más verdes** (`LETO_Naves_Riego`): el jardín de los aviones, las dos isletas y los parterres del bloque. Que tengan riego es inventado.
- **Matas de hierba:** al pie de los árboles, donde no llega la segadora, y algo bajo la copa; muy pocas sueltas. Así se ve en fotos de la Casa de Campo de Madrid (Wikimedia Commons, solo miradas). No hay fotos de los troncos de esta parcela: el sitio de cada mata es inventado.
- **Focos de suelo** (`Proyector`, 124 / 44 / 14 triángulos): seis, para los aviones expuestos. Inventados, a petición del modelador: en las fotos no se ven. FPS con todo esto: 56,7 a 61,6 en cinco medidas, de día y de noche, como antes.
- **Operarios:** figuras del juego base; el sitio es inventado.
- En el campo del oeste no se ponen árboles: ya se ven los del simulador.

## Suelo pintado (`naves_suelo.py`)

- 635 `Apron` y unos 27.000 vértices, con los dos materiales que ya usa el autor: calles, explanadas, aparcamientos, tierra, grava, juntas, losas de otro tono, rodadas, manchas, grietas, parches y pintura.
- Prioridades de -82 a -60, por debajo de las del autor (la más baja, -50): donde se cruzan se ve lo suyo. Índices de grupo desde el 30001. Etiqueta «Suelo naves».
- `LETO.xml` pasa de 20,3 a unos 22,5 MB.
- **Medido** en la imagen de 2026, con 1 m de margen: contorno del pavimento, plazas, pasos de peatones y rayas.
- **Deducido**: el tono de cada material, corregido con los factores que el autor midió en sus capturas.
- **Inventado**: la posición de cada junta, mancha, rodada, grieta y parche, y el tamaño de las losas (unos 5 m).
- **Bordillos**: donde se ven en la imagen (unos 1.600 m); en el borde con la plataforma no hay. Inventada la sección, de 15 x 12 cm. Siguen una superficie suave ajustada al terreno del IGN, que viene redondeado al metro: hay que ver en el simulador si asoman o se hunden. Bajan 40 cm bajo tierra.
- **Borde con la plataforma sin bordillo** (unos 1.900 m): en las fotos de 2026 el césped llega a ras del hormigón junto a los cazas, con el borde gastado, y en la imagen aérea los demás parterres tienen el borde irregular. Se pone una franja de tierra gastada de 0,25 a 1 m por el lado del césped y 230 matas pequeñas. Ancho y posición de las matas, inventados. No pisa nada del autor.
- Donde hay malla de césped, el `Apron` de tierra lleva opacidad 1 de 255: no se ve y solo quita los árboles inventados (con `drawSurface` en `FALSE` no los quitaba). Pintado, tapaba el césped. Índices de grupo del césped: 32001 a 32011.

## De dónde sale cada dato

**Medido**
- Planta y posición: imagen aérea de 2026 (Google, solo mirada), que coincide con OpenStreetMap. Respecto al láser del IGN hay una diferencia media de 1,5 m, así que ese es el margen.
- Alturas de aleros y cumbreras: láser del IGN (CC BY 4.0), que da metros enteros; en casi todos la diferencia no pasa de 0,35 m. Los que más se apartan: `Caseta`, 0,7 m por debajo del láser; `Roja`, 0,65 m por encima, y `Patio` y `Banco`, 0,4 m por encima.
- Color de los tejados, remiendos, lucernarios, paneles solares y posición de las liras de la tubería que se ven: imagen aérea.

**Deducido**
- Altura de `Blanca` (9 m): por su sombra; el láser no ve nada ahí.
- Altura de `Deposito` (3,2 m) y de los módulos (2,7 m): por su aspecto y su sombra; el láser tampoco los ve, quizá porque son posteriores.
- Liras de la tubería en los tramos tapados en la imagen: siguen la misma separación, cada 66,8 m.
- Celosía de 6,9 a 8 m de altura delante de `Banco`: sale en el láser; su forma es inventada.

**Inventado**
- **Las fachadas, salvo las que se ven en las fotos** (hangares por los extremos y `Bloque` por el lado de los aviones): puertas, ventanas, portones, material y color de las paredes, bajantes, aparatos de aire, armarios, bolardos y lámparas.
- Qué ventanas y lámparas se encienden de noche.
- Altura y aspecto de las tapias, soportes de los paneles y de la tubería, y desgaste.

## Colisión

Cajas y paredes sencillas en todos los edificios, tapias y tubería. Los edificios están cerrados: no se puede entrar.

## Comprobado

- `revisar.py`: todos los modelos, "todo bien", en una copia con la parte de Diego.
- `validate.py`: 0 errores en una copia limpia con el `LETO.xml` del 29-12-2026, también junto con el suelo, los aviones y el VOR. Repetir el script da el mismo resultado y no cambia nada más.
- Ningún edificio a menos de 47 m del borde de una calle de rodaje (el bordillo más cercano, a 31,5 m), ni a menos de 25 m de un puesto.
- Comparado en Blender con el búnker QRA, con la misma luz.

## Qué falta

- No se han probado la colisión ni los cambios de nivel de los objetos nuevos. Los FPS son de un solo equipo.
- Ver cómo apoya. Los edificios son llanos y el terreno del IGN tiene pendientes de hasta un 1 %: entre 30 y 60 cm de punta a punta en los más largos. Los cimientos bajan 1 m para taparlo, pero en la parte alta el suelo puede comerse la acera, que solo levanta 8 cm.
- Ver si los tramos de tubería casan. Llevan dentro una pendiente del 0,54 %, la media del terreno del IGN; si el del simulador es distinto, habrá algún escalón. Las bridas de las puntas tapan unos 6 cm.
- Los cables del poste eléctrico: se ven en las fotos, pero no a dónde van.
- `Almacen` queda un poco fuera del contorno pedido. Se ha incluido porque pertenece al conjunto; se quita borrando su línea en `naves.py`.
- `Banco` ya no se coloca: en su sitio está el hangar de pruebas 1 de `motores.py` (`nota-motores.md`).

## Pendiente de retocar

Fallos conocidos de esta versión, ya compilada y vista en el simulador el 29-12-2026. Irán en otra subida:
- En los jardines verdes que tienen pavimento debajo se transparentan las juntas de las losas.
- Una esquina de césped se queda sin hierba.
- Un tramo de bordillo de la calle 617 no sigue un bache del terreno.
