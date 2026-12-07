"""
Sectores: variación anual, cuadro de sectores (Cuadros 2, 4, 5 y 7 de la nota)
y serie mensual de un sector, para el total de EE.UU. o un país.
"""

import streamlit as st

import componentes as comp
import config as cfg
import datos
import formato as fmt
import graficas as gr
import metricas as m

C = datos.contexto()
ms, xs, year, month = C["ms"], C["xs"], C["anio"], C["mes"]
mes = cfg.MESES[month - 1]
nombres = C["nombres"]


def mostrar(code):
    if code == cfg.TOTAL:
        return "Total"
    return nombres.get(code, code)


# 1. Controles
opciones = [cfg.TOTAL] + list(nombres.keys())
with st.container(key="ctrl_sectores", horizontal=True, gap="large"):
    flujo = st.segmented_control("Flujo", ["Exportaciones", "Importaciones"], default="Exportaciones",
                                 key="sec_flujo")
    code = st.selectbox("País", opciones, format_func=mostrar, key="sec_pais", width=300)
    top = st.slider("Número de sectores", 3, 20, cfg.TOP_SECTORES, key="sec_top", width=300)
if flujo is None:
    flujo = "Exportaciones"
df = ms
if flujo == "Exportaciones":
    df = xs
st.write("")

# 2. Título del cuadro según el país
if code == cfg.TOTAL:
    titulo = f"{flujo} de EU por sector económico"
elif flujo == "Exportaciones":
    titulo = f"Exportaciones de EU hacia {mostrar(code)} por sector económico"
else:
    titulo = f"Importaciones de EU desde {mostrar(code)} por sector económico"
grandes, totales = m.tabla_sectores(df, year, month, code, top)
cuadro = m.cuadro_sectores(grandes, totales, year)

# 3. Variación por sector y cuadro
c1, c2 = st.columns([5, 7])
with c1:
    with st.container(key="panel_sec_var"):
        comp.encabezado_panel(f"Variación anual por sector, enero-{mes}", f"(%, {year} vs. {year - 1})")
        comp.grafica(gr.barras_variacion(grandes))
        comp.fuente()
with c2:
    with st.container(key="panel_sec_cuadro"):
        comp.encabezado_panel(titulo, f"(Miles de mdd, enero-{mes}, s.o.)")
        config = comp.formato_columnas([str(year - 1), str(year)], ["Var. anual"])
        comp.tabla(cuadro, comp.columna_participacion(config))
        comp.descargar(cuadro, f"sectores_{flujo.lower()}_{code}.csv", "sec_csv")
        comp.fuente()
st.write("")

# 4. Serie mensual de un sector: año anterior y año actual
with st.container(key="panel_sec_serie"):
    with st.container(horizontal=True, vertical_alignment="bottom"):
        comp.encabezado_panel(f"{flujo} mensuales por sector: {year} y {year - 1}", "(Miles de mdd, s.o.)")
        sector = st.selectbox("Sector", list(grandes.index), format_func=fmt.nombre_sector, key="sec_sector",
                              width=300, label_visibility="collapsed")
    serie = m.serie_sector(df, code, sector, [year - 1, year])
    comp.grafica(gr.barras_dos_anios(serie, year))
    comp.fuente()
