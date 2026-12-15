"""Actualiza las vistas de cobre por capa de R15 desde la placa principal de KiCad 10."""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pcbnew as pcb
from verificar import BASE, PCB, ejecutar, exportar_tabla


def plot(archivo, carpeta, nombres):
    """Una lámina por capa con pads, taladros, zonas rellenas y el contorno de KiCad."""
    ejecutar('pcb', 'export', 'svg', '--layers', ','.join(nombres), '--common-layers', 'Edge.Cuts',
             '--page-size-mode', '2', '--mode-multi', '--exclude-drawing-sheet', '--black-and-white',
             '--drill-shape-opt', '2', '-o', str(carpeta)+'/', archivo)
    documentos = []
    for nombre in nombres:
        ruta = carpeta / f"{archivo.stem}-{nombre.replace('.', '_')}.svg"
        texto = ruta.read_text(encoding='utf8')
        # Eliminar la declaración de DTD externa y la hora de exportación para la copia local.
        texto = re.sub(r'<title>.*?</title>', '', texto[texto.index('<svg'):])
        ET.fromstring(texto)
        documentos.append(texto)
    borde = carpeta/'borde.svg'
    ejecutar('pcb', 'export', 'svg', '--layers', 'Edge.Cuts', '--page-size-mode', '2',
             '--mode-single', '--exclude-drawing-sheet', '--black-and-white', '-o', borde, archivo)
    lineas = ' '.join(p.attrib['d'] for p in ET.parse(borde).iter('{http://www.w3.org/2000/svg}path'))
    if not lineas:
        raise ValueError('No se pudo obtener el contorno.')
    return documentos, lineas


def extraer(archivo, nombre, tabla):
    placa = pcb.LoadBoard(str(archivo))
    capas = [pcb.F_Cu] + [getattr(pcb, f'In{i}_Cu') for i in range(1, placa.GetCopperLayerCount()-1)] + [pcb.B_Cu]
    nombres = [placa.GetLayerName(c) for c in capas]
    with TemporaryDirectory() as tmp:
        dibujos, contorno = plot(archivo, Path(tmp), nombres)
    # El SVG con área de página 2 parte del eje del borde, sin su grosor de dibujo.
    borde = placa.GetBoardEdgesBoundingBox()
    anchos = {t.GetWidth() for t in placa.GetDrawings() if t.GetLayer()==pcb.Edge_Cuts}
    if len(anchos) != 1:
        raise ValueError('El espesor del contorno cambió. Revisar el origen de la proyección.')
    ancho = anchos.pop()
    x0, y0 = borde.GetX()+ancho/2, borde.GetY()+ancho/2
    w, h = (borde.GetWidth()-ancho)/1e6, (borde.GetHeight()-ancho)/1e6

    def xy(q):
        return [round((q.x-x0)/1e6, 6), round((q.y-y0)/1e6, 6)]

    pistas = [[] for _ in capas]
    longitudes = [0.0]*len(capas)
    vias = []
    redes = {}
    for t in placa.GetTracks():
        red = redes.setdefault(t.GetNetname(), len(redes))
        if t.GetClass() == 'PCB_TRACK':
            i = capas.index(t.GetLayer())
            pistas[i].append([*xy(t.GetStart()), *xy(t.GetEnd()), t.GetWidth()/1e6, red])
            longitudes[i] += t.GetLength()/1e6
        elif t.GetClass() == 'PCB_VIA':
            vias.append([*xy(t.GetPosition()), capas.index(t.TopLayer()), capas.index(t.BottomLayer()),
                         t.GetWidth(t.TopLayer())/1e6, t.GetDrillValue()/1e6, red])
        else:
            raise ValueError(f'Revisar el nuevo tipo de pista {t.GetClass()} en {archivo.name}')
    filas = []
    for i, capa in enumerate(capas):
        zonas = [z.GetNetname() for z in placa.Zones() if z.IsOnLayer(capa) and not z.GetIsRuleArea()]
        n = sum(a <= i <= b for x,y,a,b,*_ in vias)
        tabla.append([nombre,i+1,nombres[i],len(pistas[i]),round(longitudes[i],6),n,
                      len({p[-1] for p in pistas[i]}),len(zonas),' | '.join(zonas)])
        filas.append(dict(nombre=nombres[i], pistas=pistas[i], mm=round(longitudes[i],6),
                          vias=n, zonas=zonas, svg=dibujos[i]))
    print(nombre, sum(map(len,pistas)), 'tramos', round(sum(longitudes),3), 'mm', len(vias), 'vías')
    return dict(w=w,h=h,borde=contorno,capas=filas,vias=vias,redes=list(redes))


def main():
    tabla = []
    datos = extraer(PCB, 'Principal', tabla)
    visor = BASE/'trazados.html'
    antes, marca, cuerpo = visor.read_text(encoding='utf8').partition('<script type="application/json" id="datos">')
    if not marca or '</script>' not in cuerpo:
        raise ValueError('No se encontró el bloque de datos en trazados.html')
    contenido = json.dumps(datos, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')
    visor.write_text(antes+marca+contenido+'</script>'+cuerpo.split('</script>',1)[1],encoding='utf8')
    exportar_tabla('trazados.csv', ['placa','nivel','capa','tramos','longitud_XY_mm','vias_que_cruzan',
                                    'redes_con_pistas','zonas','redes_de_zonas'],tabla)


if __name__ == '__main__':
    main()
