"""
Formato de números, fechas y nombres.

Todas las páginas usan estas funciones, para que una cifra se vea igual en
cualquier parte del tablero y en la nota (mismo redondeo).
"""

from decimal import Decimal, ROUND_HALF_UP

import config as cfg


def redondea(x, dec=1):
    # Redondeo "de toda la vida" (0.05 -> 0.1), no el de Python (al par)
    if dec == 0:
        patron = "1"
    else:
        patron = "0." + "0" * (dec - 1) + "1"
    numero = float(Decimal(str(x)).quantize(Decimal(patron), rounding=ROUND_HALF_UP))
    return numero


def fmt(x, dec=1):
    # 1234.567 -> "1,234.6"
    texto = f"{redondea(x, dec):,.{dec}f}"
    return texto


def mes_corto(year, month, sept=False):
    # (2026, 9) -> "sep-26"; con sept=True -> "sept-26", como en las gráficas de la nota
    mes = cfg.MESES_CORTOS[month - 1]
    if sept and month == 9:
        mes = "sept"
    texto = f"{mes}-{str(year)[2:]}"
    return texto


def etiquetas(fechas):
    # Lista de fechas -> ["jul-26", "ago-26", "sept-26"] (eje x de las gráficas)
    textos = []
    for f in fechas:
        textos.append(mes_corto(f.year, f.month, sept=True))
    return textos


def nombre_mes(month):
    # 9 -> "Septiembre"
    texto = cfg.MESES[month - 1].capitalize()
    return texto


def nombre_pais(code, nombre_ingles=""):
    # "2010" -> "México"; si no está en config, el nombre en inglés con mayúscula inicial
    if code in cfg.NOMBRES_PAISES:
        return cfg.NOMBRES_PAISES[code]
    texto = str(nombre_ingles).title()
    return texto


def nombre_sector(code):
    # "334" -> "Equipo de cómputo"
    code = str(code)[:3]
    if code in cfg.SECTORES:
        return cfg.SECTORES[code]
    return code
