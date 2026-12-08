"""
Nota mensual generada desde el tablero (página "Nota del mes").

Es la misma nota que dw_nota.py de la carpeta del mes: mismo texto, cuadros y
gráficas editables. La diferencia está en de dónde salen los datos:
  - Balanza, países y sectores: las bases del tablero (ms y xs).
  - T-MEC y arancel efectivo: calculados con metricas.py (fuentes_tablero.py),
    en lugar de las salidas 10 y 12 de la carpeta del mes.
Deja todo en Dashboard/intermediate/nota/.
"""

import os
import sys
import subprocess
from decimal import Decimal, ROUND_HALF_UP

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import fuentes_tablero as dw_base                               # datos del tablero

# =====================================================================
# 1. RUTAS Y CONSTANTES
# =====================================================================

NOTA_DIR = os.path.dirname(os.path.abspath(__file__))           # plantilla y scripts
SALIDA_DIR = dw_base.SALIDA_DIR                                  # lo que se genera
sys.path.append(NOTA_DIR)
import estilo_graficas as eg                                    # colores y estilo
import graficas_word as gw                                      # gráficas editables en Word

FUENTE = "CAP|Fuente: Elaboración propia con datos del Census Bureau."

# Colores de las gráficas, tomados de la nota de septiembre 2026
GUINDA = "#9d2449"
GUINDA_OSC = "#621132"
DORADO = "#b38e5d"
BEIGE = "#d4c19c"
VERDE = "#285c4d"
VERDE_OSC = "#13322b"
CIAN = "#00b0f0"
GRIS = "#999999"
NEGRO = "#262626"
PALETA = [DORADO, GUINDA, VERDE, CIAN, GUINDA_OSC, VERDE_OSC, BEIGE, GRIS]

# Color de cada país o sector en cada gráfica (si no está, toma el siguiente de PALETA)
COLORES_G2 = {"Taiwán": DORADO, "Vietnam": BEIGE, "México": VERDE, "China": GUINDA_OSC, "Tailandia": GRIS}
COLORES_G34 = {"México": DORADO, "Canadá": GUINDA, "Países Bajos": VERDE_OSC, "China": VERDE,
               "Reino Unido": CIAN, "Japón": GUINDA_OSC, "Vietnam": CIAN, "Taiwán": GUINDA_OSC,
               "Alemania": VERDE_OSC}
COLORES_G7 = {"Total": DORADO, "México": GUINDA, "Canadá": VERDE, "Taiwán": BEIGE, "China": GUINDA_OSC,
              "Vietnam": VERDE_OSC}
COLORES_G6 = {"111": GUINDA, "331": VERDE, "334": BEIGE}
COLORES_G8 = {"337": GUINDA, "332": VERDE, "336": BEIGE, "333": GUINDA_OSC, "331": VERDE_OSC}
ORDEN_G8 = ["337", "332", "336", "333", "331"]

# Sectores de la Gráfica 6 (uso del T-MEC por sector)
# Nombres más cortos solo dentro de los cuadros de sectores
NOMBRES_CUADRO = {"Equipo de cómputo": "Eq. de cómputo", "Equipo de transporte": "Eq. de transporte"}
# Anchos de columna (dxa) de los Cuadros 3 y 6
ANCHOS_CUADRO_3 = [990, 549, 755, 990, 815, 989]
ANCHOS_CUADRO_6 = [881, 587, 734, 1046, 881, 1048]

SECTORES_TMEC = ["111", "331", "334"]
TOP_PAISES_GRAFICA = 6

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul",
                "ago", "sep", "oct", "nov", "dic"]

# Cuántos países y sectores entran en cada cuadro
TOP_DEFICIT = 5
TOP_PAISES = 5
TOP_SECTORES = 6
TOP_SECTORES_MEX = 5
# Sectores que no entran a los cuadros de sectores (como en la nota de septiembre).
# Los códigos 9xx (no son sectores) siempre se excluyen.
EXCLUIR_SECTORES = ["211"]

# Nombres en español por código de país del Census (si falta uno, usa el nombre en inglés)
NOMBRES_PAISES = {
    "-": "Total", "2010": "México", "1220": "Canadá", "5700": "China",
    "5520": "Vietnam", "5830": "Taiwán", "5490": "Tailandia",
    "5800": "Corea del Sur", "4280": "Alemania", "5880": "Japón",
    "5330": "India", "5570": "Malasia", "4190": "Irlanda",
    "4210": "Países Bajos", "4120": "Reino Unido", "4419": "Suiza",
    "5590": "Singapur", "4759": "Italia", "4279": "Francia", "3510": "Brasil",
    "5600": "Indonesia", "4231": "Bélgica", "5081": "Israel",
    "6021": "Australia", "5650": "Filipinas", "5820": "Hong Kong",
    "4700": "España",
}

# Nombres cortos de sectores para la nota (NAICS a 3 dígitos)
SECTORES_NOTA = {
    "111": "Agricultura", "112": "Ganadería", "113": "Productos forestales",
    "114": "Pesca", "211": "Petróleo y gas", "212": "Minería",
    "311": "Industria alimentaria", "312": "Bebidas y tabaco",
    "313": "Insumos textiles", "314": "Productos textiles",
    "315": "Prendas de vestir", "316": "Cuero y piel",
    "321": "Industria de la madera", "322": "Industria del papel",
    "323": "Impresión", "324": "Derivados del petróleo",
    "325": "Industria química", "326": "Plástico y hule",
    "327": "Minerales no metálicos", "331": "Metálicas básicas",
    "332": "Productos metálicos", "333": "Maquinaria y equipo",
    "334": "Equipo de cómputo", "335": "Accesorios eléctrico-electrónicos",
    "336": "Equipo de transporte", "337": "Muebles",
    "339": "Otras manufacturas", "910": "Desperdicios y chatarra",
    "920": "Mercancía usada", "930": "Mercancía usada", "980": "Bienes devueltos",
    "990": "Disposiciones especiales",
}

ORDINALES = ["", "el más alto", "el segundo más alto", "el tercero más alto",
             "el cuarto más alto", "el quinto más alto", "el sexto más alto",
             "el séptimo más alto", "el octavo más alto", "el noveno más alto",
             "el décimo más alto"]


# =====================================================================
# 2. FUNCIONES DE APOYO (números y palabras)
# =====================================================================

def redondea(x, dec=1):
    # Redondeo "de toda la vida" (0.05 -> 0.1), no el de Python (al par)
    if dec == 0:
        patron = "1"
    else:
        patron = "0." + "0" * (dec - 1) + "1"
    return float(Decimal(str(x)).quantize(Decimal(patron), rounding=ROUND_HALF_UP))


def fmt(x, dec=1):
    # 1234.567 -> "1,234.6"
    return f"{redondea(x, dec):,.{dec}f}"


def pct(actual, anterior):
    # Variación porcentual
    return (actual / anterior - 1) * 100


def cambio(var, sube="un incremento", baja="una caída"):
    # Palabra para la dirección de la variación (sin signos + o -)
    if var >= 0:
        return sube
    return baja


def lista_es(items):
    # ["A", "B", "C"] -> "A, B y C"  (usa "e" antes de palabras con sonido i)
    if len(items) == 0:
        return ""
    if len(items) == 1:
        return items[0]
    ultimo = items[-1]
    conj = " y "
    if ultimo.lower().startswith("i") or ultimo.lower().startswith("hi"):
        conj = " e "
    return ", ".join(items[:-1]) + conj + ultimo


def une_largas(items):
    # Para frases largas que ya traen comas: "A; B, y C"
    if len(items) == 1:
        return items[0]
    return "; ".join(items[:-1]) + ", y " + items[-1]


def mes_corto(year, month, sept=False):
    # (2026, 9) -> "sep-26"  (con sept=True -> "sept-26", como en las gráficas de la nota)
    mes = MESES_CORTOS[month - 1]
    if sept and month == 9:
        mes = "sept"
    return f"{mes}-{str(year)[2:]}"


def marca_mes(month):
    # Texto que va dentro de las gráficas de líneas: "Sept.", "Oct."...
    if month == 9:
        return "Sept."
    return MESES_CORTOS[month - 1].capitalize() + "."


def nombre_pais(code, nombre_ingles=""):
    if code in NOMBRES_PAISES:
        return NOMBRES_PAISES[code]
    return str(nombre_ingles).title()


def nombre_sector(code):
    if code in SECTORES_NOTA:
        return SECTORES_NOTA[code]
    if code in dw_base.SECTORES:
        return dw_base.SECTORES[code]
    return code


def lineas_cuadro(encabezado, filas, anchos):
    # Renglones TW / TR del archivo de contenido (ver construir_nota.py)
    lineas = []
    texto_anchos = []
    for a in anchos:
        texto_anchos.append(str(a))
    lineas.append("TW|" + ",".join(texto_anchos))
    lineas.append("TR|" + "||".join(encabezado))
    for fila in filas:
        lineas.append("TR|" + "||".join(fila))
    return lineas


# =====================================================================
# 3. GRÁFICAS (mismo estilo que la nota; título y fuente van en el Word)
# =====================================================================

def colores_para(nombres, preferidos):
    # Color de cada serie: el de la nota si existe, si no el siguiente libre de PALETA
    usados = []
    colores = []
    for nombre in nombres:
        color = preferidos.get(nombre)
        if color is None or color in usados:
            for c in PALETA:
                if c not in usados:
                    color = c
                    break
        usados.append(color)
        colores.append(color)
    return colores


def caja(ax, x, y, texto, color, tam=6):
    # Etiqueta con fondo de color y letra blanca (como las de la nota)
    ax.text(x, y, texto, ha="left", va="center", fontsize=tam, color="white", fontweight="bold",
            bbox=dict(boxstyle="square,pad=0.3", fc=color, ec="none"))


def ejes(ax, izquierdo=True):
    # Ejes en gris claro, sin cuadrícula
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(izquierdo)
    ax.spines["left"].set_color("#bfbfbf")
    ax.spines["bottom"].set_color("#bfbfbf")
    ax.grid(False)
    ax.tick_params(axis="both", length=0, labelsize=6)


def orden_por_renglon(items, ncol):
    # Matplotlib llena la leyenda por columnas; esto la deja por renglones, como en Excel
    n = len(items)
    renglones = (n + ncol - 1) // ncol
    nuevo = []
    for c in range(ncol):
        for r in range(renglones):
            i = r * ncol + c
            if i < n:
                nuevo.append(items[i])
    return nuevo


def leyenda(ax, ncol, handles=None, labels=None):
    # Leyenda arriba de la gráfica, leída por renglones
    if handles is None:
        handles, labels = ax.get_legend_handles_labels()
    handles = orden_por_renglon(list(handles), ncol)
    labels = orden_por_renglon(list(labels), ncol)
    ax.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=ncol,
              fontsize=6, handlelength=1.0, columnspacing=1.0, frameon=False)


def ordena_series(series, preferidos):
    # Pone las series en el orden de la nota (el de las llaves de "preferidos"); las demás al final
    ordenadas = []
    for nombre in preferidos:
        for s in series:
            if s[0] == nombre:
                ordenadas.append(s)
    for s in series:
        if s not in ordenadas:
            ordenadas.append(s)
    return ordenadas


def marcas_x(ax, etiquetas, cada):
    # Etiquetas del eje x cada "cada" meses, empezando en la primera, giradas 90 grados
    pos = list(range(0, len(etiquetas), cada))
    textos = []
    for p in pos:
        textos.append(etiquetas[p])
    ax.set_xticks(pos)
    ax.set_xticklabels(textos, rotation=90, fontsize=5.8)


def grafica_balanza(etiquetas, exp, imp, bal, salida):
    # Gráfica 1: exportaciones (beige) arriba, importaciones (guinda) abajo y balanza (verde)
    fig, ax = plt.subplots(figsize=(eg.ANCHO, eg.ALTO + 0.4), dpi=300)
    x = list(range(len(etiquetas)))
    imp_neg = []
    for v in imp:
        imp_neg.append(-v)
    b1 = ax.bar(x, exp, color=BEIGE, width=0.75)
    b2 = ax.bar(x, imp_neg, color=GUINDA, width=0.75)
    l1, = ax.plot(x, bal, color=VERDE, lw=1.4, marker="o", ms=2.2)

    # Etiquetas del último mes, en cajas del color de cada serie
    caja(ax, x[-1] + 1.0, exp[-1], f"{exp[-1]:,.0f}", BEIGE)
    caja(ax, x[-1] + 1.0, bal[-1], f"{bal[-1]:,.0f}", VERDE)
    caja(ax, x[-1] + 1.0, imp_neg[-1], f"{imp_neg[-1]:,.0f}", GUINDA)

    piso = (int(min(imp_neg) / 100) - 1) * 100
    techo = (int(max(exp) / 100) + 1) * 100
    ax.set_ylim(piso, techo)
    ax.set_yticks(list(range(piso, techo + 1, 100)))
    ax.set_xlim(-0.8, len(x) + 4)
    marcas_x(ax, etiquetas, 4)
    ejes(ax)
    ax.spines["bottom"].set_visible(False)
    leyenda(ax, 2, [b1, b2, l1], ["Exportaciones", "Importaciones", "Balanza Comercial"])
    fig.tight_layout()
    fig.savefig(salida)
    plt.close(fig)

    # Versión editable para Word (mismos datos y colores)
    gw.balanza(etiquetas, exp, imp_neg, bal, salida[:-4], [BEIGE, GUINDA, VERDE], piso, techo)


def grafica_barras_anios(anios, series, salida, etiquetar):
    # Gráfica 2: barras agrupadas por año, una por país; etiqueta en caja a los de "etiquetar"
    fig, ax = plt.subplots(figsize=(eg.ANCHO, eg.ALTO + 0.4), dpi=300)
    series = ordena_series(series, COLORES_G2)
    nombres = []
    for nombre, valores in series:
        nombres.append(nombre)
    colores = colores_para(nombres, COLORES_G2)
    n = len(series)
    ancho = 0.8 / n
    tope = 0
    k = 0
    for nombre, valores in series:
        xs = []
        for i in range(len(anios)):
            xs.append(i - 0.4 + ancho * (k + 0.5))
        ax.bar(xs, valores, width=ancho, color=colores[k], label=nombre)
        if nombre in etiquetar:
            for xx, yy in zip(xs, valores):
                ax.text(xx, yy + 8, f"{yy:,.2f}", ha="center", va="bottom", fontsize=5.2, color="white",
                        fontweight="bold", bbox=dict(boxstyle="square,pad=0.25", fc=colores[k], ec="none"))
        tope = max(tope, max(valores))
        k += 1
    ax.set_xticks(list(range(len(anios))))
    ax.set_xticklabels(anios, fontsize=6)
    techo = (int(tope / 50) + 1) * 50
    ax.set_ylim(0, techo)
    ax.set_yticks(list(range(0, techo + 1, 50)))
    ejes(ax, izquierdo=False)
    leyenda(ax, 5)
    fig.tight_layout()
    fig.savefig(salida)
    plt.close(fig)

    # Versión editable para Word
    categorias = []
    for a in anios:
        categorias.append(str(a))
    gw.barras_agrupadas(categorias, series, colores, salida[:-4], "#,##0", etiquetar,
                        maximo=techo, unidad=50, cajas=True, tam_etiqueta=550)


def grafica_participacion(etiquetas, series, salida):
    # Gráficas 3 y 4: barras agrupadas por mes (y acumulado); México con etiqueta en %
    fig, ax = plt.subplots(figsize=(eg.ANCHO, eg.ALTO + 0.5), dpi=300)
    series = ordena_series(series, COLORES_G34)
    nombres = []
    for nombre, valores in series:
        nombres.append(nombre)
    colores = colores_para(nombres, COLORES_G34)
    n = len(series)
    ancho = 0.8 / n
    tope = 0
    k = 0
    for nombre, valores in series:
        xs = []
        for i in range(len(etiquetas)):
            xs.append(i - 0.4 + ancho * (k + 0.5))
        ax.bar(xs, valores, width=ancho * 0.95, color=colores[k], label=nombre)
        if nombre == "México":
            for xx, yy in zip(xs, valores):
                ax.text(xx, yy + 0.4, f"{yy:.1f}%", ha="center", va="bottom", fontsize=5.5, fontweight="bold")
        tope = max(tope, max(valores))
        k += 1
    ax.set_xticks(list(range(len(etiquetas))))
    ax.set_xticklabels(etiquetas, rotation=90, fontsize=5.8)
    techo = (int(tope / 5) + 1) * 5
    ax.set_ylim(0, techo)
    marcas = list(range(0, techo + 1, 5))
    ax.set_yticks(marcas)
    textos = []
    for m in marcas:
        textos.append(f"{m}%")
    ax.set_yticklabels(textos)
    ejes(ax, izquierdo=False)
    leyenda(ax, 3)
    fig.tight_layout()
    fig.savefig(salida)
    plt.close(fig)

    # Versión editable para Word
    gw.barras_agrupadas(etiquetas, series, colores, salida[:-4], '0.0"%"', ["México"],
                        formato_eje='0"%"', maximo=techo, unidad=5, rotar=True, sin_eje=True,
                        color_etiqueta="000000")


def grafica_linea_tmec(etiquetas, valores, salida, month):
    # Gráfica 5: una línea guinda oscuro con el último dato en caja
    fig, ax = plt.subplots(figsize=(eg.ANCHO, eg.ALTO + 0.2), dpi=300)
    x = list(range(len(etiquetas)))
    ax.plot(x, valores, color=GUINDA_OSC, lw=1.4)
    caja(ax, x[-1] + 0.8, valores[-1], f"{valores[-1]:.2f}", GUINDA_OSC)
    ax.text(x[-1] - 2, 48, marca_mes(month), ha="right", fontsize=6)
    ax.set_ylim(40, 100)
    ax.set_yticks(list(range(40, 101, 10)))
    ax.set_xlim(-0.8, len(x) + 4.5)
    marcas_x(ax, etiquetas, 4)
    ejes(ax)
    fig.tight_layout()
    fig.savefig(salida)
    plt.close(fig)

    # Versión editable para Word
    gw.lineas(etiquetas, [("T-MEC", valores)], [GUINDA_OSC], salida[:-4], 40, 100, 10, saltar=3,
              caja_ultimo="0.00", grosores=[19050], leyenda=False, area=gw.AREA_G5)


def grafica_lineas_sectores(etiquetas, total, series, colores, salida, paso, marcador, cada, month):
    # Gráficas 6 y 8: total en negro con marcadores y una línea por sector
    fig, ax = plt.subplots(figsize=(eg.ANCHO, eg.ALTO + 0.6), dpi=300)
    x = list(range(len(etiquetas)))
    ax.plot(x, total, color=NEGRO, lw=1.3, marker=marcador, ms=2.6, label="Total")
    tope = max(total)
    k = 0
    for nombre, valores in series:
        ax.plot(x, valores, color=colores[k], lw=1.1, label=nombre)
        validos = pd.Series(valores, dtype=float).dropna()
        if len(validos) > 0:
            tope = max(tope, validos.max())
        k += 1
    techo = (int(tope / paso) + 1) * paso
    ax.set_ylim(0, techo)
    ax.set_yticks(list(range(0, techo + 1, paso)))
    ax.text(x[-1] - 1, techo * 0.1, marca_mes(month), ha="right", fontsize=6)
    ax.set_xlim(-0.5, len(x) - 0.5)
    marcas_x(ax, etiquetas, cada)
    ejes(ax)
    leyenda(ax, 2)
    fig.tight_layout()
    fig.savefig(salida)
    plt.close(fig)

    # Versión editable para Word
    todas = [("Total", total)] + list(series)
    grosores = [19050]
    if marcador == "s":
        grosores = [12700]
    for s in series:
        grosores.append(15875)
    simbolo = "circle"
    if marcador == "s":
        simbolo = "square"
    gw.lineas(etiquetas, todas, [NEGRO] + list(colores), salida[:-4], 0, techo, paso, saltar=3,
              marcador_primera=simbolo, grosores=grosores)


def grafica_barras_meses(meses, nombres, valores, salida):
    # Gráfica 7: grupos = meses; una barra por país con su valor arriba. valores[i][j] = mes i, país j
    colores = colores_para(nombres, COLORES_G7)
    fig, ax = plt.subplots(figsize=(eg.ANCHO, eg.ALTO + 0.3), dpi=300)
    n = len(nombres)
    ancho = 0.8 / n
    tope = 0
    for j in range(n):
        xs = []
        ys = []
        for i in range(len(meses)):
            xs.append(i - 0.4 + ancho * (j + 0.5))
            ys.append(valores[i][j])
        ax.bar(xs, ys, width=ancho * 0.92, color=colores[j], label=nombres[j])
        for xx, yy in zip(xs, ys):
            ax.text(xx, yy + 0.3, f"{yy:.1f}", ha="center", fontsize=4.2, fontweight="bold")
            tope = max(tope, yy)
    ax.set_xticks(list(range(len(meses))))
    ax.set_xticklabels(meses, fontsize=6)
    ax.set_ylim(0, tope * 1.12)
    ax.set_yticks([])
    ejes(ax, izquierdo=False)
    leyenda(ax, 6)
    fig.tight_layout()
    fig.savefig(salida)
    plt.close(fig)

    # Versión editable para Word: una serie por país
    series = []
    for j in range(n):
        ys = []
        for i in range(len(meses)):
            ys.append(valores[i][j])
        series.append((nombres[j], ys))
    gw.barras_agrupadas(meses, series, colores, salida[:-4], "0.0", sin_eje=True, tam_etiqueta=700,
                        color_etiqueta="000000")


# =====================================================================
# 4. DATOS
# =====================================================================

def read_flows(year, first_year):
    # Importaciones (val. general) y exportaciones por país y NAICS, en miles de millones
    years = range(first_year, year + 1)
    ms = dw_base.read_imports_by_country(years)
    xs = dw_base.read_exports_by_country(years)
    ms = ms.rename(columns={"GEN_VAL_MO": "valor"})
    xs = xs.rename(columns={"ALL_VAL_MO": "valor"})
    ms["valor"] = ms["valor"].astype(float) / 1e9
    xs["valor"] = xs["valor"].astype(float) / 1e9
    return ms, xs


def total_by_month(df_):
    # Total de EE.UU. (renglón CTY_CODE "-") por año y mes
    df = dw_base.only_total(df_)
    g = df.groupby(["YEAR", "MONTH"])["valor"].sum().reset_index()
    return g


def english_names(df_, year):
    # Nombre en inglés de cada código, tomado del último año
    df = df_[df_["YEAR"] == year][["CTY_CODE", "CTY_NAME"]].drop_duplicates("CTY_CODE")
    nombres = {}
    for _, r in df.iterrows():
        nombres[r["CTY_CODE"]] = r["CTY_NAME"]
    return nombres


def read_output(name, year, month):
    # Salidas 10 y 12 calculadas con las bases del tablero (fuentes_tablero.py)
    df = dw_base.read_output(name, year, month)
    return df


# =====================================================================
# 5. SECCIONES DE LA NOTA
# =====================================================================

def seccion_balanza(ms, xs, year, month):
    # 1. Totales mensuales
    exp = total_by_month(xs).rename(columns={"valor": "exp"})
    imp = total_by_month(ms).rename(columns={"valor": "imp"})
    bal = exp.merge(imp, on=["YEAR", "MONTH"])
    bal["deficit"] = bal["imp"] - bal["exp"]

    # 2. Mes actual y mismo mes del año anterior
    act = bal[(bal["YEAR"] == year) & (bal["MONTH"] == month)].iloc[0]
    ant = bal[(bal["YEAR"] == year - 1) & (bal["MONTH"] == month)].iloc[0]
    v_exp = pct(act["exp"], ant["exp"])
    v_imp = pct(act["imp"], ant["imp"])
    v_def = pct(act["deficit"], ant["deficit"])
    mes = MESES[month - 1]

    if act["deficit"] > ant["deficit"]:
        compara = "mayor"
    else:
        compara = "menor"

    p1 = (f"P|En {mes} de {year}, las exportaciones de bienes de Estados Unidos (EU), con cifras "
          f"originales (s.o.), alcanzaron un total de {fmt(act['exp'], 0)} mil millones de dólares "
          f"(mdd), lo que implicó {cambio(v_exp)} anual de {fmt(abs(v_exp), 2)}%. Las importaciones "
          f"de bienes sumaron {fmt(act['imp'], 0)} mil mdd, con {cambio(v_imp, 'un aumento', 'una disminución')} "
          f"anual de {fmt(abs(v_imp), 2)}%. Como resultado, la balanza comercial de bienes de EU registró "
          f"un déficit de {fmt(act['deficit'], 0)} mil mdd, {compara} al observado en {mes} de {year - 1} "
          f"({fmt(ant['deficit'], 0)} mil mdd), por lo que el déficit tuvo "
          f"{cambio(v_def, 'un alza', 'una reducción')} anual de {fmt(abs(v_def), 2)}% (Gráfica 1).")
    lineas = [p1]

    # 3. Acumulado (solo si ya hay más de un mes en el año)
    if month > 1:
        acum = bal[bal["MONTH"] <= month].groupby("YEAR")[["exp", "imp", "deficit"]].sum()
        a1 = acum.loc[year]
        a0 = acum.loc[year - 1]
        va_exp = pct(a1["exp"], a0["exp"])
        va_imp = pct(a1["imp"], a0["imp"])
        va_def = pct(a1["deficit"], a0["deficit"])
        if a1["deficit"] > a0["deficit"]:
            compara = "mayor"
        else:
            compara = "menor"
        p2 = (f"P|En el acumulado de enero a {mes} y con s.o., las exportaciones sumaron "
              f"{fmt(a1['exp'], 0)} mil mdd, {cambio(va_exp, 'un crecimiento', 'una contracción')} de "
              f"{fmt(abs(va_exp), 2)}% respecto al mismo periodo de {year - 1}. Las importaciones "
              f"alcanzaron {fmt(a1['imp'], 0)} mil mdd, {cambio(va_imp)} de {fmt(abs(va_imp), 2)}%. "
              f"Con ello, la balanza comercial acumuló un déficit de {fmt(a1['deficit'], 0)} mil mdd, "
              f"{compara} al del mismo periodo de {year - 1} ({fmt(a0['deficit'], 0)} mil mdd), lo que "
              f"significó {cambio(va_def, 'un aumento', 'una disminución')} del déficit de "
              f"{fmt(abs(va_def), 2)}%.")
        lineas.append(p2)

    # 4. Gráfica 1: desde enero de hace dos años
    g = bal[bal["YEAR"] >= year - 2]
    g = g[(g["YEAR"] < year) | (g["MONTH"] <= month)]
    etiquetas = []
    for _, r in g.iterrows():
        etiquetas.append(mes_corto(int(r["YEAR"]), int(r["MONTH"])))
    bal_neg = []
    for v in g["deficit"]:
        bal_neg.append(-v)
    grafica_balanza(etiquetas, list(g["exp"]), list(g["imp"]), bal_neg,
                    os.path.join(SALIDA_DIR, "grafica1.png"))

    lineas += ["CAPT|Gráfica 1. Balanza comercial de Estados Unidos",
               "CAPU|(Miles de mdd, s.o.)",
               "CHART|grafica1",
               FUENTE]
    return lineas


def seccion_deficit(ms, xs, year, month):
    # 1. Mismo periodo cada año, últimos 5 años
    years = list(range(year - 4, year + 1))
    m = ms[(ms["MONTH"] <= month) & (ms["YEAR"].isin(years))]
    x = xs[(xs["MONTH"] <= month) & (xs["YEAR"].isin(years))]

    # 2. Déficit por país y año (importaciones menos exportaciones)
    m_pais = dw_base.only_countries(m).groupby(["CTY_CODE", "YEAR"])["valor"].sum()
    x_pais = dw_base.only_countries(x).groupby(["CTY_CODE", "YEAR"])["valor"].sum()
    d = pd.concat([m_pais.rename("imp"), x_pais.rename("exp")], axis=1).fillna(0)
    d["deficit"] = d["imp"] - d["exp"]
    tabla = d["deficit"].unstack("YEAR").fillna(0)

    # 3. Total
    m_tot = dw_base.only_total(m).groupby("YEAR")["valor"].sum()
    x_tot = dw_base.only_total(x).groupby("YEAR")["valor"].sum()
    total = m_tot - x_tot

    # 4. Países con mayor déficit este año (México siempre entra)
    ranking = tabla.sort_values(year, ascending=False)
    top = list(ranking.index[:TOP_DEFICIT])
    if "2010" not in top:
        top[-1] = "2010"
    lugar_mex = list(ranking.index).index("2010") + 1
    nombres_en = english_names(ms, year)

    # 5. Texto: primero los que bajan, luego los que suben, al final México
    mes = MESES[month - 1]
    bajan = []
    suben = []
    for code in top:
        if code == "2010":
            continue
        if tabla.loc[code, year] < tabla.loc[code, year - 1]:
            bajan.append(code)
        else:
            suben.append(code)

    frases = []
    for code in bajan:
        a0 = tabla.loc[code, year - 1]
        a1 = tabla.loc[code, year]
        frases.append(f"{nombre_pais(code, nombres_en.get(code))} redujo su déficit de {fmt(a0, 0)} mil mdd "
                      f"en {year - 1} a {fmt(a1, 0)} mil mdd en {year - 0}, una caída de "
                      f"{fmt(abs(pct(a1, a0)), 2)}%")
    partes_suben = []
    k = 0
    for code in suben:
        a0 = tabla.loc[code, year - 1]
        a1 = tabla.loc[code, year]
        if k == 0:
            texto = (f"{nombre_pais(code, nombres_en.get(code))} pasó de {fmt(a0, 0)} mil mdd a "
                     f"{fmt(a1, 0)} mil mdd, un alza de {fmt(abs(pct(a1, a0)), 2)}%")
        else:
            texto = (f"{nombre_pais(code, nombres_en.get(code))}, de {fmt(a0, 0)} mil mdd a "
                     f"{fmt(a1, 0)} mil mdd, un alza de {fmt(abs(pct(a1, a0)), 2)}%")
        if code == ranking.index[0]:
            texto += ", con lo que se colocó como el país con el mayor déficit"
        partes_suben.append(texto)
        k += 1
    if len(partes_suben) > 0:
        frases.append(une_largas(partes_suben))

    a0 = tabla.loc["2010", year - 1]
    a1 = tabla.loc["2010", year]
    v = pct(a1, a0)
    frase_mex = (f"El déficit con México pasó de {fmt(a0, 0)} mil mdd a {fmt(a1, 0)} mil mdd, "
                 f"{cambio(v, 'un incremento', 'una reducción')} de {fmt(abs(v), 2)}%, y se ubicó como "
                 f"{ORDINALES[lugar_mex] if lugar_mex < len(ORDINALES) else 'uno de los más altos'} "
                 f"entre los socios comerciales de EU (Gráfica 2 y Cuadro 1).")

    p = (f"P|Al desagregar el déficit comercial acumulado de EU por país de origen (enero a {mes}, "
         f"s.o.), " + ". ".join(frases) + ". " + frase_mex)
    lineas = [p]

    # 6. Gráfica 2: déficit de los países seleccionados, barras por año
    series = []
    for code in top:
        valores = []
        for y in years:
            valores.append(tabla.loc[code, y])
        series.append((nombre_pais(code, nombres_en.get(code)), valores))
    etiquetas = []
    for y in years:
        etiquetas.append(str(y))
    # Con etiqueta: México y el país con mayor déficit al inicio del periodo
    mayor_inicio = tabla.loc[top, years[0]].idxmax()
    etiquetar = ["México", nombre_pais(mayor_inicio, nombres_en.get(mayor_inicio))]
    grafica_barras_anios(etiquetas, series, os.path.join(SALIDA_DIR, "grafica2.png"), etiquetar)
    lineas += ["CAPT|Gráfica 2. Evolución del déficit comercial de principales socios comerciales",
               f"CAPU|(Miles de mdd, enero a {mes} de cada año, s.o.)",
               "CHART|grafica2",
               FUENTE]

    # 7. Cuadro 1
    encabezado = ["País"]
    for y in years:
        encabezado.append(str(y))
    encabezado.append("Var. anual (%)")
    filas = []
    fila = ["Total"]
    for y in years:
        fila.append(fmt(total.loc[y], 0))
    fila.append(fmt(pct(total.loc[year], total.loc[year - 1])))
    filas.append(fila)
    for code in top:
        fila = [nombre_pais(code, nombres_en.get(code))]
        for y in years:
            fila.append(fmt(tabla.loc[code, y], 0))
        fila.append(fmt(pct(tabla.loc[code, year], tabla.loc[code, year - 1])))
        filas.append(fila)
    lineas += ["CAPT|Cuadro 1. Déficit comercial de principales socios comerciales",
               f"CAPU|(Miles de mdd, enero a {mes} de cada año, s.o.)"]
    lineas += lineas_cuadro(encabezado, filas, [840, 640, 640, 640, 720, 740, 620])
    lineas.append(FUENTE)
    return lineas


def tabla_sectores(df_, year, month, country_code, top):
    # Sectores más grandes de un país ("-" = total EE.UU.), acumulado de ambos años
    # 1. Filtrar país y periodo
    df = df_[(df_["CTY_CODE"] == country_code) & (df_["MONTH"] <= month)]
    df = df[df["YEAR"].isin([year - 1, year])]

    # 2. Un renglón por sector, una columna por año
    g = df.groupby(["sector", "YEAR"])["valor"].sum().unstack("YEAR").fillna(0)
    g = g.rename(columns={year - 1: "anterior", year: "actual"})
    totales = {"anterior": g["anterior"].sum(), "actual": g["actual"].sum()}

    # 3. Los más grandes del año actual (sin 9xx ni EXCLUIR_SECTORES)
    candidatos = g[~g.index.str.startswith("9") & ~g.index.isin(EXCLUIR_SECTORES)]
    candidatos = candidatos.sort_values("actual", ascending=False)
    grandes = candidatos.head(top).copy()
    grandes["var"] = pct(grandes["actual"], grandes["anterior"])
    grandes["part"] = grandes["actual"] / totales["actual"] * 100
    grandes["cambio_abs"] = grandes["actual"] - grandes["anterior"]
    nombres = []
    for code in grandes.index:
        nombres.append(nombre_sector(code))
    grandes["nombre"] = nombres

    totales["resto_anterior"] = totales["anterior"] - grandes["anterior"].sum()
    totales["resto_actual"] = totales["actual"] - grandes["actual"].sum()
    return grandes, totales


def cuadro_sectores(grandes, totales, year):
    # Renglones del cuadro de sectores: Total, sectores, Resto
    encabezado = ["Sector", str(year - 1), str(year), "Var. anual (%)", "Partic. (%)"]
    filas = [["Total", fmt(totales["anterior"]), fmt(totales["actual"]),
              fmt(pct(totales["actual"], totales["anterior"])), "100.0"]]
    for code, r in grandes.iterrows():
        nombre = NOMBRES_CUADRO.get(r["nombre"], r["nombre"])
        filas.append([nombre, fmt(r["anterior"]), fmt(r["actual"]), fmt(r["var"]), fmt(r["part"])])
    filas.append(["Resto de sectores", fmt(totales["resto_anterior"]), fmt(totales["resto_actual"]),
                  fmt(pct(totales["resto_actual"], totales["resto_anterior"])),
                  fmt(totales["resto_actual"] / totales["actual"] * 100)])
    return lineas_cuadro(encabezado, filas, [1700, 790, 790, 780, 780])


def frases_caidas(grandes):
    # Sectores que bajan o casi no cambian (para cerrar el párrafo de sectores)
    frases = []
    caen = grandes[grandes["var"] <= -1].sort_values("var")
    planos = grandes[grandes["var"].abs() < 1]
    if len(caen) == 1:
        r = caen.iloc[0]
        frases.append(f"El sector de {r['nombre'].lower()} registró una caída de {fmt(abs(r['var']), 2)}%.")
    if len(caen) > 1:
        nombres = []
        valores = []
        for _, r in caen.head(3).iterrows():
            nombres.append(r["nombre"].lower())
            valores.append(f"{fmt(abs(r['var']), 2)}%")
        frases.append(f"Los sectores de {lista_es(nombres)} registraron caídas de {lista_es(valores)}, "
                      f"respectivamente.")
    for _, r in planos.iterrows():
        palabra = cambio(r["var"], "un aumento", "una disminución")
        frases.append(f"{r['nombre']} registró {palabra} marginal de {fmt(abs(r['var']), 2)}%.")
    return frases


def texto_sectores_total(grandes, flujo, year, month, cuadro):
    # Párrafo de sectores del total (Cuadros 2 y 5)
    suben = grandes[grandes["var"] > 0]
    n = len(grandes)
    if len(suben) == n:
        como = "el desempeño positivo de todos los subsectores de mayor peso"
    elif len(suben) > n / 2:
        como = "el desempeño positivo de la mayoría de los subsectores de mayor peso"
    elif len(suben) == 0:
        como = "el desempeño negativo de los subsectores de mayor peso"
    else:
        como = "el comportamiento mixto de los subsectores de mayor peso"

    texto = (f"P|En enero a {MESES[month - 1]} de {year}, el desempeño de las {flujo} de bienes se "
             f"explicó por {como} (Cuadro {cuadro}).")
    destacan = grandes[grandes["var"] >= 1].sort_values("var", ascending=False).head(3)
    if len(destacan) == 1:
        r = destacan.iloc[0]
        texto += (f" Con s.o., destacó el incremento de {r['nombre'].lower()}, que creció "
                  f"{fmt(r['var'], 2)}% en comparación con {year - 1}.")
    if len(destacan) > 1:
        nombres = []
        valores = []
        for _, r in destacan.iterrows():
            nombres.append(r["nombre"].lower())
            valores.append(f"{fmt(r['var'], 2)}%")
        texto += (f" Con s.o., destacaron los incrementos de {lista_es(nombres)}, que crecieron "
                  f"{lista_es(valores)}, respectivamente, en comparación con {year - 1}.")
    for frase in frases_caidas(grandes):
        texto += " " + frase
    return texto


def texto_sectores_mexico(grandes, totales, flujo, year, month, cuadro):
    # Párrafo de sectores con México (Cuadros 4 y 7)
    if flujo == "exportaciones":
        sujeto = "las exportaciones hacia México"
    else:
        sujeto = "las importaciones desde México"
    texto = f"P|Con s.o., el desempeño de {sujeto} en el periodo enero a {MESES[month - 1]} se explicó"

    motores = grandes[grandes["cambio_abs"] > 0].sort_values("cambio_abs", ascending=False).head(2)
    if len(motores) == 0:
        r = grandes.sort_values("cambio_abs").iloc[0]
        texto += (f" principalmente por la caída de {r['nombre'].lower()}, de {fmt(abs(r['var']), 2)}%.")
    else:
        r = motores.iloc[0]
        texto += (f" primordialmente por {r['nombre'].lower()}, que registró {cambio(r['var'])} de "
                  f"{fmt(abs(r['var']), 2)}% y representó el {fmt(r['part'])}% del total")
        if len(motores) == 2:
            r2 = motores.iloc[1]
            texto += (f", y por {r2['nombre'].lower()}, que creció {fmt(r2['var'], 2)}%")
        texto += "."
    for frase in frases_caidas(grandes):
        texto += " " + frase
    texto = texto[:-1] + f" (Cuadro {cuadro})."
    return texto


def tabla_paises(df_, year, month, top, n_meses=4):
    # Participación de los principales países por mes y en el acumulado
    df = df_[df_["YEAR"].isin([year - 1, year])]
    total = total_by_month(df)
    paises = dw_base.only_countries(df).groupby(["CTY_CODE", "YEAR", "MONTH"])["valor"].sum().reset_index()

    # 1. Acumulado de cada país, año actual y anterior
    acum = paises[paises["MONTH"] <= month].groupby(["CTY_CODE", "YEAR"])["valor"].sum().unstack("YEAR").fillna(0)
    acum = acum.rename(columns={year - 1: "anterior", year: "actual"})
    total_acum = total[(total["YEAR"] == year) & (total["MONTH"] <= month)]["valor"].sum()

    # 2. Principales países del año actual
    acum = acum.sort_values("actual", ascending=False)
    top_codes = list(acum.index[:top])
    tabla = acum.loc[top_codes].copy()
    tabla["var"] = pct(tabla["actual"], tabla["anterior"])
    tabla["part_acum"] = tabla["actual"] / total_acum * 100

    # 3. Participación en los últimos meses
    meses = []
    for k in range(n_meses - 1, -1, -1):
        mm = month - k
        yy = year
        if mm < 1:
            mm += 12
            yy -= 1
        meses.append((yy, mm))
    for yy, mm in meses:
        tot_mes = total[(total["YEAR"] == yy) & (total["MONTH"] == mm)]["valor"].sum()
        col = mes_corto(yy, mm)
        valores = []
        for code in top_codes:
            v = paises[(paises["CTY_CODE"] == code) & (paises["YEAR"] == yy) & (paises["MONTH"] == mm)]["valor"].sum()
            valores.append(v / tot_mes * 100)
        tabla[col] = valores

    # 4. Siguiente país (para mencionar empates en el texto)
    siguiente = None
    if len(acum) > top:
        code = acum.index[top]
        siguiente = (code, acum.loc[code, "actual"] / total_acum * 100)
    return tabla, meses, siguiente


def seccion_comercio(df, flujo, year, month, cuadros, grafica):
    # Exportaciones o importaciones: sectores, países y México
    mes = MESES[month - 1]
    nombres_en = english_names(df, year)
    lineas = []
    cuadro_sec, cuadro_pais, cuadro_mex = cuadros

    # 1. Sectores del total
    grandes, totales = tabla_sectores(df, year, month, "-", TOP_SECTORES)
    lineas.append(texto_sectores_total(grandes, flujo, year, month, cuadro_sec))
    lineas += [f"CAPT|Cuadro {cuadro_sec}. {flujo.capitalize()} de EU por sector económico",
               "CAPU|(Miles de mdd, s.o.)"]
    lineas += cuadro_sectores(grandes, totales, year)
    lineas.append(FUENTE)

    # 2. Países
    tabla, meses, siguiente = tabla_paises(df, year, month, TOP_PAISES)
    if flujo == "exportaciones":
        papel = "destino"
        verbo = "las cuales ascendieron a"
    else:
        papel = "país de origen"
        verbo = "que sumaron"
    frases = []
    k = 0
    for code, r in tabla.head(3).iterrows():
        nombre = nombre_pais(code, nombres_en.get(code))
        if k == 0:
            frases.append(f"P|En enero a {mes} de {year} y con s.o., el principal {papel} de las {flujo} de "
                          f"EU fue {nombre} (participación de {fmt(r['part_acum'])}%), {verbo} "
                          f"{fmt(r['actual'], 0)} mil mdd, con {cambio(r['var'], 'un aumento', 'una disminución')} "
                          f"anual de {fmt(abs(r['var']), 1)}%.")
        else:
            frases.append(f"{nombre} (participación de {fmt(r['part_acum'])}%), con {fmt(r['actual'], 0)} mil mdd "
                          f"y {cambio(r['var'], 'un aumento', 'una disminución')} anual de {fmt(abs(r['var']), 1)}%")
        k += 1
    texto = frases[0] + " Le siguen " + une_largas(frases[1:])
    if siguiente is not None and abs(siguiente[1] - tabla.iloc[2]["part_acum"]) < 0.1:
        texto += (f", prácticamente a la par de {nombre_pais(siguiente[0], nombres_en.get(siguiente[0]))} "
                  f"(participación de {fmt(siguiente[1])}%)")
    texto += f" (Gráfica {grafica} y Cuadro {cuadro_pais})."
    lineas.append(texto)

    # Gráfica: participación de los 6 principales en los últimos 5 meses y el acumulado
    tabla5, meses5, _ = tabla_paises(df, year, month, TOP_PAISES_GRAFICA, n_meses=5)
    etiquetas = []
    for yy, mm in meses5:
        etiquetas.append(mes_corto(yy, mm, sept=True))
    fin_periodo = MESES_CORTOS[month - 1]
    if month == 9:
        fin_periodo = "sep"
    etiquetas.append(f"Acumulado\n(ene-{fin_periodo})")
    series = []
    for code, r in tabla5.iterrows():
        valores = []
        for yy, mm in meses5:
            valores.append(r[mes_corto(yy, mm)])
        valores.append(r["part_acum"])
        series.append((nombre_pais(code, nombres_en.get(code)), valores))
    grafica_participacion(etiquetas, series, os.path.join(SALIDA_DIR, f"grafica{grafica}.png"))
    if flujo == "exportaciones":
        titulo = "Evolución de los principales países compradores de EU"
    else:
        titulo = "Evolución de los principales países de origen de las importaciones de EU"
    lineas += [f"CAPT|Gráfica {grafica}. {titulo}", "CAPU|(%, s.o.)",
               f"CHART|grafica{grafica}", FUENTE]

    # Cuadro de participación
    encabezado = ["País"]
    for yy, mm in meses:
        encabezado.append(MESES[mm - 1].capitalize())
    encabezado.append("Acumulado")
    filas = []
    resto = {}
    for yy, mm in meses:
        resto[mes_corto(yy, mm)] = 100.0
    resto["acum"] = 100.0
    for code, r in tabla.iterrows():
        fila = [nombre_pais(code, nombres_en.get(code))]
        for yy, mm in meses:
            fila.append(fmt(r[mes_corto(yy, mm)]))
            resto[mes_corto(yy, mm)] -= r[mes_corto(yy, mm)]
        fila.append(fmt(r["part_acum"]))
        resto["acum"] -= r["part_acum"]
        filas.append(fila)
    fila = ["Resto de países"]
    for yy, mm in meses:
        fila.append(fmt(resto[mes_corto(yy, mm)]))
    fila.append(fmt(resto["acum"]))
    filas.append(fila)
    lineas += [f"CAPT|Cuadro {cuadro_pais}. {flujo.capitalize()} de EU: participación de países seleccionados",
               "CAPU|(%)"]
    if cuadro_pais == 3:
        anchos = ANCHOS_CUADRO_3
    else:
        anchos = ANCHOS_CUADRO_6
    lineas.append("TS|14")                     # letra de 7 puntos
    lineas += lineas_cuadro(encabezado, filas, anchos)
    lineas.append(FUENTE)

    # 3. México por sector
    grandes, totales = tabla_sectores(df, year, month, "2010", TOP_SECTORES_MEX)
    lineas.append(texto_sectores_mexico(grandes, totales, flujo, year, month, cuadro_mex))
    if flujo == "exportaciones":
        titulo = "Exportaciones de EU hacia México por sector económico"
    else:
        titulo = "Importaciones de EU desde México por sector económico"
    lineas += [f"CAPT|Cuadro {cuadro_mex}. {titulo}", "CAPU|(Miles de mdd, s.o.)"]
    lineas += cuadro_sectores(grandes, totales, year)
    lineas.append(FUENTE)
    return lineas, list(tabla.index)


def seccion_tmec(year, month):
    # Uso del T-MEC (salidas 12a y 12b)
    mensual = read_output("12_tmec_mensual.xlsx", year, month)
    sectores = read_output("12_participacion_tmec.xlsx", year, month)
    mes = MESES[month - 1]

    # 1. Total: mes actual contra el anterior
    actual = mensual["part_tmec"].iloc[-1]
    previo = mensual["part_tmec"].iloc[-2]
    fecha_previa = mensual.index[-2]
    dif = actual - previo
    if abs(dif) < 0.05:
        compara = "en el mismo nivel"
        de = "que"
    elif dif > 0 and dif < 1:
        compara = "ligeramente por encima"
        de = "de"
    elif dif >= 1:
        compara = "por encima"
        de = "de"
    elif dif > -1:
        compara = "ligeramente por debajo"
        de = "de"
    else:
        compara = "por debajo"
        de = "de"
    lineas = [f"P|En {mes} de {year}, con cifras originales, las importaciones de México que ingresaron "
              f"mediante el T-MEC representaron el {fmt(actual, 2)}% del total (Gráfica 5), {compara} {de} lo "
              f"observado en {MESES[fecha_previa.month - 1]} ({fmt(previo, 2)}%)."]

    # Gráfica 5: desde enero de hace tres años
    g = mensual[mensual.index >= pd.Timestamp(year - 3, 1, 1)]
    etiquetas = []
    for f in g.index:
        etiquetas.append(mes_corto(f.year, f.month, sept=True))
    grafica_linea_tmec(etiquetas, list(g["part_tmec"]), os.path.join(SALIDA_DIR, "grafica5.png"), month)
    lineas += ["CAPT|Gráfica 5. Importaciones de EU originarias de México que ingresan mediante el T-MEC",
               "CAPU|(%)", "CHART|grafica5", FUENTE]

    # 2. Sectores de la Gráfica 6 (SECTORES_TMEC); el texto habla del que más cambió
    columnas = []
    for code in SECTORES_TMEC:
        for c in sectores.columns:
            if str(c)[:3] == code:
                columnas.append(c)
    mayor = None
    for c in columnas:
        serie = sectores[c].dropna()
        d = serie.iloc[-1] - serie.iloc[-2]
        if mayor is None or abs(d) > abs(mayor[1]):
            mayor = (c, d, serie.iloc[-2], serie.iloc[-1])
    nombre = nombre_sector(str(mayor[0])[:3]).lower()
    lineas.append(f"P|A nivel sectorial, se observó {cambio(mayor[1], 'un incremento', 'una disminución')} "
                  f"del uso del tratado en el sector de {nombre}, que pasó de {fmt(mayor[2], 2)}% a "
                  f"{fmt(mayor[3], 2)}% (Gráfica 6).")

    g = sectores[sectores.index >= pd.Timestamp(year - 2, 1, 1)]
    etiquetas = []
    for f in g.index:
        etiquetas.append(mes_corto(f.year, f.month, sept=True))
    series = []
    colores = []
    for c in columnas:
        series.append((nombre_sector(str(c)[:3]), list(g[c])))
        colores.append(COLORES_G6.get(str(c)[:3], GRIS))
    grafica_lineas_sectores(etiquetas, list(g["Total"]), series, colores,
                            os.path.join(SALIDA_DIR, "grafica6.png"), paso=10, marcador="o", cada=4, month=month)
    lineas += ["CAPT|Gráfica 6. Importaciones de EU originarias de México que ingresan mediante el T-MEC: "
               "sectores seleccionados", "CAPU|(%)", "CHART|grafica6", FUENTE]
    return lineas


def seccion_aranceles(ms, year, month, origenes):
    # Arancel efectivo (salidas 10b y 10c)
    paises = read_output("10_tarifa_efectiva_ponderado_pais.xlsx", year, month)
    sectores = read_output("10_tarifa_ponderada_MEX_N3.xlsx", year, month)
    nombres_en = english_names(ms, year)

    # 1. Columnas: Total y los principales países de origen (México primero)
    codigos = ["2010"]
    for code in origenes:
        if code != "2010":
            codigos.append(code)
    columnas = ["TOTAL FOR ALL COUNTRIES"]
    nombres = ["Total"]
    for code in codigos:
        en = nombres_en.get(code)
        if en in paises.columns:
            columnas.append(en)
            nombres.append(nombre_pais(code, en))
        else:
            print(f"Aviso: {en} no está en la salida 10b; no entra a la Gráfica 7.")

    # 2. Texto: total (mes contra mes anterior) y México contra los demás
    total_act = paises["TOTAL FOR ALL COUNTRIES"].iloc[-1]
    total_ant = paises["TOTAL FOR ALL COUNTRIES"].iloc[-2]
    mes = MESES[month - 1]
    mes_ant = MESES[paises.index[-2].month - 1]
    if total_act < total_ant:
        mov = "tuvieron una reducción"
    else:
        mov = "tuvieron un aumento"
    mex = paises["MEXICO"].iloc[-1]
    mayores = []
    menores = []
    for col, nombre in zip(columnas[2:], nombres[2:]):
        v = paises[col].iloc[-1]
        if v > mex:
            mayores.append(f"{nombre} ({fmt(v, 2)}%)")
        else:
            menores.append(f"{nombre} ({fmt(v, 2)}%)")
    texto = (f"P|Los aranceles del total de las importaciones de Estados Unidos {mov}, al pasar de "
             f"{fmt(total_ant, 2)}% en {mes_ant} a {fmt(total_act, 2)}% en {mes}. El arancel efectivo a "
             f"las importaciones mexicanas fue de {fmt(mex, 2)}%")
    if len(mayores) > 0:
        texto += f", inferior al de {lista_es(mayores)}"
    if len(menores) > 0:
        if len(mayores) > 0:
            texto += ","
        texto += f" y superior al de {lista_es(menores)}"
    texto += " (Gráfica 7)."
    lineas = [texto]

    # Gráfica 7: últimos 3 meses
    ultimos = paises.tail(3)
    meses = []
    valores = []
    for f, r in ultimos.iterrows():
        meses.append(mes_corto(f.year, f.month, sept=True))
        fila = []
        for col in columnas:
            fila.append(r[col])
        valores.append(fila)
    grafica_barras_meses(meses, nombres, valores, os.path.join(SALIDA_DIR, "grafica7.png"))
    lineas += ["CAPT|Gráfica 7. Arancel efectivo a los principales países de origen", "CAPU|(%)",
               "CHART|grafica7", FUENTE]

    # 3. Sectores de México: los 5 con mayor arancel en el último mes (sin códigos 9xx)
    ultimo = sectores.iloc[-1].dropna()
    elegibles = []
    for col in ultimo.index:
        if not str(col).startswith("9"):
            elegibles.append(col)
    ultimo = ultimo[elegibles].sort_values(ascending=False)
    top = list(ultimo.index[:5])
    partes = []
    for col in top[:3]:
        partes.append(f"{nombre_sector(str(col)[:3]).lower()} ({fmt(ultimo[col], 2)}%)")
    lineas.append(f"P|Dentro de las importaciones mexicanas, los sectores con mayor arancel fueron "
                  f"{lista_es(partes)} (Gráfica 8).")

    # Gráfica 8: desde enero del año anterior, en el orden de la nota
    orden = []
    for code in ORDEN_G8:
        for col in top:
            if str(col)[:3] == code:
                orden.append(col)
    for col in top:
        if col not in orden:
            orden.append(col)
    desde = pd.Timestamp(year - 1, 1, 1)
    g = sectores[sectores.index >= desde]
    total_mex = paises[paises.index >= desde]["MEXICO"]
    etiquetas = []
    for f in g.index:
        etiquetas.append(mes_corto(f.year, f.month, sept=True))
    series = []
    codigos = []
    for col in orden:
        series.append((nombre_sector(str(col)[:3]), list(g[col])))
        codigos.append(str(col)[:3])
    colores = colores_para(codigos, COLORES_G8)
    grafica_lineas_sectores(etiquetas, list(total_mex), series, colores,
                            os.path.join(SALIDA_DIR, "grafica8.png"), paso=2, marcador="s", cada=2, month=month)
    lineas += ["CAPT|Gráfica 8. Arancel efectivo de las importaciones mexicanas: sectores seleccionados",
               "CAPU|(%)", "CHART|grafica8", FUENTE]
    return lineas


# =====================================================================
# 6. NOTA COMPLETA
# =====================================================================

def generar_nota(year, month=None, ms=None, xs=None, tmec=None):
    # month: mes de corte (si no se da, el último disponible)
    # ms, xs: datos ya leídos (el tablero los pasa para no leer dos veces)
    os.makedirs(SALIDA_DIR, exist_ok=True)
    dw_base.DATOS["ms"] = ms
    dw_base.DATOS["tmec"] = tmec

    # 1. Datos: NAICS por país de los últimos 5 años
    if ms is None or xs is None:
        ms, xs = read_flows(year, year - 4)
    if month is None:
        last_year, month = dw_base.last_month(ms)
    ms = ms[(ms["YEAR"] < year) | (ms["MONTH"] <= month)]
    xs = xs[(xs["YEAR"] < year) | (xs["MONTH"] <= month)]
    ms = ms[ms["YEAR"] <= year]
    xs = xs[xs["YEAR"] <= year]
    print(f"Nota de {MESES[month - 1]} de {year}")

    # 2. Texto, cuadros y gráficas, sección por sección
    lineas = [f"T|Nota: balanza comercial de bienes de Estados Unidos en {MESES[month - 1]} {year}"]
    lineas += seccion_balanza(ms, xs, year, month)
    lineas += seccion_deficit(ms, xs, year, month)
    lineas.append("HN|Exportaciones")
    texto, destinos = seccion_comercio(xs, "exportaciones", year, month, (2, 3, 4), 3)
    lineas += texto
    lineas.append("HN|Importaciones")
    texto, origenes = seccion_comercio(ms, "importaciones", year, month, (5, 6, 7), 4)
    lineas += texto
    lineas += seccion_tmec(year, month)
    lineas += seccion_aranceles(ms, year, month, origenes)

    # 3. Guardar el contenido (se puede revisar o editar a mano)
    contenido = os.path.join(SALIDA_DIR, "contenido.txt")
    with open(contenido, "w", encoding="utf8") as f:
        f.write("\n".join(lineas))

    # 4. Armar el Word con la plantilla
    salida = os.path.join(SALIDA_DIR, f"Nota_Balanza_Comercial_EU_{MESES[month - 1]}_{year}.docx")
    subprocess.run([sys.executable, os.path.join(NOTA_DIR, "construir_nota.py"),
                    "--contenido", contenido,
                    "--imagenes", SALIDA_DIR,
                    "--plantilla", os.path.join(NOTA_DIR, "plantilla_nota.docx"),
                    "--salida", salida], check=True)
    print(f"Guardado {salida}")
    return salida
