"""
Socios comerciales: déficit por país (Gráfica 2) y participación de países
compradores y de origen (Gráficas 3 y 4, Cuadros 3 y 6 de la nota).
"""

import streamlit as st

import componentes as comp
import config as cfg
import datos
import graficas as gr
import metricas as m

C = datos.contexto()
ms, xs, year, month = C["ms"], C["xs"], C["anio"], C["mes"]
mes = cfg.MESES[month - 1]
nombres = C["nombres"]

# 1. Controles
with st.container(key="ctrl_socios", horizontal=True, gap="large"):
    vista = st.segmented_control("Vista", ["Déficit por país", "Países compradores", "Países de origen"],
                                 default="Déficit por país", key="soc_vista")
    top = st.slider("Número de países", 3, 12, cfg.TOP_DEFICIT, key="soc_top", width=300)
if vista is None:
    vista = "Déficit por país"
st.write("")

# 2. Déficit por país
if vista == "Déficit por país":
    primero = int(ms["YEAR"].min())
    tabla = m.deficit_paises(ms, xs, month)
    anios = list(range(max(primero, year - 4), year + 1))
    tabla = tabla[anios].sort_values(year, ascending=False).head(top)
    with st.container(key="panel_soc_def"):
        comp.encabezado_panel("Evolución del déficit comercial de principales socios comerciales",
                              f"(Miles de mdd, enero-{mes} de cada año, s.o.)")
        mayor_inicio = tabla[anios[0]].idxmax()
        etiquetar = ["México", nombres.get(mayor_inicio, mayor_inicio)]
        comp.grafica(gr.barras_por_anio(tabla, anios, nombres, etiquetar, alto=380))
        cuadro = tabla.copy()
        cuadro.index = [nombres.get(c, c) for c in cuadro.index]
        cuadro.columns = [str(c) for c in cuadro.columns]
        cuadro["Var. anual"] = m.pct(cuadro[str(year)], cuadro[str(year - 1)])
        cuadro.index.name = "País"
        comp.tabla(cuadro, comp.formato_columnas([str(a) for a in anios], ["Var. anual"]))
        comp.descargar(cuadro, "deficit_por_pais.csv", "soc_def_csv")
        comp.fuente()
    st.stop()

# 3. Países compradores o de origen
if vista == "Países compradores":
    df = xs
    titulo_g = "Evolución de los principales países compradores de EU"
    titulo_c = "Exportaciones de Estados Unidos: participación de países seleccionados"
else:
    df = ms
    titulo_g = "Evolución de los principales países de origen de las importaciones de EU"
    titulo_c = "Importaciones de Estados Unidos: participación de países seleccionados"
tabla5, meses5 = m.tabla_paises(df, year, month, max(top, cfg.TOP_PAISES_GRAFICA), n_meses=5)
tabla4, meses4 = m.tabla_paises(df, year, month, top, n_meses=4)

c1, c2 = st.columns([7, 5])
with c1:
    with st.container(key="panel_soc_g"):
        comp.encabezado_panel(titulo_g, "(%, s.o.)")
        comp.grafica(gr.barras_participacion(tabla5, meses5, month, nombres))
        comp.fuente()
with c2:
    with st.container(key="panel_soc_c"):
        comp.encabezado_panel(titulo_c, "(%)")
        cuadro = m.cuadro_participacion(tabla4, meses4, nombres)
        comp.tabla(cuadro, comp.formato_columnas((), list(cuadro.columns)))
        comp.descargar(cuadro, "participacion_paises.csv", "soc_part_csv")
        comp.fuente()
