# Parcela de los hangares de prueba de motores

30-12-2026. Todo lo que va de la torre de control a la calle del nordeste: 59 modelos `LETO_PTN_*`, su suelo, bordillos, césped, árboles y vehículos aparcados. También pone el césped y las plantas de alrededor de la torre.

## Integración

`python reference/tools/motores.py --write`, que se puede repetir. Si cambia el suelo, antes `motores_trazado.py`. El suelo va por debajo del del autor, que no se toca. Usa `LETO_Naves_Hierba`, `_Riego`, `_Detalle` y `LETO_Naves_Pasto` por su nombre, sin cambiarlos. Vehículos, árboles y matas, del simulador base.

La calle que la separa del Ala 45 es de `ala45_suelo.py`: en la imagen aérea mide 7 m, como allí. Aquí solo van el bordillo y el césped de este lado; `cede()`, en `motores_trazado.py`, lleva el contorno de esa calle y hay que ajustarlo si cambia.

El hangar de pruebas 1 ocupa el sitio de `LETO_Naves_Banco`, que ya no se coloca.

## Medido, deducido e inventado

- Medido en la imagen aérea (1 m, más o menos) y con las alturas del IGN: contornos, cubiertas, alturas, calles, patios, tuberías, vallas y árboles.
- Medido en el simulador: el terreno de toda la parcela, cada 4 m, y cada 1 o 2 m en los hangares de prueba.
- Deducido por la forma: que los dos edificios del fondo son hangares de prueba de motores (*hush house*). No se ha encontrado foto ni fuente que lo confirme.
- Inventado: fachadas, puertas, ventanas, interiores, la escena del motor, el uso de cada nave, rótulos, juntas, grietas, manchas, matas, el riego y las especies. Los postes no llevan cables.
- El mástil alto de focos no está aquí: es de otro modelo.

## Suelo

- Los modelos con el suelo a la vista (`LETO_PTN_Banco`, `_Escena_1`, `_Escena_2`, `_Oxido`) van de 5 a 16 cm por encima del terreno (`ELEVA`), porque bajo ellos varía hasta 19 cm y asomaba por el suelo. El escalón lo cubren la zapata y la rampa del modelo.
- `LETO_PTN_Borde_1` a `_6` son franjas proyectadas, con transparencia y `drawOrder="APRON"`, que casan la hierba con losas, arcenes y tierra, también en los bordes del autor.

## Modelo

| Triángulos por nivel | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| `LETO_PTN_Azul` | 29645 | 18050 | 15242 | 6600 | 630 | 48 | – |
| `LETO_PTN_Banco` | 127842 | 110622 | 63855 | 49133 | 24553 | 662 | 440 |
| `LETO_PTN_Cobertizo` | 3805 | 1513 | 338 | 148 | – | – | – |
| `LETO_PTN_Escena_1` | 99267 | 88649 | 68786 | 26499 | 3046 | – | – |
| `LETO_PTN_Escena_2` | 153563 | 133965 | 112666 | 40605 | 5434 | – | – |
| `LETO_PTN_Gemelas` | 9169 | 4247 | 753 | 423 | – | – | – |
| `LETO_PTN_Hangar_1` | 53875 | 28711 | 24404 | 15773 | 716 | 104 | – |
| `LETO_PTN_Hangar_2` | 58600 | 28027 | 22620 | 13428 | 606 | 92 | – |
| `LETO_PTN_Larga` | 29032 | 15431 | 12272 | 8578 | 606 | 48 | – |
| `LETO_PTN_Naranja` | 39610 | 22910 | 19646 | 14352 | 808 | 88 | – |
| `LETO_PTN_Nave` | 28482 | 16833 | 12919 | 7418 | 660 | 48 | – |
| `LETO_PTN_Oxido` | 10126 | 5673 | 3214 | 232 | – | – | – |
| `LETO_PTN_Parque` | 98709 | 48153 | 41637 | 24999 | 3628 | 348 | – |
| `LETO_PTN_Patio` | 20940 | 10441 | 2442 | 1029 | – | – | – |
| `LETO_PTN_Rojiblanca` | 9313 | 4448 | 650 | 248 | – | – | – |

Texturas propias de 4096, compartidas por familias (`LETO_PTN_*`). Fuente en `blender/leto_ptn_*.blend`.

## Estado

Compila sin errores. La segunda versión se vio en el simulador el 29-12-2026; las correcciones de esta tercera están sin ver.

Sin comprobar: **que las franjas de borde se dibujen bien en el simulador**, los suelos subidos, las luces de noche, los FPS y la colisión con un avión.
