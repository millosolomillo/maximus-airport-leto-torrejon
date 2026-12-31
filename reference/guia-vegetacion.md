# Vegetación y colores del suelo en LETO

Para que toda la base parezca un solo sitio. Sale de la parcela del museo del Ala 12 (`LETO_Naves_*`) y de la del Ala 45, compiladas y vistas en el simulador. `CLAUDE.md` manda sobre este texto.

## Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Catálogo de plantas del juego: `specieName`, `modelGUID`, alto, copa, si pierde la hoja | `reference/catalogo-plantas.md` |
| Texturas `LETO_Naves_Hierba*`, `_Riego*`, `_Hojas*` | `PackageSources/ModelLib/texture/` |
| Mata de hierba alta `LETO_Naves_Pasto` | `PackageSources/ModelLib/` |
| Scripts que colocan las plantas | `reference/tools/naves_verde.py` y `ala45_verde.py`, con su `.txt` |

Los scripts que dibujan la hierba, la malla y el reparto son de cada parcela y no están en el repositorio.

## Decisiones ya tomadas

Son las de la rama `3d-objetos`, para que todas las parcelas casen. El autor puede cambiarlas, pero entonces hay que cambiarlas en todas.

1. **Una sola hierba para todo el año:** ocre con manchas verdosas suaves, más verdes en unas zonas que en otras. Punto medio entre la imagen de verano (ocre) y la de invierno (dos tercios verdosa): alrededor del 40 % de verde. El verde uniforme se probó y desentonaba con el terreno de MSFS.
2. **Verde vivo solo con riego:** jardines junto a edificios, isletas y parterres con bordillo. Qué parterre tiene riego se puede inventar; anótalo.
3. **Plantas nativas del juego siempre que existan.** No modeles árboles.
4. **La hierba alta, al pie de los troncos,** donde no llega la segadora. **Ninguna suelta en el césped que da a la plataforma.**
5. **Detalle donde se mira rodando.** Lo que no se ve desde la cabina va ligero.
6. **Coches: los del juego base.** Los modelados a mano se rechazaron.

## 1. Hierba

| Textura | Media sRGB | Tamaño real |
|---|---|---|
| `LETO_Naves_Hierba_ALBD` (campo) | 98, 87, 58 | baldosa de 6 m |
| `LETO_Naves_Riego_ALBD` (regada) | 84, 90, 53 | baldosa de 6 m |
| `LETO_Naves_Hierba_Detalle_ALBD` (manchas) | 128 = neutro | 288 m por vuelta |
| `LETO_Naves_Hierba_NORM`, `_COMP` | comunes a las dos | baldosa de 6 m |

- Material: `ASOBO_material_detail_map` con `detailColorTexture` = manchas, `UVScale` = 1/48 y `blendThreshold` = 0.001. Multiplica sobre el albedo.
- En el simulador, el color sale más claro que en la textura. Referencias en captura: terreno vecino 106, 91, 82; nuestro césped antiguo, rechazado, 144, 144, 99. Ajusta comparando capturas, no renders de Blender.
- **Las UV, continuas para toda la parcela.** Si cada trozo de malla las empieza en su centro, se ven las costuras.
- La baldosa no puede tener variación de baja frecuencia: desde el aire dibuja una cuadrícula.
- Manchas con contraste bajo. Muy marcadas parecían camuflaje.

## 2. Malla de césped

- `ProjectedMesh`, `surface="GRASS"`, `priority="0"`, `groundMerging="FALSE"`, con el modelo a `heading` = rumbo de la parcela + 270 en nuestro sistema de ejes.
- **Trozos de 226 x 148 m como mucho.** Una malla única de 680 m no se dibujaba. La causa exacta no está demostrada.
- **Los `Apron` tapan las mallas proyectadas.** Donde haya césped, el `Apron` de tierra lleva `opacity="1"` (de 255): no se ve y sigue quitando los árboles que genera el simulador. Con `drawSurface="FALSE"` los árboles volvían.
- `drawOrder="APRON"` dibuja el césped encima del pavimento, **pero se transparentan las juntas de las losas.** En la parcela del museo aún quedan tres trozos así. La solución prevista, recortar el pavimento bajo el jardín, **está sin hacer**.
- Junto a la plataforma no hay bordillo: el césped queda a ras, con una franja de tierra gastada de 0,25 a 1 m.
- Un `Polygon` con `BiomeName` no da césped: siembra árboles y tocones al azar, también sobre las calles.

## 3. Árboles

```xml
<Tree displayName="ETIQUETA nombre" specieName="PinusPinaster" modelGUID="{...}" lat="" lon="" altitude="" heading="" scale="" snapToGround="TRUE"/>
```

- **`altitude` en metros y con la altura real del terreno.** Con 0 no aparecen, aunque lleve `snapToGround`.
- `scale` = alto real / alto del catálogo. Funciona desde 0,15.
- Preferidos: `Pinaster 3` (hace de piñonero), `Pino pinaster`, `Roble 1`, `Roble bosque`, `Roble joven`, `Cerezo`, `Olivo joven`, `Abeto`, cedros. En cunetas, `Sauce` y `Sauce 2`.
- El ciprés mide 60 m a escala 1: usa de 0,15 a 0,25.
- No hay encina: usa `Olivo` reducido. `QuercusIlex` sale con el modelo del cerezo y pierde la hoja.
- Tienen colisión: uno puesto sobre una avioneta la volcó. Nunca donde se rueda.

**Método:**
1. Sitio y altura del láser del IGN (CC BY 4.0).
2. Compruébalo en la imagen aérea actual, que es de invierno. Sin copa ni sombra, ese árbol ya no existe: fuera. El láser y la foto de 2009 traen muchos así.
3. Clasifica: pelado = hoja caduca; verde oscuro con sombra redonda = pino; sombra estrecha y alta = abeto o ciprés. La primera línea, la que se ve rodando, copa a copa. El interior, por color.
4. Mezcla dos o tres modelos por tipo y gíralos al azar, con semilla fija.
5. Filtra: la copa no entra en edificios; el tronco no cae en pavimento, ni a menos de 2,2 m de una farola, ni a menos de 2,4 m de otro árbol.

Las imágenes aéreas y las fotos solo se miran. No entran en el paquete.

## 4. Matas

- `LETO_Naves_Pasto` mide unos 3,5 m de ancho a escala 1. Triángulos: 256 / 112 / 40.
- De nuestras 1.145, unas dos de cada tres van junto a árboles:

| Dónde | Escala | Cuántas |
|---|---|---|
| al pie del tronco, en el campo | 0,38 a 0,62 | en 9 de cada 10 árboles |
| bajo copa de más de 2,2 m de radio | 0,30 a 0,55 | 0, 1 o 2 más |
| al pie del tronco, con riego | 0,30 a 0,40 | en la mitad de los árboles |
| cunetas, zanjas y arcenes | 0,55 a 1,05 | pocas; ninguna con riego ni en el césped de la plataforma |

- `<UseInstancing/>`, `snapToNormal="TRUE"` e `imageComplexity="DENSE"` en las pequeñas.
- **Comprueba el césped con la anchura de la mata** (radio 1,75 m por la escala), no con su centro. Con el centro, se salían al asfalto.
- Del juego: `Enebro` en jardines, `Artemisa 1` y `2` en el campo (radio 0,8 m por la escala). Van como `SceneryObject` con `LibraryObject`.
- `Hedge`, `Grass` y `Floweringplant` aparecen en el editor, pero son de complementos. No los uses.
- **Las hojas planas, con dos caras simples y las mismas normales.** Con `doubleSided` salen negras por detrás.

## 5. Tintes de los `Apron`

Con los dos materiales del autor. El simulador los aclara entre 1,2 y 1,4 veces.

| Suelo | Material | Tinte |
|---|---|---|
| hormigón | piedra | 128, 120, 110 |
| asfalto nuevo | asfalto | 55, 57, 60 |
| asfalto viejo | asfalto | 101, 105, 106 |
| grava | piedra | 126, 113, 95 |
| acera | piedra | 152, 146, 136 |
| borde gastado del césped | piedra | 92, 79, 60 |

## 6. FPS

Con 632 árboles y 94 matas del juego y 1.145 matas propias, medimos entre 56 y 62 FPS, como antes de ponerlos. Es un solo equipo, y potente: no garantiza nada en otros. Mide antes y después en los mismos puntos.

## 7. Convivencia entre parcelas

- `LETO_Naves_Hierba*`, `LETO_Naves_Riego*`, `LETO_Naves_Hojas*` y `LETO_Naves_Pasto` se usan **por su nombre, sin cambiarlos, copiarlos ni renombrarlos**: el paquete lleva una sola copia.
- El GUID de un modelo es `uuid5(NAMESPACE_URL, "maximus-airport-leto-torrejon/" + nombre)`.

## 8. Antes de decir que está terminado

Distingue siempre "exporta", "compila" y "visto en el simulador", y anota qué es medido, deducido o inventado.

- [ ] Desde el aire, la parcela se funde con el terreno vecino y no hay cuadrícula.
- [ ] A ras de suelo y rodando: ninguna mata en el asfalto, ningún árbol flotando ni dentro de un edificio.
- [ ] Visto en invierno, en verano y de noche.
- [ ] FPS medidos antes y después.
- [ ] `validate.py` da 0 errores.
