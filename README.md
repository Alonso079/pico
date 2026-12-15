# ONE-X B.1 · MAIN R15 de 14 capas

**14 de diciembre de 2026 · Prototipo para revisión de fabricación y presupuesto. No fabricar ni alimentar.**

[Proyecto KiCad](main-pcb.kicad_pro) · [PCB](main-pcb.kicad_pcb) · [Esquema editable](main-pcb.kicad_sch) · [Esquema de 23 hojas](esquema-r15.pdf) · [Trazados](trazados.html#principal-1) · [Explorar las redes](explorador.html) · [Resultados de validación](validacion.txt)

La principal mantiene el contorno de 143,16 × 58,52 mm, las 14 capas de cobre, el espesor de 1,60 mm y el acabado ENIG de la R14. Conserva el RK3576, la RAM de 8 GB, el UFS de 64 GB, el módulo inalámbrico y el conector de batería J908. Se modificó el trazado de 20 redes. Los terminales y las posiciones de montaje se conservan.

## Abrir el proyecto

1. [Descarga el proyecto completo](https://github.com/Alonso079/pico/archive/refs/heads/main.zip) y descomprímelo, o ejecuta `git clone https://github.com/Alonso079/pico.git`.
2. Abre `main-pcb.kicad_pro` en **KiCad 10** con las bibliotecas estándar de símbolos, huellas y modelos 3D instaladas. Conserva la carpeta `MainPCB.pretty`, la biblioteca `MainPCB.kicad_sym` y las tablas de bibliotecas junto al proyecto.
3. Para revisar sin KiCad, abre el [esquema en PDF](esquema-r15.pdf) o los visores HTML en tu navegador **desde la carpeta descargada**. El visor de [trazados](trazados.html#principal-1) permite recorrer las 14 capas. El [explorador](explorador.html) permite localizar una red, una referencia o un pin y saltar a su hoja del esquema.

Esta publicación contiene únicamente la placa principal. Incluye sus interfaces J902 y J908. Las placas del panel táctil y de la batería quedan fuera de esta revisión independiente. La hoja `auxiliar.kicad_sch` pertenece al esquema de la MAIN.

![Cara frontal de la MAIN R15 en KiCad](cobre-top.png)

## Qué cambia en fábrica

Se eliminan las perforaciones láser entre L3 y L4 y entre L11 y L12. Esto permite solicitar **HDI 2+10+2** con un bloque central de diez capas L3–L12 y dos capas adicionales por cara. El principal ahorro potencial viene de simplificar la secuencia de fabricación. El precio dependerá del apilado que acepte la fábrica.

| Métrica de la principal | R14 | R15 |
|---|---:|---:|
| Capas de cobre | 14 | 14 |
| Pares de capas con microvías | 6 | 4 |
| Microvías L3–L4 / L11–L12 | 29 / 3 | 0 / 0 |
| Microvías totales en KiCad | 6.460 | 6.420 |
| Mayor relación dieléctrico / diámetro láser | 1,278 | 0,833 |
| Vías mecánicas enterradas L3–L12 | 1.500 | 1.500 |
| Vías pasantes | 423 | 423 |
| Tramos de pista | 20.709 | 20.399 |
| Redes con continuidad comprobada | 708 | 708 |
| Componentes previstos | 727 | 727 |

Las 32 entradas de la R14 ocupaban 31 posiciones. En VDD_DDR_S0 había dos objetos en las mismas coordenadas. El [detalle de cambios por red](cambios-hdi.csv) identifica las coordenadas originales y compara longitudes y vías de ambas revisiones. Son medidas del cobre XY de toda la red, incluidas las ramas.

Las 16 redes afectadas ya usan otras rutas o conexiones existentes. Se ajustaron también MCU_CPU_SPI_MISO y SD0_PWREN para liberar espacio junto a U201. Se alineó una columna de GND y se separaron dos perforaciones de LAN1_AV33. Los 1.366 elementos de señal LP5_ mantienen su geometría. L6 sigue destinada a GND.

## Datos para cotizar

[Gerber y taladros para cotizar la placa desnuda](fabricacion/ONEXR15_JLCPCB_HDI14.zip) · [Visor local de los 26 archivos](fabricacion/ONEXR15_visor.html) · [Consulta sobre gastos de preparación](fabricacion/one-x-b1-r15-preconsulta-hdi.txt) · [Solicitud de revisión y presupuesto](fabricacion/one-x-b1-r15-rfq.txt)

Para cotizar usa **`ONEXR15_JLCPCB_HDI14.zip`**. Su SHA-256 es `27c03a0f8cd050e0391c8105127acbebf4f1d01869d717690ee47b77b3bc669e`. La [exportación alternativa de KiCad](fabricacion/one-x-b1-r15-main-gerbers-cotizacion.zip) también incluye las capas de pasta y el archivo `.gbrjob`. Los dos paquetes corresponden a la misma placa. Usa solo uno por cotización.

En el [cotizador de JLCPCB](https://cart.jlcpcb.com/quote) se cargó el ZIP Gerber X2 con extensiones Protel. La carga finalizó sin imagen ni medidas. Para reproducir la estimación, seleccionar **HDI, 14 capas, 2-step, 143,16 × 58,52 mm, 5 unidades, 1,60 mm y ENIG**. El mínimo pasante es de 0,20 mm. Especificar por separado el láser de 0,09 y 0,10 mm y el enterrado de 0,15 y 0,20 mm. El visor local permite contrastar el cobre y las perforaciones de cada tramo con el perfil.

El 14 de diciembre de 2026 la estimación web fue de **US$769,71 por cinco placas desnudas**, antes de los cargos de laminación, vías enterradas, envío e impuestos. El formulario fijó el cobre interior en 1 oz y dejó el apilado sujeto a revisión. La R15 pide 18 µm internos (aprox. 0,5 oz). Confirmar este punto con fábrica y revisar las impedancias antes de aprobar cualquier sustitución. La estimación manual no acredita que JLCPCB haya validado los archivos.

El ZIP contiene 19 Gerber y 7 archivos Excellon. Se verificaron las 14 capas de cobre, el perfil cerrado y las 8.414 posiciones de perforación, incluidas 14 ranuras. Gerbonara advierte sobre la posición de G90 en el encabezado Excellon de KiCad. Las coordenadas leídas coinciden con la PCB. Para revisar el ZIP, abrir el visor HTML junto al archivo en la misma carpeta. Las caras se ven desde el exterior y las capas individuales desde arriba.

| Concepto | Especificación de la R15 |
|---|---|
| Sustrato y cobre | FR4, 35 µm en las caras, 18 µm en capas internas. Solicitar apilado real y tolerancias antes de ajustar impedancias. |
| Láser | L1–L2, L2–L3, L12–L13 y L13–L14. Dieléctrico de 75 µm. 5.460 taladros de 90 µm y 960 de 100 µm. Relleno y recubrimiento. |
| Núcleo mecanizado | L3–L12, espesor teórico de 1,194 mm incluido el cobre exterior del bloque. 1.441 vías de 150 µm y 59 de 200 µm, rellenas y recubiertas. |
| Geometría mínima | Pista de 90 µm y separación de cobre de 100 µm en las zonas HDI. Se mantienen las reglas de KiCad de la R14. |
| Ensamblaje | 260 posiciones en F.Cu y 467 en B.Cu. Solicitar por separado preparación, esténciles, soldadura, inspección de BGA y prueba eléctrica de la PCB. |

[Taladros por diámetro y capa](taladros-hdi.csv) · [Compras para una y cinco placas](compras-r15.csv) · [Componentes individuales](componentes-r15.csv) · [Posiciones](posiciones.csv) · [Conectores](conectores-r15.csv)

La [guía HDI de JLCPCB](https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq) indica una relación máxima de 1:1 para perforación láser. El peor caso de la R15 es 75 / 90 = 0,833. El margen calculado del taladro láser al borde es de 0,515 mm como mínimo.

**Pedir aceptación escrita de los taladros de 90 µm, los pads de 240 µm y las columnas apiladas.** La [ficha de proceso de JLCPCB](https://jlcpcb.com/pcb-fabrication/hdi-pcb) enumera diámetros nominales de 75, 100 y 125 µm. También describe un incremento de pad de 6 mil (152,4 µm), mientras que la guía indica 150 µm. El diseño usa 150 µm de diferencia mínima. La fábrica debe confirmar qué límite y qué prepreg prensado aplica. El ensayo de ampliar globalmente las microvías de 90 a 100 µm y sus pads de 240 a 250 µm produjo conflictos de separación y se descartó.

## Cómo evaluar el ahorro

La [tabla de prototipos de NextPCB](https://www.nextpcb.com/pcb-type/hdi-pcb) muestra 14 capas 2+10+2 desde US$628 y 14 días de producción. Omite la cantidad de referencia de esa fila. Ese mínimo comercial no determina el precio de cinco ONE-X. [AtlasPCB](https://www.atlaspcb.com/blog/hdi-pcb-sequential-lamination-vs-any-layer-cost/) explica el efecto de la laminación secuencial sobre el costo. Sus ejemplos corresponden a otros tamaños y tiradas.

Para comparar ofertas, fijamos como **objetivo de negociación un 20 % menos en la PCB desnuda** sobre el presupuesto preliminar anterior. El cálculo mantiene constantes el costo de los componentes y el montaje. El 20 % es una hipótesis para evaluar propuestas. La simulación web fue solo para estimar el precio. No se encargó la fabricación.

| Cinco placas principales, en USD | Presupuesto anterior | Si se alcanza el objetivo |
|---|---:|---:|
| Fabricación de las cinco PCB | 1.000–2.000 | 800–1.600 |
| Componentes para las cinco | 1.500–2.500 | 1.500–2.500 |
| Montaje e inspección del lote | 400–600 | 400–600 |
| Total del lote | 2.900–5.100 | 2.700–4.700 |
| Promedio por placa montada | 580–1.020 | 540–940 |

El alcance excluye flete, impuestos, pruebas funcionales, rediseño, carcasa, módulo M.2 y las demás placas. Para limitar el gasto inicial conviene comparar el precio de montar una muestra primero con el de montar las cinco juntas. Pedir el costo de repetir la preparación. La [tarifa de montaje de JLCPCB](https://jlcpcb.com/help/article/pcb-assembly-price) distingue preparación, cargas de alimentador y uniones soldadas.

El archivo de compras agrupa por valor y huella, y separa las cantidades por cara. Sus 185 grupos suman 3.635 piezas para cinco placas antes de merma. Excluye 19 posiciones DNP y 41 referencias de cobre por placa. Antes de comprar, confirmar fabricante, tensión, tolerancia, corriente y demás requisitos de cada uso. Conviene cotizar U701, U702 y MOD1 por separado por su disponibilidad y comprobar el patrón del módulo de radio.

## Validación y límites

Se probó con KiCad 10.0.8, `kicad-cli` y el módulo `pcbnew` del Python del sistema. Desde esta carpeta, ejecuta `python3 verificar.py` para comprobar la placa sin actualizar los informes. Los siguientes comandos regeneran las tablas, los datos de los visores de conexiones y trazados y el esquema en PDF.

```sh
/usr/bin/python3 verificar.py --exportar > validacion.txt
/usr/bin/python3 trazados.py
kicad-cli sch export pdf -o esquema-r15.pdf main-pcb.kicad_sch
```

La verificación ejecuta ERC y DRC con relleno de zonas, compara el esquema con la placa y revisa los terminales de la MAIN, los contactos de J902 y los anclajes de J908. Comprueba la pila de 14 capas, los pares de taladrado, las relaciones de aspecto y los espacios entre microvías y otras vías que comparten capa. Exporta Excellon temporalmente y coteja los recuentos por diámetro y por par de capas interiores y ciegas. La tabla de cambios documenta la transición de R14 a R15. Las comprobaciones se ejecutan solo sobre la R15.

Quedan pendientes los retornos y las impedancias de las señales rápidas, la alimentación, la radio y el encaje. En L2 hay 18,95 mm más de pistas en total, sobre una capa que también distribuye masa. Revisar los retornos de U201 y el par USB2 OTG1 tras el cambio. Los [24 pares medidos](pares-interfaces.csv) mantienen sus valores de la R14, incluida la diferencia de 13,5868 mm en HDMI D3. Un DRC limpio no acredita el funcionamiento.

[Vista de KiCad de la cara F](cobre-top.png) · [Cara B](cobre-bottom.png) · [Trazados por capa](trazados.csv) · [Redes y terminales](redes-placa.csv)

Las vistas 3D pueden incluir modelos de posiciones DNP. Para montaje consultar la columna `montar` de la lista de componentes.

## Referencias del diseño

ONE-X B.1 R15 es un prototipo independiente que toma como referencia la arquitectura de [G4MEOVER ONE-X EVT6](https://github.com/G4MEOVER18/g4meover-one-x/tree/32adb17742c04af86f960f2ea9435c2e2a5064d7) y la [mecánica B.1 publicada por Flipper Devices](https://github.com/flipperdevices/flipperone-mechanics/tree/8d90ad86b3ed2e83e5cf20c538233c9a09dadb8f/CURRENT/B.1). El esquema y la PCB de este repositorio corresponden a ONE-X. No son archivos oficiales de Flipper Devices.
