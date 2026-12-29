# Entrega: recinto de radio del INTA

29-12-2026. Tres objetos: `LETO_INTA_Torre` (torre con antenas, puesta tres veces), `LETO_INTA_Nave` (nave de cubierta curva) y `LETO_INTA_Caseta` (caseta de ladrillo). Están al noroeste de la pista, en 40.4961 N, 3.4551 W.

## Integración

Integrado en `msfs2024`: los cinco objetos y la zona sin edificios están en `LETO.xml`. Para repetirlo, en este orden:

```
python reference/tools/no_trees.py --write
python reference/tools/inta_radio.py --write
python reference/tools/validate.py
```

El primero quita los edificios y árboles que pone el simulador en ese sitio (zona "INTA radio site" de `no_trees.json`). El segundo coloca los cinco objetos. Los dos se pueden repetir.

## De dónde sale cada dato

De una foto hecha desde la zona de la C5, con la cámara resuelta, y de la imagen aérea reciente. Ninguna de las dos está en los archivos.

- **Medido:** sitio de las torres por el pie de su sombra, ajustado 1,4 m con la foto (±1,5 m); planta de la nave (19,5 x 6,4 m) y de la caseta (9,5 x 13 m); altos en la foto (±10 %): 16,4 m el cuerpo de la torre, 17,7 m los brazos, 4 m la nave y 3,1 m la caseta; franjas de la torre, colores, puerta roja y puerta y ventanas blancas del lado de la pista.
- **Deducido:** que son torres de radio, por las antenas y el recinto; la franja roja de abajo, que la nave tapa en la foto; los cuatro brazos en diagonal, porque en la foto solo se ven sus puntas; el tejado azul de la caseta, por la imagen aérea.
- **Inventado:** qué antena va en cada brazo y su forma exacta, el dibujo de la celosía, la escalera y los cables, las caras que no se ven en la foto, la puerta y la marquesina de la caseta, los aparatos de aire, los respiraderos de la nave y las zapatas.
- **Falta:** la valla del recinto y el depósito o antena blanca que asoma sobre la caseta, que puede ser de un camión aparcado delante.

## Modelo

| Triángulos por nivel | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| `LETO_INTA_Torre` | 3336 | 1598 | 640 | 444 |
| `LETO_INTA_Nave` | 720 | 460 | 142 | 82 |
| `LETO_INTA_Caseta` | 306 | 242 | 72 | 38 |

`minSize` 45 / 18 / 5 / 0. Los tres comparten un juego de texturas de 2048 (`LETO_EDI_Equipo`), dibujado por código, con 95 a 230 píxeles por metro: menos que la guía de 300, porque no se ven de cerca. Bases enterradas 60 cm; el terreno cambia menos de 20 cm bajo cada objeto. Colisión: una caja por objeto. Sin luces: en la foto no se distingue ninguna de obstáculo.

Se rehace con Blender 5.2 y `blender/leto_edificios/hornea.py`; después, `exporta.py` y `texturas.py`.

## Estado

Compila. Dado por bueno por ahora por el autor el 29-12-2026. Sin caras del revés en los niveles cercanos y `validate.py` con 0 errores.

Sin comprobar expresamente: el salto entre niveles de detalle, la colisión con un avión y los FPS.
