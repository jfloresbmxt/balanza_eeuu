"""
Gráficas de Plotly del tablero.

Cada función recibe datos ya calculados (de metricas.py) y regresa una figura.
Los colores, tipos de gráfica y etiquetas son los de la nota mensual. Para
cambiar el aspecto de todas las gráficas basta con tocar estilo().
"""

import plotly.graph_objects as go

import config as cfg
import formato as fmt

PLOTLY_CONFIG = {"displayModeBar": False}


# =====================================================================
# 1. ESTILO COMÚN
# =====================================================================

def estilo(fig, alto=360, categorias=True, unidad=""):
    # Limpio, leyenda arriba a la izquierda, etiquetas horizontales
    fig.update_layout(
        height=alto, margin=dict(l=4, r=12, t=36, b=24),
        font=dict(family="Noto Sans, Arial", size=12, color="#4a4a4a"),
        plot_bgcolor="white", paper_bgcolor="white", barcornerradius=2,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title_text="",
                    font=dict(size=12), itemsizing="constant"),
        hovermode="x unified", hoverlabel=dict(bgcolor="white", font_size=12, bordercolor=cfg.LINEA),
    )
    if categorias:
        fig.update_xaxes(type="category", nticks=8, tickangle=0)
    fig.update_xaxes(showgrid=False, linecolor="#DDD6CD", ticks="", tickfont=dict(size=11, color=cfg.TENUE))
    fig.update_yaxes(showgrid=True, gridcolor="#F1ECE6", zeroline=True, zerolinecolor="#DDD6CD", zerolinewidth=1,
                     tickfont=dict(size=11, color=cfg.TENUE), ticksuffix=unidad)
    return fig


def anotar_ultimo(fig, x, y, texto, color):
    # Último dato en una etiqueta de su color (como las cajas de la nota)
    fig.add_annotation(x=x, y=y, text=f"<b>{texto}</b>", showarrow=False, xanchor="left", xshift=6,
                       font=dict(color="white", size=11), bgcolor=color, borderpad=3)


def color_de(nombre, colores, k):
    # Color fijo de la nota si lo tiene; si no, el siguiente de la paleta
    if nombre in colores:
        return colores[nombre]
    color = cfg.COLORES[k % len(cfg.COLORES)]
    return color


# =====================================================================
# 2. GRÁFICAS DE LA NOTA
# =====================================================================

def grafica_balanza(bal_):
    # Gráfica 1: exportaciones arriba, importaciones abajo y la balanza en línea
    x = fmt.etiquetas(bal_["fecha"])
    fig = go.Figure()
    fig.add_bar(x=x, y=bal_["exp"], name="Exportaciones", marker_color=cfg.BEIGE, hovertemplate="%{y:,.1f}")
    fig.add_bar(x=x, y=-bal_["imp"], name="Importaciones", marker_color=cfg.GUINDA, hovertemplate="%{y:,.1f}")
    fig.add_scatter(x=x, y=-bal_["deficit"], name="Balanza comercial", line=dict(color=cfg.VERDE, width=2.5),
                    mode="lines+markers", marker=dict(size=4.5), hovertemplate="%{y:,.1f}")
    anotar_ultimo(fig, x[-1], bal_["exp"].iloc[-1], f"{bal_['exp'].iloc[-1]:,.0f}", "#b8a37a")
    anotar_ultimo(fig, x[-1], -bal_["deficit"].iloc[-1], f"{-bal_['deficit'].iloc[-1]:,.0f}", cfg.VERDE)
    anotar_ultimo(fig, x[-1], -bal_["imp"].iloc[-1], f"{-bal_['imp'].iloc[-1]:,.0f}", cfg.GUINDA)
    fig.update_layout(barmode="relative", bargap=0.3)
    fig = estilo(fig, 380)
    fig.update_xaxes(range=[-0.6, len(x) + 1.2])
    return fig


def barras_por_anio(tabla_, anios, nombres, etiquetar, alto=330):
    # Gráfica 2: déficit por país, barras agrupadas por año
    fig = go.Figure()
    k = 0
    for code, fila in tabla_.iterrows():
        nombre = nombres.get(code, code)
        color = color_de(nombre, cfg.COLORES_G2, k)
        textos = None
        if nombre in etiquetar:
            textos = []
            for v in fila.values:
                textos.append(f"{v:,.1f}")
        fig.add_bar(x=[str(a) for a in anios], y=fila.values, name=nombre, marker_color=color, text=textos,
                    textposition="outside", textfont=dict(size=14, color=color), cliponaxis=False,
                    hovertemplate="%{y:,.1f}")
        k = k + 1
    fig.update_layout(barmode="group", bargap=0.2, bargroupgap=0.05)
    fig = estilo(fig, alto)
    return fig


def barras_participacion(tabla_, meses, month, nombres):
    # Gráficas 3 y 4: participación por mes y acumulado; México con su porcentaje
    etiq = []
    for yy, mm in meses:
        etiq.append(fmt.mes_corto(yy, mm, sept=True))
    etiq.append(f"Acumulado (ene-{cfg.MESES_CORTOS[month - 1]})")
    fig = go.Figure()
    k = 0
    for code, fila in tabla_.iterrows():
        valores = []
        for yy, mm in meses:
            valores.append(fila[fmt.mes_corto(yy, mm)])
        valores.append(fila["part_acum"])
        nombre = nombres.get(code, code)
        color = color_de(nombre, cfg.COLORES_G34, k)
        textos = None
        if code == cfg.MEXICO:
            textos = []
            for v in valores:
                textos.append(f"<b>{v:.1f}%</b>")
        fig.add_bar(x=etiq, y=valores, name=nombre, marker_color=color, text=textos, textposition="outside",
                    textfont=dict(size=10.5, color="#2b2b2b"), cliponaxis=False, hovertemplate="%{y:.1f}%")
        k = k + 1
    fig.update_layout(barmode="group", bargap=0.2, bargroupgap=0.05)
    fig = estilo(fig, 380, unidad="%")
    return fig


def linea_tmec(serie_, alto=330):
    # Gráfica 5: participación del T-MEC en las importaciones desde México
    x = fmt.etiquetas(serie_.index)
    fig = go.Figure()
    fig.add_scatter(x=x, y=serie_.values, name="T-MEC", line=dict(color=cfg.GUINDA_OSC, width=2.5),
                    hovertemplate="%{y:.2f}%")
    anotar_ultimo(fig, x[-1], serie_.iloc[-1], f"{serie_.iloc[-1]:.2f}", cfg.GUINDA_OSC)
    fig = estilo(fig, alto)
    fig.update_yaxes(range=[40, 100])
    fig.update_xaxes(range=[-0.5, len(x) + 1.5])
    return fig


def lineas_sectores(total_, tabla_, sectores, colores, alto=330, decimales=2, marcador="circle"):
    # Gráficas 6 y 8: total en negro y una línea por sector
    x = fmt.etiquetas(tabla_.index)
    fig = go.Figure()
    fig.add_scatter(x=x, y=total_.values, name="Total", line=dict(color=cfg.NEGRO, width=2.5), mode="lines+markers",
                    marker=dict(size=4, symbol=marcador), hovertemplate=f"%{{y:.{decimales}f}}%")
    k = 0
    for s in sectores:
        if s not in tabla_.columns:
            continue
        color = color_de(s, colores, k + 2)
        fig.add_scatter(x=x, y=tabla_[s], name=fmt.nombre_sector(s), line=dict(color=color, width=1.8),
                        hovertemplate=f"%{{y:.{decimales}f}}%")
        k = k + 1
    fig = estilo(fig, alto)
    return fig


def barras_arancel_paises(tabla_, codigos, nombres, alto=330):
    # Gráfica 7: arancel efectivo de los últimos tres meses por país
    x = fmt.etiquetas(tabla_.index)
    fig = go.Figure()
    k = 0
    for code in codigos:
        if code not in tabla_.columns:
            continue
        nombre = nombres.get(code, code)
        color = color_de(nombre, cfg.COLORES_G7, k)
        textos = []
        for v in tabla_[code]:
            textos.append(f"{v:.1f}")
        fig.add_bar(x=x, y=tabla_[code], name=nombre, marker_color=color, text=textos, textposition="outside",
                    textfont=dict(size=10), cliponaxis=False, hovertemplate="%{y:.2f}%")
        k = k + 1
    fig.update_layout(barmode="group", bargap=0.18, bargroupgap=0.04)
    fig = estilo(fig, alto)
    fig.update_yaxes(showticklabels=False, showgrid=False)
    return fig


# =====================================================================
# 3. GRÁFICAS DE APOYO DEL TABLERO
# =====================================================================

def lineas_dos_flujos(se_, si_, alto=320):
    # Exportaciones e importaciones de EE.UU. con un país
    xe = fmt.etiquetas(se_["fecha"])
    fig = go.Figure()
    fig.add_scatter(x=xe, y=se_["valor"], name="Exportaciones de EU", line=dict(color=cfg.DORADO, width=2.5),
                    hovertemplate="%{y:,.1f}")
    fig.add_scatter(x=fmt.etiquetas(si_["fecha"]), y=si_["valor"], name="Importaciones de EU",
                    line=dict(color=cfg.GUINDA, width=2.5), hovertemplate="%{y:,.1f}")
    anotar_ultimo(fig, xe[-1], se_["valor"].iloc[-1], f"{se_['valor'].iloc[-1]:,.1f}", cfg.DORADO)
    anotar_ultimo(fig, xe[-1], si_["valor"].iloc[-1], f"{si_['valor'].iloc[-1]:,.1f}", cfg.GUINDA)
    fig = estilo(fig, alto)
    fig.update_xaxes(range=[-0.5, len(xe) + 0.8])
    return fig


def lineas_arancel_pais(tabla_, code, nombre, alto=300):
    # Arancel efectivo de un país contra el total de EE.UU.
    x = fmt.etiquetas(tabla_.index)
    fig = go.Figure()
    fig.add_scatter(x=x, y=tabla_[cfg.TOTAL], name="Total", line=dict(color=cfg.NEGRO, width=2),
                    hovertemplate="%{y:.2f}%")
    fig.add_scatter(x=x, y=tabla_[code], name=nombre, line=dict(color=cfg.GUINDA, width=2.5),
                    hovertemplate="%{y:.2f}%")
    anotar_ultimo(fig, x[-1], tabla_[code].iloc[-1], f"{tabla_[code].iloc[-1]:.2f}", cfg.GUINDA)
    fig = estilo(fig, alto)
    fig.update_xaxes(range=[-0.5, len(x) + 0.8])
    return fig


def barras_variacion(grandes_):
    # Variación anual por sector, barras horizontales (verde sube, guinda baja)
    orden = grandes_.sort_values("var")
    colores = []
    textos = []
    for v in orden["var"]:
        if v >= 0:
            colores.append(cfg.VERDE)
        else:
            colores.append(cfg.GUINDA)
        textos.append(f"{v:.1f}%")
    fig = go.Figure(go.Bar(x=orden["var"], y=list(orden["nombre"]), orientation="h", marker_color=colores,
                           text=textos, textposition="outside", cliponaxis=False, textfont=dict(size=11),
                           hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    fig = estilo(fig, 38 + 35 * (len(orden) + 2) + 40, categorias=False)
    minimo = min(0, orden["var"].min())
    maximo = max(0, orden["var"].max())
    margen = (maximo - minimo) * 0.2
    fig.update_xaxes(range=[minimo - margen, maximo + margen], showgrid=True, gridcolor="#F1ECE6", ticksuffix="%")
    fig.update_yaxes(type="category", showgrid=False, ticksuffix="  ")
    fig.update_layout(hovermode="closest", showlegend=False, margin=dict(t=10))
    return fig


def barras_dos_anios(serie_, year):
    # Un sector mes a mes: año anterior en beige y año actual en guinda
    fig = go.Figure()
    for y, color in [(year - 1, cfg.BEIGE), (year, cfg.GUINDA)]:
        sy = serie_[serie_["YEAR"] == y]
        etiq = []
        for mm in sy["MONTH"]:
            etiq.append(cfg.MESES_CORTOS[mm - 1])
        fig.add_bar(x=etiq, y=sy["valor"], name=str(y), marker_color=color, hovertemplate="%{y:,.2f}")
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.06)
    fig = estilo(fig, 300)
    fig.update_xaxes(nticks=13)
    return fig
