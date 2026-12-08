"""
Cálculos del tablero. Solo pandas, sin Streamlit.

Cada función recibe datos y regresa una tabla, una serie o un número, así que
cualquier cálculo se puede revisar en un notebook sin abrir el tablero:

    import metricas as m
    import config as cfg
    comercio = m.cargar_comercio(cfg.BASE_COMERCIO)
    ms, xs = m.separar_flujos(comercio)
    m.balanza_mensual(ms, xs).tail()

Unidades:
- "valor" está en miles de millones de dólares (como en la nota).
- "val_con" y "arancel" quedan en dólares; solo se usan para la tasa (arancel / val_con).

Los cuadros y las participaciones siguen las mismas reglas que dw_nota.py,
para que el tablero y la nota digan lo mismo (revisar_metricas.py lo comprueba).
"""

import pandas as pd

import config as cfg
import formato as fmt


# =====================================================================
# 1. CARGA Y PERIODO
# =====================================================================

def cargar_comercio(ruta):
    # Base de gen_base_tablero.py, con "valor" en miles de millones
    df = pd.read_parquet(ruta)
    df["valor"] = df["valor"] / 1e9
    return df


def cargar_tmec(ruta):
    df = pd.read_parquet(ruta)
    return df


def separar_flujos(comercio_):
    # Importaciones (ms) y exportaciones (xs), como en la nota
    comercio = comercio_.copy()
    ms = comercio[comercio["flujo"] == "imp"].reset_index(drop=True)
    xs = comercio[comercio["flujo"] == "exp"].reset_index(drop=True)
    return ms, xs


def ultimo_mes(df_):
    # (año, mes) del último dato
    year = int(df_["YEAR"].max())
    month = int(df_[df_["YEAR"] == year]["MONTH"].max())
    return year, month


def hasta(df_, year, month):
    # Todo lo que hay hasta el mes de corte
    df = df_[(df_["YEAR"] < year) | ((df_["YEAR"] == year) & (df_["MONTH"] <= month))]
    return df


def agregar_fecha(df_):
    # Columna fecha (primer día del mes) a partir de YEAR y MONTH
    df = df_.copy()
    df["fecha"] = pd.to_datetime(df["YEAR"].astype(str) + "-" + df["MONTH"].astype(str).str.zfill(2) + "-01")
    return df


def solo_paises(df_):
    df = df_[df_["CTY_CODE"] != cfg.TOTAL]
    return df


def solo_total(df_):
    df = df_[df_["CTY_CODE"] == cfg.TOTAL]
    return df


def pct(actual, anterior):
    # Variación porcentual
    variacion = (actual / anterior - 1) * 100
    return variacion


def nombres_paises(ms_, xs_, year):
    # {código: nombre en español}; el nombre en inglés es el del último año
    df = pd.concat([ms_, xs_])
    df = df[(df["YEAR"] == year) & (df["CTY_CODE"] != cfg.TOTAL)]
    df = df[["CTY_CODE", "CTY_NAME"]].drop_duplicates("CTY_CODE")
    nombres = {}
    for _, r in df.iterrows():
        nombres[r["CTY_CODE"]] = fmt.nombre_pais(r["CTY_CODE"], r["CTY_NAME"])
    return nombres


# =====================================================================
# 2. BALANZA (Gráfica 1)
# =====================================================================

def total_por_mes(df_):
    # Total de EE.UU. por año y mes
    df = solo_total(df_)
    g = df.groupby(["YEAR", "MONTH"], as_index=False)["valor"].sum()
    g = agregar_fecha(g)
    return g


def serie_pais(df_, code):
    # Un país por año y mes
    df = df_[df_["CTY_CODE"] == code]
    g = df.groupby(["YEAR", "MONTH"], as_index=False)["valor"].sum()
    g = agregar_fecha(g)
    return g


def balanza_mensual(ms_, xs_):
    # Exportaciones, importaciones y déficit de EE.UU. por mes
    exp = total_por_mes(xs_).rename(columns={"valor": "exp"})
    imp = total_por_mes(ms_).rename(columns={"valor": "imp"})
    bal = exp.merge(imp, on=["YEAR", "MONTH", "fecha"])
    bal["deficit"] = bal["imp"] - bal["exp"]
    return bal


def balanza_acumulada(bal_, month):
    # Enero a mes de corte de cada año
    bal = bal_[bal_["MONTH"] <= month]
    acum = bal.groupby("YEAR")[["exp", "imp", "deficit"]].sum()
    return acum


# =====================================================================
# 3. DÉFICIT POR PAÍS (Gráfica 2 y Cuadro 1)
# =====================================================================

def deficit_paises(ms_, xs_, month):
    # Déficit acumulado (enero a mes de corte) por país y año: país en renglones, años en columnas
    m = solo_paises(ms_[ms_["MONTH"] <= month])
    x = solo_paises(xs_[xs_["MONTH"] <= month])
    m = m.groupby(["CTY_CODE", "YEAR"])["valor"].sum().rename("imp")
    x = x.groupby(["CTY_CODE", "YEAR"])["valor"].sum().rename("exp")
    d = pd.concat([m, x], axis=1).fillna(0)
    d["deficit"] = d["imp"] - d["exp"]
    tabla = d["deficit"].unstack("YEAR").fillna(0)
    return tabla


def cuadro_deficit(ms_, xs_, top_, anios, year, month, nombres):
    # Cuadro 1: total de EE.UU. y principales países, con variación anual
    # 1. Déficit total por año
    m = solo_total(ms_[ms_["MONTH"] <= month]).groupby("YEAR")["valor"].sum()
    x = solo_total(xs_[xs_["MONTH"] <= month]).groupby("YEAR")["valor"].sum()
    total = m - x

    # 2. Un renglón por país
    renglones = ["Total"]
    for code in top_.index:
        renglones.append(nombres.get(code, code))
    cuadro = pd.DataFrame(index=renglones)
    for y in anios:
        valores = [total.loc[y]]
        for code in top_.index:
            valores.append(top_.loc[code, y])
        cuadro[str(y)] = valores

    # 3. Variación
    cuadro["Var. anual"] = pct(cuadro[str(year)], cuadro[str(year - 1)])
    cuadro.index.name = "País"
    return cuadro


# =====================================================================
# 4. PARTICIPACIÓN POR PAÍS (Gráficas 3 y 4, Cuadros 3 y 6)
# =====================================================================

def ultimos_meses(year, month, n):
    # [(2026, 6), (2026, 7), (2026, 8), (2026, 9)] para n=4
    meses = []
    for k in range(n - 1, -1, -1):
        mm = month - k
        yy = year
        if mm < 1:
            mm = mm + 12
            yy = yy - 1
        meses.append((yy, mm))
    return meses


def tabla_paises(df_, year, month, top, n_meses=4):
    # Participación de los principales países por mes y en el acumulado
    df = df_[df_["YEAR"].isin([year - 1, year])]
    total = total_por_mes(df)
    paises = solo_paises(df).groupby(["CTY_CODE", "YEAR", "MONTH"])["valor"].sum().reset_index()

    # 1. Acumulado de cada país, año actual y anterior
    acum = paises[paises["MONTH"] <= month].groupby(["CTY_CODE", "YEAR"])["valor"].sum().unstack("YEAR").fillna(0)
    acum = acum.rename(columns={year - 1: "anterior", year: "actual"})
    total_acum = total[(total["YEAR"] == year) & (total["MONTH"] <= month)]["valor"].sum()

    # 2. Principales países del año actual
    acum = acum.sort_values("actual", ascending=False)
    top_codes = list(acum.index[:top])
    tabla = acum.loc[top_codes].copy()
    tabla["var"] = pct(tabla["actual"], tabla["anterior"])
    tabla["part_acum"] = tabla["actual"] / total_acum * 100

    # 3. Participación en los últimos meses
    meses = ultimos_meses(year, month, n_meses)
    for yy, mm in meses:
        tot_mes = total[(total["YEAR"] == yy) & (total["MONTH"] == mm)]["valor"].sum()
        valores = []
        for code in top_codes:
            v = paises[(paises["CTY_CODE"] == code) & (paises["YEAR"] == yy) & (paises["MONTH"] == mm)]["valor"].sum()
            valores.append(v / tot_mes * 100)
        tabla[fmt.mes_corto(yy, mm)] = valores

    return tabla, meses


def cuadro_participacion(tabla_, meses, nombres):
    # Cuadros 3 y 6: participación por mes, acumulado y resto de países
    salida = pd.DataFrame(index=[nombres.get(c, c) for c in tabla_.index] + ["Resto de países"])
    for yy, mm in meses:
        valores = list(tabla_[fmt.mes_corto(yy, mm)])
        valores.append(100 - sum(valores))
        salida[fmt.nombre_mes(mm)] = valores
    valores = list(tabla_["part_acum"])
    valores.append(100 - sum(valores))
    salida["Acumulado"] = valores
    salida.index.name = "País"
    return salida


# =====================================================================
# 5. SECTORES (Cuadros 2, 4, 5 y 7)
# =====================================================================

def tabla_sectores(df_, year, month, country_code, top):
    # Sectores más grandes de un país ("-" = total EE.UU.), acumulado de ambos años
    # 1. Filtrar país y periodo
    df = df_[(df_["CTY_CODE"] == country_code) & (df_["MONTH"] <= month)]
    df = df[df["YEAR"].isin([year - 1, year])]

    # 2. Un renglón por sector, una columna por año
    g = df.groupby(["sector", "YEAR"])["valor"].sum().unstack("YEAR")
    g = g.reindex(columns=[year - 1, year]).fillna(0)
    g = g.rename(columns={year - 1: "anterior", year: "actual"})
    totales = {"anterior": g["anterior"].sum(), "actual": g["actual"].sum()}

    # 3. Los más grandes del año actual (sin 9xx ni EXCLUIR_SECTORES)
    candidatos = g[~g.index.str.startswith("9") & ~g.index.isin(cfg.EXCLUIR_SECTORES)]
    candidatos = candidatos.sort_values("actual", ascending=False)
    grandes = candidatos.head(top).copy()
    grandes["var"] = pct(grandes["actual"], grandes["anterior"])
    grandes["part"] = grandes["actual"] / totales["actual"] * 100
    nombres = []
    for code in grandes.index:
        nombres.append(fmt.nombre_sector(code))
    grandes["nombre"] = nombres

    totales["resto_anterior"] = totales["anterior"] - grandes["anterior"].sum()
    totales["resto_actual"] = totales["actual"] - grandes["actual"].sum()
    return grandes, totales


def cuadro_sectores(grandes_, totales, year):
    # Total, sectores y resto, con año anterior, año actual, variación y participación
    filas = [["Total", totales["anterior"], totales["actual"], pct(totales["actual"], totales["anterior"]), 100.0]]
    for _, r in grandes_.iterrows():
        filas.append([r["nombre"], r["anterior"], r["actual"], r["var"], r["part"]])
    filas.append(["Resto de sectores", totales["resto_anterior"], totales["resto_actual"],
                  pct(totales["resto_actual"], totales["resto_anterior"]),
                  totales["resto_actual"] / totales["actual"] * 100])
    cuadro = pd.DataFrame(filas, columns=["Sector", str(year - 1), str(year), "Var. anual", "Participación"])
    cuadro = cuadro.set_index("Sector")
    return cuadro


def serie_sector(df_, code, sector, anios):
    # Un país y un sector por año y mes
    df = df_[(df_["CTY_CODE"] == code) & (df_["sector"] == sector) & (df_["YEAR"].isin(anios))]
    g = df.groupby(["YEAR", "MONTH"], as_index=False)["valor"].sum()
    return g


# =====================================================================
# 6. FICHA POR PAÍS
# =====================================================================

def acumulado(df_, code, year, month):
    # Enero a mes de corte de un país (o del total con "-")
    df = df_[(df_["CTY_CODE"] == code) & (df_["YEAR"] == year) & (df_["MONTH"] <= month)]
    valor = df["valor"].sum()
    return valor


def ranking_comercio(ms_, xs_, year, month):
    # Países ordenados por comercio total (exportaciones + importaciones) en el acumulado
    m = solo_paises(ms_[(ms_["YEAR"] == year) & (ms_["MONTH"] <= month)])
    x = solo_paises(xs_[(xs_["YEAR"] == year) & (xs_["MONTH"] <= month)])
    comercio = m.groupby("CTY_CODE")["valor"].sum().add(x.groupby("CTY_CODE")["valor"].sum(), fill_value=0)
    comercio = comercio.sort_values(ascending=False)
    return comercio


# =====================================================================
# 7. ARANCEL EFECTIVO (Gráficas 7 y 8; mismo cálculo que la salida 10)
# =====================================================================

def tasa_arancel(g_):
    # Arancel efectivo = arancel calculado / importaciones para consumo, en %
    g = g_.copy()
    g["arancel_efectivo"] = 0.0
    con_valor = g["val_con"] > 0
    g.loc[con_valor, "arancel_efectivo"] = g.loc[con_valor, "arancel"] / g.loc[con_valor, "val_con"] * 100
    return g


def arancel_paises(ms_):
    # Fechas en renglones, países (código, con "-" = total) en columnas
    g = ms_.groupby(["CTY_CODE", "YEAR", "MONTH"], as_index=False)[["val_con", "arancel"]].sum()
    g = tasa_arancel(g)
    g = agregar_fecha(g)
    tabla = g.pivot(index="fecha", columns="CTY_CODE", values="arancel_efectivo")
    return tabla


def principales_origenes(ms_, year, top):
    # Códigos de los países con más importaciones para consumo en el año (el total va primero)
    df = solo_paises(ms_[ms_["YEAR"] == year])
    ranking = df.groupby("CTY_CODE")["val_con"].sum().sort_values(ascending=False)
    codigos = [cfg.TOTAL] + list(ranking.index[:top])
    return codigos


def arancel_sectores(ms_, code):
    # Arancel efectivo de un país por sector: fechas en renglones, sectores en columnas
    df = ms_[ms_["CTY_CODE"] == code]
    g = df.groupby(["sector", "YEAR", "MONTH"], as_index=False)[["val_con", "arancel"]].sum()
    g = tasa_arancel(g)
    g = agregar_fecha(g)
    tabla = g.pivot(index="fecha", columns="sector", values="arancel_efectivo")

    # Arancel más alto del último mes primero
    orden = tabla.iloc[-1].sort_values(ascending=False).index
    tabla = tabla[orden]
    return tabla


# =====================================================================
# 8. T-MEC (Gráficas 5 y 6; mismo cálculo que la salida 12)
# =====================================================================

def participacion_tratado(tmec_, columnas):
    # Suma por tratado y calcula qué parte entra por T-MEC (%)
    df = tmec_.groupby(columnas + ["tratado"])["val_gen"].sum().reset_index()
    tabla = df.pivot_table(index=columnas, columns="tratado", values="val_gen", aggfunc="sum").fillna(0)
    tabla.columns.name = None
    for c in ["TMEC", "Ninguno", "Otro"]:
        if c not in tabla.columns:
            tabla[c] = 0.0
    tabla["total"] = tabla["TMEC"] + tabla["Ninguno"] + tabla["Otro"]
    tabla["part_tmec"] = tabla["TMEC"] / tabla["total"] * 100
    tabla = tabla.reset_index()
    return tabla


def tmec_mensual(tmec_):
    # Participación mensual del T-MEC en las importaciones desde México
    tabla = participacion_tratado(tmec_, ["YEAR", "MONTH"])
    tabla = agregar_fecha(tabla)
    serie = tabla.set_index("fecha")["part_tmec"]
    return serie


def tmec_por_sector(tmec_):
    # Fechas en renglones, sectores en columnas; "Total" como primera columna
    tabla = participacion_tratado(tmec_, ["YEAR", "MONTH", "sector"])
    tabla = agregar_fecha(tabla)
    por_sector = tabla.pivot(index="fecha", columns="sector", values="part_tmec")
    por_sector.insert(0, "Total", tmec_mensual(tmec_))
    return por_sector


def tmec_acumulado(tmec_, month):
    # Enero a mes de corte de cada año
    tabla = participacion_tratado(tmec_[tmec_["MONTH"] <= month], ["YEAR"])
    serie = tabla.set_index("YEAR")["part_tmec"]
    return serie


def sectores_tmec_por_tamano(tmec_, year):
    # Sectores ordenados por importaciones desde México en el año (para las listas de opciones)
    df = tmec_[tmec_["YEAR"] == year]
    orden = df.groupby("sector")["val_gen"].sum().sort_values(ascending=False)
    sectores = list(orden.index)
    return sectores


# =====================================================================
# 9. ASISTENTE: BALANZA DE UN PAÍS Y QUÉ EXPLICA UN CAMBIO
# =====================================================================

def balanza_pais(ms_, xs_, code):
    # Exportaciones, importaciones y déficit de un país por mes ("-" = total, igual que balanza_mensual)
    exp = serie_pais(xs_, code).rename(columns={"valor": "exp"})
    imp = serie_pais(ms_, code).rename(columns={"valor": "imp"})
    bal = exp.merge(imp, on=["YEAR", "MONTH", "fecha"], how="outer").fillna(0)
    bal["deficit"] = bal["imp"] - bal["exp"]
    bal = bal.sort_values(["YEAR", "MONTH"]).reset_index(drop=True)
    return bal


def flujo_deficit(ms_, xs_):
    # Una sola base con valor = importaciones - exportaciones, para desglosar el déficit
    imp = ms_.copy()
    exp = xs_.copy()
    exp["valor"] = -exp["valor"]
    df = pd.concat([imp, exp], ignore_index=True)
    df["flujo"] = "deficit"
    return df


def contribuciones(df_, year, month, por, code=cfg.TOTAL, periodo="acumulado"):
    # Qué países (por="pais") o qué sectores de un país (por="sector") explican el cambio de un flujo.
    # periodo: "acumulado" (enero-mes contra el año anterior), "anual" (mes contra el mismo mes
    # del año anterior) o "mensual" (mes contra el mes anterior)

    # 1. Periodo actual y periodo de comparación
    if periodo == "acumulado":
        act = df_[(df_["YEAR"] == year) & (df_["MONTH"] <= month)]
        ant = df_[(df_["YEAR"] == year - 1) & (df_["MONTH"] <= month)]
    elif periodo == "anual":
        act = df_[(df_["YEAR"] == year) & (df_["MONTH"] == month)]
        ant = df_[(df_["YEAR"] == year - 1) & (df_["MONTH"] == month)]
    else:
        yy, mm = ultimos_meses(year, month, 2)[0]
        act = df_[(df_["YEAR"] == year) & (df_["MONTH"] == month)]
        ant = df_[(df_["YEAR"] == yy) & (df_["MONTH"] == mm)]

    # 2. Desglose por país (sin el renglón total) o por sector de un país
    if por == "pais":
        act = solo_paises(act)
        ant = solo_paises(ant)
        columna = "CTY_CODE"
    else:
        act = act[act["CTY_CODE"] == code]
        ant = ant[ant["CTY_CODE"] == code]
        columna = "sector"

    # 3. Cambio de cada componente y su contribución (puntos porcentuales de la variación total)
    a = act.groupby(columna)["valor"].sum().rename("actual")
    b = ant.groupby(columna)["valor"].sum().rename("anterior")
    tabla = pd.concat([b, a], axis=1).fillna(0)
    total_ant = tabla["anterior"].sum()
    total_act = tabla["actual"].sum()
    tabla["cambio"] = tabla["actual"] - tabla["anterior"]
    tabla["var"] = pct(tabla["actual"], tabla["anterior"])
    tabla.loc[tabla["anterior"] == 0, "var"] = None
    tabla["contribucion"] = tabla["cambio"] / abs(total_ant) * 100

    # 4. Los que más se movieron primero (en valor absoluto)
    orden = tabla["cambio"].abs().sort_values(ascending=False).index
    tabla = tabla.loc[orden]
    totales = {"anterior": total_ant, "actual": total_act, "cambio": total_act - total_ant,
               "var": pct(total_act, total_ant)}
    return tabla, totales


def arancel_sectores_mes(ms_, code, year, month):
    # Importaciones para consumo (miles de mdd) y arancel efectivo por sector de un país en un mes
    df = ms_[(ms_["CTY_CODE"] == code) & (ms_["YEAR"] == year) & (ms_["MONTH"] == month)]
    g = df.groupby("sector", as_index=False)[["val_con", "arancel"]].sum()
    g = tasa_arancel(g)
    g["val_con"] = g["val_con"] / 1e9
    g = g.sort_values("val_con", ascending=False).reset_index(drop=True)
    return g
