# Normas de trabajo: LETO para MSFS 2024

Claude lee este archivo al empezar cada sesión. Vale para todas las personas que trabajan en el escenario y para sus Claude.
Si algo de aquí choca con lo que pide la persona con la que trabajas, manda la persona, pero avísale.

Con este archivo se cargan solos otros tres, que son igual de importantes:

- Calidad que se espera (detalle, texturas, materiales, luces y suelo): @reference/estandar-modelado-3d.md
- Niveles de detalle comunes: @reference/estandar-lods.md
- Cómo se hace una zona, qué hemos aprendido y qué hace cada script: @reference/metodo-de-trabajo.md

Para que se carguen, el chat se abre en la carpeta raíz del repositorio y la rama tiene que llevar lo último de `msfs2024`.

## Lo primero

1. **No inventar.** Cada dato se marca como medido, deducido o inventado. Si no se sabe, se dice.
2. **Enseñar antes de cambiar.** El trazado, las líneas, los puestos, las luces y lo ya colocado no se tocan sin un sí del autor del aeropuerto. Si un objeto no cuadra, se mueve el objeto.
3. **Primero la referencia real.** Fotos del objeto, AIP o documentación del fabricante antes de modelar. Si ya hay un objeto del simulador que sea ese mismo, se usa.
4. **Realismo sin complicarse.** Mejor pocas piezas bien hechas que muchas dudosas. Pocas vueltas y resultados que se puedan ver.
5. **Decir lo que falta.** Lo que no se ha visto en el simulador se anota como "sin comprobar".

## Cómo se trabaja

- Respuestas en español, claras y cortas. Una sola duda importante cada vez, con una recomendación; lo que tenga una respuesta razonable se decide y se cuenta.
- Solo se toca el objeto asignado. Los modelos y texturas de otra persona se usan por su nombre, sin cambiarlos ni renombrarlos.
- **Orden de cada objeto:** rama nueva → entenderlo y ver desde dónde se mira → referencias y medidas → plan corto → volumen simple → detalle → exportar y revisar → colocar → compilar y mirar → nota. El plan y el volumen simple se enseñan antes de seguir.
- **El modelo sale de scripts**, con Blender en segundo plano (`-b --factory-startup`). Una corrección se hace en el script, nunca a mano en Blender.
- El entorno se hace a la vez que el edificio: vallas, farolas, bordillos, puertas con su acceso, pintura. Un edificio bueno en un patio vacío queda pobre.
- **Ceñirse a la foto aérea.** No adornar de más: jardines, banderas, marquesinas y trastos inventados se han tenido que quitar. Ante la duda, menos cosas y mejor acabadas.
- Los renders se miran con ojo crítico y se corrigen antes de enseñarlos.
- Las correcciones que alguien ve en el simulador se apuntan todas en una lista, con su sitio, y se hacen juntas.

## Material permitido

- Solo material propio, del simulador (llamado por su nombre, sin copiarlo) o con licencia que permita usarlo. El escenario es CC BY-NC-SA 4.0 y no se vende.
- **Google, Esri, fotos de otras personas y folletos: solo se miran.** No van al repositorio, ni al paquete, ni a una textura.
- Nada depende de complementos de terceros. No se copian archivos de otros paquetes ni del SDK.
- El repositorio es público: nada de datos personales, correos, claves ni rutas privadas.
- Datos aeronáuticos: AIP España y ENAIRE. Marcas y luces según OACI, no FAA.
- Nada de Sketchfab, modelos de otros complementos ni generadores por IA. Escudos, rótulos y libreas se dibujan desde cero.
- Es una base militar en uso: no se buscan interiores ni detalles que no estén publicados.
- **Los `.blend` guardan dentro la ruta de tu carpeta personal**: pasarles `reference/tools/3d/sin_ruta.py` antes de subirlos.

## Referencias y medidas

- La planta se mide sobre lo que toca el suelo, no sobre el tejado: en la imagen aérea lo alto sale desplazado. Para plantas, la ortofoto de 2009 y OpenStreetMap; lo reciente sirve para saber qué sigue en pie.
- Alturas: láser del IGN (CC BY 4.0), la sombra o una foto con algo de tamaño conocido. Se anota el margen de error.
- El PNOA sale difuminado en la base.
- La vista aérea se repasa trozo a trozo buscando sombras: así aparecen postes, vallas, tuberías y farolas.
- Las fachadas sin foto se hacen sobrias y se anotan como inventadas. No se rotula de quién es un edificio si no está confirmado.

## Modelos 3D

**Forma**
- Medidas reales en metros. Nada flota: cada tubo, cable o foco llega a la pieza que lo sujeta.
- Biseles en lo que se ve de cerca y espesor en chapas y marcos.
- Se revisa por detrás, por debajo y por dentro: sin caras del revés, huecos ni caras que parpadeen.
- Metros, con el origen en el centro de la base y a ras de suelo. En Blender, el frente es -Y y la derecha, +X.
- La referencia de calidad son el búnker QRA y las carpas de los cazas; para edificios con su entorno, también el SAER y el 43 Grupo. Si al lado de ellos se nota cuál es el flojo, no está terminado.
- **El detalle va donde se mira desde el avión al rodar**, en cabina y en externa. Lo que nadie ve va sencillo.
- Láminas finas (hojas, vallas, carteles): dos caras simples con las mismas normales. Con `doubleSided` salen negras por detrás.
- Puertas a las que se pueda llegar, focos centrados y fachadas ordenadas: son los fallos que más se ven.
- Los tejados se miran desde arriba y por encima del alero: es donde más huecos se escapan.
- Ya se han rechazado: focos que eran un palo doblado, tirantes sin sujetar, patas en el aire, cables inventados, un camión puesto como generador y coches modelados a mano.

**Texturas**
- `ALBD` (color), `COMP` (oclusión, rugosidad y metal) y `NORM` (normales, en DirectX dentro de `PackageSources`). `EMIS` si brilla.
- Lados en potencia de dos: 4096 solo en lo principal, 2048 normal, 1024 en piezas pequeñas. Se comparten entre objetos parecidos.
- Como guía, 300 píxeles por metro en lo que se ve de cerca. Se admite menos en lo que queda lejos.
- Desgaste con motivo: suciedad abajo, chorretones donde cae agua. Relieve suave, porque el simulador lo exagera.
- `COMP`: rojo oclusión, verde rugosidad, azul metal. Las normales van en OpenGL en `blender/textures` y en DirectX en `PackageSources/ModelLib/texture`; `texturas.py` las convierte.
- El simulador aclara los tintes, entre 1,2 y 1,4 veces en el suelo. Los colores se ajustan con capturas, no con renders.
- Una textura con manchas grandes dibuja una cuadrícula desde el aire, y las motas se repiten: la baldosa, uniforme, y la variación en un mapa de detalle. Las UV, continuas entre piezas vecinas.
- Un mapa de detalle por tipo de superficie: el del hormigón sobre chapa da a todo el mismo dibujo rugoso.

**Niveles de detalle y FPS**
- **Los niveles son comunes a todo el proyecto**: el tipo de objeto decide cuántos lleva, su `minSize` y sus vértices. La tabla está en `reference/estandar-lods.md`; en resumen:

| Tipo de objeto | `minSize` |
|---|---|
| Edificio principal, abierto o visto de cerca | 150 / 45 / 14 / 3 / 0 |
| Edificio cerrado | 60 / 25 / 8 / 0 |
| Estructura repetida (carpa, torre de luz) | 50 / 20 / 5 / 0 |
| Equipo o vehículo | 40 / 14 / 3 / 0 |
| Mobiliario y plantas propias | 20 / 6 / 0 |

- En piezas muy sencillas bastan dos. Cada nivel lleva la mitad de vértices que el anterior o menos, sin que cambie la silueta y sin que desaparezca nada grande.
- El simulador también cuenta los vértices: pide un 1 % de pantalla por cada 2.500. Se comprueba con `niveles.py`.
- El último lleva `minSize="0"`. Los triángulos por nivel se apuntan en la nota.
- Cuanto más se repite un objeto, más ligeros sus niveles lejanos.
- **Los FPS mandan desde el diseño.** El presupuesto de triángulos y texturas se fija antes de modelar, según desde dónde se ve y cuántas veces se repite.
- Pocos materiales, compartidos en toda la zona. Antes de hacer una pieza o una textura, mirar si ya hay una parecida en el paquete.
- Los niveles lejanos se hacen quitando piezas, no solo con Decimate, y sin transparencias.
- Se mide en el simulador antes y después, con el mismo avión, hora y puntos.

**Luces**
- Toda luz sale de una lámpara modelada. Se encienden solas de noche y solo las necesarias alumbran de verdad.
- Las que deban verse de lejos van en un objeto aparte (`LETO_<Objeto>_Luces`): el simulador las apaga cuando su objeto se ve pequeño.
- El alcance de una luz sale de su intensidad; si es poca, corta en seco. Valores que han quedado bien: 3500 en los focos de las carpas, 18000 en farolas de calle y 400000 en las torres de la plataforma. Cerca del suelo, mucho menos.
- Lo que brilla es `emissiveFactor` por la textura `EMIS`: 1800 en una lámpara y unos 110 en una ventana encendida.
- Ventanas encendidas: una sala entera o ninguna, nunca a cuadros sueltos.
- Los focos van en los `.blend` como luces SPOT; `exportar.py` los convierte.

**Suelo y colisión**
- La base entra entre 30 y 60 cm en el terreno. En objetos largos se mide la pendiente.
- Colisión simple, solo donde chocaría un avión. Se comprueba el hueco con puestos, líneas de rodaje y objetos vecinos.
- `snapToNormal` no inclina bien los objetos largos: la pendiente va dentro del modelo. Los edificios, a nivel; muros y albardillas también, con la base siguiendo el terreno.
- **Bordillos, vallas y caminos siguen el terreno del simulador**, medido allí con `medir_suelo.py`, no un plano.
- Una colisión por encima de la cabeza impide que la cámara libre entre: si se puede entrar, colisión solo en las paredes.
- Las alturas de los `Rectangle` de terreno no salen como se escriben, y el desfase no es constante: escribir, compilar, medir y corregir. Se consultan antes con el autor.

**Suelo pintado (`Apron`)**
- El suelo del autor queda encima y las calles nuevas toman su mismo tono, para que no se vea el empalme.
- Las uniones entre losas que rozan esquinas salen como triángulos oscuros: comprobar con `triangulos.py`.
- **Los `Apron` tapan las mallas proyectadas** (césped). Debajo del césped, tierra con `opacity="1"` de 255: no se ve y sigue quitando los árboles que inventa el simulador.
- **Toda malla proyectada lleva su tipo de suelo:** `surface="GRASS"`, `"DIRT"`, `"GRAVEL"`, `"ASPHALT"` o `"CONCRETE"` en su `<ProjectedMesh>`. Sin él, el simulador la toma por asfalto y no pone hierba.
- El tipo es uno por malla: lo que es hierba, tierra o firme va en mallas distintas, según lo que haya de verdad en cada sitio.
- La hierba se recorta también **debajo de las losas de los objetos**: el simulador saca césped a través de ellas.
- Las mallas proyectadas, en trozos de 226 x 148 m como mucho: una de 680 m no se dibujaba.
- **Tierra arada:** textura con surcos (`LETO_SO_Labrado`) y mapa de color a 4 píxeles por metro; a 2,4 se veía borrosa. Cada parcela se gira según su surco, medido en la imagen y no a ojo.
- Los mapas de color del suelo se compilan en calidad alta (`texturas.py . LETO_<Objeto> fina`): con la compresión normal salían motas naranjas y verdosas. Pesan el doble.
- Lo que se corrige en una parcela se revisa en todas las iguales, no solo en la señalada.
- **Antes de pintar junto a otra zona, mirar también las ramas sin unir** (`git fetch` y su `LETO.xml`): la calle de servicio del CLAEX se pintó dos veces.
- Un `groupIndex` no se puede repetir entre dos piezas del mismo tipo: mirar los que ya hay en todas las ramas.

## Plantas, coches y personas

- **Vegetación:** plantas del juego base, todas las que se pueda; no se modelan árboles. Catálogo en `reference/catalogo-plantas.md` y método en `reference/guia-vegetacion.md`.
- Un `<Tree>` necesita la altitud real del terreno, en metros: con 0 no aparece. Los árboles tienen colisión: nunca donde se rueda.
- **Una sola hierba para todo el año:** ocre con manchas verdosas. Verde vivo solo donde hay riego. Las matas altas, al pie de los troncos; ninguna suelta en el césped que da a la plataforma.
- **Coches:** solo los del juego base, aparcados y de día. Encienden los faros solos y nada los apaga, así que los pone un módulo que los retira de noche (`naves_coches.py`, `ala45_coches.py`). Necesita el grupo `modules` en `PackageDefinitions`.
- **Aviones, tractores y carros:** no se dejan aparcados donde puede aparecer una persona.
- **Personas:** muy pocas, uno o dos operarios en una puerta a la que llegaría un avión. El juego no trae militares.

## Archivos

- Modelo `LETO_<Objeto>`, niveles `LETO_<Objeto>_LOD00.gltf`, texturas `LETO_<Objeto>_<Parte>_ALBD.png`. Fuente editable en `blender/`, con rutas relativas.
- GUID propio en cada modelo; no cambia al volver a exportar.
- **Las posiciones se escriben con un script** de `reference/tools`, que se pueda repetir y solo toque lo suyo. Nunca a mano en `LETO.xml`.
- Un solo grupo `modelLib` en `PackageDefinitions`. Con dos, el escenario carga roto.
- Cada objeto lleva `reference/nota-<objeto>.md`: qué es, fuentes, medido / deducido / inventado, triángulos por nivel y qué queda sin comprobar.
- El GUID sale del nombre: `uuid5(NAMESPACE_URL, "maximus-airport-leto-torrejon/LETO_<Objeto>")`. Por eso el nombre no cambia una vez entregado.
- Colisión `COL_LETO_<Objeto>`. Cada textura lleva al lado su `.png.xml`.
- Se entregan solo los archivos del objeto: modelo, texturas, `.blend`, script de colocación y nota.

## Ramas

- `msfs2024` es la rama común: solo entra lo terminado y aprobado. `master` guarda la versión de MSFS 2020 y no se toca.
- **Cada trabajo empieza en su propia rama**, sacada de `msfs2024` con lo último. El prefijo dice qué es:
  - `feat/<nombre>`: algo nuevo, que no existía. `feat/hangar-claex`
  - `modif/<nombre>`: un cambio en algo que ya estaba. `modif/niveles-torre`
  - `fix/<nombre>`: arreglar un fallo. `fix/luces-43-grupo`
- Una sola cosa por rama, con nombre corto, en minúsculas, sin tildes y con guiones. Si por el camino sale otro trabajo, va en otra.
- Claude crea la rama en el ordenador antes del primer cambio y dice cómo se llama. Subirla sigue necesitando permiso.
- Las ramas anteriores a esta norma se terminan como están; lo siguiente ya lleva prefijo.
- Nadie sube a la rama de otra persona ni une ramas sin permiso.
- En una rama de objeto, `LETO.xml` no se sube hasta el momento de integrar, para no pisarse.
- Antes de subir, bajar lo último. Nunca `push --force` en una rama compartida.
- Cada commit, una sola cosa, con un mensaje que diga qué cambia.
- Commit, push, pull request y unir ramas: solo con permiso de la persona, cada vez.
- **Al integrar una rama de objetos** se ejecutan sus scripts sobre el `LETO.xml` de `msfs2024`, no se mezclan dos versiones del archivo. Los de `3d-objetos` van todos en `python reference/tools/objetos_3d.py --write`, que además comprueba que no falte nada.
- `centre_black.py` va después de los demás scripts del suelo de rodaje. Si se repite `ala45_ground.py`, después hay que repetir `ala45_marco.py`.

## Compilar y probar

- Antes de compilar: `python reference/tools/validate.py`, con 0 errores, y copia de seguridad de `LETO.xml`.
- **Compilar solo el paquete que toca.** Nunca "Build All" ni "Clean All": borra la foto del terreno ya compilada.
- Si `LETO.xml` se ha cambiado por fuera, cerrar el proyecto **sin guardar** y volver a abrirlo.
- Preguntar antes de compilar, abrir o cerrar el simulador, o tocar `Community`.
- **El simulador se abre por tandas**, con varias cosas nuevas que ver: cargarlo cuesta mucho.
- No guardar el escenario desde el editor del simulador: pisa cambios de `LETO.xml` y borra datos de la pista.

**Compilar desde la consola:** `fspackagetool.exe "<ruta completa>\LETO.xml" -nopause`, con el simulador cerrado.
- El código de salida engaña: `0x87E50043` sale aunque haya ido bien. Lo que vale es `_PackageInt\_RPTErrors.xml` vacío y **de ahora**, y los modelos y texturas dentro de `Packages`.
- Avisos que no son un fallo: "Found absolute path in image or buffer uri" (se revisaron los 1.599 modelos y ninguno la lleva) y "Failed to find asset group for file ...\blender\textures\..." (es la copia de trabajo, que no va en el paquete).
- Puede quedarse parado al terminar. Si acaba al instante con código 43, quedan procesos de la vez anterior: `fspackagetool`, `gamelaunchhelper`, `gamingservicesui` o un simulador colgado.
- Si `Community` tiene un enlace a otra carpeta, no borrarlo de forma recursiva: se llevaría los archivos de verdad.

**Mirar en el simulador**
- `camara.py` coloca la vista por coordenadas y cambia la hora. No funciona con la cámara de desarrollador o la de dron puestas.
- Ir despacio: 5 o 6 segundos por vista.
- `medir_suelo.py`: menos de 100 puntos cada vez y nunca recién cargado el vuelo. Tras medir 255 se colgó el equipo; la causa no está demostrada.
- Edificios y árboles que atraviesan los nuestros son del propio simulador: se quitan con las zonas `cleared` de `reference/no_trees.json`, que son del autor.
- Lo que se ve en el simulador manda sobre lo que se ve en Blender. Distinguir siempre "exporta", "compila" y "visto en el simulador".

## Herramientas

Las de modelado están en `reference/tools/3d/`; cada una explica su uso en la cabecera. Los scripts que dibujan cada parcela no van en el repositorio.

| Script | Para qué |
|---|---|
| `exportar.py` | del `.blend` a `ModelLib`, con los materiales, luces y niveles de MSFS. El material se decide por su **nombre** (`_LED`, `_Cristal`, `_Malla`, `_Hojas`, `_Colision`). No hace falta el plugin de Asobo |
| `texturas.py` | de `blender/textures` a `ModelLib/texture`, con su `.png.xml` |
| `revisar.py` | triángulos por nivel, texturas, píxeles por metro y GUID repetidos |
| `niveles.py` | si los niveles cumplen la norma común: vértices, distancia y salto de cada cambio. Sin nombre de objeto, repasa todos |
| `rayos.py` | caras del revés y huecos, vistos desde fuera |
| `triangulos.py` | dibujos del suelo que rellenan de más |
| `colocar.py` | plantilla del script de colocación: se copia a `reference/tools/<objeto>.py` |
| `sin_ruta.py` | quita la ruta personal de los `.blend` |
| `camara.py`, `medir_suelo.py`, `fps.py` | vista, altura del terreno y FPS, con el simulador en vuelo |
| `choque_barrido.py` | rueda el avión contra un objeto para probar su colisión, y lo devuelve |
| `titulos_sim.py` | lista los objetos que trae el simulador |
| `leer_gltf.py` | lo usan los demás para leer un modelo exportado |

```
blender -b --factory-startup blender/leto_<objeto>.blend --python reference/tools/3d/exportar.py -- . LETO_<Objeto> 50,20,5,0
python reference/tools/3d/texturas.py . LETO_<Objeto>
python reference/tools/3d/revisar.py . LETO_<Objeto>
python reference/tools/3d/niveles.py . LETO_<Objeto>
```

Los scripts que colocan cada zona (`saer_buildings.py`, `grupo43_buildings.py`, `motores.py`...) y su orden están en `reference/metodo-de-trabajo.md`.

## Vídeos de avance

Un rótulo por zona, cierre de EOG PRODUCTIONS con su escudo, la misma canción y 20 MB como máximo. Planos lentos, con luz de atardecer y algo de noche. La canción tiene derechos: no entra en el repositorio ni en nada público.

## Antes de dar algo por bueno

- [ ] Comparado con las fotos reales, a la misma distancia.
- [ ] Visto en el simulador por todos los lados, de cerca y alejándose, y de noche si lleva luz.
- [ ] Apoya bien y no estorba a aviones, líneas ni objetos vecinos.
- [ ] `validate.py` da 0 errores y el paquete compila.
- [ ] `revisar.py` y `niveles.py` dicen "todo bien" y `rayos.py` no encuentra caras del revés.
- [ ] Al lado del QRA y de las carpas, no se nota cuál es el flojo.
- [ ] Triángulos por nivel apuntados y FPS medidos antes y después.
- [ ] `.blend` sin rutas personales.
- [ ] Nota escrita, con lo que queda sin comprobar.
- [ ] Visto bueno del autor del aeropuerto. Solo entonces pasa a `msfs2024`.

Más detalle de fuentes, herramientas y trabajo pendiente: `reference/README.md`. Vegetación: `reference/guia-vegetacion.md`. Estudio de niveles de detalle: `reference/estudio-lods.md`.
