"""
Genera las bases del tablero a partir de los datos crudos de Census.

Lee con tu propio dw_base.py (el de la carpeta de mes más reciente), así que
usa las mismas rutas y funciones que el reporte mensual. Deja dos archivos en
Dashboard/intermediate/:

    base_comercio.parquet   NAICS 3 por país y mes, exportaciones e importaciones
        flujo      "exp" o "imp"
        CTY_CODE, CTY_NAME, sector, YEAR, MONTH
        valor      exportaciones (ALL_VAL_MO) o importaciones generales (GEN_VAL_MO), dólares
        val_con    importaciones para consumo (CON_VAL_MO), dólares; 0 en exportaciones
        arancel    arancel calculado (CAL_DUT_MO), dólares; 0 en exportaciones

    base_tmec.parquet       importaciones desde México (HS10) por sector, mes y tratado
        YEAR, MONTH, sector, tratado ("TMEC", "Ninguno", "Otro"), val_gen (dólares)

Uso (cada mes, después de bajar los datos):
    python gen_base_tablero.py              vuelve a leer los últimos años y conserva los anteriores
    python gen_base_tablero.py --completo   vuelve a leer todo desde PRIMER_ANIO

Al final imprime revisiones y cifras para comparar con la tabla oficial de Census.
"""

import datetime
import os
import sys

import pandas as pd

import config as cfg

COLUMNAS_LLAVE = ["flujo", "CTY_CODE", "CTY_NAME", "sector", "YEAR", "MONTH"]


# =====================================================================
# 1. LECTURA (con las funciones de dw_base.py)
# =====================================================================

def agregar_anio_mes(df_):
    # YEAR y MONTH como números; si el archivo no los trae, salen de "time" ("2026-09")
    df = df_.copy()
    if "YEAR" not in df.columns or "MONTH" not in df.columns:
        df["YEAR"] = df["time"].str[:4]
        df["MONTH"] = df["time"].str[5:7]
    df["YEAR"] = df["YEAR"].astype(int)
    df["MONTH"] = df["MONTH"].astype(int)
    return df


def leer_importaciones(dw_base, years):
    # 1. Leer NAICS por país
    df = dw_base.read_imports_by_country(years)
    df = agregar_anio_mes(df)

    # 2. Solo el total y los países (sin grupos como "EUROPEAN UNION")
    df = pd.concat([dw_base.only_total(df), dw_base.only_countries(df)])

    # 3. Nombres de columnas del tablero y valores numéricos
    df = df.rename(columns={"GEN_VAL_MO": "valor", "CON_VAL_MO": "val_con", "CAL_DUT_MO": "arancel"})
    for col in ["valor", "val_con", "arancel"]:
        df[col] = df[col].astype(float)
    df["flujo"] = "imp"

    # 4. A nivel sector (NAICS 3), sin los renglones en cero
    df = df.groupby(COLUMNAS_LLAVE, as_index=False)[["valor", "val_con", "arancel"]].sum()
    df = df[(df["valor"] != 0) | (df["val_con"] != 0)]
    return df


def leer_exportaciones(dw_base, years):
    # 1. Leer NAICS por país
    df = dw_base.read_exports_by_country(years)
    df = agregar_anio_mes(df)

    # 2. Solo el total y los países
    df = pd.concat([dw_base.only_total(df), dw_base.only_countries(df)])

    # 3. Nombres de columnas del tablero (las exportaciones no traen arancel)
    df = df.rename(columns={"ALL_VAL_MO": "valor"})
    df["valor"] = df["valor"].astype(float)
    df["val_con"] = 0.0
    df["arancel"] = 0.0
    df["flujo"] = "exp"

    # 4. A nivel sector (NAICS 3), sin los renglones en cero
    df = df.groupby(COLUMNAS_LLAVE, as_index=False)[["valor", "val_con", "arancel"]].sum()
    df = df[(df["valor"] != 0) | (df["val_con"] != 0)]
    return df


def leer_tmec(dw_base, years):
    # HS10 de México, un año a la vez (es lo más lento)
    piezas = []
    for y in years:
        print(f"  T-MEC {y}...")
        df = dw_base.read_hs10_imports_country(y, cfg.MEXICO)
        df = df[df["tratado"] != "Total"]          # TMEC + Ninguno + Otro = Total
        df["val_gen"] = df["val_gen"].astype(float)
        df = df.groupby(["YEAR", "MONTH", "sector", "tratado"], as_index=False)["val_gen"].sum()
        piezas.append(df)
    df = pd.concat(piezas, ignore_index=True)
    return df


def ultimo_anio(dw_base):
    # 1. Si dw_base tiene latest_year(), se usa esa
    if hasattr(dw_base, "latest_year"):
        return dw_base.latest_year()

    # 2. Si no, el año más reciente que se pueda leer, empezando por el actual
    actual = datetime.date.today().year
    for y in range(actual, cfg.PRIMER_ANIO - 1, -1):
        try:
            df = dw_base.read_imports_by_country([y])
        except Exception:
            continue
        if len(df) > 0:
            return y
    raise FileNotFoundError("No pude leer importaciones de ningún año con dw_base.read_imports_by_country")


# =====================================================================
# 2. ARMAR LAS BASES (solo se vuelven a leer los años recientes)
# =====================================================================

def juntar_con_anterior(nueva_, ruta, primer_anio_nuevo):
    # Conserva de la base anterior los años que no se volvieron a leer
    nueva = nueva_.copy()
    if not os.path.exists(ruta):
        return nueva
    anterior = pd.read_parquet(ruta)
    anterior = anterior[anterior["YEAR"] < primer_anio_nuevo]
    base = pd.concat([anterior, nueva], ignore_index=True)
    return base


def generar(completo=False):
    # 1. dw_base.py de la carpeta del mes
    print(f"Carpeta del mes: {cfg.carpeta_mes()}")
    dw_base = cfg.modulo_del_mes("dw_base")
    ultimo = ultimo_anio(dw_base)
    print(f"Último año con datos: {ultimo}")

    # 2. Qué años se leen
    if completo or not os.path.exists(cfg.BASE_COMERCIO):
        desde = cfg.PRIMER_ANIO
    else:
        desde = ultimo - cfg.ANIOS_RECIENTES + 1
    if completo or not os.path.exists(cfg.BASE_TMEC):
        desde_tmec = cfg.PRIMER_ANIO_TMEC
    else:
        desde_tmec = max(cfg.PRIMER_ANIO_TMEC, desde)
    print(f"Comercio: se leen {desde} a {ultimo}")

    # 3. Comercio por país y sector
    imp = leer_importaciones(dw_base, range(desde, ultimo + 1))
    exp = leer_exportaciones(dw_base, range(desde, ultimo + 1))
    comercio = pd.concat([exp, imp], ignore_index=True)
    comercio = juntar_con_anterior(comercio, cfg.BASE_COMERCIO, desde)
    comercio = comercio.sort_values(["flujo", "YEAR", "MONTH", "CTY_CODE", "sector"]).reset_index(drop=True)

    # 4. T-MEC
    print(f"T-MEC: se leen {desde_tmec} a {ultimo}")
    tmec = leer_tmec(dw_base, range(desde_tmec, ultimo + 1))
    tmec = juntar_con_anterior(tmec, cfg.BASE_TMEC, desde_tmec)
    tmec = tmec.sort_values(["YEAR", "MONTH", "sector", "tratado"]).reset_index(drop=True)

    # 5. Revisar antes de guardar: si algo está mal, no se guarda
    revisar(comercio, tmec)

    # 6. Guardar
    os.makedirs(cfg.INTERMEDIATE_DIR, exist_ok=True)
    comercio.to_parquet(cfg.BASE_COMERCIO, index=False)
    tmec.to_parquet(cfg.BASE_TMEC, index=False)
    print(f"\nGuardado: {cfg.BASE_COMERCIO} ({len(comercio):,} renglones)")
    print(f"Guardado: {cfg.BASE_TMEC} ({len(tmec):,} renglones)")
    return comercio, tmec


# =====================================================================
# 3. REVISIONES
# =====================================================================

def meses_por_anio(df_):
    # {año: [meses que trae]}
    meses = {}
    for y, g in df_.groupby("YEAR"):
        meses[y] = sorted(g["MONTH"].unique())
    return meses


def revisar_meses(df_, nombre):
    # 1. Todos los años completos, salvo el último, que va de enero al último mes sin huecos
    meses = meses_por_anio(df_)
    anios = sorted(meses.keys())
    for y in anios[:-1]:
        assert meses[y] == list(range(1, 13)), f"{nombre}: a {y} le faltan meses: {meses[y]}"
    ultimo = anios[-1]
    n = len(meses[ultimo])
    assert meses[ultimo] == list(range(1, n + 1)), f"{nombre}: {ultimo} tiene huecos: {meses[ultimo]}"
    return ultimo, n


def revisar(comercio_, tmec_):
    comercio = comercio_.copy()
    tmec = tmec_.copy()
    print("\nREVISIONES")

    # 1. Meses completos y mismo corte en exportaciones, importaciones y T-MEC
    corte_exp = revisar_meses(comercio[comercio["flujo"] == "exp"], "Exportaciones")
    corte_imp = revisar_meses(comercio[comercio["flujo"] == "imp"], "Importaciones")
    corte_tmec = revisar_meses(tmec, "T-MEC")
    assert corte_exp == corte_imp, f"Exportaciones llegan a {corte_exp} e importaciones a {corte_imp}"
    if corte_tmec != corte_imp:
        print(f"  ⚠ El T-MEC llega a {corte_tmec} y el comercio a {corte_imp}")
    print(f"  1. Meses completos; último dato: {corte_imp[1]}/{corte_imp[0]}")

    # 2. El total de EE.UU. debe ser igual a la suma de los países
    total = comercio[comercio["CTY_CODE"] == cfg.TOTAL]
    paises = comercio[comercio["CTY_CODE"] != cfg.TOTAL]
    total = total.groupby(["flujo", "YEAR", "MONTH"])["valor"].sum()
    paises = paises.groupby(["flujo", "YEAR", "MONTH"])["valor"].sum()
    diferencia = ((paises / total - 1) * 100).abs()
    print(f"  2. Total vs suma de países: diferencia máxima {diferencia.max():.3f}%")
    if diferencia.max() > 0.5:
        print("     ⚠ Revisa estos meses:")
        print(diferencia[diferencia > 0.5])

    # 3. El T-MEC (HS10) debe sumar lo mismo que las importaciones desde México (NAICS)
    mex = comercio[(comercio["flujo"] == "imp") & (comercio["CTY_CODE"] == cfg.MEXICO)]
    mex = mex.groupby(["YEAR", "MONTH"])["valor"].sum()
    hs = tmec.groupby(["YEAR", "MONTH"])["val_gen"].sum()
    juntos = pd.concat([mex.rename("naics"), hs.rename("hs10")], axis=1).dropna()
    diferencia = ((juntos["hs10"] / juntos["naics"] - 1) * 100).abs()
    print(f"  3. Importaciones desde México, HS10 vs NAICS: diferencia máxima {diferencia.max():.3f}%")
    if diferencia.max() > 0.5:
        print("     ⚠ Revisa estos meses:")
        print(diferencia[diferencia > 0.5])

    # 4. Sectores sin nombre en config.SECTORES
    sin_nombre = []
    for s in sorted(comercio["sector"].unique()):
        if s not in cfg.SECTORES:
            sin_nombre.append(s)
    if len(sin_nombre) > 0:
        print(f"  ⚠ Sectores sin nombre en config.SECTORES: {sin_nombre}")

    # 5. Cifras del último mes para comparar con la tabla oficial (country.xlsx)
    y, m = corte_imp[0], corte_imp[1]
    print(f"\nCIFRAS DE {cfg.MESES[m - 1].upper()} {y} (millones de dólares, para comparar con Census)")
    for flujo, nombre in [("exp", "Exportaciones"), ("imp", "Importaciones generales")]:
        for code in [cfg.TOTAL, cfg.MEXICO]:
            df = comercio[(comercio["flujo"] == flujo) & (comercio["CTY_CODE"] == code)]
            mes = df[(df["YEAR"] == y) & (df["MONTH"] == m)]["valor"].sum() / 1e6
            acum = df[(df["YEAR"] == y) & (df["MONTH"] <= m)]["valor"].sum() / 1e6
            print(f"  {nombre:<24} {cfg.NOMBRES_PAISES[code]:<6} mes {mes:>12,.1f}   enero-{cfg.MESES[m - 1]} {acum:>14,.1f}")


if __name__ == "__main__":
    completo = "--completo" in sys.argv
    generar(completo)