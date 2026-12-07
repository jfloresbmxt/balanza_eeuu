"""
Imprime las cifras principales del tablero para revisarlas sin abrirlo.

Uso:
    python revisar_metricas.py            último mes disponible
    python revisar_metricas.py 2026 9     un mes en particular

Si en la carpeta del mes ya están las salidas 10 y 12 (intermediate/*.xlsx),
también compara el arancel efectivo y el T-MEC contra ellas: deben ser iguales.
"""

import os
import sys

import pandas as pd

import config as cfg
import formato as fmt
import metricas as m


def renglon(texto, valor, unidad=""):
    print(f"  {texto:<46} {valor:>12} {unidad}")


def comparar_con_salida(nombre, columna_salida, serie_tablero, year, month):
    # Compara una serie del tablero con la misma columna de una salida de la carpeta del mes
    ruta = os.path.join(cfg.carpeta_mes(), "intermediate", nombre)
    if not os.path.exists(ruta):
        print(f"  (no está {nombre}; se omite)")
        return
    salida = pd.read_excel(ruta, index_col=0)
    salida.index = pd.to_datetime(salida.index)
    corte = pd.Timestamp(year, month, 1)
    a = salida[columna_salida]
    a = a[a.index <= corte]
    b = serie_tablero.reindex(a.index)
    diferencia = (a - b).abs().max()
    estado = "igual" if diferencia < 1e-6 else "⚠ DIFERENTE"
    print(f"  {nombre} [{columna_salida}]: diferencia máxima {diferencia:.8f} -> {estado}")


def main(year=None, month=None):
    # 1. Datos
    comercio = m.cargar_comercio(cfg.BASE_COMERCIO)
    tmec = m.cargar_tmec(cfg.BASE_TMEC)
    ms, xs = m.separar_flujos(comercio)
    if year is None:
        year, month = m.ultimo_mes(ms)
    ms = m.hasta(ms, year, month)
    xs = m.hasta(xs, year, month)
    tmec = m.hasta(tmec, year, month)
    mes = cfg.MESES[month - 1]
    nombres = m.nombres_paises(ms, xs, year)
    print(f"\nCIFRAS DEL TABLERO: {mes} de {year} (miles de millones de dólares)\n")

    # 2. Balanza
    bal = m.balanza_mensual(ms, xs)
    act = bal[(bal["YEAR"] == year) & (bal["MONTH"] == month)].iloc[0]
    ant = bal[(bal["YEAR"] == year - 1) & (bal["MONTH"] == month)].iloc[0]
    acum = m.balanza_acumulada(bal, month)
    print("Balanza")
    for col, texto in [("exp", "Exportaciones"), ("imp", "Importaciones"), ("deficit", "Déficit")]:
        renglon(f"{texto}, {mes}", fmt.fmt(act[col]), f"(var. anual {fmt.fmt(m.pct(act[col], ant[col]))}%)")
        renglon(f"{texto}, enero-{mes}", fmt.fmt(acum.loc[year, col]),
                f"(var. anual {fmt.fmt(m.pct(acum.loc[year, col], acum.loc[year - 1, col]))}%)")

    # 3. Déficit por país
    print(f"\nDéficit enero-{mes}, principales países")
    tabla = m.deficit_paises(ms, xs, month).sort_values(year, ascending=False).head(cfg.TOP_DEFICIT)
    for code, fila in tabla.iterrows():
        renglon(nombres.get(code, code), fmt.fmt(fila[year]), f"({year - 1}: {fmt.fmt(fila[year - 1])})")

    # 4. Participación por país
    for df, texto in [(xs, "Exportaciones"), (ms, "Importaciones")]:
        print(f"\n{texto}: participación enero-{mes} (%)")
        tabla, _ = m.tabla_paises(df, year, month, cfg.TOP_PAISES)
        for code, fila in tabla.iterrows():
            renglon(nombres.get(code, code), fmt.fmt(fila["part_acum"]), f"(var. anual {fmt.fmt(fila['var'])}%)")

    # 5. Arancel efectivo y T-MEC
    aranceles = m.arancel_paises(ms)
    print(f"\nArancel efectivo, {mes} (%)")
    renglon("Total", fmt.fmt(aranceles[cfg.TOTAL].iloc[-1], 2))
    renglon("México", fmt.fmt(aranceles[cfg.MEXICO].iloc[-1], 2))
    serie_tmec = m.tmec_mensual(tmec)
    acum_tmec = m.tmec_acumulado(tmec, month)
    print("\nImportaciones desde México que entran por T-MEC (%)")
    renglon(f"{mes}", fmt.fmt(serie_tmec.iloc[-1], 2))
    for y in acum_tmec.index[-3:]:
        renglon(f"enero-{mes} {y}", fmt.fmt(acum_tmec.loc[y], 2))

    # 6. Cotejo contra las salidas 10 y 12 de la carpeta del mes
    print(f"\nCOTEJO CON LAS SALIDAS DE {cfg.carpeta_mes()}")
    comparar_con_salida("10_tarifa_efectiva_ponderado_pais.xlsx", "MEXICO", aranceles[cfg.MEXICO], year, month)
    comparar_con_salida("10_tarifa_efectiva_ponderado_pais.xlsx", "TOTAL FOR ALL COUNTRIES",
                        aranceles[cfg.TOTAL], year, month)
    comparar_con_salida("12_tmec_mensual.xlsx", "part_tmec", serie_tmec, year, month)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        main(int(sys.argv[1]), int(sys.argv[2]))
    else:
        main()
