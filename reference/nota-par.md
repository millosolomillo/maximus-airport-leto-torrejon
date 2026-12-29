# Entrega: radar PAR de Torrejón y sus casetas

29-12-2026. Cuatro objetos: `LETO_PAR` (antena, plataforma de servicio, caseta a rayas, armarios y losa), `LETO_PAR_Caseta_Blanca` (con su depósito amarillo), `LETO_PAR_Caseta_Beis` y `LETO_PAR_Caseta_Ladrillo`. Las dos últimas se repiten a lo largo de la pista.

## Integración

`python reference/tools/par.py --write` pone los 17 objetos en `LETO.xml`; se puede repetir. El grupo `modelLib` ya está en `PackageDefinitions`.

## Qué es

- El AIP (AD 2.18) dice que Torrejón GCA tiene PAR y ASR, sin decir dónde ni qué modelo.
- Por la forma es un AN/GPN-22: reflector de tres por tres cuadros, brazo por encima y celosía detrás, igual que el de Elmendorf (Alaska) en las [fotos de la USAF](https://www.dvidshub.net/image/6378719/3rd-oss-hosts-par-decommissioning), de dominio público. No hay documento que lo confirme para Torrejón.

## Medidas

De dos fotos hechas desde fuera de la base (±5 %) y de la imagen aérea reciente.

- Medido: posición de la antena (con la torre y las casetas como referencia), plantas de la losa, de las casetas y de los tejados, alturas, colores y franjas de las caras que se ven.
- Medido: antena de unos 6,5 m de alto; reflector de 3,85 m de ancho y 4 m de alto; caseta a rayas de 5 x 5,3 m; blanca de 2,6 x 5 m; beis de 2,9 x 7 m; ladrillo de 3,6 x 8,1 m.
- Deducido: que apunta a la aproximación de la 22, el sitio de la plataforma y de los armarios en la losa, y el de la jaula de equipos.
- Inventado: las caras que no se ven en las fotos (con la puerta de la caseta a rayas), la forma de los armarios, la canaleta de cables, las juntas de las losas y los avisos.
- Falta: otra caseta junto al camino, tapada por el PAR en las fotos, y la caseta beis del foso más cercano a la 04, que no se distingue.

## Modelo

| Triángulos por nivel | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| `LETO_PAR` | 4462 | 2060 | 550 | 268 |
| `LETO_PAR_Caseta_Blanca` | 428 | 286 | 84 | 72 |
| `LETO_PAR_Caseta_Beis` | 134 | 124 | 44 | 34 |
| `LETO_PAR_Caseta_Ladrillo` | 506 | 366 | 96 | 56 |

Los cuatro comparten dos juegos de texturas de 2048 (`LETO_PAR_Equipo` y `LETO_PAR_Casetas`), dibujados por código. Sin luces ni transparencias. Las bases van enterradas unos 60 cm; el terreno cambia menos de 30 cm bajo cada una.

Se rehace con Blender 5.2 y `blender/leto_par/hornea.py`; después, `exporta.py` y `texturas.py`.

## Estado

Exporta bien y pasa las comprobaciones. **Sin compilar ni ver en el simulador.**
