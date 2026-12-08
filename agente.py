"""
Asistente del tablero: el modelo contesta usando las funciones de metricas.py como herramientas.

Sin Streamlit, igual que metricas.py, así que se puede probar en un notebook:

    import anthropic
    import agente as ag
    import config as cfg
    import metricas as m
    comercio = m.cargar_comercio(cfg.BASE_COMERCIO)
    ms, xs = m.separar_flujos(comercio)
    tmec = m.cargar_tmec(cfg.BASE_TMEC)
    bases = ag.preparar_bases(ms, xs, tmec, 2026, 10)
    ag.ejecutar_herramienta("balanza", {"pais": "México"}, bases)        # sin modelo
    cliente = anthropic.Anthropic(api_key="...")
    texto, fuentes, uso = ag.responder(cliente, [], "¿Cómo cerró la balanza en octubre?", bases)

Cómo funciona:
1. El modelo recibe la pregunta, las instrucciones (reglas de la nota) y la lista de herramientas.
2. Si necesita cifras, pide una herramienta; aquí se corre la función de metricas.py y se le
   regresa el resultado ya redondeado, con la fuente.
3. Repite hasta que tiene todo y redacta. Cada herramienta usada queda en "fuentes".
"""

import json
import unicodedata

import pandas as pd

import config as cfg
import formato as fmt
import metricas as m

FUENTE_BASE = "base_comercio.parquet (U.S. Census Bureau, cifras originales, miles de millones de dólares)"
FUENTE_TMEC = "base_tmec.parquet (U.S. Census Bureau, importaciones generales desde México por tratado)"


# =====================================================================
# 1. BASES Y AYUDAS
# =====================================================================

def preparar_bases(ms, xs, tmec, anio, mes):
    # Todo lo que usan las herramientas: datos hasta el corte del tablero y nombres de países
    bases = {
        "ms": m.hasta(ms, anio, mes),
        "xs": m.hasta(xs, anio, mes),
        "tmec": m.hasta(tmec, anio, mes),
        "anio": anio,
        "mes": mes,
        "nombres": m.nombres_paises(ms, xs, anio),
    }
    return bases


def r(x, dec=1):
    # Redondeo de la nota; None si no hay número
    if x is None or pd.isna(x):
        return None
    numero = fmt.redondea(float(x), dec)
    return numero


def variacion(actual, anterior):
    # Variación porcentual redondeada; None si el periodo anterior es cero
    if anterior == 0:
        return None
    resultado = r(m.pct(actual, anterior))
    return resultado


def sin_acentos(texto):
    # "México" -> "mexico"
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    texto = texto.lower().strip()
    return texto


def codigo_pais(texto, nombres):
    # Nombre en español, nombre en inglés o código de Census -> código; None si no se encuentra
    # 1. Total de EE.UU.
    if texto is None or sin_acentos(texto) in ["", "-", "total", "mundo", "estados unidos", "eeuu", "ee.uu."]:
        return cfg.TOTAL

    # 2. Código exacto
    if texto in nombres:
        return texto

    # 3. Nombre igual y, si no, nombre que lo contiene
    buscado = sin_acentos(texto)
    for code, nombre in nombres.items():
        if sin_acentos(nombre) == buscado:
            return code
    for code, nombre in nombres.items():
        if buscado in sin_acentos(nombre):
            return code
    return None


def codigo_sector(texto):
    # "334" o "cómputo" -> "334"; None si no se encuentra
    texto = str(texto).strip()
    if texto[:3] in cfg.SECTORES:
        return texto[:3]
    buscado = sin_acentos(texto)
    for code, nombre in cfg.SECTORES.items():
        if buscado in sin_acentos(nombre):
            return code
    return None


def periodo_pedido(args, bases):
    # Año y mes que pide el modelo; si no dice, el corte del tablero
    anio = int(args.get("anio") or bases["anio"])
    mes = int(args.get("mes") or bases["mes"])
    if (anio, mes) > (bases["anio"], bases["mes"]):
        raise ValueError(f"No hay datos después de {cfg.MESES[bases['mes'] - 1]} {bases['anio']}.")
    return anio, mes


def texto_periodo(anio, mes):
    textos = {"mes": f"{cfg.MESES[mes - 1]} {anio}", "acumulado": f"enero-{cfg.MESES[mes - 1]} {anio}"}
    return textos


def valor_mes(tabla_, anio, mes, columna):
    df = tabla_[(tabla_["YEAR"] == anio) & (tabla_["MONTH"] == mes)]
    valor = df[columna].sum()
    return valor


def cifras(tabla_, columna, anio, mes):
    # Mes, mismo mes del año anterior, mes anterior y acumulado de una columna (exp, imp o deficit)
    # 1. Valores
    yy, mm = m.ultimos_meses(anio, mes, 2)[0]
    actual = valor_mes(tabla_, anio, mes, columna)
    anio_ant = valor_mes(tabla_, anio - 1, mes, columna)
    mes_ant = valor_mes(tabla_, yy, mm, columna)
    acum = tabla_[(tabla_["YEAR"] == anio) & (tabla_["MONTH"] <= mes)][columna].sum()
    acum_ant = tabla_[(tabla_["YEAR"] == anio - 1) & (tabla_["MONTH"] <= mes)][columna].sum()

    # 2. Redondeados, con cambio absoluto y porcentual
    resultado = {
        "mes": r(actual),
        "mismo_mes_anio_anterior": r(anio_ant),
        "cambio_anual": r(actual - anio_ant),
        "var_anual_pct": variacion(actual, anio_ant),
        "mes_anterior": r(mes_ant),
        "cambio_mensual": r(actual - mes_ant),
        "var_mensual_pct": variacion(actual, mes_ant),
        "acumulado": r(acum),
        "acumulado_anio_anterior": r(acum_ant),
        "cambio_acumulado": r(acum - acum_ant),
        "var_acumulada_pct": variacion(acum, acum_ant),
    }
    return resultado


# =====================================================================
# 2. HERRAMIENTAS (cada una llama a metricas.py y regresa cifras redondeadas con su fuente)
# =====================================================================

def herr_balanza(args, bases):
    # Exportaciones, importaciones y déficit de EE.UU. o de un país
    anio, mes = periodo_pedido(args, bases)
    code = codigo_pais(args.get("pais"), bases["nombres"])
    if code is None:
        raise ValueError(f"No encontré el país '{args.get('pais')}'.")
    ms, xs = bases["ms"], bases["xs"]

    # 1. Serie mensual del país (o del total)
    bal = m.balanza_pais(ms, xs, code)

    # 2. Cifras de cada flujo
    datos = {"pais": bases["nombres"].get(code, "Total EE.UU."), "periodo": texto_periodo(anio, mes)}
    for columna in ["exp", "imp", "deficit"]:
        datos[columna] = cifras(bal, columna, anio, mes)

    # 3. Para un país: peso en el comercio de EE.UU. y lugar como socio
    if code != cfg.TOTAL:
        part_exp = m.acumulado(xs, code, anio, mes) / m.acumulado(xs, cfg.TOTAL, anio, mes) * 100
        part_imp = m.acumulado(ms, code, anio, mes) / m.acumulado(ms, cfg.TOTAL, anio, mes) * 100
        ranking = m.ranking_comercio(ms, xs, anio, mes)
        datos["participacion_acumulada_pct"] = {"exp": r(part_exp), "imp": r(part_imp)}
        datos["lugar_como_socio_comercial"] = int(list(ranking.index).index(code)) + 1

    resultado = {"datos": datos,
                 "fuente": f"metricas.balanza_pais, acumulado y ranking_comercio · {FUENTE_BASE}"}
    return resultado


def herr_principales_paises(args, bases):
    # Principales países en exportaciones, importaciones o déficit (acumulado)
    anio, mes = periodo_pedido(args, bases)
    flujo = args.get("flujo", "imp")
    top = int(args.get("top") or cfg.TOP_PAISES)
    ms, xs, nombres = bases["ms"], bases["xs"], bases["nombres"]
    filas = []

    # 1. Déficit: el cuadro 1 de la nota
    if flujo == "deficit":
        tabla = m.deficit_paises(ms, xs, mes)
        tabla = tabla.sort_values(anio, ascending=False).head(top)
        for code, fila in tabla.iterrows():
            filas.append({"pais": nombres.get(code, code), "acumulado": r(fila[anio]),
                          "acumulado_anio_anterior": r(fila.get(anio - 1, 0)),
                          "var_anual_pct": variacion(fila[anio], fila.get(anio - 1, 0))})
        fuente = f"metricas.deficit_paises (Cuadro 1 de la nota) · {FUENTE_BASE}"

    # 2. Exportaciones o importaciones: participación (cuadros 3 y 6 de la nota)
    else:
        if flujo == "imp":
            df = ms
        else:
            df = xs
        tabla, meses = m.tabla_paises(df, anio, mes, top)
        for code, fila in tabla.iterrows():
            ultimos = {}
            for yy, mm in meses:
                ultimos[fmt.mes_corto(yy, mm)] = r(fila[fmt.mes_corto(yy, mm)])
            filas.append({"pais": nombres.get(code, code), "acumulado": r(fila["actual"]),
                          "acumulado_anio_anterior": r(fila["anterior"]), "var_anual_pct": r(fila["var"]),
                          "participacion_acumulada_pct": r(fila["part_acum"]),
                          "participacion_ultimos_meses_pct": ultimos})
        fuente = f"metricas.tabla_paises (Cuadros 3 y 6 de la nota) · {FUENTE_BASE}"

    resultado = {"datos": {"flujo": flujo, "periodo": texto_periodo(anio, mes), "paises": filas},
                 "fuente": fuente}
    return resultado


def herr_sectores(args, bases):
    # Sectores más grandes de EE.UU. o de un país (cuadros 2, 4, 5 y 7 de la nota)
    anio, mes = periodo_pedido(args, bases)
    code = codigo_pais(args.get("pais"), bases["nombres"])
    if code is None:
        raise ValueError(f"No encontré el país '{args.get('pais')}'.")
    flujo = args.get("flujo", "imp")
    top = int(args.get("top") or cfg.TOP_SECTORES)
    if flujo == "imp":
        df = bases["ms"]
    else:
        df = bases["xs"]

    # 1. Cuadro de la nota: total, sectores y resto
    grandes, totales = m.tabla_sectores(df, anio, mes, code, top)
    cuadro = m.cuadro_sectores(grandes, totales, anio)

    # 2. Un renglón por sector
    filas = []
    for nombre, fila in cuadro.iterrows():
        filas.append({"sector": nombre, "acumulado_anio_anterior": r(fila[str(anio - 1)]),
                      "acumulado": r(fila[str(anio)]), "var_anual_pct": r(fila["Var. anual"]),
                      "participacion_pct": r(fila["Participación"])})

    datos = {"pais": bases["nombres"].get(code, "Total EE.UU."), "flujo": flujo,
             "periodo": texto_periodo(anio, mes), "sectores": filas,
             "nota": "Sin petróleo y gas (211) ni códigos 9xx, como en la nota."}
    resultado = {"datos": datos, "fuente": f"metricas.tabla_sectores y cuadro_sectores · {FUENTE_BASE}"}
    return resultado


def herr_explicar_cambio(args, bases):
    # Qué países o sectores explican la variación de un flujo
    anio, mes = periodo_pedido(args, bases)
    flujo = args.get("flujo", "imp")
    por = args.get("por", "pais")
    periodo = args.get("periodo", "acumulado")
    top = int(args.get("top") or 8)
    code = codigo_pais(args.get("pais"), bases["nombres"])
    if code is None:
        raise ValueError(f"No encontré el país '{args.get('pais')}'.")

    # 1. Base del flujo (para el déficit: importaciones menos exportaciones)
    if flujo == "imp":
        df = bases["ms"]
    elif flujo == "exp":
        df = bases["xs"]
    else:
        df = m.flujo_deficit(bases["ms"], bases["xs"])

    # 2. Contribuciones
    tabla, totales = m.contribuciones(df, anio, mes, por, code, periodo)

    # 3. Los que más se movieron
    filas = []
    for clave, fila in tabla.head(top).iterrows():
        if por == "pais":
            nombre = bases["nombres"].get(clave, clave)
        else:
            nombre = fmt.nombre_sector(clave)
        filas.append({"nombre": nombre, "anterior": r(fila["anterior"]), "actual": r(fila["actual"]),
                      "cambio": r(fila["cambio"]), "var_pct": r(fila["var"]),
                      "contribucion_pp": r(fila["contribucion"], 2)})

    resto = tabla.iloc[top:]
    if por == "sector":
        nombre_pais = bases["nombres"].get(code, "Total EE.UU.")
    else:
        nombre_pais = "Total EE.UU."
    datos = {
        "flujo": flujo, "desglose": por, "comparacion": periodo, "periodo": texto_periodo(anio, mes),
        "pais": nombre_pais,
        "total": {"anterior": r(totales["anterior"]), "actual": r(totales["actual"]),
                  "cambio": r(totales["cambio"]), "var_pct": r(totales["var"])},
        "componentes": filas,
        "resto": {"cambio": r(resto["cambio"].sum()), "contribucion_pp": r(resto["contribucion"].sum(), 2)},
        "nota": "contribucion_pp = cambio del componente / total del periodo anterior * 100; "
                "las contribuciones suman la variación total.",
    }
    resultado = {"datos": datos, "fuente": f"metricas.contribuciones · {FUENTE_BASE}"}
    return resultado


def herr_arancel(args, bases):
    # Arancel efectivo de EE.UU. o de un país, y por sector si se pide
    anio, mes = periodo_pedido(args, bases)
    code = codigo_pais(args.get("pais"), bases["nombres"])
    if code is None:
        raise ValueError(f"No encontré el país '{args.get('pais')}'.")
    ms = bases["ms"]

    # 1. Serie del país: mes, mismo mes del año anterior y mes anterior
    serie = m.arancel_paises(ms[ms["CTY_CODE"] == code])[code]
    yy, mm = m.ultimos_meses(anio, mes, 2)[0]
    datos = {
        "pais": bases["nombres"].get(code, "Total EE.UU."), "periodo": texto_periodo(anio, mes),
        "arancel_efectivo_pct": r(serie.get(pd.Timestamp(anio, mes, 1))),
        "mismo_mes_anio_anterior_pct": r(serie.get(pd.Timestamp(anio - 1, mes, 1))),
        "mes_anterior_pct": r(serie.get(pd.Timestamp(yy, mm, 1))),
    }

    # 2. Por sector (los más grandes por importaciones para consumo)
    if args.get("por_sector"):
        g = m.arancel_sectores_mes(ms, code, anio, mes)
        filas = []
        for _, fila in g.head(int(args.get("top") or 10)).iterrows():
            filas.append({"sector": fmt.nombre_sector(fila["sector"]), "imp_consumo": r(fila["val_con"]),
                          "arancel_efectivo_pct": r(fila["arancel_efectivo"])})
        datos["sectores"] = filas

    datos["nota"] = "Arancel efectivo = arancel calculado / importaciones para consumo."
    resultado = {"datos": datos,
                 "fuente": f"metricas.arancel_paises y arancel_sectores_mes (Gráficas 7 y 8) · {FUENTE_BASE}"}
    return resultado


def herr_tmec(args, bases):
    # Participación del T-MEC en las importaciones desde México, total o de un sector
    anio, mes = periodo_pedido(args, bases)
    tmec = bases["tmec"]
    sector = args.get("sector")

    # 1. Serie mensual y acumulado (total o un sector)
    if sector:
        code = codigo_sector(sector)
        if code is None:
            raise ValueError(f"No encontré el sector '{sector}'.")
        tmec = tmec[tmec["sector"] == code]
        nombre = fmt.nombre_sector(code)
    else:
        nombre = "Total"
    serie = m.tmec_mensual(tmec)
    acum = m.tmec_acumulado(tmec, mes)

    # 2. Cifras
    datos = {
        "sector": nombre, "periodo": texto_periodo(anio, mes),
        "part_tmec_mes_pct": r(serie.get(pd.Timestamp(anio, mes, 1))),
        "part_tmec_mismo_mes_anio_anterior_pct": r(serie.get(pd.Timestamp(anio - 1, mes, 1))),
        "part_tmec_acumulado_pct": r(acum.get(anio)),
        "part_tmec_acumulado_anio_anterior_pct": r(acum.get(anio - 1)),
    }
    resultado = {"datos": datos,
                 "fuente": f"metricas.tmec_mensual y tmec_acumulado (Gráficas 5 y 6) · {FUENTE_TMEC}"}
    return resultado


def herr_serie(args, bases):
    # Serie mensual reciente de un flujo para EE.UU. o un país, opcionalmente de un sector
    anio, mes = periodo_pedido(args, bases)
    code = codigo_pais(args.get("pais"), bases["nombres"])
    if code is None:
        raise ValueError(f"No encontré el país '{args.get('pais')}'.")
    flujo = args.get("flujo", "imp")
    n = min(int(args.get("meses") or 13), 36)

    # 1. Base del flujo y, si se pide, solo un sector
    if flujo == "deficit":
        df = m.flujo_deficit(bases["ms"], bases["xs"])
    elif flujo == "imp":
        df = bases["ms"]
    else:
        df = bases["xs"]
    nombre_sector = "Todos"
    if args.get("sector"):
        sector = codigo_sector(args.get("sector"))
        if sector is None:
            raise ValueError(f"No encontré el sector '{args.get('sector')}'.")
        df = df[df["sector"] == sector]
        nombre_sector = fmt.nombre_sector(sector)

    # 2. Últimos n meses
    serie = m.serie_pais(m.hasta(df, anio, mes), code).tail(n)
    valores = {}
    for _, fila in serie.iterrows():
        valores[fmt.mes_corto(int(fila["YEAR"]), int(fila["MONTH"]))] = r(fila["valor"])

    datos = {"pais": bases["nombres"].get(code, "Total EE.UU."), "flujo": flujo, "sector": nombre_sector,
             "valores": valores}
    resultado = {"datos": datos, "fuente": f"metricas.serie_pais · {FUENTE_BASE}"}
    return resultado


# El nombre que ve el modelo y la función que se corre
FUNCIONES = {
    "balanza": herr_balanza,
    "principales_paises": herr_principales_paises,
    "sectores": herr_sectores,
    "explicar_cambio": herr_explicar_cambio,
    "arancel": herr_arancel,
    "tmec": herr_tmec,
    "serie_mensual": herr_serie,
}


# =====================================================================
# 3. DESCRIPCIÓN DE LAS HERRAMIENTAS (lo que lee el modelo para decidir cuál usar)
# =====================================================================

ANIO = {"type": "integer", "description": "Año. Si no se indica, el del corte del tablero."}
MES = {"type": "integer", "description": "Mes (1 a 12). Si no se indica, el del corte del tablero."}
PAIS = {"type": "string", "description": "País en español (ej. 'México', 'China') o código Census. "
                                         "Vacío o 'Total' = total de EE.UU."}
FLUJO = {"type": "string", "enum": ["exp", "imp", "deficit"],
         "description": "exp = exportaciones de EE.UU.; imp = importaciones generales; deficit = imp - exp."}
TOP = {"type": "integer", "description": "Cuántos renglones regresar."}

HERRAMIENTAS = [
    {"name": "balanza",
     "description": "Exportaciones, importaciones y déficit comercial de EE.UU. o de EE.UU. con un país: "
                    "mes, mismo mes del año anterior, mes anterior y acumulado enero-mes, con cambios y "
                    "variaciones. Para un país también su participación y su lugar como socio comercial.",
     "input_schema": {"type": "object", "properties": {"pais": PAIS, "anio": ANIO, "mes": MES}}},
    {"name": "principales_paises",
     "description": "Principales socios de EE.UU. en el acumulado enero-mes: en exportaciones o importaciones "
                    "con participación (cuadros 3 y 6 de la nota), o en déficit (cuadro 1 de la nota).",
     "input_schema": {"type": "object", "properties": {"flujo": FLUJO, "top": TOP, "anio": ANIO, "mes": MES},
                      "required": ["flujo"]}},
    {"name": "sectores",
     "description": "Sectores (NAICS a 3 dígitos) más grandes en las exportaciones o importaciones de EE.UU. "
                    "o con un país, acumulado enero-mes contra el año anterior, con participación.",
     "input_schema": {"type": "object",
                      "properties": {"pais": PAIS, "flujo": {"type": "string", "enum": ["exp", "imp"]},
                                     "top": TOP, "anio": ANIO, "mes": MES},
                      "required": ["flujo"]}},
    {"name": "explicar_cambio",
     "description": "Explica una variación: qué países (por='pais') o qué sectores de un país (por='sector') "
                    "aportan más al cambio de un flujo, con su contribución en puntos porcentuales. Úsala "
                    "siempre que pregunten por qué subió o bajó algo.",
     "input_schema": {"type": "object",
                      "properties": {"flujo": FLUJO,
                                     "por": {"type": "string", "enum": ["pais", "sector"]},
                                     "pais": PAIS,
                                     "periodo": {"type": "string", "enum": ["acumulado", "anual", "mensual"],
                                                 "description": "acumulado = enero-mes contra el año anterior; "
                                                                "anual = mes contra el mismo mes del año "
                                                                "anterior; mensual = mes contra el mes anterior."},
                                     "top": TOP, "anio": ANIO, "mes": MES},
                      "required": ["flujo", "por"]}},
    {"name": "arancel",
     "description": "Arancel efectivo (arancel calculado / importaciones para consumo, en %) de EE.UU. o de un "
                    "país, y opcionalmente por sector.",
     "input_schema": {"type": "object",
                      "properties": {"pais": PAIS, "por_sector": {"type": "boolean"}, "top": TOP,
                                     "anio": ANIO, "mes": MES}}},
    {"name": "tmec",
     "description": "Participación del T-MEC en las importaciones de EE.UU. desde México: mes y acumulado, "
                    "total o de un sector.",
     "input_schema": {"type": "object",
                      "properties": {"sector": {"type": "string", "description": "Código NAICS o nombre."},
                                     "anio": ANIO, "mes": MES}}},
    {"name": "serie_mensual",
     "description": "Serie mensual reciente (hasta 36 meses) de un flujo para EE.UU. o un país, opcionalmente "
                    "de un solo sector. Útil para ver tendencias.",
     "input_schema": {"type": "object",
                      "properties": {"flujo": FLUJO, "pais": PAIS,
                                     "sector": {"type": "string", "description": "Código NAICS o nombre."},
                                     "meses": {"type": "integer"}, "anio": ANIO, "mes": MES},
                      "required": ["flujo"]}},
]


# =====================================================================
# 4. INSTRUCCIONES (reglas de la nota mensual)
# =====================================================================

def instrucciones(bases):
    mes = cfg.MESES[bases["mes"] - 1]
    texto = f"""Eres el asistente del tablero de balanza comercial de bienes de Estados Unidos de la Dirección \
de Estudios Económicos de Nafin y Bancomext. Contestas en español con cifras del tablero.

Datos
- El corte del tablero es {mes} de {bases['anio']}. Si no te piden otro periodo, usa ese.
- Toda cifra sale de una herramienta. Nunca uses cifras de memoria ni las estimes. Si ninguna herramienta \
tiene el dato, dilo y sugiere qué sí puedes calcular.
- Las cifras ya vienen redondeadas como en la nota. No las recalcules ni las vuelvas a redondear.
- Unidades: miles de millones de dólares, cifras originales (sin desestacionalizar). Arancel y T-MEC en %.
- Déficit = importaciones menos exportaciones de EE.UU. Un déficit negativo es superávit de EE.UU.
- Para explicar por qué cambió algo usa explicar_cambio y reporta las contribuciones en puntos porcentuales.

Redacción (reglas de la nota mensual)
- Español institucional pensado en español, sin estructuras traducidas del inglés.
- Entra directo al tema; no hables del texto ni de ti mismo.
- No uses guion como signo de puntuación; usa comas.
- No uses oraciones adversativas (pero, sino, aunque, sin embargo, no obstante).
- Nunca pongas signo positivo o negativo antes de una cifra o porcentaje; el sentido se dice con palabras \
("una caída de 3.3%", "un aumento de 12.4 miles de millones de dólares").
- Cuando hables de la balanza, sigue el orden exportaciones, importaciones y balanza; para cada una da \
primero el monto y después la variación.
- Prosa breve. Usa una tabla en markdown solo si te piden comparar muchos países o sectores.

Fuentes
- Termina siempre con un renglón que empiece con "Fuente:" y diga de qué funciones de metricas.py salen \
las cifras (vienen en el campo "fuente" de cada herramienta), sin repetir funciones."""
    return texto


# =====================================================================
# 5. CONVERSACIÓN CON EL MODELO
# =====================================================================

def ejecutar_herramienta(nombre, args, bases):
    # Corre la herramienta; si falla, le regresa el error al modelo para que lo corrija o lo diga
    if nombre not in FUNCIONES:
        return {"error": f"No existe la herramienta {nombre}."}
    try:
        resultado = FUNCIONES[nombre](args, bases)
    except Exception as e:
        resultado = {"error": str(e)}
    return resultado


def texto_respuesta(respuesta):
    # Junta los bloques de texto de la respuesta del modelo
    partes = []
    for bloque in respuesta.content:
        if bloque.type == "text":
            partes.append(bloque.text)
    texto = "\n".join(partes)
    return texto


def responder(cliente, historial, pregunta, bases, modelo=cfg.MODELO_IA):
    # Regresa el texto de la respuesta, las herramientas usadas (fuentes) y los tokens gastados
    # 1. Conversación previa (solo texto) y la pregunta nueva
    mensajes = list(historial) + [{"role": "user", "content": pregunta}]
    sistema = [{"type": "text", "text": instrucciones(bases), "cache_control": {"type": "ephemeral"}}]
    fuentes = []
    uso = {"entrada": 0, "salida": 0}

    # 2. El modelo pide herramientas, aquí se corren y se le regresan, hasta que contesta
    for vuelta in range(cfg.MAX_VUELTAS_IA):
        respuesta = cliente.messages.create(model=modelo, max_tokens=cfg.MAX_TOKENS_IA, system=sistema,
                                            tools=HERRAMIENTAS, messages=mensajes)
        uso["entrada"] = uso["entrada"] + respuesta.usage.input_tokens
        uso["salida"] = uso["salida"] + respuesta.usage.output_tokens
        if respuesta.stop_reason != "tool_use":
            return texto_respuesta(respuesta), fuentes, uso

        mensajes.append({"role": "assistant", "content": respuesta.content})
        resultados = []
        for bloque in respuesta.content:
            if bloque.type == "tool_use":
                resultado = ejecutar_herramienta(bloque.name, bloque.input, bases)
                fuentes.append({"herramienta": bloque.name, "argumentos": bloque.input, "resultado": resultado})
                resultados.append({"type": "tool_result", "tool_use_id": bloque.id,
                                   "content": json.dumps(resultado, ensure_ascii=False)})
        mensajes.append({"role": "user", "content": resultados})

    # 3. Si se acabaron las vueltas sin respuesta
    texto = "No pude terminar el cálculo con las herramientas disponibles. Intenta con una pregunta más acotada."
    return texto, fuentes, uso
