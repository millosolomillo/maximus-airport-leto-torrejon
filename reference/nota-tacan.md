# Entrega: TACAN de Torrejón (TJZ)

29-12-2026. Dos objetos: `LETO_TACAN` (antena, torre con plataforma y caseta) y `LETO_TACAN_Luces` (el destello de sus dos balizas). La radioayuda no se toca: ya la escribe `navaids.py`.

## Integración

Integrado en `msfs2024`: el objeto está en `LETO.xml` (lo pone `python reference/tools/tacan.py --write`, que se puede repetir) y el grupo `modelLib` en `PackageDefinitions`. Solo puede haber un `modelLib`: al juntar otras ramas de 3D se queda uno, que recoge todos los modelos. Va en versión 1; con la 0 el editor pide convertirlo y avisa de que está anticuado.

## Modelo

| Triángulos por nivel | `minSize` |
|---|---|
| 7256 / 2732 / 1064 / 426 | 45 / 18 / 5 / 0 |

Texturas `Caseta` y `Equipo` a 2048 y `Baliza_LED` a 64, todas dibujadas por código. Paredes a unos 140-155 píxeles por metro, por debajo de los 300 orientativos del estándar; radomo a 330 y placa a 900. Las dos balizas rojas de la caseta brillan de noche.

**Balizas.** La bombilla brilla de noche con su material, pero mide 10 cm y de lejos ocupa menos de un píxel: desaparecía a poca distancia. Por eso el destello va en un objeto aparte, `LETO_TACAN_Luces`, con un solo nivel (`minSize` 0) y cuatro triángulos de 2 cm enterrados a 100 m para que el simulador lo cuente como grande. Es el sistema de las torres de luz de la plataforma. Luz de tipo farola a 360°, solo de noche y solo destello: no alumbra nada. Intensidad inventada, 500 candelas, en `blender/leto_luces/luces.py`; si se mueve una bombilla, se vuelve a pasar. Visto de noche en el simulador y dado por bueno por el autor.

Se rehace con Blender 5.2 y `blender/leto_tacan/hornea.py`; después, `exportar.py` y `texturas.py` comunes.

## De dónde sale cada dato

**Posición:** la de ENAIRE, la misma de la radioayuda. Cae en el pie de la antena, a menos de 1 m, en imagen reciente y en la ortofoto PNOA de 2009.

**Medido** en una foto del autor, con la escala de la imagen aérea (±5 %):
- Antena de 1 m de ancho y 3,7 m de alto; 9 m hasta la tapa, sin contar lo que tapa la pista. Se han supuesto 15 cm tapados.
- Plataforma de 2,6 m de lado, girada unos 26° respecto a la caseta. Base de 1,7 x 1,7 m.
- Caseta de 5,3 x 5,2 m, alineada con la pista. Siete franjas por pared, tres en la base y tejado a cuadros de 3 x 3.
- Losa de hormigón de 7,1 x 15 m, medida en la imagen aérea: va del frente de la caseta hacia atrás y llega al camino.
- Ventana, caja con rejillas, armario, cajón lateral, canalón, bajante, mástil y balizas.

**Aproximado:** giro de la torre de celosía (sus patas se confunden con la escalera). Las juntas de la losa son inventadas.

**Inventado**
- Cara trasera: puerta, visera y rejilla. La cara noreste sigue las mismas franjas.
- Placa, con el estilo de la del VOR y los datos oficiales (AIP AD 2.19: canal 72X, 112,50 MHz), y avisos de riesgo eléctrico y de emisión de radio. Forma y colores de los avisos, del RD 485/1997.
- Tornillos, uniones, cables, desgaste y suciedad.

El rótulo vertical de una franja blanca no se lee en la foto y no se ha puesto. Tampoco la cuerda baja que hay delante de la caseta.

## Colisión

Cajas en la caseta, la base, la torre, la plataforma y la antena.

## Estado

Compila sin errores. Visto en el simulador y dado por bueno por el autor el 29-12-2026. La losa va nivelada, con 80 cm de canto enterrado.

Sin comprobar: el salto entre niveles de detalle, la colisión con un avión y los FPS.
