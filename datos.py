"""
Carga de datos con caché. Es lo único que llaman las páginas para tener datos.

La caché depende de la fecha de modificación de cada base: cuando
gen_base_tablero.py guarda una base nueva, el tablero la vuelve a leer solo,
sin reiniciar nada.
"""

import os
import sys

import streamlit as st

import config as cfg
import metricas as m


# =====================================================================
# 1. BASES (se leen una vez por versión del archivo)
# =====================================================================

def fecha_archivo(ruta):
    # Fecha de modificación; si no existe, mensaje claro y se detiene la página
    if not os.path.exists(ruta):
        st.error(f"No encuentro {os.path.basename(ruta)}. Corre primero: python gen_base_tablero.py")
        st.stop()
    fecha = os.path.getmtime(ruta)
    return fecha


@st.cache_data(show_spinner="Leyendo la base de comercio...")
def cargar_comercio(fecha):
    # "fecha" solo sirve para que la caché se renueve cuando cambia el archivo
    comercio = m.cargar_comercio(cfg.BASE_COMERCIO)
    ms, xs = m.separar_flujos(comercio)
    return ms, xs


@st.cache_data(show_spinner=False)
def cargar_tmec(fecha):
    tmec = m.cargar_tmec(cfg.BASE_TMEC)
    return tmec


def bases():
    # Importaciones, exportaciones y T-MEC completos
    ms, xs = cargar_comercio(fecha_archivo(cfg.BASE_COMERCIO))
    tmec = cargar_tmec(fecha_archivo(cfg.BASE_TMEC))
    return ms, xs, tmec


def ultimo_dato():
    # (año, mes) del último dato de las importaciones
    ms, _, _ = bases()
    year, month = m.ultimo_mes(ms)
    return year, month


# =====================================================================
# 2. DATOS DEL PERIODO ELEGIDO (año y mes del renglón de periodo)
# =====================================================================

def periodo():
    # El año y el mes los elige app.py; si no hay, el último dato
    year, month = ultimo_dato()
    anio = st.session_state.get("f_anio", year)
    mes = st.session_state.get("f_mes", month)
    return anio, mes


def contexto():
    # Todo lo que usa una página: periodo, datos hasta el corte y nombres de países
    ms, xs, tmec = bases()
    anio, mes = periodo()
    ms = m.hasta(ms, anio, mes)
    xs = m.hasta(xs, anio, mes)
    datos = {
        "anio": anio,
        "mes": mes,
        "ms": ms,
        "xs": xs,
        "tmec": m.hasta(tmec, anio, mes),
        "nombres": nombres_paises(ms, xs, anio),
    }
    return datos


def nombres_paises(ms_, xs_, anio):
    nombres = m.nombres_paises(ms_, xs_, anio)
    return nombres


# =====================================================================
# 3. NOTA DEL MES (nota/nota_mensual.py)
# =====================================================================

def modulo_nota():
    # nota/nota_mensual.py: la nota con los datos del tablero (funciona también en la nube)
    carpeta = os.path.join(cfg.BASE_DIR, "nota")
    if carpeta not in sys.path:
        sys.path.insert(0, carpeta)
    try:
        import nota_mensual
    except Exception as e:
        st.error(f"No pude cargar nota/nota_mensual.py: {e}")
        return None
    return nota_mensual
