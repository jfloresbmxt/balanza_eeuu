"""
T-MEC y aranceles: Gráficas 5 a 8 de la nota y el arancel efectivo de las
importaciones desde México por sector.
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
ms, year, month = C["ms"], C["anio"], C["mes"]
mes = cfg.MESES[month - 1]
nombres = dict(C["nombres"])
nombres[cfg.TOTAL] = "Total"

# 1. Cálculos (todo hasta el mes de corte)
tmec = m.tmec_mensual(C["tmec"])
tmec_sec = m.tmec_por_sector(C["tmec"])
aranceles = m.arancel_paises(ms)
ar_sectores = m.arancel_sectores(ms, cfg.MEXICO)

# 2. Opciones y selección por omisión de cada gráfica
opciones_tmec = m.sectores_tmec_por_tamano(C["tmec"], year)
defecto_tmec = []
for s in cfg.SECTORES_TMEC:
    if s in opciones_tmec:
        defecto_tmec.append(s)
opciones_paises = m.principales_origenes(ms, year, 10)
defecto_paises = []
for code in cfg.PAISES_G7:
    if code in opciones_paises:
        defecto_paises.append(code)
mas_altos = list(ar_sectores.iloc[-1].dropna().sort_values(ascending=False).index[:6])
defecto_ar = []
for s in cfg.ORDEN_G8:
    if s in mas_altos:
        defecto_ar.append(s)


def mostrar_pais(code):
    return nombres.get(code, code)


# 3. Controles: desde qué año y qué series (en ventanas, para no mover las gráficas)
with st.container(key="ctrl_tmec", horizontal=True, gap="medium", vertical_alignment="bottom"):
    desde = st.slider("Gráficas desde", cfg.PRIMER_ANIO_TMEC, year, year - 2, key="tm_desde", width=320)
    with st.popover("Sectores T-MEC", icon=":material/tune:"):
        sel_tmec = st.multiselect("Sectores", opciones_tmec, default=defecto_tmec,
                                  format_func=fmt.nombre_sector, key="tm_secs")
    with st.popover("Países", icon=":material/tune:"):
        sel_paises = st.multiselect("Países", opciones_paises, default=defecto_paises, format_func=mostrar_pais,
                                    key="ar_paises")
    with st.popover("Sectores arancel", icon=":material/tune:"):
        sel_ar = st.multiselect("Sectores", list(ar_sectores.columns), default=defecto_ar,
                                format_func=fmt.nombre_sector, key="ar_secs")
inicio = pd.Timestamp(desde, 1, 1)
st.write("")

# 4. Tarjetas del mes (cambio contra el mes anterior, en puntos porcentuales)
c1, c2, c3 = st.columns(3)
with c1:
    comp.tarjeta("otro_t", "Importaciones de México por T-MEC", f"{mes.capitalize()} {year}", fmt.fmt(tmec.iloc[-1], 2),
                 "%", detalle=comp.var_html(tmec.iloc[-1] - tmec.iloc[-2], sufijo=" pp", texto="vs. mes anterior"))
for col, clave, etiqueta, code in [(c2, "imp_t", "Arancel efectivo a México", cfg.MEXICO),
                                   (c3, "def_t", "Arancel efectivo total", cfg.TOTAL)]:
    v = aranceles[code]
    with col:
        comp.tarjeta(clave, etiqueta, f"{mes.capitalize()} {year}", fmt.fmt(v.iloc[-1], 2), "%",
                     detalle=comp.var_html(v.iloc[-1] - v.iloc[-2], inverso=True, sufijo=" pp",
                                           texto="vs. mes anterior"))
st.write("")

# 5. Gráficas 5 y 6: uso del T-MEC
alto = 330
c1, c2 = st.columns(2)
with c1:
    with st.container(key="panel_g5"):
        comp.encabezado_panel("Importaciones de EU originarias de México que ingresan mediante el T-MEC", "(%)")
        comp.grafica(gr.linea_tmec(tmec[tmec.index >= inicio], alto))
        comp.fuente()
with c2:
    with st.container(key="panel_g6"):
        comp.encabezado_panel("Importaciones de EU originarias de México que ingresan mediante el T-MEC: "
                              "sectores seleccionados", "(%)")
        g = tmec_sec[tmec_sec.index >= inicio]
        comp.grafica(gr.lineas_sectores(g["Total"], g, sel_tmec, cfg.COLORES_G6, alto, decimales=1))
        comp.fuente()
st.write("")

# 6. Gráficas 7 y 8: arancel efectivo
c1, c2 = st.columns(2)
with c1:
    with st.container(key="panel_g7"):
        comp.encabezado_panel("Arancel efectivo a los principales países de origen", "(%)")
        comp.grafica(gr.barras_arancel_paises(aranceles.tail(3), sel_paises, nombres, alto))
        comp.fuente()
with c2:
    with st.container(key="panel_g8"):
        comp.encabezado_panel("Arancel efectivo de las importaciones mexicanas: sectores seleccionados", "(%)")
        desde8 = inicio
        if desde < year - 1:
            desde8 = max(inicio, pd.Timestamp(year - 1, 1, 1))
        g = ar_sectores[ar_sectores.index >= desde8]
        total = aranceles[aranceles.index >= desde8][cfg.MEXICO]
        comp.grafica(gr.lineas_sectores(total, g, sel_ar, cfg.COLORES_G8, alto, marcador="square"))
        comp.fuente()
st.write("")

# 7. Arancel por sector, últimos tres meses
with st.container(key="panel_ar_tabla"):
    comp.encabezado_panel("Arancel efectivo de las importaciones mexicanas por sector, últimos tres meses", "(%)")
    tabla = ar_sectores.tail(3).T
    columnas = fmt.etiquetas(tabla.columns)
    tabla.columns = columnas
    tabla.index = [fmt.nombre_sector(c) for c in tabla.index]
    tabla.index.name = "Sector"
    tabla = tabla.sort_values(columnas[-1], ascending=False)
    tabla["Cambio (pp)"] = tabla[columnas[-1]] - tabla[columnas[-2]]
    config = {}
    for c in columnas + ["Cambio (pp)"]:
        config[c] = st.column_config.NumberColumn(c, format="%.2f")
    comp.tabla(tabla, config, maximo=12)
    comp.descargar(tabla, "arancel_sectores_mexico.csv", "ar_csv")
    comp.fuente()
