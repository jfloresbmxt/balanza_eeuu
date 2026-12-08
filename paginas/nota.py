"""
Nota del mes: genera el borrador en Word (gráficas editables) con
nota/nota_mensual.py y muestra una vista previa del texto y las gráficas.

Usa solo las bases del tablero, así que funciona también en Streamlit Cloud.
"""

import os

import streamlit as st

import config as cfg
import datos

C = datos.contexto()
year, month = C["anio"], C["mes"]
mes = cfg.MESES[month - 1]
dw_nota = datos.modulo_nota()
if dw_nota is None:
    st.stop()

archivo = os.path.join(dw_nota.SALIDA_DIR, f"Nota_Balanza_Comercial_EU_{mes}_{year}.docx")
contenido = os.path.join(dw_nota.SALIDA_DIR, "contenido.txt")

# 1. Generar y descargar
with st.container(key="ctrl_nota", horizontal=True, vertical_alignment="center", gap="medium"):
    st.markdown(f'<div class="p-titulo">Nota: balanza comercial de bienes de Estados Unidos en {mes} {year}</div>'
                f'<div class="p-unidad">Borrador en Word con el membrete, el texto, los cuadros y las gráficas. '
                f'Las gráficas se pueden editar en Word (clic derecho, "Editar datos").</div>', unsafe_allow_html=True)
    if st.button("Generar nota", type="primary", key="nota_generar", icon=":material/description:"):
        with st.spinner("Armando texto, cuadros y gráficas..."):
            try:
                dw_nota.generar_nota(year, month, ms=C["ms"], xs=C["xs"], tmec=C["tmec"])
            except Exception as e:
                st.error(f"No se pudo generar la nota: {e}")
    if os.path.exists(archivo):
        with open(archivo, "rb") as f:
            st.download_button("Descargar Word", f.read(), file_name=os.path.basename(archivo), key="nota_bajar",
                               icon=":material/download:",
                               mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
st.write("")

# 2. Vista previa (solo si el contenido es del periodo elegido)
if not (os.path.exists(archivo) and os.path.exists(contenido)):
    st.info("Da clic en Generar nota.")
    st.stop()
with open(contenido, encoding="utf8") as f:
    lineas = f.read().splitlines()
if not lineas[0].endswith(f"{mes} {year}"):
    st.info("La vista previa es de otro periodo. Da clic en Generar nota.")
    st.stop()

with st.container(key="panel_nota_vista"):
    c1, c2 = st.columns([3, 2], gap="large")
    for linea in lineas[1:]:
        tipo, _, texto = linea.partition("|")
        texto = texto.replace("**", "")
        if tipo == "P":
            c1.markdown(f'<div class="parrafo-nota">{texto}</div>', unsafe_allow_html=True)
        elif tipo == "HN":
            c1.markdown(f'<div class="p-titulo" style="margin:8px 0 6px 0">{texto}</div>', unsafe_allow_html=True)
        elif tipo == "CAPT" and texto.startswith("Gráfica"):
            c2.markdown(f'<div class="p-titulo" style="text-align:center">{texto}</div>', unsafe_allow_html=True)
        elif tipo == "IMG":
            c2.image(os.path.join(dw_nota.SALIDA_DIR, texto), width="stretch")
        elif tipo == "CHART":
            # En el Word la gráfica es editable; aquí se muestra su imagen
            c2.image(os.path.join(dw_nota.SALIDA_DIR, texto + ".png"), width="stretch")
