"""
Gráficas nativas de Word (editables) para la nota.

Cada función arma una gráfica de Office con sus datos en un Excel incrustado,
igual que si se hiciera con Insertar > Gráfico en Word. Se guardan dos archivos
en la carpeta de la nota:
    graficaN.chart.xml   la gráfica (formato de Office)
    graficaN.xlsx        sus datos (Word los abre con "Editar datos")
construir_nota.py los mete al Word cuando el contenido dice CHART|graficaN.

El XML base lo arma python-pptx (las gráficas de Word y PowerPoint son el mismo
formato); aquí solo se ajusta el estilo para que se vea como la nota.
"""

import copy
import os

from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.chart.xmlwriter import ChartXmlWriter
from pptx.enum.chart import XL_CHART_TYPE

C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"c": C, "a": A}

# Área de trazado (x, y, ancho, alto como fracción de la gráfica), tomada de la nota editada a mano
AREA_G1 = (0.1150, 0.2480, 0.8020, 0.5616)
AREA_G5 = (0.0927, 0.0637, 0.8119, 0.7694)
# Corrimiento de las cajas del último mes en la Gráfica 1 (x, y como fracción de la gráfica)
CAJA_G1_EXP = (0.0540, -0.0452)
CAJA_G1_IMP = (0.0540, -0.1040)

LETRA = "Noto Sans"
TAM = 700          # 7 puntos
GRIS_EJE = "BFBFBF"
GRIS_TEXTO = "404040"


# =====================================================================
# 1. PIEZAS DE XML
# =====================================================================

def nodo(xml):
    # Texto XML -> elemento (con los espacios de nombres de las gráficas)
    texto = f'<x xmlns:c="{C}" xmlns:a="{A}" xmlns:r="{R}">{xml}</x>'
    return etree.fromstring(texto)[0]


def texto_props(tam=TAM, color=GRIS_TEXTO, negrita=False, rot=None):
    # Letra de un elemento de la gráfica
    b = ' b="1"' if negrita else ' b="0"'
    r = f' rot="{rot}" vert="horz"' if rot is not None else ''
    return (f'<c:txPr><a:bodyPr{r}/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="{tam}"{b}>'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:latin typeface="{LETRA}"/><a:cs typeface="{LETRA}"/></a:defRPr></a:pPr>'
            f'<a:endParaRPr lang="es-MX"/></a:p></c:txPr>')


def relleno(color):
    return f'<c:spPr><a:solidFill><a:srgbClr val="{color.lstrip("#")}"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>'


def linea(color, grosor=19050):
    return (f'<c:spPr><a:ln w="{grosor}" cap="rnd"><a:solidFill><a:srgbClr val="{color.lstrip("#")}"/></a:solidFill>'
            f'<a:round/></a:ln></c:spPr>')


def quitar(padre, etiqueta):
    for e in padre.findall(etiqueta, NS):
        padre.remove(e)


def poner_despues(padre, nuevo, etiquetas_antes):
    # Inserta "nuevo" después del último hijo cuyo nombre esté en etiquetas_antes (orden del esquema)
    pos = 0
    for i, hijo in enumerate(padre):
        nombre = etree.QName(hijo).localname
        if nombre in etiquetas_antes:
            pos = i + 1
    padre.insert(pos, nuevo)


# =====================================================================
# 2. ESTILO GENERAL
# =====================================================================

def estilo_general(raiz, leyenda=True):
    # Letra, sin borde, leyenda arriba, sin título
    chart = raiz.find("c:chart", NS)
    quitar(chart, "c:title")
    atd = chart.find("c:autoTitleDeleted", NS)
    if atd is None:
        chart.insert(0, nodo('<c:autoTitleDeleted val="1"/>'))
    else:
        atd.set("val", "1")

    quitar(chart, "c:legend")
    if leyenda:
        ley = nodo('<c:legend><c:legendPos val="t"/><c:overlay val="0"/>' + texto_props() + '</c:legend>')
        poner_despues(chart, ley, ["autoTitleDeleted", "pivotFmts", "view3D", "floor", "sideWall", "backWall", "plotArea"])

    # Sin borde ni fondo en el área de la gráfica, letra general
    quitar(raiz, "c:spPr")
    quitar(raiz, "c:txPr")
    raiz.append(nodo('<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'))
    raiz.append(nodo(texto_props()))


def estilo_ejes(raiz, formato_valor="#,##0", minimo=None, maximo=None, unidad_mayor=None,
                sin_valores=False, rotar_categorias=False, saltar=None, etiquetas_abajo=False,
                linea_valor=True, marcas_fuera=False):
    plot = raiz.find(".//c:plotArea", NS)
    for eje in plot.findall("c:catAx", NS) + plot.findall("c:valAx", NS):
        quitar(eje, "c:majorGridlines")
        quitar(eje, "c:spPr")
        quitar(eje, "c:txPr")
        es_valor = etree.QName(eje).localname == "valAx"
        tick = eje.find("c:majorTickMark", NS)
        if tick is not None:
            if marcas_fuera:
                tick.set("val", "out")
            else:
                tick.set("val", "none")
        # Línea del eje en gris claro
        if es_valor and not linea_valor:
            sp = nodo('<c:spPr><a:ln><a:noFill/></a:ln></c:spPr>')
        else:
            sp = nodo(f'<c:spPr><a:ln w="6350"><a:solidFill><a:srgbClr val="{GRIS_EJE}"/></a:solidFill></a:ln></c:spPr>')
        rot = -5400000 if (rotar_categorias and not es_valor) else None
        poner_despues(eje, sp, ["axId", "scaling", "delete", "axPos", "majorGridlines", "minorGridlines", "title",
                                "numFmt", "majorTickMark", "minorTickMark", "tickLblPos"])
        poner_despues(eje, nodo(texto_props(rot=rot)), ["axId", "scaling", "delete", "axPos", "majorGridlines",
                                                        "minorGridlines", "title", "numFmt", "majorTickMark",
                                                        "minorTickMark", "tickLblPos", "spPr"])
        if es_valor:
            # Formato de los números del eje (va antes de majorTickMark)
            quitar(eje, "c:numFmt")
            poner_despues(eje, nodo(f'<c:numFmt formatCode=\'{formato_valor}\' sourceLinked="0"/>'),
                          ["axId", "scaling", "delete", "axPos", "majorGridlines", "minorGridlines", "title"])
            # Escala: orientación, máximo y mínimo, en ese orden
            esc = eje.find("c:scaling", NS)
            for hijo in list(esc):
                esc.remove(hijo)
            esc.append(nodo('<c:orientation val="minMax"/>'))
            if maximo is not None:
                esc.append(nodo(f'<c:max val="{maximo}"/>'))
            if minimo is not None:
                esc.append(nodo(f'<c:min val="{minimo}"/>'))
            if unidad_mayor is not None:
                quitar(eje, "c:majorUnit")
                poner_despues(eje, nodo(f'<c:majorUnit val="{unidad_mayor}"/>'),
                              ["axId", "scaling", "delete", "axPos", "majorGridlines", "minorGridlines", "title",
                               "numFmt", "majorTickMark", "minorTickMark", "tickLblPos", "spPr", "txPr", "crossAx",
                               "crosses", "crossesAt", "crossBetween"])
            if sin_valores:
                eje.find("c:delete", NS).set("val", "1")
        else:
            pos = eje.find("c:tickLblPos", NS)
            if pos is not None and etiquetas_abajo:
                pos.set("val", "low")
            quitar(eje, "c:tickLblSkip")
            quitar(eje, "c:tickMarkSkip")
            if saltar is not None:
                antes = ["axId", "scaling", "delete", "axPos", "majorGridlines", "minorGridlines", "title",
                         "numFmt", "majorTickMark", "minorTickMark", "tickLblPos", "spPr", "txPr", "crossAx",
                         "crosses", "crossesAt", "auto", "lblAlgn", "lblOffset"]
                poner_despues(eje, nodo(f'<c:tickLblSkip val="{saltar}"/>'), antes)
                if marcas_fuera:
                    poner_despues(eje, nodo(f'<c:tickMarkSkip val="{saltar}"/>'), antes + ["tickLblSkip"])


# =====================================================================
# 3. SERIES Y ETIQUETAS
# =====================================================================

def series_de(raiz):
    return raiz.findall(".//c:ser", NS)


def color_barra(ser, color):
    quitar(ser, "c:spPr")
    poner_despues(ser, nodo(relleno(color)), ["idx", "order", "tx"])
    # Sin esto, Word pinta las barras negativas en blanco (solo el contorno)
    quitar(ser, "c:invertIfNegative")
    poner_despues(ser, nodo('<c:invertIfNegative val="0"/>'), ["idx", "order", "tx", "spPr"])


def color_linea(ser, color, grosor=19050, marcador="none", tam_marcador=4):
    quitar(ser, "c:spPr")
    quitar(ser, "c:marker")
    poner_despues(ser, nodo(linea(color, grosor)), ["idx", "order", "tx"])
    if marcador == "none":
        m = '<c:marker><c:symbol val="none"/></c:marker>'
    else:
        m = (f'<c:marker><c:symbol val="{marcador}"/><c:size val="{tam_marcador}"/>'
             f'<c:spPr><a:solidFill><a:srgbClr val="{color.lstrip("#")}"/></a:solidFill>'
             f'<a:ln><a:noFill/></a:ln></c:spPr></c:marker>')
    poner_despues(ser, nodo(m), ["idx", "order", "tx", "spPr"])
    suave = ser.find("c:smooth", NS)
    if suave is not None:
        suave.set("val", "0")


def etiquetas_serie(ser, formato, posicion="outEnd", negrita=False, tam=600, color=GRIS_TEXTO):
    # Valor arriba de cada barra o punto
    quitar(ser, "c:dLbls")
    dl = nodo(f'<c:dLbls><c:numFmt formatCode=\'{formato}\' sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
              + texto_props(tam, color, negrita) +
              f'<c:dLblPos val="{posicion}"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/>'
              '<c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>')
    poner_despues(ser, dl, ["idx", "order", "tx", "spPr", "invertIfNegative", "pictureOptions", "marker", "dPt"])


def etiqueta_caja(ser, punto, formato, color, posicion="r"):
    # Solo un punto con etiqueta blanca sobre fondo de color (las "cajas" de la nota)
    quitar(ser, "c:dLbls")
    dl = nodo(
        f'<c:dLbls><c:dLbl><c:idx val="{punto}"/><c:numFmt formatCode=\'{formato}\' sourceLinked="0"/>'
        f'<c:spPr><a:solidFill><a:srgbClr val="{color.lstrip("#")}"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>'
        + texto_props(600, "FFFFFF", True) +
        f'<c:dLblPos val="{posicion}"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/>'
        '<c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbl>'
        '<c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/><c:showSerName val="0"/>'
        '<c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>')
    poner_despues(ser, dl, ["idx", "order", "tx", "spPr", "invertIfNegative", "pictureOptions", "marker", "dPt"])


def area_trazado(raiz, area):
    # Fija el tamaño y la posición del área de trazado (como al moverla a mano en Word)
    x, y, w, h = area
    plot = raiz.find(".//c:plotArea", NS)
    quitar(plot, "c:layout")
    plot.insert(0, nodo(f'<c:layout><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/>'
                        f'<c:yMode val="edge"/><c:x val="{x}"/><c:y val="{y}"/><c:w val="{w}"/><c:h val="{h}"/>'
                        '</c:manualLayout></c:layout>'))


def mover_caja(ser, corrimiento):
    # Mueve la caja de un punto (la de etiqueta_caja) x, y como fracción de la gráfica
    dl = ser.find("c:dLbls/c:dLbl", NS)
    if dl is None:
        return
    x, y = corrimiento
    quitar(dl, "c:layout")
    dl.insert(1, nodo(f'<c:layout><c:manualLayout><c:x val="{x}"/><c:y val="{y}"/></c:manualLayout></c:layout>'))


def separacion_barras(raiz, gap, overlap):
    for bc in raiz.findall(".//c:barChart", NS):
        g = bc.find("c:gapWidth", NS)
        if g is None:
            poner_despues(bc, nodo(f'<c:gapWidth val="{gap}"/>'), ["barDir", "grouping", "varyColors", "ser", "dLbls"])
        else:
            g.set("val", str(gap))
        o = bc.find("c:overlap", NS)
        if o is None:
            poner_despues(bc, nodo(f'<c:overlap val="{overlap}"/>'), ["barDir", "grouping", "varyColors", "ser",
                                                                       "dLbls", "gapWidth"])
        else:
            o.set("val", str(overlap))


# =====================================================================
# 4. ARMAR Y GUARDAR
# =====================================================================

def datos_grafica(categorias, series, formato="General"):
    datos = CategoryChartData(number_format=formato)
    datos.categories = categorias
    for nombre, valores in series:
        limpios = []
        for v in valores:
            if v is None or v != v:      # NaN -> vacío
                limpios.append(None)
            else:
                limpios.append(float(v))
        datos.add_series(nombre, limpios)
    return datos


def base(tipo, categorias, series, formato="General"):
    datos = datos_grafica(categorias, series, formato)
    xml = ChartXmlWriter(tipo, datos).xml
    raiz = etree.fromstring(xml.encode("utf-8"))
    return raiz, datos


def guardar(raiz, datos, salida):
    # salida = ruta sin extensión (…/grafica1); deja grafica1.chart.xml y grafica1.xlsx
    # Identificadores de ejes positivos (el esquema de Office no acepta negativos)
    for e in raiz.findall(".//c:axId", NS) + raiz.findall(".//c:crossAx", NS):
        e.set("val", str(abs(int(e.get("val")))))
    quitar(raiz, "c:externalData")
    raiz.append(nodo('<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData>'))
    with open(salida + ".chart.xml", "wb") as f:
        f.write(etree.tostring(raiz, xml_declaration=True, encoding="UTF-8", standalone=True))
    with open(salida + ".xlsx", "wb") as f:
        f.write(datos.xlsx_blob)


# =====================================================================
# 5. GRÁFICAS DE LA NOTA
# =====================================================================

def balanza(etiquetas, exp, imp_neg, bal, salida, colores, minimo, maximo):
    # Gráfica 1: barras apiladas (exportaciones arriba, importaciones abajo) y la balanza en línea
    raiz, datos = base(XL_CHART_TYPE.COLUMN_STACKED, etiquetas,
                       [("Exportaciones", exp), ("Importaciones", imp_neg), ("Balanza Comercial", bal)])
    plot = raiz.find(".//c:plotArea", NS)
    barras = plot.find("c:barChart", NS)
    sers = barras.findall("c:ser", NS)

    # La tercera serie pasa a una gráfica de línea sobre los mismos ejes
    ser_bal = sers[2]
    barras.remove(ser_bal)
    ejes = []
    for ax in barras.findall("c:axId", NS):
        ejes.append(ax.get("val"))
    quitar(ser_bal, "c:invertIfNegative")
    lc = nodo('<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/></c:lineChart>')
    lc.append(ser_bal)
    lc.append(nodo('<c:marker val="1"/>'))
    for e in ejes:
        lc.append(nodo(f'<c:axId val="{e}"/>'))
    barras.addnext(lc)

    color_barra(sers[0], colores[0])
    color_barra(sers[1], colores[1])
    color_linea(ser_bal, colores[2], 19050, "circle", 3)
    ultimo = len(etiquetas) - 1
    etiqueta_caja(sers[0], ultimo, "#,##0", colores[0], "inEnd")
    etiqueta_caja(sers[1], ultimo, "#,##0", colores[1], "inEnd")
    etiqueta_caja(ser_bal, ultimo, "#,##0", colores[2], "r")
    mover_caja(sers[0], CAJA_G1_EXP)
    mover_caja(sers[1], CAJA_G1_IMP)

    separacion_barras(raiz, 40, 100)
    area_trazado(raiz, AREA_G1)
    estilo_general(raiz)
    estilo_ejes(raiz, "#,##0", minimo, maximo, 100, rotar_categorias=True, saltar=4, etiquetas_abajo=True)
    guardar(raiz, datos, salida)


def barras_agrupadas(categorias, series, colores, salida, formato_etiqueta=None, etiquetar=(),
                     formato_eje="#,##0", maximo=None, unidad=None, sin_eje=False, rotar=False,
                     cajas=False, tam_etiqueta=600, color_etiqueta=GRIS_TEXTO):
    # Gráficas 2, 3, 4 y 7: una barra por serie en cada categoría
    raiz, datos = base(XL_CHART_TYPE.COLUMN_CLUSTERED, categorias, series)
    sers = series_de(raiz)
    for k, ser in enumerate(sers):
        color_barra(ser, colores[k])
        nombre = series[k][0]
        if formato_etiqueta is not None and (len(etiquetar) == 0 or nombre in etiquetar):
            if cajas:
                quitar(ser, "c:dLbls")
                dl = nodo(f'<c:dLbls><c:numFmt formatCode=\'{formato_etiqueta}\' sourceLinked="0"/>'
                          f'<c:spPr><a:solidFill><a:srgbClr val="{colores[k].lstrip("#")}"/></a:solidFill></c:spPr>'
                          + texto_props(tam_etiqueta, "FFFFFF", True) +
                          '<c:dLblPos val="outEnd"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/>'
                          '<c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>')
                poner_despues(ser, dl, ["idx", "order", "tx", "spPr", "invertIfNegative"])
            else:
                etiquetas_serie(ser, formato_etiqueta, "outEnd", True, tam_etiqueta, color_etiqueta)
    separacion_barras(raiz, 40, 0)
    estilo_general(raiz)
    estilo_ejes(raiz, formato_eje, 0, maximo, unidad, sin_valores=sin_eje, rotar_categorias=rotar,
                linea_valor=False)
    guardar(raiz, datos, salida)


def lineas(categorias, series, colores, salida, minimo=None, maximo=None, unidad=None, saltar=3,
           marcador_primera=None, caja_ultimo=None, grosores=None, leyenda=True, area=None):
    # Gráficas 5, 6 y 8: una línea por serie; la primera puede llevar marcador
    raiz, datos = base(XL_CHART_TYPE.LINE, categorias, series)
    sers = series_de(raiz)
    for k, ser in enumerate(sers):
        grosor = 15875
        if grosores is not None:
            grosor = grosores[k]
        marcador = "none"
        if k == 0 and marcador_primera is not None:
            marcador = marcador_primera
        color_linea(ser, colores[k], grosor, marcador, 3)
    if caja_ultimo is not None:
        etiqueta_caja(sers[0], len(categorias) - 1, caja_ultimo, colores[0], "r")
    if area is not None:
        area_trazado(raiz, area)
    estilo_general(raiz, leyenda)
    estilo_ejes(raiz, "#,##0", minimo, maximo, unidad, rotar_categorias=True, saltar=saltar, marcas_fuera=True)
    guardar(raiz, datos, salida)
