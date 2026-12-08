"""
Fuente de datos de la nota cuando se genera desde el tablero.

nota_mensual.py es la misma nota que dw_nota.py de la carpeta del mes. Aquí se
reemplazan las dos cosas que allá vienen de la carpeta del mes:
  - dw_base: filtros de total y países, y nombres de sectores.
  - salidas 10 y 12 (Excel): se calculan con metricas.py a partir de las bases
    del tablero, con el mismo formato (fechas en renglones y las mismas columnas).
Así la nota se genera también en Streamlit Cloud, sin la carpeta del mes.
"""

import os
import sys

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))          # ...\Dashboard\nota
DASHBOARD = os.path.dirname(AQUI)
if DASHBOARD not in sys.path:
    sys.path.insert(0, DASHBOARD)
import metricas as m                                        # noqa: E402

SALIDA_DIR = os.path.join(DASHBOARD, "intermediate", "nota")

# Lo que el tablero le pasa a la nota antes de generarla (importaciones y T-MEC)
DATOS = {"ms": None, "tmec": None}

# Nombres largos de los sectores (los de dw_base.py)
SECTORES = {
    "111": "Agricultura", "112": "Cria y explotación de animales", "113": "Aprovechamiento forestal",
    "114": "Pesca, caza y captura", "115": "Servicios relacionados con las actividades agropecuarias y forestales",
    "211": "Extracción de petroleo y gas", "212": "Mineria de metales metálicos y no metálicos",
    "213": "Servicios relacionados con la mineria", "221": "Generación energia", "311": "Industria alimentaria",
    "312": "Bebida y tabaco", "313": "Insumos textiles y acabado de textiles", "314": "Productos textiles",
    "315": "Prendas de vestir", "316": "Curtido y acabado de cuero y piel", "321": "Industria de la madera",
    "322": "Industria del papel", "323": "Impresion e industrias conexas",
    "324": "Derivados del petroleo y del carbon", "325": "Industria química",
    "326": "Industria del plastico y hule", "327": "Productos a base de minerales no métalicos",
    "331": "Industrias metálicas básicas", "332": "Productos metálicos", "333": "Maquinaria y equipo",
    "334": "Equipo de computación", "335": "Accesorios eléctrico - electronicos", "336": "Equipo de transporte",
    "337": "Muebles, colchones y persianas", "339": "Otras industrias manufactureras",
    "910": "Industrias no identificadas", "930": "Industrias no identificadas", "980": "Industrias no identificadas",
    "990": "Industrias no identificadas",
}


# =====================================================================
# 1. LO QUE ALLÁ HACE dw_base
# =====================================================================

def only_total(df_):
    df = df_[df_["CTY_CODE"] == "-"]
    return df


def only_countries(df_):
    # Las bases del tablero ya traen solo el total y los países
    df = df_[df_["CTY_CODE"] != "-"]
    return df


def last_month(df_):
    year = int(df_["YEAR"].max())
    month = int(df_[df_["YEAR"] == year]["MONTH"].max())
    return year, month


def read_imports_by_country(years):
    raise RuntimeError("Desde el tablero la nota recibe los datos ya cargados (ms y xs).")


def read_exports_by_country(years):
    raise RuntimeError("Desde el tablero la nota recibe los datos ya cargados (ms y xs).")


# =====================================================================
# 2. SALIDAS 10 Y 12, CALCULADAS CON metricas.py
# =====================================================================

def titulos_sectores(tabla_):
    # "334" -> "334 Equipo de computación" (como en las salidas de la carpeta del mes)
    tabla = tabla_.copy()
    nuevas = []
    for c in tabla.columns:
        if c in SECTORES:
            nuevas.append(f"{c} {SECTORES[c]}")
        else:
            nuevas.append(c)
    tabla.columns = nuevas
    return tabla


def nombres_ingles(ms_):
    # Código -> nombre en inglés del último año (las columnas de la salida 10b)
    year = int(ms_["YEAR"].max())
    df = ms_[ms_["YEAR"] == year][["CTY_CODE", "CTY_NAME"]].drop_duplicates("CTY_CODE")
    nombres = {"-": "TOTAL FOR ALL COUNTRIES"}
    for _, r in df.iterrows():
        if r["CTY_CODE"] != "-":
            nombres[r["CTY_CODE"]] = r["CTY_NAME"]
    return nombres


def read_output(name, year, month):
    ms = DATOS["ms"]
    tmec = DATOS["tmec"]
    if ms is None or tmec is None:
        raise RuntimeError("Faltan los datos del tablero (ms y tmec).")

    # 1. La tabla que corresponde a cada salida
    if name == "12_tmec_mensual.xlsx":
        df = m.tmec_mensual(tmec).to_frame("part_tmec")
    elif name == "12_participacion_tmec.xlsx":
        df = titulos_sectores(m.tmec_por_sector(tmec))
    elif name == "10_tarifa_efectiva_ponderado_pais.xlsx":
        df = m.arancel_paises(ms)
        df = df.rename(columns=nombres_ingles(ms))
    elif name == "10_tarifa_ponderada_MEX_N3.xlsx":
        df = titulos_sectores(m.arancel_sectores(ms, "2010"))
    else:
        raise ValueError(f"La nota pidió una salida que el tablero no calcula: {name}")

    # 2. Hasta el mes de corte, y que sí traiga ese mes
    df = df[df.index <= pd.Timestamp(year, month, 1)]
    if len(df) == 0 or df.index.max() != pd.Timestamp(year, month, 1):
        raise ValueError(f"Las bases del tablero no traen {year}-{month:02d}. Corre gen_base_tablero.py.")
    return df
