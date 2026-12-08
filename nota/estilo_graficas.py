"""Gráficas con el estilo de las notas Bancomext-Nafin.

Paleta institucional, leyenda arriba, etiquetas de valor y sin cuadrícula.
El título, las unidades y la fuente NO van dentro de la imagen: van en el Word
(líneas CAPT, CAPU y CAP del archivo de contenido).

Ejemplo:
    from estilo_graficas import barras, lineas, barras_agrupadas
    barras(['México', 'Canadá'], [20.1, 26.9], 'grafica1.png', resaltar='México')
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib import font_manager

_disponibles = {f.name for f in font_manager.fontManager.ttflist}
FUENTE = next((f for f in ('Noto Sans', 'Noto Sans CJK JP', 'Arial', 'DejaVu Sans') if f in _disponibles), 'DejaVu Sans')

GUINDA, DORADO, VERDE, BEIGE, GRIS, TEXTO = '#982449', '#b08f5c', '#285d4d', '#d1c29b', '#8c8c8c', '#262626'
SERIES = [GUINDA, DORADO, VERDE, GRIS]          # orden fijo para líneas
ANCHO, ALTO = 3.35, 2.2                         # pulgadas: una columna de la nota

plt.rcParams.update({'font.family': FUENTE, 'font.size': 7,
                     'text.color': TEXTO, 'axes.edgecolor': '#bfbfbf', 'axes.labelcolor': TEXTO,
                     'xtick.color': TEXTO, 'ytick.color': TEXTO, 'axes.spines.top': False,
                     'axes.spines.right': False, 'legend.frameon': False})


def _miles(ax):
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:,.0f}'))


def _leyenda_arriba(ax, ncol):
    ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=ncol, fontsize=6.5,
              handlelength=1.2, columnspacing=1.0)


def barras(etiquetas, valores, salida, resaltar=None, decimales=1, ymax=None):
    """Columnas de una sola serie; la categoría `resaltar` va en guinda y el resto en beige."""
    fig, ax = plt.subplots(figsize=(ANCHO, ALTO), dpi=300)
    x = range(len(valores))
    ax.bar(x, valores, color=[GUINDA if e == resaltar else BEIGE for e in etiquetas], width=0.62)
    tope = ymax or max(valores) * 1.15
    for k, v in zip(x, valores):
        ax.text(k, v + tope * 0.02, f'{v:,.{decimales}f}', ha='center', fontsize=6.5,
                fontweight='bold' if etiquetas[k] == resaltar else 'normal')
    ax.set_xticks(list(x)); ax.set_xticklabels([e.replace(' ', '\n', 1) if len(e) > 9 else e for e in etiquetas], fontsize=6)
    ax.set_ylim(0, tope); ax.tick_params(axis='x', length=0)
    fig.tight_layout(); fig.savefig(salida); plt.close(fig)


def lineas(fechas, series, salida, marca=None, ymax=None, cada=2):
    """Líneas; `series` = [(nombre, valores), ...] en el orden de SERIES. Etiqueta el último valor de cada línea.
    `marca` = (índice, texto) para una línea vertical punteada, por ejemplo un cambio de política."""
    fig, ax = plt.subplots(figsize=(ANCHO, ALTO + 0.25), dpi=300)
    x = list(range(len(fechas)))
    finales = []
    for (nombre, valores), color in zip(series, SERIES):
        ax.plot(x, valores, color=color, lw=1.6, label=nombre)
        finales.append([valores[-1], valores[-1]])
    tope = ymax or max(max(v) for _, v in series) * 1.1
    orden = sorted(range(len(finales)), key=lambda k: finales[k][0])
    for a, b in zip(orden, orden[1:]):                    # separa etiquetas encimadas
        if finales[b][1] - finales[a][1] < tope * 0.045:
            finales[b][1] = finales[a][1] + tope * 0.045
    for valor, pos in finales:
        ax.text(x[-1] + 0.4, pos, f'{valor:,.0f}', va='center', fontsize=6)
    if marca:
        ax.axvline(marca[0] - 0.5, color=GRIS, lw=0.7, ls=(0, (3, 2)))
        ax.text(marca[0] - 0.3, tope * 0.97, marca[1], fontsize=5.5, color=GRIS, va='top')
    ax.set_xticks(x[::cada]); ax.set_xticklabels(fechas[::cada], rotation=90, fontsize=5.5)
    ax.set_xlim(-0.5, len(x) + 1.2); ax.set_ylim(0, tope); _miles(ax)
    _leyenda_arriba(ax, 2)
    fig.tight_layout(); fig.savefig(salida); plt.close(fig)


def barras_agrupadas(categorias, serie1, serie2, salida, nombres=('Serie 1', 'Serie 2'), ymax=None):
    """Dos series lado a lado (beige y guinda), con etiqueta de valor en cada barra."""
    fig, ax = plt.subplots(figsize=(ANCHO, ALTO), dpi=300)
    xs = list(range(len(categorias))); w = 0.36
    ax.bar([k - w / 2 - 0.01 for k in xs], serie1, width=w, color=BEIGE, label=nombres[0])
    ax.bar([k + w / 2 + 0.01 for k in xs], serie2, width=w, color=GUINDA, label=nombres[1])
    tope = ymax or max(max(serie1), max(serie2)) * 1.12
    for k in xs:
        ax.text(k - w / 2, serie1[k] + tope * 0.015, f'{serie1[k]:,.0f}', ha='center', fontsize=5.8)
        ax.text(k + w / 2, serie2[k] + tope * 0.015, f'{serie2[k]:,.0f}', ha='center', fontsize=5.8)
    ax.set_xticks(xs); ax.set_xticklabels(categorias, fontsize=6); ax.tick_params(axis='x', length=0)
    ax.set_ylim(0, tope); _miles(ax)
    _leyenda_arriba(ax, 1)
    fig.tight_layout(); fig.savefig(salida); plt.close(fig)
