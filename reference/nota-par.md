# Entrega: radar PAR de Torrejón y sus casetas

29-12-2026. Cinco objetos: `LETO_PAR` (antena, plataforma de servicio, caseta a rayas, armarios y losa), `LETO_PAR_Caseta_Blanca` (con su depósito amarillo), `LETO_PAR_Caseta_Beis` y `LETO_PAR_Caseta_Ladrillo`. Las dos últimas se repiten a lo largo de la pista. El quinto, `LETO_PAR_Luces`, solo lleva el destello de la baliza.

## Integración

`python reference/tools/par.py --write` pone los 18 objetos en `LETO.xml`; se puede repetir. El grupo `modelLib` ya está en `PackageDefinitions`.

## Qué es

- El AIP (AD 2.18) dice que Torrejón GCA tiene PAR y ASR, sin decir dónde ni qué modelo.
- Por la forma es un AN/GPN-22: reflector de tres por tres cuadros, brazo por encima y celosía detrás. Lo respalda que el perfil publicado de esa antena, puesto sobre la foto de Torrejón, da la misma escala que se midió por otro lado (1 %). No hay documento que lo diga.
- Fuentes de la forma, solo como referencia: [foto de la USAF en Elmendorf, Alaska](https://www.dvidshub.net/image/6378719/3rd-oss-hosts-par-decommissioning) (dominio público), [foto de frente en radartutorial.eu](https://www.radartutorial.eu/02.basics/en/rp32.en.html) (con derechos: no se copia nada de ella) y la ecuación del reflector en el informe [ADA048964](https://archive.org/details/DTIC_ADA048964), figura 4 y ecuación 12.

## Medidas

De dos fotos hechas desde fuera de la base (±5 %) y de la imagen aérea reciente.

- Medido: posición de la antena (con la torre y las casetas como referencia), plantas de la losa, de las casetas y de los tejados, alturas, colores y franjas de las caras que se ven.
- Medido: caseta a rayas de 5 x 5,3 m; blanca de 2,6 x 5 m; beis de 2,9 x 7 m; ladrillo de 3,6 x 8,1 m.
- Medido con las fotos del mismo modelo de antena: reflector de unos 5,2 m de ancho (±0,2) por 4 m de alto siguiendo su curva; brazo de 1 m de ancho por 0,5 de canto; cabeza (caja con nervios y el frente inclinado, cuerpo bajo hacia un lado que se cierra en diagonal hasta el brazo, y una toma de aire inclinada a cada lado) con unos 10 cm de error. La cámara de cada foto se resolvió con los cruces de los cuadros y las esquinas de la cabeza.
- De las dos fotos de Torrejón: las franjas de la caseta, con la corta de arriba; la greca, que empieza en blanco junto a la esquina; el rojo oscuro; y la luz roja en un mástil fino, en la esquina trasera del techo de la cabeza. En la foto de Alaska parece salir de la punta del brazo, pegada a la cabeza, a menos de medio metro; se ha dejado donde está por decisión del autor.
- Deducido: que mira a la aproximación de la 22, casi paralela a la pista (foto e imagen aérea, ±3°), el sitio de la plataforma y de los armarios en la losa, y el de la jaula de equipos.
- Inventado: la parte de atrás de la cabeza, el fondo de las capotas, las caras de las casetas que no se ven en las fotos (con la puerta de la caseta a rayas), la forma de los armarios, la canaleta de cables, las juntas de las losas, los avisos y la placa (con el formato de la del TACAN; el modelo de radar que pone es el deducido, y la banda y el fabricante son los que da radartutorial.eu para ese modelo).
- Falta: otra caseta junto al camino, tapada por el PAR en las fotos, y la caseta beis del foso más cercano a la 04, que no se distingue.

## Modelo

| Triángulos por nivel | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| `LETO_PAR` | 4409 | 2431 | 615 | 302 |
| `LETO_PAR_Caseta_Blanca` | 392 | 270 | 84 | 72 |
| `LETO_PAR_Caseta_Beis` | 134 | 124 | 44 | 34 |
| `LETO_PAR_Caseta_Ladrillo` | 506 | 366 | 96 | 56 |

Los cuatro comparten dos juegos de texturas de 2048 (`LETO_PAR_Equipo` y `LETO_PAR_Casetas`), dibujados por código. Sin transparencias. La bombilla usa la textura `LETO_TACAN_Baliza_LED`. El relieve de la chapa es casi nulo, porque en el simulador se exagera. Las bases van enterradas unos 60 cm; el terreno cambia menos de 30 cm bajo cada una.

**Baliza.** La bombilla brilla de noche con su material, pero mide 10 cm y de lejos ocupa menos de un píxel: desaparecía a poca distancia. Por eso el destello va en un objeto aparte, `LETO_PAR_Luces`, con un solo nivel (`minSize` 0) y cuatro triángulos de 2 cm enterrados a 100 m para que el simulador lo cuente como grande. Es el sistema de las torres de luz de la plataforma. Luz de tipo farola a 360°, solo de noche y solo destello: no alumbra nada. Intensidad inventada, 500 candelas, en `blender/leto_luces/luces.py`; si se mueve una bombilla, se vuelve a pasar. **La baliza encendida está sin ver en el simulador.**

Se rehace con Blender 5.2 y `blender/leto_par/hornea.py`; después, `exporta.py` y `texturas.py`.

## Estado

La primera versión se vio en el simulador el 29-12-2026: apoya bien y la orientación es buena. Después se rehicieron la cabeza, el codo, los colores y la caseta, y se añadió la placa: **esta versión está sin compilar ni ver en el simulador.**
