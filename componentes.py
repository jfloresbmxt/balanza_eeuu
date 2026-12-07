"""
Piezas de pantalla que se repiten: estilos, banda con el menú, renglón del
periodo, paneles, tarjetas, tablas y pie de página.

Los colores base (fondo, letra, color principal) están en .streamlit/config.toml.
El CSS de aquí es solo para lo que el tema no cubre: banda, paneles y tarjetas.
"""

import streamlit as st

import config as cfg
import formato as fmt

ESTILOS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, p, label, input, textarea, button {{ font-family: 'Noto Sans', sans-serif; }}
header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"],
[data-testid="stSidebarCollapsedControl"], section[data-testid="stSidebar"] {{ display: none !important; }}
.block-container {{ padding-top: 0; padding-bottom: 3rem; max-width: 1360px; }}
p {{ color: {cfg.TEXTO}; }}

/* Banda guinda */
.st-key-banda {{ background: {cfg.BANDA}; margin-top: 20px; padding: 18px 28px; border-radius: 12px; width: 100% !important;
                 justify-content: space-between; }}
.banda-chico {{ font-size: 11px; letter-spacing: .16em; text-transform: uppercase; color: #E6D3B3; font-weight: 500; }}
.banda-titulo {{ font-size: 21px; font-weight: 600; color: #FFFFFF; line-height: 1.35; letter-spacing: -.005em; }}
.st-key-banda a[data-testid="stPageLink-NavLink"] {{ padding: 6px 13px; border-radius: 6px; background: transparent; }}
.st-key-banda a[data-testid="stPageLink-NavLink"]:hover {{ background: rgba(255,255,255,.10); }}
.st-key-banda a[data-testid="stPageLink-NavLink"] p {{ color: rgba(255,255,255,.88); font-size: 13.5px; font-weight: 400; }}
.st-key-menu_activa a[data-testid="stPageLink-NavLink"] {{ background: #FFFFFF !important; }}
.st-key-menu_activa a[data-testid="stPageLink-NavLink"] p {{ color: {cfg.BANDA} !important; font-weight: 600; }}

/* Renglón de periodo: título de la página a la izquierda, filtros a la derecha */
.st-key-periodo {{ margin: 22px 0 6px 0; align-items: flex-end; justify-content: space-between; }}
.pagina-titulo {{ font-size: 22px; font-weight: 600; color: #1f1f1f; letter-spacing: -.01em; line-height: 1.3; }}
.pagina-sub {{ font-size: 13px; color: {cfg.TENUE}; margin-top: 2px; }}
.st-key-periodo [data-testid="stSelectbox"] label p {{ font-size: 11.5px; color: {cfg.TENUE}; letter-spacing: .06em;
                                                      text-transform: uppercase; }}

/* Paneles blancos: st.container(key="panel_...") */
div[class*="st-key-panel"] {{ background: #FFFFFF; border: 1px solid {cfg.LINEA}; border-radius: 10px;
                              padding: 20px 24px 14px 24px; }}
.p-titulo {{ font-size: 15px; font-weight: 600; color: #1f1f1f; line-height: 1.35; }}
.p-unidad {{ font-size: 12.5px; color: {cfg.TENUE}; margin-bottom: 4px; }}
.p-fuente {{ font-size: 11.5px; color: #a29d97; border-top: 1px solid #F0EBE5; padding-top: 8px; margin-top: 2px; }}

/* Paneles lado a lado con la misma altura */
div[data-testid="stHorizontalBlock"] {{ align-items: stretch; }}
div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"] {{ height: 100%; }}
div[data-testid="stColumn"] div[data-testid="stLayoutWrapper"]:has(> div[class*="st-key-panel"]),
div[data-testid="stColumn"] div[data-testid="stLayoutWrapper"]:has(> div[class*="st-key-kpi"]) {{ flex: 1 1 auto; }}
div[data-testid="stColumn"] div[class*="st-key-panel"],
div[data-testid="stColumn"] div[class*="st-key-kpi"] {{ height: 100%; }}
div[class*="st-key-panel"] > div[data-testid="stElementContainer"]:has(.p-fuente) {{ margin-top: auto; }}

/* Tarjetas: st.container(key="kpi_...") */
div[class*="st-key-kpi"] {{ background: #FFFFFF; border: 1px solid {cfg.LINEA}; border-radius: 10px; padding: 18px 22px;
                            border-top: 3px solid {cfg.DORADO}; }}
div[class*="st-key-kpi_imp"] {{ border-top-color: {cfg.GUINDA}; }}
div[class*="st-key-kpi_def"] {{ border-top-color: {cfg.VERDE_OSC}; }}
div[class*="st-key-kpi_otro"] {{ border-top-color: {cfg.GUINDA_OSC}; }}
.k-etq {{ font-size: 11.5px; color: {cfg.TENUE}; text-transform: uppercase; letter-spacing: .1em; font-weight: 500; }}
.k-per {{ font-size: 12px; color: {cfg.TENUE}; margin-top: 10px; }}
.k-val {{ font-size: 30px; font-weight: 600; color: {cfg.BANDA}; line-height: 1.2; font-variant-numeric: tabular-nums;
          letter-spacing: -.01em; }}
.k-val2 {{ font-size: 20px; font-weight: 600; color: #3a3a3a; line-height: 1.25; font-variant-numeric: tabular-nums; }}
.k-uni {{ font-size: 13px; font-weight: 400; color: {cfg.TENUE}; letter-spacing: 0; }}
.k-var {{ font-size: 12.5px; color: {cfg.TENUE}; margin-top: 2px; }}
.k-sep {{ border-top: 1px solid #F0EBE5; margin: 12px 0 0 0; }}
.bien {{ color: {cfg.VERDE}; font-weight: 600; }}
.mal {{ color: {cfg.GUINDA}; font-weight: 600; }}

/* Controles de cada página */
div[class*="st-key-ctrl"] {{ background: #FFFFFF; border: 1px solid {cfg.LINEA}; border-radius: 10px; padding: 12px 24px 4px 24px;
                             align-items: flex-end; }}

.parrafo-nota {{ font-size: 14.5px; line-height: 1.7; text-align: justify; color: {cfg.TEXTO}; margin-bottom: 10px; }}
.pie {{ text-align: center; font-size: 11.5px; color: #a29d97; margin-top: 34px; letter-spacing: .02em; }}
</style>
"""


# =====================================================================
# 1. MARCO DE LA APLICACIÓN
# =====================================================================

def aplicar_estilos():
    st.markdown(ESTILOS, unsafe_allow_html=True)


def banda(paginas, actual):
    # Banda guinda con el título y el menú (la página activa va en blanco)
    with st.container(key="banda", horizontal=True, vertical_alignment="center", gap="medium"):
        st.markdown(f'<div class="banda-chico">{cfg.INSTITUCION}</div>'
                    f'<div class="banda-titulo">{cfg.TITULO}</div>', unsafe_allow_html=True)
        with st.container(key="menu", horizontal=True, width="content", gap="small"):
            for pagina in paginas:
                if pagina.title == actual.title:
                    clave = "menu_activa"
                else:
                    clave = f"menu_{pagina.url_path}"
                with st.container(key=clave, width="content"):
                    st.page_link(pagina, label=pagina.title)


def renglon_periodo(titulo, ultimo_anio, ultimo_mes, primer_anio):
    # Título de la página a la izquierda; año y mes de corte a la derecha
    anios = list(range(primer_anio, ultimo_anio + 1))
    with st.container(key="periodo", horizontal=True, vertical_alignment="bottom"):
        espacio_titulo = st.empty()
        with st.container(horizontal=True, width="content", gap="small"):
            anio = st.selectbox("Año", anios, index=len(anios) - 1, key="f_anio", width=110)
            meses = list(range(1, 13))
            if anio == ultimo_anio:
                meses = list(range(1, ultimo_mes + 1))
            mes = st.selectbox("Mes", meses, index=len(meses) - 1, format_func=fmt.nombre_mes, key="f_mes",
                               width=150)
    espacio_titulo.markdown(
        f'<div class="pagina-titulo">{titulo}</div>'
        f'<div class="pagina-sub">{fmt.nombre_mes(mes)} de {anio} · cifras originales (s.o.) · último dato disponible: '
        f'{cfg.MESES[ultimo_mes - 1]} de {ultimo_anio}</div>', unsafe_allow_html=True)
    return anio, mes


def pie():
    st.markdown(f'<div class="pie">{cfg.PIE}</div>', unsafe_allow_html=True)


# =====================================================================
# 2. PANELES Y TARJETAS
# =====================================================================

def encabezado_panel(titulo, unidad=""):
    # Título y unidades como en la nota: "Balanza comercial..." / "(Miles de mdd, s.o.)"
    st.markdown(f'<div class="p-titulo">{titulo}</div><div class="p-unidad">{unidad}</div>', unsafe_allow_html=True)


def fuente():
    st.markdown(f'<div class="p-fuente">{cfg.FUENTE}</div>', unsafe_allow_html=True)


def var_html(variacion, inverso=False, sufijo="%", texto="anual"):
    # Variación con flecha: verde si mejora, guinda si empeora (en el déficit es al revés)
    bueno = variacion >= 0
    if inverso:
        bueno = not bueno
    clase = "mal"
    if bueno:
        clase = "bien"
    flecha = "▼"
    if variacion >= 0:
        flecha = "▲"
    html = f'<span class="{clase}">{flecha} {fmt.fmt(abs(variacion), 2)}{sufijo}</span> {texto}'
    return html


def tarjeta(clave, etiqueta, periodo, valor, unidad, variacion=None, inverso=False, texto_var="anual",
            periodo2=None, valor2=None, variacion2=None, texto_var2="anual", detalle=""):
    # Etiqueta, periodo, cifra y variación; opcionalmente un segundo periodo debajo de una línea
    html = f'<div class="k-etq">{etiqueta}</div><div class="k-per">{periodo}</div>'
    html = html + f'<div class="k-val">{valor} <span class="k-uni">{unidad}</span></div>'
    if variacion is not None:
        html = html + f'<div class="k-var">{var_html(variacion, inverso, texto=texto_var)}</div>'
    if detalle != "":
        html = html + f'<div class="k-var">{detalle}</div>'
    if periodo2 is not None:
        html = html + f'<div class="k-sep"></div><div class="k-per">{periodo2}</div>'
        html = html + f'<div class="k-val2">{valor2} <span class="k-uni">{unidad}</span></div>'
        html = html + f'<div class="k-var">{var_html(variacion2, inverso, texto=texto_var2)}</div>'
    with st.container(key=f"kpi_{clave}"):
        st.markdown(html, unsafe_allow_html=True)


# =====================================================================
# 3. GRÁFICAS Y TABLAS
# =====================================================================

def grafica(fig):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def formato_columnas(columnas_numero=(), columnas_pct=(), decimales=1):
    # Números con separador de miles y porcentajes
    config = {}
    for c in columnas_numero:
        config[c] = st.column_config.NumberColumn(c, format=f"%,.{decimales}f")
    for c in columnas_pct:
        config[c] = st.column_config.NumberColumn(c, format="%.1f%%")
    return config


def columna_participacion(config):
    # Participación como barra de 0 a 100
    config["Participación"] = st.column_config.ProgressColumn("Participación", format="%.1f%%", min_value=0,
                                                              max_value=100)
    return config


def tabla(df, config, maximo=None):
    # Tabla sin barra de desplazamiento (salvo que pase de "maximo" renglones)
    renglones = len(df)
    if maximo is not None:
        renglones = min(renglones, maximo)
    st.dataframe(df, width="stretch", height=38 + 35 * renglones, column_config=config)


def descargar(df, nombre, key):
    st.download_button("Descargar (CSV)", df.to_csv().encode("utf-8-sig"), file_name=nombre, mime="text/csv",
                       key=key, type="tertiary", icon=":material/download:")
