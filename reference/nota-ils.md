# Entrega: modelos del ILS de la pista 22 (ITJA)

29-12-2026. Seis objetos: `LETO_ILS_LOC` (localizador), `LETO_ILS_Caseta` (la del localizador), `LETO_ILS_GP` (mástil de la senda, mástil corto del DME y su caseta), `LETO_ILS_Equipos` (tres equipos bajos junto a la senda) y dos que solo llevan el destello de las balizas, `LETO_ILS_LOC_Luces` y `LETO_ILS_GP_Luces`.

## Integración

`python reference/tools/ils.py --write` pone los seis en `LETO.xml`; se puede repetir. La radioayuda no se toca: la escribe `runway_aids.py`.

## Posición

- Oficial: localizador, senda y DME, del [Real Decreto 120/2019](https://noticias.juridicas.com/base_datos/Admin/643121-rd-120-2019-de-1-mar-servidumbres-aeronauticas-de-la-base-aerea-de-torrejon.html), artículo 4. El decreto da el mismo punto a la senda y al DME.
- Medido en la imagen aérea reciente: que las dos antenas están ahí (menos de un metro de diferencia), las casetas y los equipos.

## Medidas

- Medido: 14 antenas en 26,2 m, con el canal blanco de cables detrás y la caja en el centro; losa de 6 x 28 m; casetas de 6,2 x 5,7 m con techo oscuro; mástil de la senda de unos 17 m con antenas hacia 6,7, 11 y 15,3 m; mástil corto de unos 6,4 m con la punta blanca y gruesa; planta y alto de los equipos.
- De norma: la separación entre las antenas del localizador (FAA Order 6750.54), que da el mismo ancho que la imagen.
- De fotos de otros aeropuertos, solo como referencia: la forma de las antenas, sus patas y las luces dobles en los extremos.
- Deducido: **que el mástil corto sea la antena del DME**. A favor: el punto del decreto, los 4,75 m que lo separan del mástil de la senda y la punta gruesa. En contra: podría ser un poste de luces de obstáculo, como en Hannover. Una foto desde el suelo lo aclararía.
- Deducido: que el mástil de la senda sea de celosía, sus franjas y el lado de las puertas.
- Inventado: puertas, rejillas, aparatos de aire, avisos, placas (con el formato de la del TACAN y los datos del AIP), el aspecto de los equipos y el fondo de las bases.

## Modelo

| Triángulos por nivel | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| `LETO_ILS_LOC` | 5620 | 1722 | 836 | 570 |
| `LETO_ILS_GP` | 2210 | 876 | 472 | 168 |
| `LETO_ILS_Caseta` | 156 | 148 | 86 | 46 |
| `LETO_ILS_Equipos` | 182 | 122 | 86 | 56 |

Comparten un juego de texturas de 2048 (`LETO_ILS_Equipo`), dibujado por código. Sin transparencias. Las bombillas usan `LETO_TACAN_Baliza_LED`. Colisión simple en cajas.

Se rehace con Blender 5.2 y `blender/leto_ils/hornea.py`; después, `exporta.py`, `texturas.py` y `blender/leto_luces/luces.py`.

## Estado

Sin compilar ni ver todavía en el simulador.
