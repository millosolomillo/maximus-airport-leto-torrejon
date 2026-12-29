# Estándar de calidad del modelado 3D — LETO

Lo que tiene que cumplir cualquier objeto 3D del escenario antes de darlo por bueno.

**La referencia son dos modelos ya aprobados: el búnker QRA (`LETO_QRA`) y las carpas de los cazas (`LETO_Caseta_Caza_1` a `_6`).**
Un modelo nuevo se pone al lado de ellos, de cerca y a la misma distancia. Si se nota cuál es el flojo, no está terminado.

## 1. Antes de modelar

1. **Buscar primero en el simulador.** Si ya trae un objeto que sirve (calzos, conos, coches), se usa ese.
2. **Que sea el objeto correcto, no uno parecido.** El generador del juego se descartó por ser un camión: hacía falta uno remolcado y parado.
3. **Si no existe, se modela a este nivel.** Mejor no poner nada que poner algo que se note improvisado.
4. **Trabajar con referencias reales**: fotos del objeto y medidas sobre imagen aérea o plano. Lo que se ponga a ojo se anota como tal.

## 2. Geometría

- **Medidas reales**, en metros.
- **Nada flota.** Cada tirante, tubo, foco o cable llega a la pieza que lo sujeta y se ve cómo se une: placa, abrazadera, tornillos o soldadura.
- **Las piezas se modelan como lo que son.** Un foco tiene carcasa, soporte, cristal y LED o bombilla; un palo doblado no es un foco.
- **Aristas con bisel** en lo que se ve de cerca. En metal y hormigón no hay cantos perfectos.
- **Espesor** en chapas, lonas y marcos que se puedan ver de canto.
- **Sin caras invisibles.** Se revisa por detrás, por debajo y por dentro; las caras solo se ven por su lado bueno.
- **Sin triángulos degenerados** ni caras coplanares que parpadeen.

## 3. Texturas y materiales

- **PBR completo**: color (`ALBD`), oclusión + rugosidad + metal (`COMP`, en R, G y B) y normales (`NORM`). `EMIS` en lo que se ilumina.
- **Oclusión, desgaste y normales horneados** a partir del propio modelo, no un color liso.
- **El desgaste tiene motivo**: suciedad abajo y en los rincones, chorretones por donde cae el agua, pintura saltada en las aristas, polvo en lo horizontal.
- **Rótulos, placas y calcomanías propios**, legibles de cerca. Nada de logotipos ni texturas sin permiso de uso.
- **Lados en potencia de dos.** 4096 en la superficie principal, 2048 en el resto y 1024 en piezas pequeñas.
- **Normales**: en `blender/textures` van en formato OpenGL; en `PackageSources/ModelLib/texture`, en DirectX (verde invertido).
- **Cristales** con material de cristal de MSFS y **superficies grandes** con mapa de detalle, para que no se vean borrosas de cerca.

Densidad de textura de los modelos aprobados (mediana por superficie):

| Pieza | Píxeles por metro |
|---|---|
| Nave del QRA (muy grande, con mapa de detalle) | 68 |
| Lona de las carpas (con mapa de detalle) | 201 |
| Generador, carrocería | 315 |
| QRA, equipos | 458 |
| Carpas, estructura metálica | 512 |
| Generador, panel de mandos | 1944 |

Como guía: unos 300 o más en lo que se ve a pie de avión, y bastante más en paneles y rótulos.

## 4. Luces

- **La luz sale de una lámpara modelada**, con su cristal y su textura emisiva. No hay luz sin foco ni foco sin luz.
- **Se encienden solas de noche** (`day_night_cycle`), también la parte emisiva.
- **Color e intensidad creíbles.** Referencia: focos de las carpas, blanco cálido `[1, 0.88, 0.74]`, intensidad 3500 y cono de 125°; foco del QRA, 6000 y 120°.
- **Las mínimas que hagan falta.** Cada carpa tiene ocho focos modelados que brillan, pero solo dos alumbran de verdad.
- Se comprueban de día y de noche.

## 5. Niveles de detalle (LOD) y rendimiento

- **Al menos cuatro niveles** en objetos con detalle; en piezas sencillas (marquesina, bordillo) bastan dos o menos.
- **El detalle va donde se ve.** Los tornillos solo están en el primer nivel, y cada nivel se reduce mucho respecto al anterior.
- **El salto entre niveles no se debe notar**: misma silueta y mismos colores.
- **Último nivel**: `minSize="0"` si el objeto forma parte del paisaje; un valor pequeño si puede desaparecer de lejos.

| Modelo | Triángulos por nivel | `minSize` |
|---|---|---|
| `LETO_QRA` (1 en el escenario) | 199k / 79k / 43k / 8k / 3k | 150 / 45 / 18 / 4 / 0 |
| `LETO_TWR` (1) | 22k / 4,6k / 1,3k / 0,7k / 0,5k | 60 / 25 / 10 / 3 / 0 |
| `LETO_TWR_EDIF` (1) | 9,5k / 2,8k / 1,6k / 0,3k | 60 / 25 / 8 / 0 |
| `LETO_TWR_Entorno` (1) | 33k / 9,4k / 2,1k | 75 / 24 / 0 |
| `LETO_Caseta_Caza_*` (24) | 55k / 10,7k / 2,3k / 0,3k | 50 / 20 / 5 / 0 |
| `LETO_Generador` (7) | 44k / 9,7k / 3,7k / 0,6k | 40 / 14 / 2 / 0,5 |

Cuanto más se repite un objeto, más importa que los niveles lejanos sean ligeros.

## 6. Colocación en el escenario

- **Sigue el suelo.** Lo largo se inclina con la plataforma, no se deja nivelado ni se confía en `snapToNormal`: en 21 m quedaban patas en el aire y otras hundidas.
- **Se mide el suelo del simulador bajo cada apoyo** y la pendiente va dentro del modelo. Si cambia mucho de un sitio a otro, se hacen variantes. Las carpas usan seis y ajustan a 2,5 cm.
- **La base entra un poco en el suelo** (unos 30 cm en las carpas) para que nunca se vea hueco.
- **Las líneas y los stands del autor no se mueven.** Si algo no cuadra, se mueve el objeto 3D. Solo se tocan si se pide de forma expresa.
- **No estorba.** Se mide el hueco con el avión en su stand, con las líneas de rodaje y con los objetos vecinos. Con un F-18 en la carpa quedan 0,79 m entre ala y pata en el peor caso.
- **Colisión simple y aparte**: solo donde un avión chocaría de verdad. En las carpas, las patas; el paso queda libre.

## 7. Objetos que pueden ocupar un stand

- **Si la persona aparece en el stand, el objeto se quita**, y vuelve cuando se aleja. Un objeto fijo del escenario no lo hace solo: los F-18 los crea un módulo (`tools/fighter_aircraft.py`).
- **Aparcado quiere decir apagado**: sin luces, sin motores y frenado.
- **No se copian archivos de otros paquetes.** Se llaman por su título y, si no están instalados, el sitio queda vacío.
- Los F-18 de las MTL de IVAO tienen menos detalle que este estándar; se aceptaron así como aviones de ambiente.

## 8. Archivos

- **Nombres**: `LETO_<Objeto>` para el modelo, `LETO_<Objeto>_LOD00.gltf` para cada nivel y `LETO_<Objeto>_<Parte>_ALBD.png` para las texturas.
- **Fuente editable** en `blender/`, con sus texturas en `blender/textures/` y rutas relativas.
- **GUID propio y único** en cada modelo; no cambia al volver a exportar.
- **Las posiciones se escriben con un script** de `reference/tools` que se pueda repetir, no a mano.
- **Un solo grupo del paquete genera las texturas.** Con dos (`modelLib` y `modelLibTextures`) chocaron al compilar y el escenario cargó sin suelo y con árboles por todas partes.

## 9. Lista antes de darlo por bueno

- [ ] Comparado con el QRA y las carpas, de cerca y con la misma luz.
- [ ] Visto por delante, por detrás, por dentro y por debajo: sin huecos, sin piezas sueltas, sin caras invisibles.
- [ ] Focos con cristal y LED o bombilla; vistos de noche.
- [ ] Texturas en potencia de dos y nítidas a pie de avión.
- [ ] Niveles de detalle sin saltos al alejarse.
- [ ] Apoya bien en todos los puntos, en cada sitio donde se ha puesto.
- [ ] No toca aviones, líneas de rodaje ni objetos vecinos.
- [ ] `python reference/tools/validate.py` da 0 errores y el paquete compila sin errores.
- [ ] Visto en el simulador, no solo en Blender. Si no se ha podido, se dice.
