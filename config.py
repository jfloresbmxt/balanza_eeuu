"""
Configuración del tablero de balanza comercial de Estados Unidos.

Aquí van las rutas, los nombres en español, los colores y los textos fijos.
Todo lo demás (gen_base_tablero.py, metricas.py, datos.py y las páginas) lee
de este archivo. Si algo cambia (una ruta, un color, cuántos países entran en
un cuadro), se cambia aquí y en ningún otro lado.

Ubicación esperada:
    Comercio exterior USA/
    └── Scripts/
        ├── Dashboard/                  <- esta carpeta
        └── Reportes mensuales/
            └── 2026/
                └── 09 - Septiembre/    dw_base.py, dw_outputs.py, dw_nota.py, nota/
"""

import glob
import importlib
import os
import sys

# =====================================================================
# 1. RUTAS
# =====================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))         # ...\Scripts\Dashboard
SCRIPTS_DIR = os.path.dirname(BASE_DIR)                         # ...\Scripts
REPORTES_DIR = os.path.join(SCRIPTS_DIR, "Reportes mensuales")  # carpetas de cada mes

# Lo que genera gen_base_tablero.py (es lo único que lee el tablero)
INTERMEDIATE_DIR = os.path.join(BASE_DIR, "intermediate")
BASE_COMERCIO = os.path.join(INTERMEDIATE_DIR, "base_comercio.parquet")
BASE_TMEC = os.path.join(INTERMEDIATE_DIR, "base_tmec.parquet")

# Carpeta del mes de donde se toman dw_base.py (para leer los datos crudos) y
# dw_nota.py (para la nota). None = la más reciente que tenga dw_base.py.
# Para fijar una, escribe la ruta completa, por ejemplo:
# CARPETA_MES = os.path.join(REPORTES_DIR, "2026", "09 - Septiembre")
CARPETA_MES = None

# =====================================================================
# 2. PERIODO
# =====================================================================

PRIMER_ANIO = 2018          # inicio de las series de comercio
PRIMER_ANIO_TMEC = 2021     # inicio de la serie del T-MEC (HS10 de México)
ANIOS_RECIENTES = 2         # gen_base_tablero.py vuelve a leer estos años cada mes (revisiones de Census)

# =====================================================================
# 3. CÓDIGOS DE CENSUS
# =====================================================================

TOTAL = "-"                 # renglón del total de EE.UU.
MEXICO = "2010"

# Clasificación del tratado (CTY_SUBCODE del HS10)
SUBCODIGOS_TMEC = ["S", "S+", "CA", "MX"]
SUBCODIGOS_NINGUNO = ["00", "01"]

# =====================================================================
# 4. CUÁNTOS PAÍSES Y SECTORES ENTRAN (los mismos que la nota)
# =====================================================================

TOP_DEFICIT = 5
TOP_PAISES = 5
TOP_PAISES_GRAFICA = 6
TOP_SECTORES = 6
TOP_SECTORES_MEX = 5
# Sectores que no entran a los cuadros de sectores. Los 9xx (no son sectores) siempre se excluyen.
EXCLUIR_SECTORES = ["211"]
# Sectores de la Gráfica 6 (T-MEC) y orden de la Gráfica 8 (arancel por sector)
SECTORES_TMEC = ["111", "331", "334"]
ORDEN_G8 = ["337", "332", "336", "333", "331"]
# Países que salen por omisión en la Gráfica 7
PAISES_G7 = ["-", "2010", "1220", "5830", "5700", "5520"]

# =====================================================================
# 5. NOMBRES EN ESPAÑOL
# =====================================================================

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul",
                "ago", "sep", "oct", "nov", "dic"]

# Por código de país del Census (si falta uno, se usa el nombre en inglés)
NOMBRES_PAISES = {
    "-": "Total", "2010": "México", "1220": "Canadá", "5700": "China",
    "5520": "Vietnam", "5830": "Taiwán", "5490": "Tailandia",
    "5800": "Corea del Sur", "4280": "Alemania", "5880": "Japón",
    "5330": "India", "5570": "Malasia", "4190": "Irlanda",
    "4210": "Países Bajos", "4120": "Reino Unido", "4419": "Suiza",
    "5590": "Singapur", "4759": "Italia", "4279": "Francia", "3510": "Brasil",
    "5600": "Indonesia", "4231": "Bélgica", "5081": "Israel",
    "6021": "Australia", "5650": "Filipinas", "5820": "Hong Kong",
    "4700": "España",
}

# Nombres cortos de sectores (NAICS a 3 dígitos), los de la nota
SECTORES = {
    "111": "Agricultura", "112": "Ganadería", "113": "Productos forestales",
    "114": "Pesca", "115": "Servicios agropecuarios", "211": "Petróleo y gas", "212": "Minería",
    "311": "Industria alimentaria", "312": "Bebidas y tabaco",
    "313": "Insumos textiles", "314": "Productos textiles",
    "315": "Prendas de vestir", "316": "Cuero y piel",
    "321": "Industria de la madera", "322": "Industria del papel",
    "323": "Impresión", "324": "Derivados del petróleo",
    "325": "Industria química", "326": "Plástico y hule",
    "327": "Minerales no metálicos", "331": "Metálicas básicas",
    "332": "Productos metálicos", "333": "Maquinaria y equipo",
    "334": "Equipo de cómputo", "335": "Accesorios eléctrico-electrónicos",
    "336": "Equipo de transporte", "337": "Muebles",
    "339": "Otras manufacturas", "910": "Desperdicios y chatarra",
    "920": "Mercancía usada", "930": "Mercancía usada", "980": "Bienes devueltos",
    "990": "Disposiciones especiales",
}

# =====================================================================
# 6. COLORES (los de la nota)
# =====================================================================

BANDA = "#691C32"
GUINDA = "#9d2449"
GUINDA_OSC = "#621132"
DORADO = "#b38e5d"
BEIGE = "#d4c19c"
VERDE = "#285c4d"
VERDE_OSC = "#13322b"
CIAN = "#00b0f0"
GRIS = "#999999"
NEGRO = "#262626"

# Para series que no tienen color asignado
COLORES = [DORADO, GUINDA, VERDE, CIAN, GUINDA_OSC, VERDE_OSC, BEIGE, GRIS, "#7a6a4f", "#a35c7a",
           "#6f8f7f", "#4d4d4d", "#c9a227", "#2f5e8a", "#d98fa5"]

# Color de cada país o sector en cada gráfica de la nota
COLORES_G2 = {"Taiwán": DORADO, "Vietnam": BEIGE, "México": VERDE, "China": GUINDA_OSC, "Tailandia": GRIS}
COLORES_G34 = {"México": DORADO, "Canadá": GUINDA, "Países Bajos": VERDE_OSC, "China": VERDE,
               "Reino Unido": CIAN, "Japón": GUINDA_OSC, "Vietnam": CIAN, "Taiwán": GUINDA_OSC,
               "Alemania": VERDE_OSC}
COLORES_G6 = {"111": GUINDA, "331": VERDE, "334": BEIGE}
COLORES_G7 = {"Total": DORADO, "México": GUINDA, "Canadá": VERDE, "Taiwán": BEIGE, "China": GUINDA_OSC,
              "Vietnam": VERDE_OSC}
COLORES_G8 = {"337": GUINDA, "332": VERDE, "336": BEIGE, "333": GUINDA_OSC, "331": VERDE_OSC}

# Colores de texto y líneas del tablero
TEXTO = "#2b2b2b"
TENUE = "#8a8580"
LINEA = "#E6E0D8"

# =====================================================================
# 7. TEXTOS FIJOS
# =====================================================================

TITULO = "Balanza comercial de bienes de Estados Unidos"
INSTITUCION = "Nafin · Bancomext · Dirección de Estudios Económicos"
FUENTE = "Fuente: Elaboración propia con datos del Census Bureau."
PIE = "Dirección de Estudios Económicos · Nafin · Bancomext · Fuente: U.S. Census Bureau"


# =====================================================================
# 8. CARPETA DEL MES (para usar dw_base.py y dw_nota.py)
# =====================================================================

def carpeta_mes():
    # 1. Si se fijó una carpeta arriba, esa
    if CARPETA_MES is not None:
        return CARPETA_MES

    # 2. Si no, la más reciente: Reportes mensuales\<año>\<NN - Mes> con dw_base.py
    #    (el nombre empieza con el número de mes, así que ordenar el texto basta)
    archivos = glob.glob(os.path.join(REPORTES_DIR, "*", "*", "dw_base.py"))
    if len(archivos) == 0:
        raise FileNotFoundError(f"No encontré ninguna carpeta de mes con dw_base.py en {REPORTES_DIR}")
    carpetas = []
    for archivo in archivos:
        carpetas.append(os.path.dirname(archivo))
    carpetas = sorted(carpetas)
    return carpetas[-1]


def modulo_del_mes(nombre):
    # Importa dw_base o dw_nota desde la carpeta del mes
    carpeta = carpeta_mes()
    if carpeta not in sys.path:
        sys.path.insert(0, carpeta)
    modulo = importlib.import_module(nombre)
    return modulo


# =====================================================================
# 9. ASISTENTE (página "Asistente")
# =====================================================================

# Proveedor: "gemini" (llave GEMINI_API_KEY) o "anthropic" (llave ANTHROPIC_API_KEY).
# Las llaves van en los secrets de Streamlit, nunca en el código.
PROVEEDOR_IA = "gemini"
MODELO_IA = "claude-sonnet-5-5"
MODELO_GEMINI = "gemini-3.5-flash"
MAX_TOKENS_GEMINI = 4000    # en Gemini incluye lo que el modelo "piensa" antes de contestar
RAZONAMIENTO_GEMINI = "low" # "minimal", "low", "medium" o "high": más alto, más lento y más tokens
MAX_TOKENS_IA = 2000        # largo máximo de cada respuesta
MAX_VUELTAS_IA = 8          # cuántas veces puede pedir herramientas por pregunta
HISTORIAL_IA = 6            # cuántos mensajes previos se le mandan (preguntas y respuestas)
