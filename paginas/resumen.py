"""
Resumen: balanza del mes y acumulada, Gráfica 1, Gráfica 2 y Cuadro 1 de la nota.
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

# 1. Balanza del mes, del mismo mes del año anterior y acumulada
bal = m.balanza_mensual(ms, xs)
act = bal[(bal["YEAR"] == year) & (bal["MONTH"] == month)].iloc[0]
ant = bal[(bal["YEAR"] == year - 1) & (bal["MONTH"] == month)].iloc[0]
acum = m.balanza_acumulada(bal, month)
a1 = acum.loc[year]
a0 = acum.loc[year - 1]

# 2. Tarjetas: mes y acumulado (los dos primeros párrafos de la nota)
c1, c2, c3 = st.columns(3)
for col, clave, etiqueta, campo, inverso in [(c1, "exp", "Exportaciones", "exp", False),
                                             (c2, "imp", "Importaciones", "imp", False),
                                             (c3, "def", "Déficit comercial", "deficit", True)]:
    with col:
        comp.tarjeta(clave, etiqueta, f"{mes.capitalize()} {year}", fmt.fmt(act[campo]), "mil mdd",
                     m.pct(act[campo], ant[campo]), inverso=inverso, periodo2=f"Enero-{mes} {year}",
                     valor2=fmt.fmt(a1[campo]), variacion2=m.pct(a1[campo], a0[campo]))
st.write("")

# 3. Gráfica 1: balanza comercial mensual (últimos tres años)
with st.container(key="panel_g1"):
    comp.encabezado_panel("Balanza comercial de Estados Unidos", "(Miles de mdd, s.o.)")
    comp.grafica(gr.grafica_balanza(bal[bal["YEAR"] >= year - 2]))
    comp.fuente()
st.write("")

# 4. Gráfica 2 y Cuadro 1: déficit de principales socios
anios = list(range(year - 4, year + 1))
tabla_def = m.deficit_paises(ms, xs, month)
tabla_def = tabla_def[[a for a in anios if a in tabla_def.columns]]
top = tabla_def.sort_values(year, ascending=False).head(cfg.TOP_DEFICIT)
c1, c2 = st.columns([7, 5])
with c1:
    with st.container(key="panel_g2"):
        comp.encabezado_panel("Evolución del déficit comercial de principales socios comerciales",
                              f"(Miles de mdd, enero-{mes} de cada año, s.o.)")
        mayor_inicio = top[anios[0]].idxmax()
        etiquetar = ["México", C["nombres"].get(mayor_inicio, mayor_inicio)]
        comp.grafica(gr.barras_por_anio(top, anios, C["nombres"], etiquetar))
        comp.fuente()
with c2:
    with st.container(key="panel_c1"):
        comp.encabezado_panel("Déficit comercial de principales socios comerciales", "(Miles de mdd, s.o.)")
        cuadro = m.cuadro_deficit(ms, xs, top, anios, year, month, C["nombres"])
        comp.tabla(cuadro, comp.formato_columnas([str(a) for a in anios], ["Var. anual"]))
        comp.descargar(cuadro, "cuadro1_deficit.csv", "c1_csv")
        comp.fuente()
