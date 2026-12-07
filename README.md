# Tablero: balanza comercial de bienes de Estados Unidos

Tablero en Streamlit construido sobre la nota mensual "Balanza comercial de bienes de EU".
Tiene seis páginas y usa los mismos títulos, unidades, fuentes y colores que la nota.
Fuente de los datos: U.S. Census Bureau (NAICS por país y HS10 de México).

| Página | Qué muestra | De la nota |
|---|---|---|
| Resumen | Exportaciones, importaciones y déficit del mes y acumulados; balanza mensual; déficit por país | Gráficas 1 y 2, Cuadro 1 |
| Socios comerciales | Déficit por país; participación de países compradores y de origen | Gráficas 2 a 4, Cuadros 3 y 6 |
| Ficha por país | Comercio con un país, sus sectores, su arancel efectivo y, para México, el T-MEC | Cuadros 5 y 7 |
| Sectores | Variación, cuadro y serie mensual por sector, del total o de un país | Cuadros 2 y 4 |
| T-MEC y aranceles | Uso del T-MEC y arancel efectivo por país y por sector | Gráficas 5 a 8 |
| Nota del mes | Genera el Word con `dw_nota.py` de la carpeta del mes y muestra una vista previa | Toda la nota |

## Estructura

```
Scripts/
├── Dashboard/                      <- esta carpeta
│   ├── app.py                      banda, menú y periodo; llama a la página elegida
│   ├── paginas/
│   │   ├── resumen.py
│   │   ├── socios.py
│   │   ├── ficha.py
│   │   ├── sectores.py
│   │   ├── tmec_aranceles.py
│   │   └── nota.py
│   ├── config.py                   rutas, nombres en español, colores, cuántos países y sectores entran
│   ├── metricas.py                 cálculos con pandas, sin Streamlit (se pueden probar en un notebook)
│   ├── datos.py                    carga con caché; lo único que llaman las páginas para tener datos
│   ├── graficas.py                 gráficas de Plotly (una función por tipo de gráfica de la nota)
│   ├── componentes.py              estilos, banda, tarjetas, paneles y tablas
│   ├── formato.py                  formato de números y nombres (un solo lugar)
│   ├── gen_base_tablero.py         datos crudos -> intermediate/*.parquet, con revisiones
│   ├── revisar_metricas.py         imprime las cifras del tablero y las coteja con las salidas 10 y 12
│   ├── intermediate/               bases que genera gen_base_tablero.py (no se suben a git)
│   │   ├── base_comercio.parquet
│   │   └── base_tmec.parquet
│   ├── .streamlit/config.toml      colores y letra del tablero
│   ├── requirements.txt            versiones fijas
│   └── .gitignore
└── Reportes mensuales/
    └── 2026/09 - Septiembre/       dw_base.py, dw_outputs.py, dw_nota.py, nota/, intermediate/
```

Quién usa a quién: `paginas/` -> `datos` -> `metricas` -> `config`. Las páginas también usan
`graficas`, `componentes` y `formato`. `metricas.py` no importa Streamlit.

## De dónde salen los datos

1. `gen_base_tablero.py` busca la carpeta de mes más reciente en `Scripts\Reportes mensuales`
   (la que tenga `dw_base.py`) y lee los datos crudos con tus funciones:
   `read_imports_by_country`, `read_exports_by_country` y `read_hs10_imports_country`.
   Así usa las mismas rutas de `data\raw` que el reporte mensual. Para fijar otra carpeta,
   cambia `CARPETA_MES` en `config.py`.
2. Deja dos bases en `Dashboard\intermediate`:
   - `base_comercio.parquet`: NAICS 3 por país y mes (total y países, sin grupos), con
     exportaciones, importaciones generales, importaciones para consumo y arancel calculado.
   - `base_tmec.parquet`: importaciones desde México por sector, mes y tratado (T-MEC, ninguno, otro).
3. `metricas.py` calcula todo a partir de esas dos bases, incluidos el arancel efectivo
   (arancel / importaciones para consumo) y el uso del T-MEC. El tablero ya no depende de los
   Excel 10 y 12 de la carpeta del mes; `revisar_metricas.py` comprueba que den lo mismo.
4. La página "Nota del mes" llama a `dw_nota.py` de la carpeta del mes con los datos del tablero.
   La nota sigue leyendo las salidas 10 y 12 de esa carpeta, así que primero se corre el reporte
   mensual. El Word queda en `<carpeta del mes>\intermediate\nota`.

## Instalación (una vez)

```bash
cd "Comercio exterior USA\Scripts\Dashboard"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Uso cada mes

1. Bajar los datos y correr el reporte mensual en la carpeta del mes, como siempre.
2. Actualizar las bases del tablero:
   ```bash
   python gen_base_tablero.py
   ```
   Vuelve a leer los dos últimos años (Census revisa cifras) y conserva los anteriores.
   Con `--completo` vuelve a leer todo desde 2018. Si alguna revisión falla, no guarda nada.
3. Revisar cifras (opcional):
   ```bash
   python revisar_metricas.py
   ```
   Compara las cifras del final con la tabla oficial de Census (country.xlsx). El cotejo con las
   salidas 10 y 12 debe decir "igual".
4. Abrir el tablero:
   ```bash
   streamlit run app.py
   ```
   Cuando cambia una base, la caché se renueva sola (`datos.py` usa la fecha de modificación).

## Revisiones de gen_base_tablero.py

1. Meses completos en todos los años, sin huecos en el último, y el mismo corte en
   exportaciones e importaciones.
2. Total de EE.UU. igual a la suma de los países, mes por mes.
3. Importaciones desde México: el HS10 por tratado suma lo mismo que el NAICS.
4. Sectores sin nombre en `config.SECTORES`.
5. Cifras del último mes (millones de dólares) para cotejar con Census.

## Convenciones

- Cifras originales (s.o.), en miles de millones de dólares (mil mdd).
- Comparaciones anuales: el mes contra el mismo mes del año anterior, y enero al mes de corte
  contra el mismo periodo del año anterior.
- Importaciones: valor general (`GEN_VAL_MO`); arancel efectivo: contra importaciones para consumo.
- En los cuadros de sectores no entran los 9xx ni `EXCLUIR_SECTORES` (petróleo y gas), igual que la nota.
- Redondeo hacia arriba en 0.05 (`formato.redondea`), el mismo de la nota.
