# Shell Paraguay · Análisis competitivo de estaciones

Análisis de **208 estaciones de servicio Shell en Paraguay**: ubicación, cobertura de productos, precios, rating de Google y un **score competitivo 0–100** (precio 40 %, rating 35 %, cobertura 25 %). El repositorio incluye los datos, los scripts reproducibles, un mapa web autónomo, las medidas DAX y el informe de Power BI.

> **Importante — datos simulados:** `csv/estacion_producto.csv` es una tabla **dummy** generada de forma determinista (semilla 42). Los precios y la disponibilidad **no son reales**; sirven para demostrar el método y alimentar los gráficos. Las estaciones, coordenadas, departamentos/distritos y ratings de Google provienen de fuentes reales.

## Estructura

```text
.
├── csv/                    # fuentes, maestro completado, hecho dummy y reportes generados
├── docs/                   # documentación e informe resumen
├── modelo/                 # medidas DAX del modelo
├── scripts/                # scripts reproducibles
├── web/                    # mapa Leaflet e informe embebido
├── shell dashboard.pbix    # informe Power BI
├── README.md
└── .gitignore
```

## Informe publicado

- [Abrir el informe en Power BI](https://app.powerbi.com/groups/me/reports/604efa76-e817-4df0-9190-7faaa7ec69bd?ctid=b522a5b9-5bf3-45a2-ae83-2df26bddae4e&pbi_source=linkShare)
- `web/informe_embed.html`: página local con un iframe al informe. Requiere iniciar sesión con una cuenta con acceso.
- `shell dashboard.pbix`: informe de Power BI Desktop con el modelo y las dos páginas del tablero.

## Contenido del repositorio

| Archivo | Descripción |
|---|---|
| `csv/estaciones_shell_paraguay.csv` | Fuente cruda original (OpenStreetMap + Google Places). |
| `csv/productos_equivalencia.csv` | Catálogo curado de los 5 productos Shell. |
| `csv/estaciones_shell_paraguay_completado.csv` | Maestro de 208 estaciones con geografía real del INE. |
| `csv/estacion_producto.csv` | Hecho dummy: 1.040 filas (208 estaciones × 5 productos). |
| `scripts/generar_datos.py` | Completa el maestro con departamento, distrito, clave INE, etc. |
| `scripts/generar_dummy.py` | Genera precios y disponibilidad simulados con semilla fija. |
| `scripts/generar_reportes.py` | Calcula el score y genera los reportes de resultados. |
| `scripts/generar_mapa.py` | Genera `web/index.html` con el mapa y los datos embebidos. |
| `web/index.html` | Frontend autónomo con mapa Leaflet, filtros y datos embebidos. |
| `modelo/medidas_dax.dax` | Medidas base del modelo (precio, rating, cobertura, score). |
| `modelo/medidas_dax_graficos.dax` | Medidas para los visuales del tablero (promedios, Top N, etc.). |
| `docs/INSTRUCCIONES_GRAFICOS.md` | Especificación de los visuales del informe. |
| `docs/reporte_resumen.md` | Resumen de resultados: Top 10, productos, departamentos y zonas. |
| `csv/reporte_*.csv` | Resultados generados listos para consultar sin ejecutar scripts. |
| `web/informe_embed.html` | Página con el iframe del informe publicado. |
| `shell dashboard.pbix` | Informe de Power BI Desktop. |

## Fuentes de datos

- **Estaciones y datos de contacto:** `csv/estaciones_shell_paraguay.csv`, construido a partir de OpenStreetMap y Google Places (208 estaciones).
- **Geografía oficial:** cartografía digital 2022 del INE Paraguay, `DISTRITOS_PY_CNPV2022.geojson` (~47 MB), disponible en <https://www.ine.gov.py/microdatos/cartografia-digital-2022.php>. El archivo no se versiona; por defecto `scripts/generar_datos.py` lo busca en `C:\Users\alan-\Downloads\DISTRITOS_PY_CNPV2022.geojson`, o se le puede pasar otra ruta como segundo argumento.
- **Productos:** catálogo de 5 productos: Regular, Super, V-Power Nafta, Evolux y V-Power Diesel.
- **Precios y disponibilidad:** simulados en `csv/estacion_producto.csv` (fecha de corte ficticia: 2026-12-17).

En el maestro completado, los campos derivados de fuentes reales son, entre otros, `departamento`, `distrito_ine`, `clave_ine`, `ciudad`, `codigo`, `operador`, `horario` y `emblema`. Algunos campos operativos como `zona`, `tms_responsable` y las banderas de disponibilidad originales son agrupaciones o valores simulados, según se documenta en el encabezado de `scripts/generar_datos.py`.

## Requisitos

- Python 3.10 o superior.
- `shapely` y `numpy` para la generación de datos y el mapa:

```bash
python -m pip install shapely numpy
```

## Cómo regenerar los datos y el mapa

Ejecutar en este orden desde la raíz del proyecto:

```bash
python scripts/generar_datos.py
python scripts/generar_dummy.py
python scripts/generar_reportes.py
python scripts/generar_mapa.py
```

Si el GeoJSON del INE está en otra ruta:

```bash
python scripts/generar_datos.py csv/estaciones_shell_paraguay.csv "D:\ruta\DISTRITOS_PY_CNPV2022.geojson"
```

Salidas principales:

- `csv/estaciones_shell_paraguay_completado.csv`
- `csv/productos_equivalencia.csv`
- `csv/estacion_producto.csv`
- `csv/reporte_mejores_estaciones.csv`
- `csv/reporte_por_producto.csv`
- `csv/reporte_por_departamento.csv`
- `csv/reporte_por_zona.csv`
- `csv/reporte_por_emblema.csv`
- `docs/reporte_resumen.md`
- `web/index.html`

## Modelo y medidas de Power BI

El modelo usa las tablas `Estaciones` (208 filas), `EstacionProducto` (1.040), `productos` (5), `TopN Selección` y `Selector Medida`, más las tablas de fechas. Las medidas están documentadas en:

- `modelo/medidas_dax.dax`: medidas base y score.
- `modelo/medidas_dax_graficos.dax`: medidas de los visuales (promedios, ranking, Top N y composición).

Fórmula del score:

```text
Score Total = 0,40 × Score Precio + 0,35 × Score Rating + 0,25 × Score Cobertura
```

El precio se normaliza con min-max invertido; el rating se lleva a escala 0–100; la cobertura es productos disponibles / 5.

Los archivos `medidas_dax_tus_tablas.dax` y `medidas_dax_graficos_tus_tablas.dax` son duplicados con el nombre de tabla antiguo (`estaciones_shell_paraguay_completado`) y no se usan en el modelo actual (`Estaciones`). No se versionan.

## Visualización web

`web/index.html` es un archivo autónomo: los datos están embebidos y el mapa usa Leaflet con teselas de OpenStreetMap, por lo que necesita conexión a internet para mostrar el mapa base. Se puede abrir directamente en el navegador.

`web/informe_embed.html` inserta el informe publicado de Power BI mediante un iframe. Si la organización bloquea iframes o exige inicio de sesión, el botón **“Abrir en Power BI”** abre el informe en una pestaña nueva.

## Git

- El informe principal `shell dashboard.pbix` se versiona explícitamente (pesa ~200 KB; no requiere Git LFS).
- `modelo/obsoletos/` (backup del `.pbix` y DAX duplicados), otros `*.pbix`, `__pycache__`, `.pyc`, el GeoJSON del INE y los duplicados DAX quedan fuera del repositorio según `.gitignore`.
- Los `csv/reporte_*.csv` sí se incluyen para poder ver los resultados sin ejecutar los scripts.
