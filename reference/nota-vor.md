# Entrega: VOR de Torrejón (DVOR/DME VTZ)

28-12-2026. Dos objetos: `LETO_VOR` (el VOR con su caseta) y `LETO_VOR_Monitor` (el poste rojo y blanco que hay a 100 m). La radioayuda no se toca: ya la escribe `navaids.py`.

## Cómo integrarlo

**Ya integrado en `msfs2024`**: `python reference/tools/objetos_3d.py --write` lo vuelve a colocar todo. Lo que sigue queda como referencia.  Hace falta el grupo `modelLib` en `PackageDefinitions`, el mismo de `nota-torres-postes-luz.md` y de la rama `3d-modeling`; solo puede haber uno. Después:

```
python reference/tools/vor.py --write
python reference/tools/validate.py
```

Para `reference/README.md`:

| Script | Qué hace |
|---|---|
| `tools/vor.py` | Coloca el DVOR VTZ y su poste monitor (`--write`; se puede repetir). |

## Modelos

| Modelo | Triángulos por nivel | `minSize` |
|---|---|---|
| `LETO_VOR` | 76760 / 22892 / 7864 / 3540 / 1020 | 90 / 35 / 12 / 4 / 0 |
| `LETO_VOR_Monitor` | 2256 / 236 / 132 / 54 | 50 / 16 / 5 / 0 |

Comparten texturas: `Acero`, `Caseta` y `Equipo` a 2048 y `Malla` a 1024. Para cuidar los FPS se hornean a 4096 y se reducen, y el último nivel va sin malla transparente. La placa de la caseta lleva unos 1.190 píxeles por metro para que se lea de cerca; las paredes, unos 170, por debajo de los 300 orientativos del estándar.

## De dónde sale cada dato

**Posición:** la del AIP (AD 2.19), que coincide con la imagen aérea a unos 2 m.

**Medido**
- Anillo de antenas de 13,3 m entre ejes: en la imagen aérea, y es lo que pide su frecuencia.

**Deducido** de tres fotos hechas desde la carretera (Street View) y de la imagen aérea, solo miradas:
- Malla de 30 m a 5,9 m de altura y viga de celosía de 1 m. Alturas, ±0,5 m.
- Seis pilares a 10 m del centro, y su orientación.
- Caseta de 5,1 x 4,2 x 2,6 m con siete franjas en la cara larga. El fondo podría estar entre 3,3 y 6 m, y el giro puede variar unos 10°.
- 48 antenas más la central: por la separación entre ellas.
- Tubo blanco (antena del DME) y cuatro varillas: su sitio, ±1 m.
- Camino de hormigón de 1,1 m de ancho hacia el sureste, casi a ras de suelo; la separación e inclinación de las losas, inventadas.
- Poste monitor: 7,7 m de alto, ±3 m en posición. Que sirva para vigilar la señal del VOR es una suposición.

**De otros VOR** (fotos de Wikimedia Commons de Pekín, Berlín-Tempelhof y otro sin identificar, solo miradas): forma de las antenas, malla de alambre y cables por debajo.

**Inventado**
- Perfiles, uniones, tornillos, bandejas de cables y bases.
- Escalera con aros de protección: en las fotos hay algo vertical ahí, sin que se distinga qué es.
- Puerta y su lado, visera, rejillas, bajante, caja eléctrica y segundo aparato de aire. El primero está donde se ve una mancha gris.
- Placa con el nombre y la frecuencia, y señal de riesgo eléctrico.
- Antena de la punta del poste monitor, su caja y sus cables.
- Desgaste y suciedad.

No lleva luces: ni las fotos ni el AIP indican que las tenga.

Todas las texturas son propias. Ninguna foto ni imagen aérea está en los archivos.

## Colisión

Cajas en la caseta, los seis pilares y el poste monitor. La malla no lleva, para que la cámara libre pueda pasar por debajo.

## Qué falta

- Visto en el simulador el 29-12-2026. El camino asomaba hasta unos 20 cm porque el terreno baja 22 cm (medido en el simulador): las losas ya siguen la caída, pero **esa corrección aún no se ha compilado ni visto**.
- Comprobar que apoya bien: está modelado sobre suelo llano, con las bases enterradas 0,7-0,9 m. Lo más delicado es el camino, que llega a 22 m del centro.
- Ver cómo dibuja el simulador la malla de alambre, que usa transparencia por mezcla.
- Probar la colisión con un avión.
- Compararlo al lado del búnker QRA y las carpas.
