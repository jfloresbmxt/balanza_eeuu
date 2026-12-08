"""
Asistente: chat que contesta con las cifras del tablero (funciones de metricas.py como herramientas).

Usa el periodo elegido arriba. El proveedor se elige en config.py (PROVEEDOR_IA) y la llave va en
los secrets de Streamlit: .streamlit/secrets.toml (en tu compu, no se sube a GitHub) o
Settings > Secrets (Streamlit Cloud)
    GEMINI_API_KEY = "..."            # si PROVEEDOR_IA = "gemini"
    ANTHROPIC_API_KEY = "sk-ant-..."  # si PROVEEDOR_IA = "anthropic"
    CLAVE_ASISTENTE = "una-clave"     # opcional: pide clave antes de usar el chat
"""

import anthropic
import streamlit as st
from google import genai
from google.genai import errors as errores_gemini

import agente as ag
import agente_gemini as agg
import config as cfg
import datos


def leer_secreto(nombre):
    # Valor de st.secrets; None si no existe (o si no hay archivo de secrets)
    try:
        valor = st.secrets.get(nombre)
    except Exception:
        valor = None
    return valor


def mostrar_fuentes(fuentes):
    # Desplegable con cada herramienta usada, sus argumentos y las cifras que regresó
    if len(fuentes) == 0:
        return
    if len(fuentes) == 1:
        etiqueta = "De dónde salen las cifras (1 consulta)"
    else:
        etiqueta = f"De dónde salen las cifras ({len(fuentes)} consultas)"
    with st.expander(etiqueta, icon=":material/fact_check:"):
        for f in fuentes:
            resultado = f["resultado"]
            st.markdown(f"**{f['herramienta']}** · `{f['argumentos']}`")
            if "error" in resultado:
                st.caption(f"Error: {resultado['error']}")
            else:
                st.caption(resultado["fuente"])
                st.json(resultado["datos"], expanded=False)


def preguntar(llave, historial, pregunta, bases):
    # Manda la pregunta al proveedor elegido en config.py
    if cfg.PROVEEDOR_IA == "gemini":
        cliente = genai.Client(api_key=llave)
        texto, fuentes, uso = agg.responder(cliente, historial, pregunta, bases)
    else:
        cliente = anthropic.Anthropic(api_key=llave)
        texto, fuentes, uso = ag.responder(cliente, historial, pregunta, bases)
    return texto, fuentes, uso


# 1. Llave y clave de acceso (el tablero es público: sin clave, cualquiera gasta tu cuota)
if cfg.PROVEEDOR_IA == "gemini":
    nombre_llave = "GEMINI_API_KEY"
else:
    nombre_llave = "ANTHROPIC_API_KEY"
llave = leer_secreto(nombre_llave)
if llave is None:
    st.info(f"Falta la llave del modelo. Agrégala en Settings > Secrets de Streamlit Cloud "
            f"(o en .streamlit/secrets.toml en tu compu) como {nombre_llave}.")
    st.stop()

clave = leer_secreto("CLAVE_ASISTENTE")
if clave is not None and not st.session_state.get("asistente_ok", False):
    with st.container(key="ctrl_clave"):
        escrita = st.text_input("Clave del asistente", type="password", key="asistente_clave")
    if escrita == clave:
        st.session_state["asistente_ok"] = True
        st.rerun()
    if escrita:
        st.error("Clave incorrecta.")
    st.stop()

# 2. Datos del periodo elegido
C = datos.contexto()
year, month = C["anio"], C["mes"]
mes = cfg.MESES[month - 1]
ms, xs, tmec = datos.bases()
bases = ag.preparar_bases(ms, xs, tmec, year, month)

# 3. Historial del chat: [{"rol", "texto", "fuentes"}]; se reinicia si cambia el periodo
if st.session_state.get("chat_periodo") != (year, month):
    st.session_state["chat"] = []
    st.session_state["chat_periodo"] = (year, month)
chat = st.session_state["chat"]

# 4. Encabezado y botón para empezar de nuevo
with st.container(key="ctrl_asistente", horizontal=True, vertical_alignment="center", gap="medium"):
    st.markdown(f'<div class="p-titulo">Pregunta sobre la balanza comercial de EE.UU. a {mes} {year}</div>'
                f'<div class="p-unidad">Contesta con las cifras del tablero y dice de qué cálculo sale cada una. '
                f'Revisa las cifras antes de usarlas en un documento.</div>', unsafe_allow_html=True)
    if st.button("Nueva conversación", key="chat_nueva", icon=":material/refresh:", type="tertiary"):
        st.session_state["chat"] = []
        st.session_state.pop("chat_ejemplo", None)
        st.rerun()
st.write("")

# 5. Ejemplos cuando el chat está vacío
pregunta = None
if len(chat) == 0:
    ejemplos = [
        f"¿Cómo cerró la balanza comercial de EE.UU. en {mes}?",
        "¿Qué países explican la variación de las importaciones en el acumulado?",
        "¿Qué sectores explican el cambio de las importaciones desde México?",
        "¿Cómo va el arancel efectivo a México contra el total?",
    ]
    elegido = st.pills("Ejemplos", ejemplos, key="chat_ejemplo", label_visibility="collapsed")
    if elegido:
        pregunta = elegido

# 6. Conversación
for mensaje in chat:
    with st.chat_message(mensaje["rol"]):
        st.markdown(mensaje["texto"])
        if mensaje["rol"] == "assistant":
            mostrar_fuentes(mensaje["fuentes"])

escrita = st.chat_input("Escribe tu pregunta")
if escrita:
    pregunta = escrita

# 7. Pregunta nueva: se manda con los últimos mensajes de texto y se guarda la respuesta
if pregunta:
    with st.chat_message("user"):
        st.markdown(pregunta)

    historial = []
    for mensaje in chat[-cfg.HISTORIAL_IA:]:
        historial.append({"role": mensaje["rol"], "content": mensaje["texto"]})

    with st.chat_message("assistant"):
        with st.spinner("Consultando las cifras..."):
            try:
                texto, fuentes, uso = preguntar(llave, historial, pregunta, bases)
            except (anthropic.APIError, errores_gemini.APIError) as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    st.error("Se acabó la cuota gratuita por ahora (por minuto o por día). Espera un poco "
                             "e intenta de nuevo.")
                else:
                    st.error(f"No pude consultar el modelo: {e}")
                st.stop()

    chat.append({"rol": "user", "texto": pregunta, "fuentes": []})
    chat.append({"rol": "assistant", "texto": texto, "fuentes": fuentes})
    st.session_state["uso"] = uso
    st.session_state.pop("chat_ejemplo", None)
    st.rerun()

# 8. Tokens de la última respuesta (para vigilar el gasto)
uso = st.session_state.get("uso")
if uso is not None and len(chat) > 0:
    st.caption(f"Última respuesta: {uso['entrada']:,} tokens de entrada y {uso['salida']:,} de salida.")
