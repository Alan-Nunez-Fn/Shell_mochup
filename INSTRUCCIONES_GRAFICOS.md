# Armado de gráficos en Power BI Desktop

El servidor MCP de Power BI **solo modela** (tablas, columnas, medidas, relaciones): no puede crear páginas ni visuales. Ya dejé el modelo listo; los visuales se arman en Escritorio de Power BI con los campos indicados abajo.

Guardo recomendación: **guárdase el .pbix** antes de seguir (el MCP ya aplicó cambios al modelo).

## Modeloactual (nombres reales)

- `Estaciones` — 208 filas. Campos: `id_eess`, `nombre`, `ciudad`, `departamento`, `zona`, `emblema`, `estado`, `tms_responsable`, `latitud`, `longitud`, `clave_ine_texto` (nuevo, texto con 4 dígitos).
- `productos` — 5 filas. Campos: `id_producto_estándar`, `emblema`, `nombre_comercial`, `tipo_combustible`, `es_premium`.
- `EstacionProducto` — 1040 filas. Campos: `id_eess`, `id_producto_estándar`, `disponible`, `precio_pyg`, `fecha_precio`, `fuente`.
- `TopN Selección` (columna `N`) y `Selector Medida` (columna `Medida`).

Correcciones aplicadas vía MCP: borradas `Medida`, `Medida 2`, `Medida 3`; `Estaciones Total = DISTINCTCOUNT ( Estaciones[id_eess] )`; nueva columna calculada `clave_ine_texto`; `latitud`/`longitud` como "No resumir" y categoría Latitud/Longitud.

## 1. Mapa de burbujas (todas las estaciones)

Visual: **Mapa de burbujas**.

- Ubicación: `Estaciones[latitud]` y `Estaciones[longitud]`
- Tamaño: `[Score Total]`
- Leyenda: `Estaciones[zona]`
- Informaciones sobre la herramienta: `[Precio Regular]`, `[Rating Estación]`, `[Productos Disponibles]`

## 2. Mapa de forma por distrito (INE)

Visual: **Mapa de forma**. Primero **Configuración de mapa → Agregar mapa → Subir archivo GeoJSON** con `DISTRITOS_PY_CNPV2022.geojson`.

- Ubicación: `Estaciones[clave_ine_texto]` (coincide con la propiedad `CLAVE`, con ceros a la izquierda)
- Saturación de color: `[Score Promedio]` o `[Estaciones Total]`

## 3. Top N dinámico

Visual: **Gráfico de barras horizontal**.

- Eje Y: `Estaciones[nombre]`
- Eje X: `[Score en TopN]`
- Filtro a nivel visual: `[Está en TopN] = 1`
- Segmentación (slicer): `TopN Selección[N]`
- Ordenar por `[Score Total]` descendente

## 4. Tabla de mejores estaciones

Visual: **Tabla**.

- Columnas: `id_eess`, `nombre`, `ciudad`, `departamento`, `zona`, `emblema`, `estado`, `[Puesto]`, `[Score Total]`, `[Precio Regular]`, `[Rating Estación]`, `[Productos Disponibles]`
- Formato condicional → barras de datos sobre `[Score Total]`
- Ordenar por `[Puesto]` ascendente

## 5. Composición del score (apilado 100%)

Visual: **Barra apilada 100%**.

- Eje Y: `Estaciones[nombre]` (aplicar filtro Top 10 del punto 3)
- Eje X: `[% Componente Precio]`, `[% Componente Rating]`, `[% Componente Cobertura]`

## 6. Cobertura por producto

Visual: **Gráfico de barras**.

- Categoría: `productos[id_producto_estándar]`
- Valores: `[Cobertura Producto %]`

Y un segundo gráfico separado para precios (por escalas distintas):

- Categoría: `productos[id_producto_estándar]`
- Valores: `[Precio Mín Producto]`, `[Precio Promedio Producto]`, `[Precio Máx Producto]`

## 7. Matriz de disponibilidad por departamento

Visual: **Matriz**.

- Filas: `Estaciones[departamento]`
- Columnas: `productos[id_producto_estándar]`
- Valores: `[Estaciones con Producto]`
- Formato condicional → color de fondo sobre los valores

## 8. Ranking por departamento / zona / emblema

Visual: **Gráfico de barras horizontal** (uno por campo).

- Categoría: `Estaciones[departamento]` (o `zona`, o `emblema`)
- Valores: `[Score Promedio]`, `[Precio Promedio Estaciones]`, `[Cobertura Promedio]`
- Orden descendente por `[Score Promedio]`

## 9. Dispersión precio vs rating

Visual: **Gráfico de dispersión**.

- X: `[Precio Producto]`
- Y: `[Rating Estación]`
- Tamaño: `[Productos Disponibles]`
- Leyenda: `Estaciones[zona]`
- Detalles: `Estaciones[nombre]`
- Agregar segmentación por `productos[id_producto_estándar]`

## Distribución sugerida en 3 páginas

1. **Resumen**: KPIs (`[Estaciones Total]`, `[Mejor Estación]`, `[KPI Score Promedio]`) + mapa de burbujas + Top N.
2. **Productos**: cobertura + precios por producto + matriz de disponibilidad + aviso de datos dummy (`[Aviso Datos Dummy]`).
3. **Territorios**: mapa de forma + rankings por departamento/zona/emblema + composición del score.

## Avisos

- Los precios y la disponibilidad son **dummy**; el score es relativo a 208 estaciones Shell. Pon `[Aviso Datos Dummy]` visible en cada página.
- `[Ranking Departamento]`, `[Ranking Zona]` y `[Participación Emblema %]` están listos si quieres ordenar o filtrar por esos campos.
- Los polígonos de 5 km no se reproducen en Power BI: se quedan en `index.html`.
