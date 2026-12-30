# Estándar de calidad del modelado 3D — LETO

Lo que tiene que cumplir cualquier objeto 3D del escenario antes de darlo por bueno.

**La referencia son dos modelos ya aprobados: el búnker QRA (`LETO_QRA`) y las carpas de los cazas (`LETO_Caseta_Caza_1` a `_6`).**
Un modelo nuevo se pone al lado de ellos, de cerca y a la misma distancia. Si se nota cuál es el flojo, no está terminado.
**Para edificios con su entorno, la referencia son el SAER y el 43 Grupo** (`LETO_SAER_*` y `LETO_43_*`): cómo se unen con el suelo, los bordillos, las aceras, las vallas y el interior a la vista.

Lo que llevan los modelos de referencia, medido en su nivel más cercano:

| Modelo | Triángulos | Materiales | Texturas, en millones de píxeles |
|---|---|---|---|
| Búnker QRA, con interior | 197.000 | 12 | 101 |
| Hangar del SAER, con interior y equipos | 193.000 | 20 | 280 |
| Hangar del 43 Grupo, con interior y taller | 121.000 | 18 | 230 |
| Carpa de caza | 55.000 | 6 | 57 |
| Generador remolcado | 44.000 | 4 | 47 |
| Torre de control | 22.000 | 6 | 31 |

No son una meta de triángulos: dicen cuánto hizo falta para que aguanten de cerca. Para texturas se toma el QRA: unos 100 millones de píxeles en un edificio principal, la mitad en lo demás. Si se pasa, se justifica en la nota.

## 1. Antes de modelar

1. **Buscar primero en el simulador.** Si ya trae un objeto que sirve (calzos, conos, coches), se usa ese.
2. **Que sea el objeto correcto, no uno parecido.** El generador del juego se descartó por ser un camión: hacía falta uno remolcado y parado.
3. **Si no existe, se modela a este nivel.** Mejor no poner nada que poner algo que se note improvisado.
4. **Trabajar con referencias reales**: fotos del objeto y medidas sobre imagen aérea o plano. Lo que se ponga a ojo se anota como tal.

## 2. Geometría

- **Medidas reales**, en metros.
- **Nada flota.** Cada tirante, tubo, foco o cable llega a la pieza que lo sujeta y se ve cómo se une: placa, abrazadera, tornillos o soldadura.
- **Las piezas se modelan como lo que son.** Un foco tiene carcasa, soporte, cristal y LED o bombilla; un palo doblado no es un foco.
- **Aristas con bisel** en lo que se ve de cerca. En metal y hormigón no hay cantos perfectos.
- **Espesor** en chapas, lonas y marcos que se puedan ver de canto.
- **Sin caras invisibles.** Se revisa por detrás, por debajo y por dentro; las caras solo se ven por su lado bueno.
- **Sin triángulos degenerados** ni caras coplanares que parpadeen. Dos piezas en el mismo plano se recortan o se separan unos milímetros.
- **Nada acaba en el aire.** Un tubo o un cable empieza y termina en algo: caja, brida, pared o suelo.
- **Lo pequeño se revisa pieza a pieza**: puertas, manillas, rótulos, cables, soportes, focos y antenas. Es donde más se mira y donde más fallos han salido.

Cuánto detalle lleva cada parte, según desde dónde se ve:

| Desde | Se modela | Va en la textura |
|---|---|---|
| A pie de avión, menos de 30 m | tornillos, bisagras, manillas, bisel de cantos, juntas de puerta, bajantes con abrazadera, foco con carcasa, marco, reflector y lámpara | grano, arañazos, chorretones, rótulos pequeños |
| Rodando, de 30 a 150 m | marcos, canalones, conductos, escaleras, barandillas, grosor de aleros y chapas | tornillería, juntas, onda fina de la chapa |
| Desde la pista o el aire | volumen, tejado, huecos, antenas y mástiles | todo lo demás |

- **Interior**: si la puerta está abierta, se modela lo que se ve desde fuera, con su estructura, sus luces y equipos creíbles. Si está cerrada, no se hace.
- **Tejado**: con sus aleros, cumbrera, canalones, lucernarios y máquinas. Se ve entero al despegar y al aterrizar.

## 3. Texturas y materiales

- **PBR completo**: color (`ALBD`), oclusión + rugosidad + metal (`COMP`, en R, G y B) y normales (`NORM`). `EMIS` en lo que se ilumina.
- **Oclusión, desgaste y normales horneados** a partir del propio modelo, no un color liso.
- **El desgaste tiene motivo**: suciedad abajo y en los rincones, chorretones por donde cae el agua, pintura saltada en las aristas, polvo en lo horizontal.
- **Rótulos, placas y calcomanías propios**, legibles de cerca. Nada de logotipos ni texturas sin permiso de uso.
- **Lados en potencia de dos.** 4096 en la superficie principal, 2048 en el resto y 1024 en piezas pequeñas.
- **Normales**: en `blender/textures` van en formato OpenGL; en `PackageSources/ModelLib/texture`, en DirectX (verde invertido).
- **Cristales** con material de cristal de MSFS y **superficies grandes** con mapa de detalle, para que no se vean borrosas de cerca.
- **Cada superficie con su propio grano**: hormigón, chapa pintada, lámina de cubierta, yeso, asfalto. Un mapa de detalle por tipo; el del hormigón puesto a todo da el mismo dibujo rugoso.
- **Grano fino y suave.** Con una desviación de 5 a 8 niveles sobre 255 se ve bien; con 12 a 19 parece piel de naranja en el simulador.
- **Hormigón mate.** El suelo de hangar brillante se rechazó dos veces.
- **Ni liso ni igual.** Dos paredes de distinto material se distinguen sin mirar el color, y el desgaste se ve a pie de avión.
- **Una textura, un dueño.** Dos familias de modelos nunca escriben el mismo archivo: así salieron puertas y armarios con la textura de otro hangar.
- **La colocación de las piezas en la textura es parte del modelo.** Si una pieza cambia de tamaño, se vuelve a hornear todo lo que comparte esa textura.

Materiales por tipo, como guía de partida:

| Superficie | Rugosidad | Metal | Relieve y desgaste |
|---|---|---|---|
| Hormigón | alta, mate | no | juntas de encofrado, poros, manchas de agua bajo los bordes |
| Chapa pintada | media | no: manda la pintura | nervio modelado o en normales, pintura saltada en cantos y fijaciones |
| Acero galvanizado | media, desigual | sí | manchas suaves, óxido solo donde se junta agua |
| Lona | alta | no | arrugas en las uniones, polvo arriba |
| Cristal | material de cristal | no | algo de polvo, más abajo |
| Goma y plástico | alta | no | apagado, sin brillo |

Densidad de textura de los modelos aprobados (mediana por superficie):

| Pieza | Píxeles por metro |
|---|---|
| Nave del QRA (muy grande, con mapa de detalle) | 68 |
| Lona de las carpas (con mapa de detalle) | 201 |
| Generador, carrocería | 315 |
| QRA, equipos | 458 |
| Carpas, estructura metálica | 512 |
| Generador, panel de mandos | 1944 |

Como guía: unos 300 o más en lo que se ve a pie de avión, y bastante más en paneles y rótulos.
Las paredes y cubiertas grandes de los hangares van entre 30 y 110, y solo aguantan de cerca porque llevan el mapa de detalle de su superficie. Sin él, lo que se ve de cerca no baja de 300.

## 4. Luces

- **La luz sale de una lámpara modelada**, con su cristal y su textura emisiva. No hay luz sin foco ni foco sin luz.
- **Se encienden solas de noche** (`day_night_cycle`), también la parte emisiva.
- **Color e intensidad creíbles.** Referencia: focos de las carpas, blanco cálido `[1, 0.88, 0.74]`, intensidad 3500 y cono de 125°; foco del QRA, 6000 y 120°.
- **Las mínimas que hagan falta.** Cada carpa tiene ocho focos modelados que brillan, pero solo dos alumbran de verdad.
- **Un rótulo luminoso grande y blanco se quema enseguida.** En el cartel del 43 Grupo, un brillo de 200 era demasiado; se bajó a 30, sin comprobar todavía.
- Se comprueban de día y de noche.

## 5. Niveles de detalle (LOD) y rendimiento

Los niveles son comunes a todo el proyecto. **La tabla por tipo de objeto y las reglas están en `reference/estandar-lods.md`**, y se comprueban con `niveles.py`.

- **El detalle va donde se ve.** Los tornillos solo están en el primer nivel.
- **El salto entre niveles no se debe notar**: misma silueta y mismos colores, y nada grande que desaparezca.
- **Último nivel** con `minSize="0"` y lo más ligero posible, porque es el que se dibuja casi siempre.

Los de los modelos aprobados:

| Modelo | Triángulos por nivel | `minSize` |
|---|---|---|
| `LETO_QRA` (1 en el escenario) | 199k / 79k / 43k / 8k / 3k | 150 / 45 / 18 / 4 / 0 |
| `LETO_TWR` (1) | 22k / 4,6k / 1,3k / 0,7k / 0,5k | 60 / 25 / 10 / 3 / 0 |
| `LETO_TWR_EDIF` (1) | 9,5k / 2,8k / 1,6k / 0,3k | 60 / 25 / 8 / 0 |
| `LETO_TWR_Entorno` (1) | 33k / 9,4k / 2,1k | 75 / 24 / 0 |
| `LETO_Caseta_Caza_*` (24) | 55k / 10,7k / 2,3k / 0,3k | 50 / 20 / 5 / 0 |
| `LETO_Generador` (7) | 44k / 9,7k / 3,7k / 0,6k | 40 / 14 / 2 / 0,5 |

Son anteriores a la tabla común. El QRA, las carpas y el generador no dan saltos de más; la torre, su edificio y su entorno tienen saltos por corregir.
Cuanto más se repite un objeto, más importa que los niveles lejanos sean ligeros.

## 6. Colocación en el escenario

- **Sigue el suelo.** Lo largo se inclina con la plataforma, no se deja nivelado ni se confía en `snapToNormal`: en 21 m quedaban patas en el aire y otras hundidas.
- **Se mide el suelo del simulador bajo cada apoyo** y la pendiente va dentro del modelo. Si cambia mucho de un sitio a otro, se hacen variantes. Las carpas usan seis y ajustan a 2,5 cm.
- **La base entra un poco en el suelo** (unos 30 cm en las carpas) para que nunca se vea hueco.
- **Las líneas y los stands del autor no se mueven.** Si algo no cuadra, se mueve el objeto 3D. Solo se tocan si se pide de forma expresa.
- **El terreno se dibuja por encima de cualquier suelo del modelo que quede más bajo.** En un edificio abierto, el suelo interior va por encima del punto más alto medido debajo, y el salto lo tapan una zapata y una rampa.
- **No estorba.** Se mide el hueco con el avión en su stand, con las líneas de rodaje y con los objetos vecinos. Con un F-18 en la carpa quedan 0,79 m entre ala y pata en el peor caso.
- **Colisión simple y aparte**: solo donde un avión chocaría de verdad. En las carpas, las patas; el paso queda libre.

### Unión con el suelo

El listón son el SAER y el 43 Grupo.

- **El suelo nuevo empieza en los mismos vértices que el del autor** y sigue con su superficie, su escala de textura, su rumbo y su color. No se toca lo suyo.
- **La losa llega hasta la hoja de la puerta**, sin franja de tierra ni de hierba en medio.
- **Bordillo donde hay hierba, y nunca donde se juntan dos firmes.** Sigue el terreno medido.
- **Entre dos superficies hay un borde de verdad**: bordillo, junta, canto roto o franja de tierra con textura. Nada de manchas anchas difuminadas.
- **Alrededor del edificio pasa algo**: acera o zócalo, suciedad al pie, rejilla, arqueta. No sale de la hierba sin más.

## 7. Objetos que pueden ocupar un stand

- **Si la persona aparece en el stand, el objeto se quita**, y vuelve cuando se aleja. Un objeto fijo del escenario no lo hace solo: los F-18 los crea un módulo (`tools/fighter_aircraft.py`).
- **Aparcado quiere decir apagado**: sin luces, sin motores y frenado.
- **No se copian archivos de otros paquetes.** Se llaman por su título y, si no están instalados, el sitio queda vacío.
- Los F-18 de las MTL de IVAO tienen menos detalle que este estándar; se aceptaron así como aviones de ambiente.

## 8. Archivos

- **Nombres**: `LETO_<Objeto>` para el modelo, `LETO_<Objeto>_LOD00.gltf` para cada nivel y `LETO_<Objeto>_<Parte>_ALBD.png` para las texturas.
- **Fuente editable** en `blender/`, con sus texturas en `blender/textures/` y rutas relativas.
- **GUID propio y único** en cada modelo; no cambia al volver a exportar.
- **Las posiciones se escriben con un script** de `reference/tools` que se pueda repetir, no a mano.
- **Un solo grupo del paquete genera las texturas.** Con dos (`modelLib` y `modelLibTextures`) chocaron al compilar y el escenario cargó sin suelo y con árboles por todas partes.

## 9. Lista antes de darlo por bueno

- [ ] Comparado con el QRA y las carpas, de cerca y con la misma luz.
- [ ] Visto por delante, por detrás, por dentro y por debajo: sin huecos, sin piezas sueltas, sin caras invisibles.
- [ ] Focos con cristal y LED o bombilla; vistos de noche.
- [ ] Texturas en potencia de dos y nítidas a pie de avión.
- [ ] Niveles de detalle según la tabla común, `niveles.py` sin fallos y sin saltos al alejarse.
- [ ] Piezas pequeñas revisadas una a una: nada al aire y ninguna textura que no sea la suya.
- [ ] El suelo llega a las puertas y cada borde tiene su remate.
- [ ] Apoya bien en todos los puntos, en cada sitio donde se ha puesto.
- [ ] No toca aviones, líneas de rodaje ni objetos vecinos.
- [ ] `python reference/tools/validate.py` da 0 errores y el paquete compila sin errores.
- [ ] Visto en el simulador, no solo en Blender. Si no se ha podido, se dice.
