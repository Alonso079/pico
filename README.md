# PICO

**Plataforma de Investigación, Conectividad y Operaciones.**

PICO se basa en la arquitectura de **ONE-X**. Su placa principal integra el procesador **Rockchip RK3576** y el microcontrolador **RP2350B** en una PCB de 143,16 × 58,52 mm.

El RK3576 gestiona los puertos de alta velocidad, los 8 GB de memoria LPDDR5 y los 64 GB de almacenamiento UFS. El RP2350B se encarga de la pantalla, los controles del frontal y el panel táctil lateral.

[Esquema eléctrico · 23 hojas](esquema-r15.pdf) · [Proyecto KiCad](main-pcb.kicad_pro) · [Diseño de la PCB](main-pcb.kicad_pcb) · [Lista de componentes](componentes-r15.csv) · [Informe de verificación](validacion.txt)

> [!WARNING]
> **Revisión B.1 R15 · Prototipo digital.** Los archivos están destinados a revisión técnica y cotización. No fabricar ni alimentar la placa hasta completar la validación eléctrica, mecánica y de fabricación.

| Cara superior · 260 componentes previstos | Cara inferior · 467 componentes previstos |
|:---:|:---:|
| [![Vista superior con el RK3576, la memoria y el módulo inalámbrico](cobre-top.png)](cobre-top.png) | [![Vista inferior con el RP2350B y los conectores externos](cobre-bottom.png)](cobre-bottom.png) |

## Arquitectura electrónica

El procesador y el microcontrolador se comunican por SPI. El puerto USB-C1 permite dirigir las señales USB 2.0 al RK3576 o al RP2350B, mientras que las líneas SuperSpeed van directamente al RK3576.

| Subsistema | Implementación prevista | [Hojas del esquema](main-pcb.kicad_sch) |
|---|---|---|
| Procesamiento y control | RK3576 (`U201`), RP2350B (`U101`) y memoria flash QSPI W25Q128JVSIQ (`U102`) | [5](mcu.kicad_sch), [7](soc.kicad_sch) |
| Memoria y almacenamiento | LPDDR5 de 8 GB en dos canales de 16 bits (`U701`) y UFS 2.2 de 64 GB con dos carriles (`U702`) | [11](memorias.kicad_sch) |
| Alimentación | Entrada USB-C1, cargador BQ25798 para batería 2S, monitor INA219 y gestión de tensiones con RK806S-5 | [8](charge.kicad_sch), [9](supplies.kicad_sch), [10](pmic.kicad_sch) |
| Red cableada | Dos interfaces Gigabit Ethernet con transceptores RTL8211F-CG (`U1001` y `U1002`) | [14](ports.kicad_sch), [17](lan1.kicad_sch) |
| Radio | Módulo WXT2AM2101 (`MOD1`) previsto para Wi-Fi 6E y Bluetooth 5.2. Huella pendiente de confirmación | [4](wifi.kicad_sch) |
| USB | Dos puertos USB-C, un USB-A y un concentrador SL6341 con conexiones al módulo inalámbrico y a la ranura M.2 | [12](hub.kicad_sch), [13](otg.kicad_sch), [19](superiores.kicad_sch) |
| Expansión y tarjetas | GPIO de 20 contactos, M.2 Key B, microSD y nano-SIM. La eSIM (`U1010`) queda sin montar | [2](gpio.kicad_sch), [3](m2.kicad_sch), [20](tarjetas.kicad_sch) |
| Vídeo y audio | Salida HDMI tipo A y códec NAU8822A para micrófono y auriculares | [18](video.kicad_sch), [21](sonido.kicad_sch) |

### Conexiones del frontal y la batería

Un solo cable flexible de 51 vías en [`X8`](enlace.kicad_sch) reúne las señales del LCD sin capa táctil, la retroiluminación, los controles y el audio. El panel táctil lateral tiene cinco contactos independientes en [`J902`](mcu.kicad_sch). La batería se conecta mediante [`J908`](servicio.kicad_sch), con ocho contactos eléctricos y dos anclajes separados 12 mm.

La [tabla de conectores](conectores-r15.csv) indica la red, la hoja del esquema y la ubicación de cada contacto. El repositorio incluye solo la placa principal y sus interfaces con las placas externas.

## Construcción de la PCB

La R15 mantiene las **14 capas** y las posiciones de montaje de la R14. El [nuevo trazado de 20 redes](cambios-hdi.csv) elimina 29 microvías entre L3 y L4 y otras 3 entre L11 y L12. Con este cambio, la relación máxima entre el espesor del dieléctrico y el diámetro del taladro láser baja de 1,278 a 0,833. El apilado propuesto es **HDI 2+10+2**, con diez capas centrales y dos adicionales por cara.

| Parámetro | Especificación de diseño |
|---|---|
| Sustrato y acabado | FR-4, espesor nominal de 1,60 mm y acabado ENIG |
| Cobre | 35 µm en las caras exteriores y 18 µm en las capas internas. L6 se dedica a masa |
| Geometría mínima en zonas HDI | 90 µm de ancho de pista y 100 µm de separación |
| Microvías láser | 6.420 de 90 o 100 µm en L1–L2, L2–L3, L12–L13 y L13–L14 |
| Vías enterradas | 1.500 de 150 o 200 µm entre L3 y L12 |
| Vías pasantes | 423 con diámetro mínimo de 200 µm |

[Distribución por capa](trazados.csv) · [Taladros por diámetro y profundidad](taladros-hdi.csv) · [Visor de cobre](trazados.html#principal-1) · [Explorador de redes](explorador.html) · [Redes y terminales](redes-placa.csv)

## Verificación del diseño

Las [pruebas con KiCad 10.0.8](validacion.txt) confirmaron la continuidad de las 708 redes con nombre y la correspondencia entre el esquema y la PCB. Las comprobaciones eléctricas (ERC) y de diseño (DRC) finalizaron sin incidencias. El trazado comprende 20.399 tramos de pista y 8.343 vías.

### Revisiones pendientes

- **Integridad de señal.** Revisar impedancias y caminos de retorno en las interfaces rápidas. Entre los [24 pares diferenciales medidos](pares-interfaces.csv), HDMI D3 presenta la mayor diferencia de longitud en planta (13,5868 mm). La medición incluye las ramas de cobre. El desfase eléctrico sigue pendiente de evaluación.
- **Alimentación y montaje.** Verificar la secuencia de encendido, la polaridad de la batería, la huella de `MOD1` y las holguras con la carcasa. Las vistas 3D incluyen modelos aproximados y pueden mostrar posiciones sin montar.
- **Fabricación.** Confirmar con el proveedor el apilado real, el dieléctrico prensado de 75 µm, las microvías apiladas y la viabilidad de taladros de 90 µm en islas de cobre de 240 µm.

<details>
<summary>Alcance de las comprobaciones y herramientas</summary>

[`verificar.py`](verificar.py) ejecuta las comprobaciones eléctricas y de diseño, compara el esquema con la PCB y contrasta las perforaciones Excellon con el modelo de KiCad. [`trazados.py`](trazados.py) genera las vistas de cobre y las estadísticas por capa. Ambos utilizan `kicad-cli` y el módulo `pcbnew` de Python.

Los visores HTML contienen los datos de la R15 y funcionan localmente. El proyecto incluye [símbolos](MainPCB.kicad_sym), [huellas y modelos 3D](MainPCB.pretty/) y [reglas de diseño](main-pcb.kicad_dru) propios, junto con referencias a las bibliotecas estándar de KiCad 10.

</details>

## Documentación de fabricación

El [paquete para cotizar la placa desnuda](fabricacion/ONEXR15_JLCPCB_HDI14.zip) contiene **19 archivos Gerber X2 y 7 archivos Excellon**. El [visor de fabricación](fabricacion/ONEXR15_visor.html) muestra las 14 capas de cobre, las máscaras, la serigrafía, el contorno y los grupos de perforaciones. La [exportación alternativa de KiCad](fabricacion/one-x-b1-r15-main-gerbers-cotizacion.zip) incorpora además las capas de pasta y el archivo `.gbrjob`.

La [lista de montaje](componentes-r15.csv) clasifica las **786 huellas** del diseño en 727 componentes previstos, 19 posiciones sin montar (DNP) y 40 referencias de cobre. Las [posiciones](posiciones.csv) y las [cantidades para una y cinco placas](compras-r15.csv) se documentan por separado.

<details>
<summary>Condiciones de cotización y referencia de costo</summary>

La estimación manual de JLCPCB del 14 de diciembre de 2026 fue de **US$769,71 por cinco placas desnudas**, antes de los cargos de laminación, vías enterradas, transporte e impuestos. El cotizador no reconoció automáticamente el contorno y utilizó cobre interno de 1 oz, frente a los 18 µm previstos. El importe es orientativo y queda sujeto a revisión técnica.

[Consulta sobre preparación y cargos de ingeniería](fabricacion/one-x-b1-r15-preconsulta-hdi.txt) · [Solicitud de revisión de fabricación y presupuesto](fabricacion/one-x-b1-r15-rfq.txt)

SHA-256 de `ONEXR15_JLCPCB_HDI14.zip`

`27c03a0f8cd050e0391c8105127acbebf4f1d01869d717690ee47b77b3bc669e`

</details>

## Referencias de diseño

El esquema y el trazado de PICO R15 son una adaptación independiente de la arquitectura de [G4MEOVER ONE-X EVT6](https://github.com/G4MEOVER18/g4meover-one-x/tree/32adb17742c04af86f960f2ea9435c2e2a5064d7). El diseño físico toma como referencia el [modelo mecánico B.1 de Flipper Devices](https://github.com/flipperdevices/flipperone-mechanics/tree/8d90ad86b3ed2e83e5cf20c538233c9a09dadb8f/CURRENT/B.1).

Los archivos técnicos de la revisión R15 conservan los identificadores `ONE-X` y `ONEXR15`.
