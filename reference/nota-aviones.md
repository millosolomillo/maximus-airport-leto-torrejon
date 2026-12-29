# Aviones expuestos de la zona de naves (LETO_Avion_*)

Cuatro aviones entre los dos hangares grandes: F-86F (6-098 / C.5-98), F-104G (104-12 / C8-12), RF-4C (12-64 / CR12-55) y F-4C (12-15 / C.12-19).

## Que se entrega
- `PackageSources/ModelLib/LETO_Avion_F86F`, `_F104G`, `_RF4C`, `_F4C` y sus texturas de `ModelLib/texture/`
- `blender/leto_aviones.blend` y sus texturas
- `reference/tools/aviones.py`, que los coloca (4 objetos, se puede repetir)

## Datos y de donde salen
- **Medido** en la imagen aerea de 2026 (solo mirada): posicion de cada uno (unos 0,5 m) y rumbo (unos 3 grados). El F-104G y los dos F-4 estan sobre sus ruedas; el F-86F, en alto.
- **Publicado**: largo, envergadura y alto de cada tipo. Los largos y envergaduras visibles en la imagen cuadran.
- **Visto en fotos oficiales** del Ejercito del Aire (2018, «Aviones historicos del Ala 12»; solo miradas): esquema, matriculas, emblema, escarapelas y accesorios del F-104G, el F-4C y el RF-4C.
- **F-86F, corregido con fotos de 2026** hechas junto al avion (solo miradas): C.5-98 / 6-098, en alto y morro arriba sobre tres soportes negros, tren recogido, banda blanca en el morro, vientre caqui. **Deducido** de ellas: 27 grados de inclinacion, soportes de 6 m delante y 4,6 m detras.
- **Deducido** de las fotos: secciones del fuselaje, cabinas, tren, bahias, toberas y cristales.
- **Inventado**: el dibujo exacto del camuflaje del F-4C fuera del morro y la toma de aire, el costado derecho y la panza de todos, el interior de las cabinas (sencillo), los registros y remaches, y las letras pequeñas (renglones sin texto). Las alas llevan el mismo dibujo a los dos lados.
- Emblemas, escarapelas y numeros dibujados desde cero. Ninguna foto entra en el paquete.

## Triangulos por nivel
| Avion | cerca | media | lejos | muy lejos |
|---|---|---|---|---|
| F-4C | 14.348 | 4.520 | 968 | 598 |
| RF-4C | 15.292 | 5.244 | 1.108 | 662 |
| F-104G | 9.436 | 3.792 | 916 | 526 |
| F-86F, con soportes | 5.428 | 2.272 | 672 | 372 |

Un juego de texturas por avion: color y relieve de 4096 x 2048, material de 2048 x 1024. Colision: el volumen del nivel mas lejano.

## Comprobado
- `revisar.py`: «todo bien» en los cuatro. `validate.py`: 0 errores en una copia limpia, tambien junto a naves, suelo y VOR.
- `solapes.py`: ninguna chapa pisa a otra en el nivel cercano; en el segundo nivel de los F-4 quedan unos 110 cm2 en el borde trasero del cristal.
- Mirados en Blender, de cerca y en los niveles lejanos.

## Falta
- La primera version compila y se vio en el simulador el 29-12-2026. Falta compilar y ver el F-86F en alto: apoyo de las ruedas, cristales, brillo, distancia de cada nivel y FPS.
