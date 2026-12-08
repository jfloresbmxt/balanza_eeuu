"""
Tablero: balanza comercial de bienes de Estados Unidos.

Solo arma el marco (banda con el menú, renglón del periodo y pie) y llama a la
página elegida. Cada página está en paginas/.

Cómo correrlo (desde Scripts\\Dashboard, en la terminal):
    python gen_base_tablero.py      cada mes, cuando ya están los datos nuevos
    streamlit run app.py
"""

import streamlit as st

import componentes as comp
import config as cfg
import datos

st.set_page_config(page_title="Balanza comercial de EU", layout="wide", initial_sidebar_state="collapsed")
comp.aplicar_estilos()

# 1. Páginas (el orden es el del menú)
PAGINAS = [
    st.Page("paginas/resumen.py", title="Resumen", url_path="resumen", default=True),
    st.Page("paginas/socios.py", title="Socios comerciales", url_path="socios"),
    st.Page("paginas/ficha.py", title="Ficha por país", url_path="ficha"),
    st.Page("paginas/sectores.py", title="Sectores", url_path="sectores"),
    st.Page("paginas/tmec_aranceles.py", title="T-MEC y aranceles", url_path="tmec"),
    st.Page("paginas/asistente.py", title="Asistente", url_path="asistente"),
    st.Page("paginas/nota.py", title="Nota del mes", url_path="nota"),
]
actual = st.navigation(PAGINAS, position="hidden")

# 2. Banda guinda con el menú
comp.banda(PAGINAS, actual)

# 3. Título de la página y periodo de corte (las páginas lo leen con datos.periodo())
ultimo_anio, ultimo_mes = datos.ultimo_dato()
comp.renglon_periodo(actual.title, ultimo_anio, ultimo_mes, cfg.PRIMER_ANIO + 4)

# 4. Página elegida y pie
actual.run()
comp.pie()
