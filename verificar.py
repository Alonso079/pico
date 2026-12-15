"""Comprueba el proyecto real con KiCad 10 y exporta las posiciones para la revisión R15."""
import argparse
import hashlib
import csv
import json
import re
import subprocess
from collections import Counter, defaultdict
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pcbnew as pcb

BASE = Path(__file__).resolve().parent
PCB = BASE / 'main-pcb.kicad_pcb'
SCH = BASE / 'main-pcb.kicad_sch'
ORIGEN = (102, 68.9)  # X10 en X=20,03 e Y=−22,00 del STEP B.1


def ejecutar(*args):
    proc = subprocess.run(['kicad-cli', *args], text=True, capture_output=True)
    if proc.returncode:
        raise RuntimeError(proc.stdout + proc.stderr)


def auditar(tmp, esquema=SCH, archivo=PCB):
    ejecutar('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', tmp/'redes.xml', esquema)
    ejecutar('sch', 'erc', '--format', 'json', '-o', tmp/'erc.json', esquema)
    ejecutar('pcb', 'drc', '--schematic-parity', '--refill-zones', '--all-track-errors', '--format', 'json',
             '-o', tmp/'drc.json', archivo)
    xml = ET.parse(tmp/'redes.xml')
    redes = {(p.get('ref'), p.get('pin')): n.get('name')
             for n in xml.findall('nets/net') for p in n.iter('node')}
    fuera = {el.get('ref') for el in xml.findall('components/comp')
             if el.find("property[@name='exclude_from_board']") is not None}
    if fuera:
        raise SystemExit(f'Revisar componentes excluidos de la placa, {sorted(fuera)}')
    erc = json.loads((tmp/'erc.json').read_text())
    drc = json.loads((tmp/'drc.json').read_text())
    incidencias = [v for hoja in erc['sheets'] for v in hoja['violations']]
    hojas = {t.get('name'): int(t.get('number')) for t in xml.findall('design/sheet')}
    paginas = {t.get('ref'): hojas[t.find('sheetpath').get('names')]
               for t in xml.findall('components/comp')}
    return redes, incidencias, drc, paginas


def exportar_tabla(archivo, campos, datos):
    with (BASE / archivo).open('w', encoding='utf8', newline='') as f:
        tabla = csv.writer(f)
        tabla.writerow(campos)
        tabla.writerows(datos)


def pila_hdi(archivo):
    """Espesores en nm. La interfaz Python de KiCad 10 entrega un puntero opaco al apilado."""
    bloque = archivo.read_text(encoding='utf8').split('(stackup', 1)[-1].split('(copper_finish', 1)[0]
    capas = re.findall(r'\(layer "([^"]+)"\s*\(type "(copper|core|prepreg)"\)\s*'
                       r'\(thickness ([\d.]+)\)', bloque)
    nombres = ['F.Cu', *(f'In{i}.Cu' for i in range(1, 13)), 'B.Cu']
    if ([c[0] for c in capas[::2]] != nombres or
            [d[0] for d in capas[1::2]] != [f'dielectric {i}' for i in range(1, 14)]):
        raise SystemExit('Revisar el orden y los espesores de las 14 capas.')
    espesores = [round(float(c[2])*1e6) for c in capas]
    if sum(espesores) != 1600000 or any(capas[i][1] != 'prepreg' for i in (1, 3, 23, 25)):
        raise SystemExit('Revisar el espesor de 1,60 mm o los cuatro dieléctricos exteriores.')
    return espesores


def comprobar_excellon(carpeta, archivo, cantidades):
    """Contrastar los taladros interiores y ciegos efectivamente exportados con la PCB."""
    ejecutar('pcb', 'export', 'drill', '--excellon-separate-th', '--excellon-units', 'mm',
             '-o', str(carpeta)+'/', archivo)
    leidos = Counter()
    for ruta in carpeta.glob('*.drl'):
        texto = ruta.read_text(encoding='utf8')
        par = re.search(r'TF.FileFunction,Plated,(\d+),(\d+),(Blind|Buried)', texto)
        if not par:
            continue
        herramientas = {i: round(float(mm)*1e6) for i, mm in
                        re.findall(r'^T(\d+)C([\d.]+)', texto, re.M)}
        herramienta = None
        for linea in texto.splitlines():
            if re.fullmatch(r'T\d+', linea):
                herramienta = herramientas[linea[1:]]
            elif linea.startswith('X'):
                leidos[int(par[1]), int(par[2]), herramienta] += 1
    if leidos != cantidades:
        raise SystemExit(f'Taladros Excellon. Faltan {cantidades-leidos}, sobran {leidos-cantidades}.')


def validar_hdi(placa, carpeta, exportar, archivo=PCB):
    """Verificar el perfil 2+10+2 y los límites de taladrado, sin alterar el DRC."""
    espesores = pila_hdi(archivo)
    capas = {c: i for i, c in enumerate([pcb.F_Cu, *(getattr(pcb, f'In{j}_Cu')
             for j in range(1, 13)), pcb.B_Cu], 1)}
    laser = {(1, 2), (2, 3), (12, 13), (13, 14)}
    tipos = {**dict.fromkeys(laser, pcb.VIATYPE_MICROVIA), (3, 12): pcb.VIATYPE_BURIED,
             (1, 14): pcb.VIATYPE_THROUGH}
    contorno = [t for t in placa.GetDrawings() if t.GetLayer() == pcb.Edge_Cuts]
    if not contorno or any(t.GetShape() != pcb.SHAPE_T_SEGMENT for t in contorno):
        raise SystemExit('Actualizar la medición del borde para el nuevo contorno.')
    bordes = [pcb.SEG(t.GetStart(), t.GetEnd()) for t in contorno]
    recuento, alturas, celdas = Counter(), {}, defaultdict(list)
    margen_borde = float('inf')
    for via in placa.GetTracks():
        if via.GetClass() != 'PCB_VIA':
            continue
        a, b = capas[via.TopLayer()], capas[via.BottomLayer()]
        d, red = via.GetDrillValue(), via.GetNetname()
        punto = via.GetPosition()
        x, y = punto
        lugar = f'{red} en ({x/1e6}, {y/1e6}) L{a}–L{b}'
        if via.GetViaType() != tipos.get((a, b)):
            raise SystemExit(f'Vía incompatible con HDI 2+10+2. {lugar}')
        es_laser = (a, b) in laser
        if es_laser:
            alto = espesores[2*a-1]
            pad = min(via.GetWidth(via.TopLayer()), via.GetWidth(via.BottomLayer()))
            if not (75000 <= d <= 125000 and 50000 <= alto <= 127000 and alto <= d and pad-d >= 150000):
                raise SystemExit(f'Revisar diámetro, anillo o relación láser. {lugar}')
            margen_borde = min(margen_borde, min(seg.Distance(punto) for seg in bordes)-d/2)
        else:
            # Espesor conservador del bloque mecanizado, incluido el cobre de sus dos caras.
            alto = sum(espesores[2*a-2:2*b-1])
            if d < 150000 or alto > 16*d or (a == 3 and (d > 550000 or alto < 300000)):
                raise SystemExit(f'Revisar taladro mecánico. {lugar}')
        if (a,b) != (1,14):
            if via.GetFillingMode() != pcb.FILLING_MODE_FILLED or via.GetCappingMode() != pcb.CAPPING_MODE_CAPPED:
                raise SystemExit(f'Revisar relleno y recubrimiento. {lugar}')
            recuento[a,b,d] += 1
            alturas[a,b] = alto
        # Buscar vecinos en celdas de 1 mm. Solo cuentan vías con alguna capa en común.
        cx, cy = x//1000000, y//1000000
        for i in range(cx-1, cx+2):
            for j in range(cy-1, cy+2):
                for u,v,c,e,diam,n,otra_laser in celdas.get((i,j), ()):
                    if max(a,c) > min(b,e) or not (es_laser or otra_laser):
                        continue
                    if (x,y) == (u,v) and red == n and (b == c or e == a):
                        continue  # Dos tramos consecutivos de una columna apilada.
                    if hypot(x-u,y-v) - (d+diam)/2 < (130000 if n == red else 240000):
                        raise SystemExit(f'Taladros duplicados o demasiado cercanos. {lugar} y {n}')
        celdas[cx,cy].append((x,y,a,b,d,red,es_laser))
    if set(alturas) != laser | {(3,12)} or margen_borde < 350000:
        raise SystemExit('Revisar pares de capas y separación de las microvías al borde.')
    comprobar_excellon(carpeta, archivo, recuento)
    filas = []
    for (a,b,d),n in sorted(recuento.items()):
        h = alturas[a,b]
        filas.append([a,b,'Láser' if (a,b) in laser else 'Mecánico',d/1e6,h/1e6,round(h/d,5),n])
    if exportar:
        exportar_tabla('taladros-hdi.csv', ['desde_L','hasta_L','proceso','diametro_mm',
                       'espesor_calculado_mm','relacion','cantidad'], filas)
    micro = [f for f in filas if f[2]=='Láser']
    print('HDI 2+10+2. Excellon verificado.',sum(f[-1] for f in micro),'microvías, relación máxima',
          max(f[-2] for f in micro),'a 1. Margen mínimo al borde',round(margen_borde/1e6,4),'mm.')


def validar_contactos(placa, ref):
    """Distancia del rectángulo de apoyo al anillo de la vía más cercana en el dorso."""
    conector = placa.FindFootprintByReference(ref)
    if not conector or conector.GetPadCount() != 5:
        raise SystemExit(f'Revisar los cinco contactos de {ref}.')
    vias = [(t.GetPosition(), t.GetWidth(pcb.B_Cu)/2) for t in placa.GetTracks()
            if t.GetClass()=='PCB_VIA' and t.IsOnLayer(pcb.B_Cu)]
    for pad in conector.Pads():
        if (not pad.IsOnLayer(pcb.B_Cu) or not pad.IsOnLayer(pcb.B_Mask)
                or pad.IsOnLayer(pcb.B_Paste) or tuple(pad.GetSize()) != (1400000, 1750000)):
            raise SystemExit(f'Revisar la geometría de {ref}.{pad.GetNumber()}.')
        w,h = pad.GetSize()
        if round(pad.GetOrientationDegrees()) % 180 == 90:
            w,h = h,w
        x,y = pad.GetPosition()
        libre = min(hypot(max(abs(x-a)-w/2,0),max(abs(y-b)-h/2,0))-r for (a,b),r in vias)
        if libre < 100000:
            raise SystemExit(f'Una vía invade el margen de contacto en {ref}.{pad.GetNumber()}.')


def clasificar_redes(placa, redes, exportar):
    """Reconcilia la lista completa. Un componente puede tener varios pads de un mismo pin."""
    esquema = defaultdict(set)
    cobre = defaultdict(dict)
    for pin, nombre in redes.items():
        if not nombre.startswith('unconnected-'):
            esquema[nombre].add(pin)
    for pieza in placa.GetFootprints():
        for pad in pieza.Pads():
            nombre = pad.GetNetname()
            if not nombre or nombre.startswith('unconnected-'):
                continue
            clave = pieza.GetReference(), pad.GetNumber()
            if redes.get(clave) != nombre:
                raise SystemExit(f'El pad {clave} no coincide con el esquema en {nombre}')
            cobre[nombre][pad.m_Uuid.AsString()] = (clave, pad)
    resumen, filas = Counter(), []
    conexion = placa.GetConnectivity()

    def lista(pines):
        return ' '.join(f'{r}.{p}' for r, p in sorted(pines))

    for nombre, esperados in sorted(esquema.items()):
        leidos = cobre[nombre]
        terminales = {pin for pin, _ in leidos.values()}
        ausentes = esperados - terminales
        if ausentes:
            raise SystemExit(f'Faltan huellas o pads de {nombre}, revisar {lista(ausentes)}')
        if len(leidos) > 1:
            ancla = next(iter(leidos.values()))[1]
            unidos = {o.m_Uuid.AsString() for o in conexion.GetConnectedItems(ancla)
                      if o.GetClass() == 'PAD'}
            if unidos != set(leidos):
                rotos = {leidos[i][0] for i in set(leidos) - unidos}
                raise SystemExit(f'Continuidad incorrecta de {nombre}, revisar {lista(rotos)}')
        if len(terminales) == 1:
            estado = 'Un terminal'
        else:
            estado = 'Completa'
        resumen[estado] += 1
        filas.append([nombre, estado, len(esperados), len(terminales), len(leidos),
                      lista(terminales), lista(ausentes)])
    if exportar:
        exportar_tabla('redes-placa.csv', ['red','estado','terminales_esquema','terminales_en_placa',
                                           'pads_fisicos','terminales','ausentes'], filas)


    print('Redes con nombre', dict(resumen))
    return resumen


def extraer(placa):
    """Extrae el cobre y las capas reales para el explorador."""
    capas = [pcb.F_Cu] + [getattr(pcb, f'In{i}_Cu') for i in range(1,13)] + [pcb.B_Cu]
    pistas, vias, pads = defaultdict(list), defaultdict(list), defaultdict(list)
    def xy(q):
        return [round(q.x/1e6, 6), round(q.y/1e6, 6)]
    for t in placa.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == 'PCB_VIA':
            vias[n].append([*xy(t.GetStart()), capas.index(t.TopLayer())+1,
                            capas.index(t.BottomLayer())+1, t.GetWidth(t.TopLayer())/1e6])
        elif t.GetClass() == 'PCB_TRACK':
            pistas[n].append([*xy(t.GetStart()), *xy(t.GetEnd()), capas.index(t.GetLayer())+1,
                              t.GetWidth()/1e6, t.GetLength()/1e6])
    for f in placa.GetFootprints():
        for pad in f.Pads():
            n = pad.GetNetname()
            if not n or n.startswith('unconnected-'):
                continue
            pads[n].append([*xy(pad.GetPosition()), f.GetReference()+'.'+pad.GetNumber(),
                            0 if pad.IsOnLayer(pcb.F_Cu) and pad.IsOnLayer(pcb.B_Cu)
                            else capas.index(f.GetLayer())+1])


    return pistas, vias, pads


def explorador(placa, pistas, vias, pads, paginas):
    def xy(q):
        return [round(q.x/1e6, 6), round(q.y/1e6, 6)]
    valores = {f.GetReference(): f.GetValue() for f in placa.GetFootprints()}
    visor = BASE / 'explorador.html'
    with (BASE/'redes-placa.csv').open(encoding='utf8') as f:
        registros = list(csv.DictReader(f))
    contorno = [[*xy(t.GetStart()), *xy(t.GetEnd())] for t in placa.GetDrawings()
                if t.GetLayer() == pcb.Edge_Cuts]
    excluidos = {f.GetReference() for f in placa.GetFootprints() if f.GetAttributes() & pcb.FP_DNP}
    for reg in registros:
        n = reg['red']
        reg['sin_montar'] = sorted({p.split('.')[0] for p in reg['terminales'].split()} & excluidos)
        extremos = (reg['terminales']+' '+reg['ausentes']).split()
        reg['paginas'] = sorted({paginas[t.split('.')[0]] for t in extremos})
        reg['componentes'] = ' '.join(sorted({valores[t.split('.')[0]] for t in extremos}))
        reg.update(p=pads[n], t=pistas[n], v=vias[n])
    datos = json.dumps([contorno, registros], ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')
    antes, marca, cuerpo = visor.read_text(encoding='utf8').partition('<script type="application/json" id="datos">')
    if not marca or '</script>' not in cuerpo:
        raise SystemExit('No se encontró el bloque de datos de explorador.html')
    visor.write_text(antes+marca+datos+'</script>'+cuerpo.split('</script>',1)[1], encoding='utf8')


def comparar_lp5(placa):
    """Comparar con R12, deshaciendo para la firma el cambio de señales de L6 a L5."""
    capas = placa.GetCopperLayerCount()
    plano = [z.GetNetname() for z in placa.Zones() if z.IsOnLayer(pcb.In5_Cu)]
    if (capas != 14 or placa.GetDesignSettings().GetBoardThickness() != 1600000 or plano != ['GND']
            or any(t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcb.In5_Cu for t in placa.GetTracks())):
        raise SystemExit('Revisar la pila de 1,60 mm o el plano de masa de L6.')
    tramos_l5 = 0
    elementos = []
    for t in placa.GetTracks():
        n = t.GetNetname()
        if not n.startswith('LP5_'):
            continue
        if t.GetClass() == 'PCB_VIA':
            elementos.append((n, 'v', *t.GetPosition(), t.TopLayer(), t.BottomLayer(),
                              t.GetWidth(t.TopLayer()), t.GetDrillValue()))
        else:
            capa = t.GetLayer()
            if capa == pcb.In4_Cu:
                tramos_l5 += 1
                capa = pcb.In5_Cu
            elementos.append((n, 't', *t.GetStart(), *t.GetEnd(), capa, t.GetWidth()))
    firma = hashlib.sha256(repr(sorted(elementos)).encode()).hexdigest()
    if tramos_l5 != 159 or firma != '719b81214d94d4b5dab502204259f91f2b7b2e033c6c7ddf8a13b5eb2671b399':
        raise SystemExit('Cambió la geometría de señales LP5_. Repetir el estudio de memoria.')
    print('LPDDR5. Coinciden los', len(elementos), 'tramos y vías de señal de R12 en XY. 159 tramos pasan a L5. L6 queda para GND.')


def puertos(redes, placa):
    refs = {f.GetReference() for f in placa.GetFootprints()}
    if refs.intersection({'J901','J903','J904','J905','J906','J907','J1008','J1009','J1010'}):
        raise SystemExit('Revisar los conectores retirados hasta R15.')
    esperados = {
        'HDMI_D2P': 'J1003.1 U201.AJ28', 'UC2_CC1': 'J1004.A5 U1003.2',
        'UC2_CC2': 'J1004.B5 U1003.1', 'USB2_DS2_DP': 'J1005.3 U213.55',
        'USB2_DS3_DP': 'J1004.A6 J1004.B6', 'SD0_CMD': 'J1006.3',
        'SD0_D3': 'J1006.2', 'SIM_CLK': 'J1007.C3 U1009.9',
        'M.2B_UIM_DATA': 'U1009.12', 'ESIM_IO': 'U1010.3 U1009.11',
        'CODEC_MCLK': 'U1011.11', 'HP_L': 'X8.2', 'HP_R': 'X8.4',
        'PACK_SDA': 'J908.4 VD1051.1 R1083.2', 'PACK_SCL': 'J908.5 VD1052.1 R1084.2', 'CHG_QONn': 'X8.47',
        'PMIC_PWRONn': 'X8.48',
        'VBAT8V4': 'U203.22 U203.23', 'BAT_NTC': 'U203.16 VD1053.1',
        'DSG_OUT': 'R1121.1', 'DSG_GATE': 'R1121.2',
        '/GPIO X10/DBG_GPIO41_MCU': 'VD51.4 VD51.7 X10.17 R250.1',
        '/GPIO X10/DBG_GPIO40_MCU': 'VD51.5 VD51.6 X10.18 R251.1',
        'MCU_GPIO41': 'R250.2 R1106.1', 'MCU_GPIO40': 'R251.2 R1107.1',
        'MUX_INTn': 'U1003.23 U103.8', 'MUX_VCONN_FAULTn_TP': 'U1003.24 TP1003.1',
        'TYPEA_UP_SW_FAULTn': 'U1004.4 U103.10', 'TYPEC_UP_SW_FAULTn': 'U1005.4 U103.9',
        'SIM_SEL': 'U1009.2 U1012.6 U201.B26', 'SIM_CD': 'U1012.3',
        'ESIM_CD': 'U1012.1 R1113.2 R1114.1', 'M.2B_SIM_DETECT': 'U1012.4 X4.66',
        'RTC_32K': 'U215.7 U1013.2 R927.2', 'SUSCLK_BUF': 'U1013.4 R1115.1',
        'M.2B_SUSCLK_32.768kHz': 'R1115.2 X4.68', 'X4_VIO_CFG': 'X4.73 TP1110.1 R1116.2',
        'VCC_1V8_S3': 'R927.1 U1013.5 R1116.1', 'VCC_3V3_S3': 'U1012.5 R1113.1',
        'GND': 'X8.MP U1012.2 U1013.3 R1114.2',
    }
    for i in range(2):
        phy, puerto = f'U{1001+i}', f'J{1001+i}'
        for k,(a,b) in enumerate([(2,3),(4,7),(5,6),(8,9)]):
            for p,j in zip('PN',(a,b)):
                esperados[f'LAN{i}_MDI{k}{p}'] = f'{puerto}.P{j}'
        for pin,n in enumerate(['MDIP0','MDIN0','AVDD10','MDIP1','MDIN1','MDIP2','MDIN2','AVDD10','MDIP3','MDIN3'],1):
            if n.startswith('MDI'):
                esperados[f'LAN{i}_MDI{n[-1]}{n[-2]}'] += f' {phy}.{pin}'
        for pin,n in enumerate(['MDC','MDIO','TXD3','TXD2','TXD1','TXD0','TXCTL','TXCLK'],13):
            esperados[f'ETH{i}_{n}'] = f'{phy}.{pin}'
    # Tabla de interfaces de ONE-X. Comprobar el orden aun si el esquema y la PCB cambian juntos.
    frontal = """GND HP_L GND HP_R GND
        JACK_MIC MCU_AUDIO_HP_DETECT MCU_AUDIO_KEY GND VCC3V3_CONTROL
        VCC3V3_CONTROL MCU_DISPLAY_TE MCU_DISPLAY_RESET MCU_DISPLAY_BACKLIGHT_EN MCU_DISPLAY_BACKLIGHT_PWM
        GND MCU_DISPLAY_D0 MCU_DISPLAY_D1 MCU_DISPLAY_D2 MCU_DISPLAY_SDA
        GND MCU_DISPLAY_SCL GND MCU_DISPLAY_CS GND
        MCU_I2C_CONTROL_SDA MCU_I2C_CONTROL_SCL MCU_EXPANDER_RESET MCU_EXPANDER_INT GND
        MCU_HAPTIC_EN MCU_HAPTIC_PWM GND MCU_POWER_LED_RED MCU_POWER_LED_GREEN
        MCU_POWER_LED_BLUE_DFU MCU_STATUS_LED_DCDC_ENABLE MCU_STATUS_LED_LINE1 MCU_STATUS_LED_LINE2 MCU_STATUS_LED_LINE3
        GND CHG_STATn MCU_NBOOT_DISABLE MCU_DEBUG_TX PACK_ALERTn
        GND CHG_QONn PMIC_PWRONn GND VCC3V3_CONTROL
        GND""".split()
    depuracion = """VCC3V3_CONTROL RESETn_MCU_DBG MCU_SWD_SWCLK_DBG MCU_SWD_SWDIO_DBG MCU_UART_TX_DBG
        MCU_UART_RX_DBG MCU_GPIO41_DBG MCU_GPIO40_DBG RESETn_CPU_DBG UART0_TX_M0_DBG
        UART0_RX_M0_DBG GPIO0_D2_DBG GPIO0_D3_DBG GND""".split()
    bateria = 'VBAT8V4 BAT_NTC GND PACK_SDA PACK_SCL GND DSG_OUT DSG_GATE'.split()
    tacto = ('GND', 'MCU_I2C_CONTROL_SDA', 'MCU_I2C_CONTROL_SCL',
             '/MCU RP2350B/MCU_TOUCHPAD_RDY', 'VCC3V3_CONTROL')
    for ref, orden in [('X8', frontal), ('X14', depuracion), ('J902', tacto), ('J908', bateria)]:
        huella = placa.FindFootprintByReference(ref)
        pines = [p.GetNumber() for p in huella.Pads() if p.GetNumber()]
        if Counter(pines) != Counter([str(i+1) for i in range(len(orden))] + (['MP','MP'] if ref=='X8' else ['1','3'] if ref=='J908' else [])):
            raise SystemExit('Revisar vías útiles y anclajes de '+ref)
        for i, n in enumerate(orden, 1):
            esperados[n] = esperados.get(n, '') + f' {ref}.{i}'
    origen = """MCU_RUNn MCU_SWCLK MCU_SWDIO MCU_UART1_TX MCU_UART1_RX MCU_GPIO41
        MCU_GPIO40 PMIC_RESETn RK_UART0_TX RK_UART0_RX STATUS_CD2 STATUS_CD3""".split()
    for i, n in enumerate(origen, 2):
        r = f'R{1099+i}'
        f = placa.FindFootprintByReference(r)
        if f.GetValue() != ('100R' if i in (5,6,10,11) else '51R') or f.GetAttributes() & pcb.FP_DNP:
            raise SystemExit('Revisar la resistencia de servicio '+r)
        esperados[n] = esperados.get(n, '') + f' {r}.1'
        esperados[depuracion[i-1]] += f' {r}.2'
    for i, n in enumerate('AUX_UART1_TX AUX_UART1_RX AUX_SAI0_SCLK AUX_SAI0_LRCK AUX_SAI0_SDO0 AUX_SAI0_SDI0'.split(),1):
        esperados[n] = f'TP{1100+i}.1'
    for n, terminales in esperados.items():
        for pin in terminales.split():
            if redes.get(tuple(pin.split('.'))) != n:
                raise SystemExit(f'Revisar conexión de {pin} en {n}')
    if any(not placa.FindFootprintByReference(r).GetAttributes() & pcb.FP_DNP for r in ('U1010','R1114')):
        raise SystemExit('La eSIM requiere confirmar variante y provisión antes de montar.')
    if not placa.FindFootprintByReference('X14').GetAttributes() & pcb.FP_DNP:
        raise SystemExit('El cabezal X14 invade la carcasa. Instalar solo en banco.')
    print('Integración de puertos. Comprobadas',len(esperados),'redes de referencia.')


def medir_pares(pistas, vias, pads, exportar):
    """Indicador de cobre total XY. Incluye ramas. No representa retardo de propagación."""
    prefijos = [f'LAN{i}_MDI{j}' for i in range(2) for j in range(4)]
    prefijos += [f'HDMI_D{i}' for i in range(4)]
    prefijos += [f'UC2_{d}{i}' for d in ('RX','TX') for i in (1,2)]
    for i in (2,3):
        prefijos += [f'USB2_DS{i}_D', f'USB3_DS{i}_TX_', f'USB3_PORT{i}_TX_', f'USB3_DS{i}_RX_']
    filas = []
    for base in prefijos:
        p, n = base+'P', base+'N'
        if not pistas[p] or not pistas[n]:
            raise SystemExit('Par sin pistas en '+base)
        a,b = (sum(s[-1] for s in pistas[red]) for red in (p,n))
        filas.append([p,n,round(a,4),round(b,4),round(abs(a-b),4),len(vias[p]),len(vias[n]),
                      len(pads[p]),len(pads[n])])
    filas.sort(key=lambda r: -r[4])
    print('Comparación de',len(filas),'pares por cobre XY. Mayor diferencia',filas[0][4],'mm en',filas[0][0])
    if exportar:
        exportar_tabla('pares-interfaces.csv', ['positivo','negativo','total_P_XY_mm','total_N_XY_mm',
                       'diferencia_XY_mm','vias_P','vias_N','pads_P','pads_N'],filas)


def inventario(placa, paginas):
    componentes, posiciones, pines = [], [], []
    compras = defaultdict(list)
    for f in sorted(placa.GetFootprints(), key=lambda o:o.GetReference()):
        r = f.GetReference()
        att = f.GetAttributes()
        montar = 'no' if att & (pcb.FP_DNP | pcb.FP_EXCLUDE_FROM_BOM) else 'sí'
        huella = str(f.GetFPID().GetLibItemName())
        x,y = (round(a/1e6,6) for a in f.GetPosition())
        id_huella = str(f.GetFPID().GetLibNickname())+':'+huella
        componentes.append([r,f.GetValue(),id_huella,paginas[r],montar,
                            'DNP' if att & pcb.FP_DNP else 'cobre' if montar=='no' else '',
                            f.GetField('Datasheet').GetText()])
        posiciones.append([r,f.GetValue(),f.GetLayerName(),f.GetOrientationDegrees(),
                           round(ORIGEN[0]-x,6),round(ORIGEN[1]-y,6),montar,huella])
        if montar == 'sí':
            compras[f.GetValue(), id_huella].append((r, f.GetLayerName()))
        if r.startswith(('J','X','TP')):
            for t in f.Pads():
                if t.GetNumber():
                    pines.append([r,t.GetNumber(),t.GetPinFunction(),t.GetNetname(),paginas[r],
                                  round(t.GetX()/1e6,6),round(t.GetY()/1e6,6),f.GetLayerName()])
    exportar_tabla('componentes-r15.csv',['ref','valor','huella','hoja','montar','nota','ficha'],componentes)
    exportar_tabla('posiciones.csv',['ref','valor','cara','angulo_KiCad','X_STEP_mm','Y_STEP_mm','montar','huella'],posiciones)
    exportar_tabla('conectores-r15.csv',['ref','pin','funcion','red','hoja','X_KiCad_mm','Y_KiCad_mm','cara'],pines)
    lotes = []
    for (valor, huella), piezas in sorted(compras.items()):
        caras = Counter(c for _,c in piezas)
        lotes.append([valor,huella,caras['F.Cu'],caras['B.Cu'],len(piezas),5*len(piezas),
                      ' '.join(r for r,_ in piezas)])
    exportar_tabla('compras-r15.csv',['valor','huella','cara_F','cara_B','una_placa',
                   'cinco_placas_sin_merma','referencias'],lotes)


def comprobar(nombre, archivo, tmp):
    redes, erc, drc, paginas = auditar(tmp,archivo.with_suffix('.kicad_sch'), archivo)
    conteos = [len(erc)] + [len(drc[k]) for k in ('violations','unconnected_items','schematic_parity')]
    print(nombre, 'ERC, DRC, conexiones abiertas y diferencias con el esquema', *conteos)
    if any(conteos):
        raise SystemExit('Revisar los informes de KiCad de '+nombre)
    placa = pcb.LoadBoard(str(archivo))
    placa.BuildConnectivity()
    if set(paginas) != {f.GetReference() for f in placa.GetFootprints()}:
        raise SystemExit('Diferencias entre referencias de la placa y del esquema.')
    print(nombre,len(paginas),'huellas,',placa.GetCopperLayerCount(),'capas,',
          dict(Counter(t.GetClass() for t in placa.GetTracks())))
    return placa, redes, paginas


def validar_retencion(placa, redes):
    """Comprueba la cara de J908, sus anclajes y el puente de descarga de la principal."""
    base = placa.FindFootprintByReference('J908')
    if base.GetLayer() != pcb.F_Cu:
        raise SystemExit('Revisar la cara de J908.')
    for ref, dx in [('NUT3', -5550000), ('NUT4', 6450000)]:
        tuerca = placa.FindFootprintByReference(ref)
        if (tuerca.GetX() - base.GetX() != dx or tuerca.GetY() != base.GetY()
                or redes.get((ref, '1')) != 'GND' or tuerca.GetAttributes() & pcb.FP_DNP):
            raise SystemExit('Revisar el anclaje '+ref)
    lazo = placa.FindFootprintByReference('R1121')
    if lazo.GetValue() != '0R' or lazo.GetAttributes() & pcb.FP_DNP:
        raise SystemExit('Revisar puente del circuito de descarga.')


def main():
    parser = argparse.ArgumentParser(description='Verificación de ONE-X B.1 R15 con KiCad 10.')
    parser.add_argument('--exportar',action='store_true',help='Actualizar tablas y explorador')
    exportar = parser.parse_args().exportar
    with TemporaryDirectory() as tmp:
        placa, redes, paginas = comprobar('Principal', PCB, Path(tmp))
        validar_hdi(placa, Path(tmp), exportar)
    montadas = [f for f in placa.GetFootprints()
                if not (f.GetAttributes() & (pcb.FP_DNP | pcb.FP_EXCLUDE_FROM_BOM))]
    sin_volumen = [f.GetReference() for f in montadas if not f.Models().size()]
    if sin_volumen:
        raise SystemExit(f'Revisar los modelos de {sorted(sin_volumen)}')
    print('Principal con modelo 3D asignado en',len(montadas),'piezas previstas. Incluye volúmenes aproximados.')
    validar_retencion(placa, redes)
    validar_contactos(placa, 'J902')
    comparar_lp5(placa)
    clasificar_redes(placa,redes,exportar)
    puertos(redes,placa)
    pistas, vias, pads = extraer(placa)
    medir_pares(pistas,vias,pads,exportar)
    if exportar:
        inventario(placa,paginas)
        explorador(placa,pistas,vias,pads,paginas)
    print('Prototipo digital. Pendientes la integridad de señal, potencia y montaje. No fabricar ni alimentar.')


if __name__ == '__main__':
    main()
