# Reference data / Datos de referencia — LETO

Official data used to validate the scenery. / Datos oficiales usados para validar el escenario.

## Sources / Fuentes
- **ENAIRE INSIGNIA (AIRAC)** — `servais.enaire.es/insigniads/rest/services/INSIGNIA_SRV/Aero_SRV_AIRAC_data_V3/FeatureServer`.
  Downloaded with `tools/fetch_enaire.py` into `enaire/` (GeoJSON, WGS84). Source: ENAIRE.
- **AIP España, AD 2-LETO** (AMDT 404/26, 19-MAR-26) and **AD 2-LETO ADC** (AIRAC AMDT 04/23) — <https://aip.enaire.es/AIP/#LETO>.
  The PDFs are not stored here; key values are summarised below.
- **Satellite imagery** for visual checks: Esri World Imagery tiles, only cached locally in `.cache/` (not committed).
  Not redistributable: reference only, never in the package.
- **Ortofoto 2025** (`spacm_vuelo2025_25cm`, 25 cm, true ortho) and **Ortofoto 2009** (`spacm_vuelo2009_50cm`, 50 cm) —
  © Comunidad de Madrid / Sistema Cartográfico Nacional, CC BY 4.0: credit them in the package. MSFS shows a blurred box
  of Bing imagery around LETO (7×6 tiles at level 15); the ground photo fills it with 2025, and with 2009 where 2025 is
  censored (base, golf course, radio station). 2009 is the only open imagery found that is sharp there: PNOA and regional
  flights of 2011-2025 are blurred, SPOT 2018 and Pléiades 2016 have no open licence.
  It is the second package of the project (`maximus-leto-foto2009`). Its tiles are not in git: generate them once with
  `python reference/tools/aerial.py build PackageSources/CGL/aerial_tiles` (needs `pillow`) before building.

## Tools / Herramientas
Requires Python 3 + `matplotlib` + `pillow` (`pip install matplotlib pillow`).

| Script | Purpose |
|---|---|
| `tools/fetch_enaire.py` | Re-download the ENAIRE layers for LETO. |
| `tools/validate.py` | Check `LETO.xml` against ENAIRE/AIP + taxi network sanity checks. |
| `tools/twy_lights.py` | Write the blue taxiway edge lights of `LETO.xml` along the edge of the pavement drawn in the scenery (`--write`). |
| `tools/taxiways.py` | Add the missing taxiway shoulders and taxi paths, and make the drawn paths transparent (`--write`, once; then run `twy_lights.py --write`). |
| `tools/twy_edge_lines.py` | Paint the yellow taxiway edge lines of `twy_edge_lines.json`, measured on aerial imagery (`--write`; it can be run again). |
| `tools/saer.py` | Paint the SAER apron (PE9): lighter concrete, stands, taxi and road lines, yellow plates (`--write`; it can be run again). |
| `tools/claex.py` | Paint the yellow taxi lines in use and the plates of the CLAEX apron, PE7, and add its two parkings (`--write`; it can be run again, after `saer_parkings.py`). |
| `tools/runway.py` + `runway_marks.json` | Hand-painted marks of runway 04-22 (thresholds, numbers, 04D, centreline, touchdown zone, aiming points, arresting cables, erased marks); switches off those of the simulator and removes the blast pads. Run it last. |
| `tools/runway_wear.py` | Wear of the runway, drawn by `runway.py`: concrete at the 04 end, shoulders, darker stretches, rubber and joints, as see-through aprons, and the hard surface of the old runway. |
| `tools/runway_aids.py` | Lights of the runway and approaches, and the ILS of runway 22 (ITJA), with the numbers of the AIP (`--write`; it can be run again). |
| `tools/c9_centre.py` | Move the centre line of C9 onto the painted one, from the SAER apron to its last bend (`--write`; it can be run again). |
| `tools/hold_lines.py` | Holding position lines of C8 and C3 on a black ground, like the ones at both runway ends, and the white stop bar of C5 (`--write`; it can be run again). |
| `tools/saer_ground.py` | Fill the trench of the simulator's ground across the SAER apron with two narrow terrain `Rectangle`s (`--write`; it can be run again). |
| `tools/saer_parkings.py` | Make those stands real parkings (N_PARKING 1-11) joined to C9 (`--write`; it can be run again, after `saer.py`). |
| `no_trees.json`, `tools/no_trees.py` | Areas where the simulator must not grow its own trees, and the script that adds them as polygons (`--write`). |
| `tools/windsocks.py` | Places the three windsocks of `enaire/wdi.geojson` (`--write`). |
| `distance_signs.json`, `tools/distance_signs.py` | Runway distance remaining signs: positions, numbers and where they face, and the script that adds them (`--write`). |
| `taxi_signs.json`, `tools/taxi_signs.py` | Signs beside the holding positions: places, facing and text, and the script that adds them (`--write`). |
| `tools/aerial.py` | Build the MSFS aerial-image tiles of the ground photo (2025 + 2009 orthophotos). |
| `tools/overlay.py` | Draw `LETO.xml` + ENAIRE data over satellite imagery (`--preset full|thr04|thr22|south|mid|north`). |

## AIP summary / Resumen del AIP (AMDT 404/26)
| Item | Value |
|---|---|
| ARP | 40°29'48.2891"N 003°26'45.1569"W — ELEV 617.67 m (2026 ft) |
| Magnetic variation | 0° (2020), annual change 8.1' E |
| RWY 04 | THR 40°29'05.18"N 003°27'38.52"W, 599.5 m — 043.40° GEO / 044° MAG — 3658 × 60 m |
| RWY 04D (military only) | THR 40°29'26.99"N 003°27'11.51"W, 602 m — 2752 m — simple ALS 420 m, PAPI MEHT 13.91 m |
| RWY 22 | THR 40°30'31.39"N 003°25'51.77"W, 617.7 m — 223.40° GEO / 224° MAG — TDZ 610.3 m |
| SWY | RWY 04: 85 × 60 m (NE end) · RWY 22: 595 × 60 m (SW end) |
| VFR circuit | East of the runway → RWY 04 right-hand, RWY 22 left-hand |
| ALS 04 / 22 | Precision CAT I 900 m, threshold identification lights; THR 22 green with wing bar |
| PAPI | 3° — 04: MEHT 17.97 m (369 m from THR) · 22: MEHT 16.25 m (465 m from THR) |
| RWY lights | CL 30 m spacing (last 900 m colour-coded) · edge 50 m (last 600 m yellow) |
| TWY lights | Edge only |
| TWY widths | C1 37 m · C2, C3, C5, C6 22 m · C4 24 m · C7, C8, C61, C62, C63 23 m · C9 15 m · C81 18 m |
| Aprons | PE 1 … PE 9 (concrete) |
| Helicopter area | 40°30'02.550"N 003°27'02.600"W, 610 m, 24.5 × 24.5 m (Guardia Civil, APN PE 9) |
| ABN | 40°29'21"N 003°26'08"W, alternating flashing white/green (IMC only) |
| Navaids | ILS ITJA 109.50 RWY 22, TACAN TJZ CH72X, DVOR/DME VTZ 115.10 |

## Pendiente / To do
- **Para que sea volable** (lo siguiente, por decisión del autor). Revisado en el archivo: los 70 puestos están conectados con la pista, no se llega a ella desde ninguno sin pasar por un punto de espera, todas las calles publicadas tienen nombre (los tramos sin nombre son de plataforma y del ramal corto junto a la C5) y torre (122,1) y rodadura (118,3) del simulador coinciden con el AIP. Queda:
  - Líneas de espera: C8 (entrada a INTA y CLAEX) y C3 sobre fondo negro (`hold_lines.py`), medidas en imagen reciente y hechas como las del autor en la 04 y la 22. El simulador dibuja la línea 0,86 m más corta por cada punta, así que se alarga eso para que cubra todo el negro; van de línea de borde a línea de borde (vistas bien en el simulador). C9: vuelve a los 89 m del eje de la pista, donde la tenía el autor; se movió a 127 m por el punto de ENAIRE, pero la pintura está donde él la puso (visto en dos imágenes).
  - **Barras de parada**: el AIP las nombra sin decir dónde (AD 2.9) y ENAIRE las marca (`STOPBAR`) en C4, C5, C7, C9, C62, C3 (a 224 m del eje) y C63 (a 166 m). Pintada solo se ve la de C5, clara (según el autor, seguramente amarillo desgastado), con unas marcas claras cada 3 m, más o menos, que cuadran con las luces rojas que pide el RD 862/2009 (5.3.19.6). En C7, C62, C63 y C3 no se ve nada en Google Maps, ni en la imagen de Esri, ni en 2009. La de la C5 va pintada de blanco, como se ve en Google Maps, por decisión del autor (`hold_lines.py`; vista bien en el simulador). Luces rojas: sin poner, a decidir por el autor (en el simulador estarían siempre encendidas; en la realidad las apaga la torre para dar paso).
  - Los puntos de C62, C3 y C63 no se añaden a la red de rodaje: no hacen falta para proteger la pista.
  - **Letreros de las esperas** (`taxi_signs.json`, `taxi_signs.py`; sin ver en el simulador): los 11 que se ven en la imagen de Esri como cajas de 3,5-4 m junto a las esperas de C1, C2, C3 (solo al sur), C8, C9 y C63. El AIP (AD 2.9) dice que los hay en los cruces de calle y pista y en los puntos de espera. **El texto es una deducción** del RD 862/2009 (5.4.2.14 y 5.4.3.21), no se lee desde arriba. Casi todas las cajas tienen dos caras; solo se pone la que mira a quien se acerca a la pista. Tamaño `SIZE3`, a ojo.
  - En C5, C7 y C62 no hay letreros verticales sino **pintados en el suelo**, de unos 11 x 4 m, sin poner: C5 (641, -178), cruce de C7 y C62 (1519, -159) y al sureste de él (1553, -192), en metros desde el centro de la pista. No se lee lo que ponen. En C4 no se ve ninguno de los dos.
  - `RunwayStart` lleva la altura del aeropuerto en los dos extremos (617,7 m), también en la 04, que está a 599,5 m. El ejemplo `AirportKALO` hace lo mismo con la suya, así que se deja; comprobar al empezar un vuelo en la 04.
  - No hay carteles de calle de rodaje ni punto de inicio en los dos helipuertos.
- **Aprons al norte de la pista (INTA y SAER)**: hechos según imagen reciente (C81, su ramal, puesto oeste, PE7, C8 y PE9); vistos en el simulador. Queda:
  - Línea central de la C9: estaba 1,7 m a un lado en toda la recta (una sola recta de 563 m); ahora va sobre la pintada, medida en imagen, y entra entre las dos placas del SAER. El autor da el SAER por terminado.
  - Repetir `saer_parkings.py` renumera sus puestos y deja huecos en los índices (los de `claex.py` van detrás): `validate.py` lo avisa. Para cambios pequeños, tocar solo esos nodos.
  - Bache en la plataforma del SAER: es una zanja del relieve del simulador, medida rodando en MSFS 2024, a 64-75 m del borde sur, de unos 10 m de ancho y 30 cm de hondo, a los dos lados del centro. No se ha encontrado nada nuestro que la cause. Se tapa con dos `Rectangle` de terreno estrechos, a la altura media del suelo de cada lado (12 cm como mucho de diferencia en las pasadas medidas); la C9, su entrada y el resto quedan como los trae el simulador (el autor lo prefiere así: una rampa para toda la plataforma dejaba un desnivel en la entrada). Ojo con las alturas: sin `forceElevation` el suelo no sale a la altura escrita (medido en el mismo punto: 608,005 m dieron 606,665 m, y 609,345 m dieron 607,52 m, o sea 0,64 m de suelo por cada metro); `saer_ground.py` calcula la altura con esa proporción. No se sabe por qué. Un `Rectangle` sin `surface` ni `forceElevation` no hace nada; con `forceElevation="TRUE"` deja el borde cortado. **Comprobado en el simulador** colocando el avión en 110 puntos: los parches salen a 1-2 cm de la altura buscada, sin escalones ni en los extremos ni en el centro; lo más inclinado es el borde sur del lado oeste, un 4 % en unos 8 m.
  - **Guardar en el editor quita datos de la pista**: `lsCategory="CAT1"` del ILS, `bias="0.23"` de su DME y `centerRed="TRUE"` de las luces de eje. Son atributos válidos del SDK (documentación y `bglcomp.xsd`), pero el editor no los vuelve a escribir (visto comparando un guardado). Tras guardar, reponerlos desde esta versión.
  - Números del SAER: los dedujo el autor mirando la imagen (helicópteros 1-8, aviones 9-11; las flechas dan el primer y el último puesto de cada lado). Están dibujados con aprons pequeños.
  - Helipuertos: el del SAER está en la posición del AIP (AD 2.16), pero en la imagen no hay nada pintado; funciona sin suelo ni letra (`NONE` y transparente). El de C9 coincide con la señal de la imagen (el polígono de ENAIRE para ese, 40.50084, -3.44679, está unos 60 m al oeste). Ninguno de los dos tiene punto de inicio (`Start`) en el archivo: según el SDK, sin él no se puede salir de ahí desde el mapa.
  - Puestos 9 a 11 del SAER: parking normal de avión (C-212 / CN-235, el que se ve en la imagen); no consta si también son para helicópteros.
  - Ver si conviene añadir texturas de parches y juntas oscuras (SAER, PE7).
  - CLAEX (PE7): pintadas solo las líneas amarillas en uso. El «1» de las dos placas lo dedujo el autor mirando la imagen.
  - Comprobar en el simulador: que N Parking 1 a 11 y NW Parking 1 y 2 (CLAEX) salgan en el mapa, que 9 a 11 admitan helicóptero y que los números se lean a ras de suelo.
- **Detalles para afinar después** (vistos en el simulador; hacerlos junto con las texturas):
  - SAER: las líneas amarillas casi se pierden sobre el hormigón claro; oscurecer un poco el hormigón, no cambiar el tipo de línea.
  - SAER: el amarillo de las placas es demasiado vivo; en la imagen está gastado.
  - INTA: C81 sale lila y las losas de C8, PE7 y el puesto oeste verdosas; en la imagen todo es del mismo beige. Igualar el tono.
  - CLAEX (PE7): añadir muy tenues las marcas borradas (líneas blanquecinas, círculos, rueda, triángulo y la placa a la derecha de la entrada), la línea clara paralela al hangar, la franja oscura central y los parches claros.
- **Continuación hacia el suroeste** (después de lo anterior o cuando lo diga el autor). La antigua extensión de la pista se queda como foto.
- **Edificios 3D** (los hace un amigo del autor: torre, hangares): zonas sin edificios ni árboles del simulador en `cleared` de `no_trees.json` (línea de hangares con la torre, hangar del CLAEX, INTA junto a la rodadura y SAER). El resto de la base sigue con los edificios de MSFS. Si en el simulador queda algún edificio dentro, será un objeto del aeropuerto por defecto y hará falta otra exclusión.
- **Árboles reales**: primero se quitan los del simulador en el aeródromo (`no_trees.json`), y también bajo las luces de aproximación de la 22; después se añaden los que existen. Zona: todo el resto del recinto (lo que en Bing sale difuminado). Recomendado: colocarlos según imagen reciente, no según la foto de 2009.
- **Piedras y hierbajos** (aparcado por decisión del autor; no hay nada puesto): MSFS llena de pedruscos las zonas de tierra; quitados en todo el recinto con `ExcludeRocks` (`no rocks` de `no_trees.json`). En su lugar hay mucha mala hierba y matas (lo dice el autor y se ve en las fotos: pasto seco y retamas). Para retomarlo:
  - **Lo que pasa**: Debug > Terrain > Debug Surface Types da arena (`SND`) en casi toda la base y muy poco verde. MSFS reparte la hierba y las plantas de un bioma [según el tipo de suelo que detecta](https://devsupport.flightsimulator.com/t/grass-issues/12279), así que un bioma sin hierba para arena no planta nada: pasó con `LETO_pasto`, que se aplicaba (visto en Debug Biomes) pero no dibujaba.
  - **Solución 1, preparada y sin ver en el simulador** (commit `7aee258`): bioma propio con hierba y plantas también para `ML_SAND`, y cinco parcelas de prueba entre la pista y la calle principal. Se recupera con `git checkout 7aee258 -- PackageSources/vegetation reference/tools/scrub.py reference/no_trees.json PackageDefinitions/maximus-airport-leto-torrejon.xml` y después `no_trees.py --write` y `scrub.py --write`.
  - **Solución 2, si la 1 no dibuja**: poner al polígono un material cuyo "surface type" sea hierba, que según Asobo obliga a que salga (`MaterialGUID`; con `MaterialOpacity` a 0 se vería la foto, sin confirmar que así funcione). Las parcelas 4 y 5 de ese commit lo prueban con el material verde del ejemplo `AirportKALO`; que sea hierba es una suposición.
  - Cuando se vea bien en una parcela, extender el mismo bioma a toda la base con polígonos (`BiomeName`) que dejen fuera pista, calles y plataformas.
  - Descartado: los biomas de MSFS `Steppe`, `Semi-Desert`, `Chaparral_Evergreen` y `Moor` con la escala reducida (quedan fatal, según el autor).
  - Formato (ejemplo `SimpleBiomes` del SDK): grupo de tipo `BiomeLib` en el paquete (si se escribe `Biome`, el editor avisa de cambios sin guardar en cada compilación), `AssetDir` `PackageSources\vegetation\`, `OutputDir` `.\Biomes\`; dentro, `BiomeRules\*.xml` con `TreeSpecies` (obligatorio, con 0 por hectárea), `GrassTypes` y `PlantTypes`. Sin ecorregión ni PNV: si se ponen, el bioma se aplica a toda esa ecorregión.
  - Nombres que usa MSFS en los campos de alrededor (Debug Biomes): plantas `PLANTS_MEADOW_Mixed` y `PLANTS_FOREST_Mixed`; hierba `GRASS_MEADOW_Temperate` y `GRASS_FOREST_Mixed`. Más seca: `GRASS_MEADOW_DESERT`, del ejemplo del SDK.
  - **Franja junto a las calles**: en unos 15 m desde el pavimento (medido en una captura) la textura de detalle del suelo es de piedrecillas; más lejos, de ondas de arena. La foto es la misma. Debug Surface Types da `SND` a los dos lados, y sus meta-markers (tecla `*`) dan `CRT` en la losa, `URB` en una tira estrecha pegada a ella y `SND` a los dos lados del cambio, así que no lo explican. Sospechoso, sin probar: `excludeVegetationAround`, que llevan todas las losas y tramos. Prueba: en la C8, quitarlo a la losa `C8 (ENAIRE)` (1560) y al tramo 1245. Tenerlo en cuenta al cambiar el tipo de suelo.
  - Tiene que pegar con la foto de 2009, que es la que se ve en el simulador (marrón seco, RGB medio de unos 88, 72, 60 entre la pista y la calle principal), no con imágenes recientes, más verdes. `useColorMask` tiñe la hierba con la imagen aérea.
  - La prioridad entre polígonos no cuenta para la vegetación. Sin comprobar si las zonas sin árboles (`no_trees.json`) quitan también la hierba.
  - Volver a cargar el vuelo quita el proyecto del simulador y obliga a compilar otra vez. "Clean All" borra también la foto de 2009 compilada.
  - Los árboles van aparte y después: solo donde estén de verdad, con Google Maps como referencia visual.
- **Pista**, comparada con el AIP:
  - Decidido con el autor: dibujar solo la pista válida (3658 m). Los dos Blast Pad automáticos ya están quitados; fuera de los umbrales se ve la foto del suelo. Comprobar en el simulador cómo se rueda por esa zona.
  - Visto en el simulador: lo pintado con prioridad 1000000000+ («Force Draw Above Runways») sale encima de la pista.
  - MSFS reparte sobre la pista parches oscuros (rectángulos) que pisaban el 0 del 04 y no están en las fotos: quitados con `RunwayPatchOpacity` = 0 en `AirportArchetype`. Las grietas son otro ajuste (`RunwayCrackOpacity`) y se quedan.
  - Hecho en `runway.py`: umbrales, números, 04D, eje, zona de toma, puntos de visada, los tres cables y las marcas borradas. De MSFS solo quedan las líneas de borde.
  - Con `precision` apagado (pinta marcas FAA por su cuenta) se pierden las luces de borde amarillas de los últimos 600 m, que el AIP sí da: buscar cómo ponerlas a mano.
  - Desgaste hecho en `runway_wear.py` y visto en el simulador: tono bien y fps aceptables según el autor. MSFS hornea los aprons en la textura del terreno (documentación de 2024), pero no publica cuánto cuesta.
  - Pista vieja tras el umbral 04: sobre la foto se rueda como sobre tierra, y un apron casi transparente no lo cambia. Los primeros 449 m están dibujados (ahí cambia el pavimento) con las flechas de hoy. Más allá hay un apron sin dibujar (`drawSurface="FALSE"`) hasta 1450 m: probar si da suelo duro.
  - Los primeros 449 m dibujados ya dan suelo duro (visto en el simulador). El hormigón de la 04 (0 a 151 m) es liso y va en bandas a lo largo, sin losas. MSFS muestra `5F176ECE` casi un 40 % más claro que su tinte, y `27C94335` más de un 50 %: tenerlo en cuenta al elegir colores.
  - Colores de la 04 medidos en el simulador: coinciden con la imagen. Los tres rectángulos oscuros pequeños sobre el hormigón no son de ningún apron nuestro.
  - Tras el umbral 22 se queda la losa del autor (grupo 357) con las flechas de hoy encima.
  - Redes de frenado del AIP (LETO-01 y LETO-05) dibujadas tumbadas en el suelo, a unos 100 m de la 04 y 37 m de la 22: cable, cuerda y tiras.
  - Umbral 04D: la imagen y las coordenadas del AIP lo sitúan a unos 925 m del 04; las distancias del AIP (2752 m) darían 906 m.
  - Alturas: la pista ya lleva las del AIP (599,5 / 602,3 / 607,5 / 617,7 m) en `RunwayDeformation`. Una malla de terreno (LiDAR del IGN) solo haría falta si el terreno de alrededor no casa en el simulador; dejarlo para el final.
  - Luces (`runway_aids.py`): alta intensidad, rojo en los últimos 900 m del eje, identificación de umbral.
  - Aproximación de la 04 y la 22: `ALSF1` de MSFS sin destellos en las dos, por decisión del autor. Es lo más parecido al CAT I del AIP: barretas cada 30 m hasta 900 m y una barra a 300 m, como en las fotos y en un vídeo nocturno de la 04. Diferencias con la realidad: barretas de 5 luces (son 4) y unas rojas junto al umbral. La ficha ADC dibuja el otro sistema (Calvert).
  - En la 22 las barretas reales van sobre postes amarillos de celosía (foto a pie de calle). Un vídeo de hace unos 14 años enseña el sistema CAT II/III (`ALSF2`), que el AIP ya no publica. La fila verde de `ALSF1` sobresale de la pista y hace de barra de ala (AIP).
  - 04D: solo el PAPI, por decisión del autor. Cuatro cajas a la izquierda, a 45-72 m del eje y 266 m de su umbral, como en la foto reciente (la ficha ADC las dibuja a los dos lados). Hecho a mano con `LightPreset` de tipo `ANGLEDIRECTIONAL`; siempre encendido. Visto en el simulador: la luz apunta a la izquierda del sentido de la fila, así que los vértices van de la pista hacia fuera. Falta comprobar el cambio de blanco a rojo.
  - En la 22 el terreno cae 12-17 m tras la losa (modelo del IGN, 618 m a 601-606 m). Visto en el simulador: `ALSF1` trae postes amarillos parecidos a los reales. Según las capturas, las luces quedan a la altura del umbral (unos 620 m, ±2) y solo hay unas 24 filas, hasta unos 720 m, cuando el AIP da 900. El plano AOC no lista los postes: quedan por debajo de su pendiente del 1 %. `slope` inclina toda la hilera.
  - Norma de referencia: [RD 862/2009](https://www.boe.es/buscar/act.php?id=BOE-A-2009-9043) (recoge el Anexo 14 de OACI). Aproximación CAT I: 900 m, luces cada 30 m desde los 30 m, barra de 30 m a 300 m (5.3.4.10 a 12), barretas de 4 m o más con luces a 1,5 m como mucho (5.3.4.16), todo a la altura del umbral (5.3.4.13). Punto de visada: empieza donde el PAPI (5.2.5.4). Barra de ala: 5 luces o más, 10 m o más hacia fuera (5.3.10.8).
  - Formato de `LightPreset`: copiado de lo que guarda el editor. Los números van separados por espacios; con comas, como dice la documentación, no compila (`#C2031 Failed element parse <Light>`).
  - De día las luces de `ALSF1` se ven flojas y MSFS no da ajuste de brillo. Las barretas hechas a mano (commit d376586) se veían mejor, pero también desde detrás.
  - Comprobar en el simulador: luces de identificación de umbral.
  - Puntos de visada alineados con los PAPI, como en la realidad y como pide OACI: 369 m en la 04 y 465 m en la 22. La imagen reciente está desplazada unos 3 m ahí, por eso se han movido las marcas.
  - Posiciones contrastadas con la ortofoto oficial de 2009 (y con la PNOA actual donde no está difuminada, pasados unos 595 m de la 22): PAPI 04 a 369 m y PAPI 22 a 465 m, como el AIP (antes la 22 estaba a 460); luces de aproximación cada 30 m hasta 899 m; localizador a 2 m y senda a unos 3 m del punto del AIP. Tampoco en 2009 había barras largas en los tramos de 450 a 900 m, y el autor no las ve en la imagen reciente.
  - PAPI: las unidades reales están a 45, 54, 63 y 73 m del eje; comprobar en el simulador si `biasX` 60 las deja ahí (el SDK no dice a qué punto se mide). El de la 04D solo tiene unidades a la izquierda, aunque el plano ADC las dibuja a los dos lados.
  - Luces amarillas de los últimos 600 m: MSFS solo las da con las marcas `precision`, que duplican las pintadas. Alternativa: hacer las luces de borde con `EdgeLights` y `LightPreset` de dos direcciones. Aplazado por decisión del autor: se quedan las luces de borde de MSFS, todas blancas (AIP AD 2.14: 3058 m blancas + 600 m amarillas).
  - Mangas de viento (`windsocks.py`): las tres del AIP, en las posiciones de `enaire/wdi.geojson` (THR 04, C8 y THR 22); en la foto de 2009 se ve el poste de C8 y el de la 22 a 2-3 m de ellas. ENAIRE las da sin iluminar; `lighted` está activado, pero en el simulador la manga de serie no se ilumina. Se quedan sin luz por ahora, por decisión del autor. Si se retoma: un foco propio (`<Light>` de tipo calle, solo de noche) en un `SimPropContainer`, que según el SDK conviene crear con el editor; también serviría para los focos de las plataformas. Es la manga de serie de MSFS, con su tamaño por defecto. Los triángulos y círculos de la ficha ADC son otra cosa: visibilímetros (RVR) y anemómetros.
  - Carteles de distancia restante (`distance_signs.py`): los 18 de `distance_signs.json`, nueve por sentido, del 9 al 1, a la izquierda de cada uno, cada 1000 pies. Son `TaxiwaySign` de MSFS, en amarillo sobre negro, como los reales según el autor (los de la FAA son blancos). En una foto real del 8 de la 22 la caja es blanca, cerrada y apoyada en el suelo, y el número, amarillento y descolorido, ocupa casi toda la cara: eso solo se consigue con un modelo 3D. Tamaño `SIZE5`, a ojo. Visto en el simulador: la cara mira 90° a la derecha de `heading` y el texto se pega a la izquierda (por eso va entre espacios). Orientación y número centrado, vistos en el simulador.
  - ILS ITJA 109,50 definido en el proyecto y borrado el de MSFS (`deleteAllILSs`), por decisión del autor. Según el SDK, así los datos de navegación de LETO dejan de actualizarse y algún procedimiento puede no cargar: comprobar que la aproximación ILS 22 sale en el FMS. Las aproximaciones, el TACAN y el VOR siguen siendo los de MSFS. No publicados y estimados: anchura del haz (2,7°) y alturas del localizador (597 m) y de la senda (613,3 m).
  - **Para más adelante** (decidido con el autor): el resto de la navegación de LETO como propia: aproximaciones, salidas y llegadas, TACAN TJZ y VOR VTZ. Hasta entonces, la de MSFS.
  - Navegación que carga el simulador, leída con `tools/sim_nav.py` (solo lectura, con MSFS abierto):
    - VTZ y TJZ venían ya en el simulador con los datos de AIP AD 2.19, pero no son del proyecto. Decidido con el autor: se definen todas las radioayudas del aeropuerto. `tools/navaids.py` escribe VTZ y TJZ; ITJA lo escribe `runway_aids.py`. Compiladas y leídas del simulador: al pedir VTZ y TJZ responde con las nuestras (45 y 70 NM, 1° W, coordenadas de ENAIRE). **Falta** ver en el mapa que no aparezca además la de MSFS, y sintonizarlas en vuelo.
    - Orientación de VTZ y TJZ: 1° W (AD 2.19). Los radiales de las cartas solo cuadran así: DUKKE está a 71,3° geográficos de VTZ (R-072) y a 73,4° de TJZ (R-074). ENR 4.1 da 1° E, que es la declinación actual del lugar, no la de la estación. MSFS trae 0°.
    - Alcance estimado, no publicado: 45 NM en VTZ y 70 NM en TJZ, la mayor distancia que usan las cartas (41,5 y 66,0 DME) redondeada a los 5 NM siguientes. MSFS trae 40.
    - Declinación del aeropuerto: `magvar` 359,0667 = 0° 56' E, del Instituto Geográfico Nacional para el 26/12/2026 (40° 29' 47" N, 3° 26' 46" O), con variación de 9,5' E al año. Dato del autor.
    - Las 18 salidas de SID 1 y 2 y las 23 llegadas de STAR 1 y 2 están, con el nombre recortado. Además carga 22 salidas que no salen en esas dos cartas.
    - Aproximaciones: están once de las trece (ILS, LOC y TACAN de la 22 en sus versiones Z, Y y HI, VOR de la 22, VOR A y VOR B). Las once cargan en el simulador y coinciden tramo a tramo con lo codificado; sin volar. Faltan LOC A y LOC B, aplazadas.
    - **Aproximaciones propias** (`tools/approaches.py`): ILS Z, ILS Y, LOC Z, LOC Y, VOR y TACAN de la 22, de las cartas IAC 1 a 5 y 10 (las seis cargan bien en el simulador, leídas tramo a tramo; sin volar). También VOR A y VOR B, de las cartas IAC 8 y 9 (cargan bien, leídas tramo a tramo; sin volar). La EFB del simulador solo enseña las dos ILS; las otras seis (LOC, VOR/DME, VOR T, VOR A y B) están cargadas y salen en el FMS del avión. Por comprobar si hace lo mismo con las de MSFS, por ejemplo en KASE (LOC 15, LOC E y RNAV F). También las tres HI de la 22 (ILS, LOC y TACAN), de las cartas IAC 11 a 13 (sin probar). Solo faltan LOC A y B, que usan los localizadores de Barajas; aplazadas. Cargan en el simulador con todos sus tramos. Con `deleteAllApproaches` activado, `sim_nav.py` solo encuentra las nuestras en LETO: **las demás no salen hasta codificarlas**. El FMS guarda la lista del aeropuerto al empezar el vuelo: tras compilar hay que empezar uno nuevo. Vistas en la EFB. Falta verlas en el FMS y volarlas.
      - Deducido, no publicado: el tipo de cada tramo y la posición de D132J y D044S (por radial y distancia). CF22Y no está en la carta: es el punto intermedio que añaden las bases de datos reales, aquí a 2 NM del FAP. Los puntos sin nombre llevan el habitual de las bases de datos de navegación (ARINC 424), los mismos que ve el autor con Navigraph; las coordenadas son las del AIP.
      - La herramienta comprueba cada punto contra el rumbo y la distancia impresos en la carta. Solo falla el MAPT de la VOR 22 (IAC 5), por el propio AIP: sus coordenadas están a 74 m de su radial y distancia. Se usan las coordenadas.
      - TACAN: con la pendiente publicada (5,3 %) el descenso pasaría 39 ft por debajo de los 2700 ft del punto de escalón (2,7 DME TJZ); se usa 3,24°. MSFS no tiene tipo TACAN: sale como VOR con la letra T. La VOR sale como VOR/DME, porque su carta exige DME.
      - VOR, frustrada «a la izquierda lo antes posible»: recto hasta 2430 ft (400 ft sobre el aeródromo) y viraje; como la mínima es 2460, es inmediato.
      - VOR A y VOR B: solo circuito, sin pista asignada (así las llevan las bases de datos). Entradas por ASBIN y TOBEK, final hasta VTZ. En VTZ se pone 3480 ft, la mínima de circuito más alta (categoría D), porque la carta no publica pendiente. Entre TOBEK y 3,6 DME PDT la carta no da altitud y se mantienen los 5000 ft de su espera. Usan PDT, BRA y SSY, que no son nuestras: las pone MSFS.
      - HI-ILS, HI-LOC y HI-TACAN: MSFS no tiene tipo HI, llevan la letra H (la TACAN sale como VOR H). Entrada en TJZ33 (32,9 DME TJZ) a FL200 o más, giro a 24 DME (D044X, que cae en R-118 RBO y R-044 TJZ), 5500 ft a 20 DME (D044T) y el mismo final que ILS Z, LOC Z y TACAN. Los nombres de esos tres puntos son nuestros: la carta no los publica. La carta pone R-073 TJZ en el punto inicial; con la declinación publicada (1° W) sale 073,9. Es el redondeo de la carta y no cambia el trazado.
      - Las frustradas llevan la espera de DUKKE; las esperas de los puntos iniciales (D044R, ASBIN, TOBEK) no se codifican, porque el FMS las volaría siempre.
      - «2600 ft o 1,8 DME VTZ, lo que sea antes» no se puede codificar tal cual: el tramo acaba en 1,8 DME VTZ, a 2600 ft o más. La espera del IAF de la ILS Y no va como tramo, porque el FMS la volaría siempre.
    - **Sin Navigraph** (desinstalado, 26/12/2026): VTZ, TJZ, ITJA y las dos ILS salen del proyecto. MSFS de serie trae las 18 salidas de SID 1 y 2, otras 12, y las 23 llegadas de STAR 1 y 2, así que esas no hace falta codificarlas. Frecuencias: 14, entre ellas 124,225 y 138,700, que no están en AIP AD 2.18.
    - SDK: por defecto el aeropuerto suma datos a los que ya hay; solo sustituye lo marcado en `<DeleteAirport>` (aproximaciones, salidas, llegadas, frecuencias, ILS, puntos y NDB terminales). No hay marca para VOR ni TACAN: `<DeleteNavigation>` borra los de todo el mundo y es solo para depurar.
  - Líneas de borde de C3: se quedan a unos 4 y 6 m de la pista; sin comparar con imagen reciente.
