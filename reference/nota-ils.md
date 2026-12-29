# Entrega: modelos del ILS de la pista 22 (ITJA)

29-12-2026. Seis objetos: `LETO_ILS_LOC` (localizador), `LETO_ILS_Caseta` (la del localizador), `LETO_ILS_GP` (mástil de la senda, mástil corto del DME y su caseta), `LETO_ILS_Equipos` (tres equipos bajos junto a la senda) y dos que solo llevan el destello de las balizas, `LETO_ILS_LOC_Luces` y `LETO_ILS_GP_Luces`.

## Integración

Integrado en `msfs2024`: los seis están en `LETO.xml`, puestos por `python reference/tools/ils.py --write`, que se puede repetir. La radioayuda no se toca: la escribe `runway_aids.py`.

## Posición

- Oficial: localizador, senda y DME, del [Real Decreto 120/2019](https://noticias.juridicas.com/base_datos/Admin/643121-rd-120-2019-de-1-mar-servidumbres-aeronauticas-de-la-base-aerea-de-torrejon.html), artículo 4. El decreto da el mismo punto a la senda y al DME.
- Medido en la imagen aérea reciente: que las dos antenas están ahí (menos de un metro de diferencia), las casetas y los equipos.

## Medidas

- Medido: 14 antenas en 26,2 m, con el canal blanco de cables detrás y la caja en el centro; losa de 6 x 28 m; casetas de 6,2 x 5,7 m con techo oscuro; mástil de la senda de unos 17 m con antenas hacia 6,7, 11 y 15,3 m; mástil corto de unos 6,4 m con la punta blanca y gruesa; planta y alto de los equipos.
- De norma (FAA Order 6750.54): la separación entre las antenas del localizador, que da el mismo ancho que la imagen, y cada antena: siete varillas, unos 2,74 m de largo, a unos 1,83 m del suelo y sobre dos patas.
- De una foto del ILS modelo 2100 de Selex, solo como referencia: la forma de las antenas del localizador (caja de morro redondo) y las de la senda (reflector en V), el mástil de celosía y las luces dobles. Que Torrejón tenga ese modelo es deducido: el Ejército del Aire actualizó en 2013 los localizadores de ese modelo "en varias bases aéreas" ([BOE-B-2013-45072](https://boe.es/boe/dias/2013/11/28/pdfs/BOE-B-2013-45072.pdf)), sin decir cuáles, y el número de antenas y la separación coinciden.
- Deducido: **que el mástil corto sea la antena del DME**. A favor: el punto del decreto, los 4,75 m que lo separan del mástil de la senda y la punta gruesa. En contra: podría ser un poste de luces de obstáculo, como en Hannover. Una foto desde el suelo lo aclararía.
- Deducido: que el mástil de la senda sea de celosía, sus franjas y el lado de las puertas.
- Quitado: la losa suelta detrás del localizador. En la imagen es una marca plana en el asfalto, sin sombra; no es un objeto.
- Inventado: puertas, rejillas, aparatos de aire, avisos, placas (con el formato de la del TACAN y los datos del AIP), el aspecto de los equipos y el fondo de las bases.

## Modelo

| Triángulos por nivel | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| `LETO_ILS_LOC` | 13260 | 4108 | 1958 | 898 |
| `LETO_ILS_GP` | 5046 | 1508 | 682 | 258 |
| `LETO_ILS_Caseta` | 156 | 148 | 86 | 46 |
| `LETO_ILS_Equipos` | 182 | 122 | 86 | 56 |

Comparten un juego de texturas de 2048 (`LETO_ILS_Equipo`), dibujado por código. Sin transparencias. Las bombillas usan `LETO_TACAN_Baliza_LED`. Colisión simple en cajas.

Se rehace con Blender 5.2 y `blender/leto_ils/hornea.py`; después, `exporta.py`, `texturas.py` y `blender/leto_luces/luces.py`.

## Estado

Compila. Visto en el simulador y dado por bueno por el autor el 29-12-2026.

Sin comprobar: la colisión con un avión y los FPS.
