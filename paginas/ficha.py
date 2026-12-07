"""
Ficha por país: comercio de EE.UU. con un país, sus sectores, su arancel
efectivo y, para México, el uso del T-MEC.
"""

import pandas as pd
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
    return nombres.get(code, code)


# 1. País (ordenados por comercio total; México por omisión)
ranking = m.ranking_comercio(ms, xs, year, month)
opciones = []
for code in ranking.index:
    if code in nombres:
        opciones.append(code)
indice = 0
if cfg.MEXICO in opciones:
    indice = opciones.index(cfg.MEXICO)
with st.container(key="ctrl_ficha", horizontal=True):
    code = st.selectbox("País", opciones, index=indice, format_func=mostrar, key="fic_pais", width=360)
nombre = mostrar(code)
st.write("")

# 2. Tarjetas: exportaciones, importaciones, saldo y comercio total (enero a mes de corte)
e1 = m.acumulado(xs, code, year, month)
e0 = m.acumulado(xs, code, year - 1, month)
i1 = m.acumulado(ms, code, year, month)
i0 = m.acumulado(ms, code, year - 1, month)
tot_e = m.acumulado(xs, cfg.TOTAL, year, month)
tot_i = m.acumulado(ms, cfg.TOTAL, year, month)
periodo = f"Enero-{mes} {year}"

c1, c2, c3, c4 = st.columns(4)
with c1:
    comp.tarjeta("exp_f", "Exportaciones de EU", periodo, fmt.fmt(e1), "mil mdd", m.pct(e1, e0),
                 detalle=f"Participación: {fmt.fmt(e1 / tot_e * 100)}% del total")
with c2:
    comp.tarjeta("imp_f", "Importaciones de EU", periodo, fmt.fmt(i1), "mil mdd", m.pct(i1, i0),
                 detalle=f"Participación: {fmt.fmt(i1 / tot_i * 100)}% del total")
with c3:
    etiqueta = "Superávit de EU"
    if i1 > e1:
        etiqueta = "Déficit de EU"
    comp.tarjeta("def_f", etiqueta, periodo, fmt.fmt(abs(i1 - e1)), "mil mdd", m.pct(abs(i1 - e1), abs(i0 - e0)),
                 inverso=i1 > e1, detalle=f"{year - 1}: {fmt.fmt(abs(i0 - e0))} mil mdd")
with c4:
    lugar = list(ranking.index).index(code) + 1
    comp.tarjeta("otro_f", "Comercio total", periodo, fmt.fmt(e1 + i1), "mil mdd", m.pct(e1 + i1, e0 + i0),
                 detalle=f"Lugar {lugar} entre los socios de EU")
st.write("")

# 3. Serie mensual de exportaciones e importaciones
with st.container(key="panel_fic_serie"):
    comp.encabezado_panel(f"Comercio de Estados Unidos con {nombre}", "(Miles de mdd, s.o.)")
    se = m.serie_pais(xs, code)
    si = m.serie_pais(ms, code)
    comp.grafica(gr.lineas_dos_flujos(se[se["YEAR"] >= year - 2], si[si["YEAR"] >= year - 2]))
    comp.fuente()
st.write("")

# 4. Sectores: exportaciones e importaciones
c1, c2 = st.columns(2)
for col, df, titulo, clave in [(c1, xs, f"Exportaciones de EU hacia {nombre} por sector económico", "fx"),
                               (c2, ms, f"Importaciones de EU desde {nombre} por sector económico", "fm")]:
    with col:
        with st.container(key=f"panel_fic_{clave}"):
            comp.encabezado_panel(titulo, f"(Miles de mdd, enero-{mes}, s.o.)")
            grandes, totales = m.tabla_sectores(df, year, month, code, cfg.TOP_SECTORES_MEX)
            cuadro = m.cuadro_sectores(grandes, totales, year)
            config = comp.formato_columnas([str(year - 1), str(year)], ["Var. anual"])
            comp.tabla(cuadro, comp.columna_participacion(config))
            comp.descargar(cuadro, f"sectores_{clave}_{code}.csv", f"fic_{clave}_csv")
            comp.fuente()
st.write("")

# 5. Arancel efectivo del país y, para México, uso del T-MEC (desde enero del año anterior)
desde = pd.Timestamp(year - 1, 1, 1)
aranceles = m.arancel_paises(ms)
aranceles = aranceles[aranceles.index >= desde]
if code == cfg.MEXICO:
    c1, c2 = st.columns(2)
else:
    c1 = st.container()
with c1:
    with st.container(key="panel_fic_arancel"):
        comp.encabezado_panel(f"Arancel efectivo: {nombre} y total de EU", "(%)")
        comp.grafica(gr.lineas_arancel_pais(aranceles, code, nombre))
        comp.fuente()
if code == cfg.MEXICO:
    with c2:
        with st.container(key="panel_fic_tmec"):
            comp.encabezado_panel("Importaciones de EU originarias de México que ingresan mediante el T-MEC", "(%)")
            serie = m.tmec_mensual(C["tmec"])
            fig = gr.linea_tmec(serie[serie.index >= desde], alto=300)
            fig.update_xaxes(range=[-0.5, len(serie[serie.index >= desde]) + 0.8])
            comp.grafica(fig)
            comp.fuente()
