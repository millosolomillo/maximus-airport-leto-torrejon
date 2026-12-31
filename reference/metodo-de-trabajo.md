# Método de trabajo — LETO

Cómo se hace una zona de principio a fin. Sale de las carpas, el QRA, la torre, el SAER, el 43 Grupo y los hangares de motores: lo que ha funcionado y lo que hubo que repetir.
`CLAUDE.md` manda sobre este texto.

## 1. Medir antes de dibujar

- **Un sistema de ejes por zona**, en metros, con su origen y su rumbo: `s` a lo largo de la fachada y `t` hacia la plataforma. Lo usan el suelo, los edificios, las plantas y los renders, así todo casa.
- **La planta sale del suelo, no del tejado.** En la imagen aérea lo alto se desplaza: en la torre, hasta 24 m. Se cruzan ENAIRE, la ortofoto de 2009, el láser del IGN y la imagen reciente antes de fijar altura, área y posición.
- **Una foto oblicua también mide.** Con unas 20 esquinas conocidas se calcula la cámara y se sacan posiciones con medio metro de error.
- **El terreno se mide en el simulador**, cada 2 a 4 m, y cada metro donde haya un suelo interior. Con el vuelo ya asentado y sin pasar de 100 puntos por vez.
- Cada dato se apunta con su origen y su error, y lo inventado, como inventado.

## 2. Cómo se hace un modelo

1. **La malla sale de un script**, con todos sus niveles de detalle a la vez. Las medidas y los sitios viven en un único archivo de datos, del que leen los demás.
2. **Se corrige la malla**: caras superpuestas, dorsos a la vista, triángulos degenerados.
3. **Se reparten las piezas en las texturas** y se hornean color, `COMP` y normales a 4096, con la oclusión y el desgaste del propio modelo. Con el simulador cerrado, por la tarjeta gráfica: minutos en vez de casi una hora.
4. **Se añade el grano** de cada superficie y su mapa de detalle.
5. **Se monta el `.blend` y se exporta** con sus luces y su colisión.
6. **Se revisa lo exportado**, no lo que hay en Blender (apartado 3).
7. **Se renderiza de cerca al lado del QRA**, y luego el conjunto sobre el suelo medido.
8. **Se coloca con su script**, se valida y se compila.

Dos avisos que ahorran tiempo:
- Una pieza que cambia de tamaño mueve el reparto de la textura y obliga a hornear de nuevo lo que la comparte. Lo nuevo se añade al final para no mover lo anterior.
- Los cambios se hacen siempre en el script. Un arreglo a mano en Blender se pierde en la siguiente exportación.

## 3. Lo que se comprueba antes de enseñarlo

| Qué se busca | Cómo |
|---|---|
| Huecos y caras del revés, desde fuera, desde arriba y por dentro | `rayos.py` |
| Triángulos, texturas que faltan, píxeles por metro, GUID repetidos | `revisar.py` |
| Saltos entre niveles y vértices de más | `niveles.py` |
| Caras en el mismo plano, que parpadean | comparar caras paralelas a menos de unos milímetros, nivel a nivel |
| Piezas que no tocan nada, tubos y cables que acaban en el aire | buscar piezas sueltas y extremos sin apoyo |
| Cosas del interior que atraviesan paredes o tejado, también en los niveles lejanos | mirar desde fuera cada nivel |
| Texturas comprimidas, que de lejos sacan rayas | comparar los píxeles por metro de cada pieza con los de sus vecinas |
| Choques con aviones, equipos, puertas y objetos vecinos | planta con las huellas de todo |
| Focos y rótulos | render de día y de noche |

Después, a ojo, de cerca y pieza por pieza: puertas, armarios, rótulos, soportes, focos, bajantes, encuentro con el suelo.

## 4. Lo aprendido en cada zona

- **Carpas de los cazas.** La plataforma cae hasta un 1,2 %. Niveladas quedaban patas al aire; la solución fueron seis variantes con la pendiente dentro del modelo, que apoyan a 2,5 cm.
- **Generador.** El del juego era un camión. Se modeló uno remolcado con fotos: un objeto equivocado se nota más que un hueco.
- **QRA.** Es el listón. Dio el foco completo, con carcasa, marco, reflector y lámpara, y el desgaste con motivo.
- **Torre.** La primera versión estaba desplazada y era un 8 % más pequeña, por medir sobre el tejado y fiarse de fotos sin escala.
- **SAER.** El suelo entraba por el hangar. El aeropuerto baja el terreno después de aplicar los `Rectangle`, así que se escriben en rampa, se compila y se mide. `forceElevation` no recibe esa bajada y dejó el hangar 1,6 m alto.
- **SAER, por dentro.** La cámara no entra en un edificio con colisión en el techo: solo en las paredes. Y no se depende de libreas de otros: los dos EC135 son propios.
- **43 Grupo.** Suelo del hangar mate. Quitar lo que parpadeaba fue lo que más mejoró el conjunto. Los mástiles altos de focos son del compañero que hace las luces.
- **QRA norte.** Bien colocado, pero liso y con todas las superficies iguales. De ahí salen el grano propio de cada material y los primeros planos al lado del modelo aprobado.
- **Hangares de motores.** Los saltos de detalle estaban muy cerca, porque el simulador también cuenta vértices: se arregló con niveles intermedios. El terreno asomaba por el suelo interior. Las losas no llegaban a las puertas. Las manchas de tierra difuminadas quedaban mal y se cambiaron por franjas con textura.
- **Montículos del suroeste.** Las alturas de un `Heightmap` van sobre el elipsoide: en Torrejón, 51,81 m más que sobre el mar. Sin sumarlos salió un foso de 45 m. Lo que aplasta el aeropuerto cambia de un sitio a otro: se mide allí, no se copia de otra zona.
- **Campos arados.** Pasaron tres versiones: el tono estaba bien, pero faltaban surcos, nitidez y dirección. Los ángulos puestos a ojo fallaban hasta 9°; se midieron por trozos en la imagen. Al leer el tono de cada celda se descartan firmes, rótulos y sombras, y se rellena con lo de al lado: si no, salen calvas grises en la hierba.
- **Encuentro entre dos zonas.** La calle que compartían la torre y el Ala 45 la habían hecho los dos. Antes de pintar el borde de una parcela se mira qué tiene la vecina, y una de las dos cede.

## 5. Los scripts que colocan cada zona

Todos funcionan igual:
- Se lanzan desde la raíz: `python reference/tools/<script>.py`. **Sin `--write` no guardan nada**: dicen qué harían.
- **Se pueden repetir.** Reconocen lo suyo por una etiqueta, lo quitan y lo vuelven a escribir. No tocan lo de nadie más.
- Leen los sitios y medidas del propio script o de un `.txt` que va al lado. Para mover algo se cambia ahí, no en `LETO.xml`.

| Script | Qué escribe | Va después de |
|---|---|---|
| `fighter_shelters.py` | las 24 carpas, cada una con la variante de su pendiente | |
| `fighter_equipment.py` | generadores, calzos y conos junto a las carpas | `fighter_shelters.py` |
| `fighter_aircraft.py` | el módulo que pone los F-18 y quita el del stand que se ocupe; no toca `LETO.xml` y necesita las herramientas WASM del SDK | si se mueve un stand de caza |
| `qra_north.py` | el QRA norte y su equipo | |
| `qra_stands.py` | un stand por nave en los dos QRA | `qra_north.py` |
| `saer_buildings.py` | hangar, oficinas, helicópteros y los `Rectangle` que nivelan el suelo | |
| `saer_surroundings.py` | calles, aparcamientos, césped, árboles y coches del SAER | `saer_buildings.py` |
| `grupo43_buildings.py` | hangar con el Canadair, oficinas y cartel | |
| `grupo43_surroundings.py` | calles, bordillos, vallas, árboles y coches del 43 Grupo | `grupo43_buildings.py` |
| `tower_parking.py` | calles, aparcamiento, bordillos y mobiliario de la torre | |
| `depositos.py` | los ocho puestos de combustible y la hierba y los caminos de los tres campos entre pista y plataforma; `--remove` lo quita | `par.py`, que pone las casetas |
| `motores_trazado.py` | dibuja el suelo de la parcela de motores en `motores_suelo.txt` y `motores_bordillos.txt` | `motores_datos.py`, que tiene los sitios |
| `motores.py` | esa parcela entera, y el césped y los árboles de la torre; `--remove` la quita | `tower_parking.py` y `motores_trazado.py` |
| `suroeste.py` | el suelo de los campos entre la pista vieja y la calle de rodaje, la isla de la plataforma, sus franjas, los campos exteriores y los del nordeste, junto al CLAEX; `--remove` lo quita | `depositos.py`, que trae parte de las texturas |
| `suroeste_monticulos.py` | el relieve de los dos montículos de tierra del suroeste; `--remove` lo quita | `suroeste.py` |

`objetos_3d.py` hace lo mismo con los objetos de la rama `3d-objetos`, todos en su orden.

**Números de grupo (`groupIndex`)** ya usados: la torre desde 7000, el SAER desde 7400, el 43 Grupo desde 8000, motores desde 20001 (suelo) y 23001 (césped), los stands de los QRA desde 23200, las naves desde 30001 y 32001, el Ala 45 desde 40001 y 42001, el CLAEX desde 33000 (alrededores del hangar) y 33100 (zona este), hasta 33399, los campos de los depósitos desde 24001 (suelo), 24201 (hierba y tierra) y 24301 (sus polígonos), y el suroeste desde 25001 (suelo), 25301 (sus polígonos), 25401 (montículos) y 26001 (campos exteriores, hasta 26499). El suelo del autor llega hasta 12223. Una zona nueva coge un tramo libre, por ejemplo desde 26500 o desde 34000, y lo apunta aquí.

## 6. Unir `LETO.xml`

- Lo normal es ejecutar los scripts de la zona sobre el `LETO.xml` de `msfs2024`.
- Si dos ramas han cambiado el archivo y no basta con eso, se une **elemento a elemento, nunca por líneas**: se parte del de `msfs2024`, se quita lo que quitó la otra rama y se añade lo que añadió.
- Después se comprueba que no haya grupos repetidos, objetos duplicados, calles de rodaje sueltas ni dos zonas encima una de otra. Y `validate.py`, con 0 errores.
- Antes de compilar se guarda una copia del paquete anterior, para poder volver.
