# Torrejón LETO scenery for MSFS 2024

Madrid-Torrejón air base (LETO) for Microsoft Flight Simulator 2024. WIP. Let's make it properly :)

[Versión en español más abajo](#escenario-torrejón-leto-para-msfs-2024)

> This is the `msfs2024` branch, where the work goes on. The MSFS 2020 version stays in [`master`](https://github.com/millosolomillo/maximus-airport-leto-torrejon/tree/master).

---

## What it has

- **Runway 04/22**: markings, lights, approach lights and PAPI, checked against the Spanish AIP.
- **Taxiways and aprons**: redrawn after recent imagery, with their slabs, patches, joints, stains and tyre marks. Holding positions, signs, edge lines and blue edge lights.
- **Aprons**: main apron, fighter stands, SAER, CLAEX and INTA, with 70 parkings (36 cargo, 26 fighter, 8 helicopter) and two helipads.
- **Navigation**: ILS 22 (ITJA 109.50), VOR/DME VTZ 115.10, TACAN TJZ (112.50 / CH 72X) and 11 of the 13 published approaches.
- **Surroundings**: no simulator trees or buildings where there are none in real life, or where our own buildings will go.
- **Ground photo**, as a second package: the simulator shows this area blurred.

## Still to do

- 3D buildings, aircraft and objects: being modelled, not in this branch yet.
- LOC A and LOC B approaches. The other eleven load well in the simulator, but only the ILS has been flown.
- The runway follows the heights of the AIP in the project, but the simulator does not follow them exactly.
- Some details are not checked in the simulator yet.

---

## Building it from this repository

You need MSFS 2024 with its SDK.

1. Open `LETO.xml` in the Project Editor of the simulator (Developer Mode).
2. Build only `maximus-airport-leto-torrejon`.
3. Copy the package from `Packages` to your `Community` folder.

The ground photo, `maximus-leto-foto2009`, cannot be built from here: its images are not in the repository.

## Credits and licence

- Scenery: [CC BY-NC-SA 4.0](LICENSE). Free, never for sale.
- Ground photo: orthophotos of 2025 and 2009, © Comunidad de Madrid / Sistema Cartográfico Nacional, CC BY 4.0.
- Aeronautical data: ENAIRE and AIP España.

For flight simulation only. Not for real navigation.

---

# Escenario Torrejón LETO para MSFS 2024

Base aérea de Madrid-Torrejón (LETO) para Microsoft Flight Simulator 2024. Trabajo en progreso. Vamos a hacerlo bien :)

> Esta es la rama `msfs2024`, donde sigue el trabajo. La versión para MSFS 2020 se queda en [`master`](https://github.com/millosolomillo/maximus-airport-leto-torrejon/tree/master).

---

## Qué tiene

- **Pista 04/22**: marcas, luces, luces de aproximación y PAPI, contrastados con el AIP.
- **Calles de rodaje y plataformas**: rehechas según imagen reciente, con sus losas, parches, juntas, manchas y rodadas. Puntos de espera, carteles, líneas de borde y luces azules.
- **Estacionamientos**: plataforma principal, puestos de cazas, SAER, CLAEX e INTA, con 70 puestos (36 de carga, 26 de caza, 8 de helicóptero) y dos helipuertos.
- **Navegación**: ILS 22 (ITJA 109.50), VOR/DME VTZ 115.10, TACAN TJZ (112.50 / CH 72X) y 11 de las 13 aproximaciones publicadas.
- **Alrededores**: sin árboles ni edificios del simulador donde en la realidad no los hay, o donde irán los nuestros.
- **Foto del terreno**, en un segundo paquete: el simulador enseña esta zona borrosa.

## Qué falta

- Edificios, aviones y objetos 3D: se están modelando y aún no están en esta rama.
- Aproximaciones LOC A y LOC B. Las otras once cargan bien en el simulador, pero solo se ha volado la ILS.
- La pista lleva en el proyecto las alturas del AIP, pero el simulador no las sigue con exactitud.
- Algunos detalles están sin comprobar en el simulador.

---

## Compilarlo desde este repositorio

Hace falta MSFS 2024 con su SDK.

1. Abre `LETO.xml` en el Project Editor del simulador (modo desarrollador).
2. Compila solo `maximus-airport-leto-torrejon`.
3. Copia el paquete de `Packages` a tu carpeta `Community`.

La foto del terreno, `maximus-leto-foto2009`, no se puede compilar desde aquí: sus imágenes no están en el repositorio.

## Créditos y licencia

- Escenario: [CC BY-NC-SA 4.0](LICENSE). Gratis, nunca a la venta.
- Foto del terreno: ortofotos de 2025 y 2009, © Comunidad de Madrid / Sistema Cartográfico Nacional, CC BY 4.0.
- Datos aeronáuticos: ENAIRE y AIP España.

Solo para simulación. No usar para navegación real.
