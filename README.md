# Conciliador de importaciones

Proyecto de práctica para conciliar importaciones: compara los pedimentos contra las facturas y el inventario para encontrar diferencias (faltantes, precios distintos, partes que no cuadran). Los datos son 100 % inventados.

## Requisitos

- [Podman](https://podman.io/) con `podman compose`.
- [uv](https://docs.astral.sh/uv/) para la parte de Python (instala Python 3.13 y pandas solo, sin tocar el Python de la computadora).
- Tener prendido el socket de Podman (se hace una sola vez, no lleva sudo):

```bash
systemctl --user enable --now podman.socket
```

## Levantar la base de datos

La base de datos corre en SQL Server 2022 dentro de un contenedor de Podman, así no se instala nada directo en la computadora.

1. Copia `.env.example` a `.env` y ponle tu contraseña. Debe tener mínimo 8 caracteres y al menos 3 de estos: mayúsculas, minúsculas, números y símbolos (con símbolos es más segura).

   ```bash
   cp .env.example .env
   ```

   El `.env` tiene la contraseña, por eso **nunca se sube a GitHub** 

2. Levanta el servidor:

   ```bash
   podman compose up -d
   ```

   Espera unos 30 segundos. Con `podman logs -f conciliador-sql` puedes ver cuando sale «SQL Server is now ready for client connections».

3. Crea la base de datos con el script:

   ```bash
   source .env
   podman exec -i conciliador-sql /opt/mssql-tools18/bin/sqlcmd \
     -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -W < sql/00_crear_bd.sql
   ```

   Si todo salió bien, en la lista aparece `conciliador` junto a las bases del sistema (`master`, `model`, `msdb` y `tempdb`). El script se puede correr varias veces sin problema: si la base ya existe, no la vuelve a crear.

4. Crea las tablas:

   ```bash
   podman exec -i conciliador-sql /opt/mssql-tools18/bin/sqlcmd \
     -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -W < sql/01_tablas.sql
   ```

   Igual que el paso 3, si una tabla ya existe no la vuelve a crear.

5. Carga los CSV a las tablas:

   ```bash
   podman exec -i conciliador-sql /opt/mssql-tools18/bin/sqlcmd \
     -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -W < sql/02_cargar.sql
   ```

   Al final salen los conteos: **10 pedimentos, 11 facturas y 10 de inventario**. Antes de cargar se vacía cada tabla, por eso se puede correr las veces que quieras sin que se dupliquen los datos.

   La carpeta `datos/entrada` se monta dentro del contenedor como `/datos` y en modo solo lectura (`ro`), así SQL Server puede leer los CSV pero no cambiarlos. Por eso en `02_cargar.sql` las rutas son `/datos/...` y no `./datos/entrada/...`: quien abre el archivo es SQL Server, dentro del contenedor.

6. Corre las consultas que buscan los errores:

   ```bash
   podman exec -i conciliador-sql /opt/mssql-tools18/bin/sqlcmd \
     -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -W < sql/03_consultas.sql
   ```

   Salen 4 resultados, de una fila cada uno: el faltante de ARN-2045, el precio de TOR-M8, la parte fantasma BOL-30 y la fracción de ARN-2045. Los 3 centavos de SEN-07 no salen, porque están dentro de la tolerancia.

## Tablas

| Tabla | Llave | Qué guarda |
|---|---|---|
| `pedimentos` | pedimento + número de parte | Lo que se declaró en la aduana: fracción, cantidad y valor en dólares |
| `facturas` | factura + número de parte | Lo que cobró el proveedor: cantidad y precio unitario |
| `inventario` | pedimento + número de parte | Lo que de verdad llegó al almacén |

- El dinero va en `DECIMAL` y no en `FLOAT`, porque `FLOAT` guarda los decimales aproximados y al comparar montos saldrían diferencias que no existen. El valor lleva 2 decimales y el precio unitario 4, porque hay piezas que cuestan centavos.
- Las cantidades no pueden ser negativas (`CHECK`). En inventario se acepta 0, porque puede pasar que de una parte no llegue nada.
- `pedimento` es del mismo tipo en las 3 tablas, porque así se van a unir en las consultas.

## Consultas

En `sql/03_consultas.sql` hay una consulta por cada error de [`ERRORES.md`](ERRORES.md):

| # | Busca | Cómo |
|---|---|---|
| 1 | **Faltantes**: lo declarado no coincide con lo que llegó | `JOIN` de pedimentos con inventario y `WHERE` con cantidades distintas |
| 2 | **Precio distinto**: el pedimento no coincide con la factura | `JOIN` con facturas, total = cantidad × precio unitario, y `ABS(diferencia) > 1` como tolerancia |
| 3 | **Partes fantasma**: vienen en la factura pero no en el pedimento | `LEFT JOIN` de facturas con pedimentos y `WHERE … IS NULL` |
| 4 | **Fracción inconsistente**: la misma parte con distinta fracción | `GROUP BY` por parte y `HAVING COUNT(DISTINCT fraccion) > 1` |

- Las tablas se unen siempre por pedimento **y** número de parte, porque la misma parte puede venir en varios pedimentos.
- La tolerancia de $1 en la consulta 2 es para no marcar como error las diferencias de centavos por redondeo.

## Limpieza con pandas

En la vida real los archivos casi nunca llegan limpios. Los exporta un sistema, alguien los abre en Excel y los vuelve a guardar, y en el camino cambian fechas, se meten comas y se cuelan filas repetidas. Si se comparan así, salen errores que no existen y se escapan los que sí.

`datos/sucios/facturas_sucio.csv` es el mismo archivo de facturas, pero con la mugre típica. `src/conciliador_importaciones/limpieza.py` lo deja igual al de `datos/entrada/facturas.csv`.

```bash
uv sync
uv run python src/conciliador_importaciones/limpieza.py
```

Primero salen los conteos (**13 filas al leer y 11 después**), luego la tabla limpia y el tipo de cada columna.

| Problema en el archivo sucio | Ejemplo | Cómo se arregla |
|---|---|---|
| BOM al inicio (lo mete OnlyOffice o Excel al guardar) | `\ufeffFactura` | `read_csv(..., encoding="utf-8-sig")` |
| Encabezados con espacios y mayúsculas | ` Factura `, `Numero Parte` | `str.strip()`, `str.lower()` y `str.replace(" ", "_")` |
| Fila vacía | `,,,,,,` | `dropna(how="all")` |
| Fila repetida | ESP-120 de INV-1001 dos veces | `drop_duplicates()` |
| Número de parte en minúsculas y con espacios | ` arn-2045 ` | `str.strip().str.upper()` |
| Pedimento con doble espacio | `26 24  3912 6000123` | `str.split().str.join(" ")` |
| Cantidad con coma de miles | `"4,000"` | quitar la coma y `astype(int)` |
| Precio con signo de pesos | `$25.00` | quitar el `$` y `astype(float)` |
| Fecha en MM-DD-YY | `10-30-26` | `pd.to_datetime(..., format="%m-%d-%y")` |

- Al leer, pandas deja `cantidad` y `precio_unitario_usd` como texto por la coma y el `$`. Con texto no se puede multiplicar cantidad × precio, por eso hay que convertirlos.
- La fecha siempre se convierte con `format`. Sin él pandas adivina, y `11-06-26` lo puede leer como 6 de noviembre o como 11 de junio sin avisar.
- El pedimento no se deja todo pegado: se queda con un espacio entre bloques, igual que en los otros archivos, para que haga match.

## Conciliación con pandas

`src/conciliador_importaciones/conciliacion.py` aplica las mismas 4 reglas de las consultas SQL, pero en Python, y junta todo en una sola tabla de diferencias. Lee los CSV de `datos/entrada/`, así que no necesita la base de datos prendida.

```bash
uv run python src/conciliador_importaciones/conciliacion.py
```

| Error | Parte | Detalle |
|---|---|---|
| Cantidad | ARN-2045 | declaradas 500, recibidas 480 |
| Valor | TOR-M8 | declarado $720, facturado $900 |
| No está en los dos | BOL-30 | solo en factura |
| Fracción | ARN-2045 | 8544.30.02 en un pedimento y 8544.42.99 en otro (ocupa 2 filas) |

- SEN-07 no sale, porque sus 3 centavos están dentro de la tolerancia fija de $1.
- La regla de cantidades parte del pedimento, así que todavía no detecta lo que llegó al almacén sin declararse.

## Reporte en Excel

`src/conciliador_importaciones/reporte.py` toma la tabla de diferencias y la guarda en un Excel para compartirla con quien no usa Python.

```bash
uv run python src/conciliador_importaciones/reporte.py
```

El archivo queda en `datos/salida/reporte_conciliacion.xlsx` y tiene 2 hojas:

| Hoja | Qué trae |
|---|---|
| Resumen | Cuántas partes tienen cada tipo de error y cuántas filas ocupan |
| Diferencias | Cada diferencia con su pedimento, número de parte y detalle |

- Las dos hojas llevan encabezado fijo, filtros y un color por tipo de error.
- La carpeta `datos/salida/` no se sube a GitHub, porque el reporte se puede volver a generar.

## Pruebas

```bash
uv run pytest
```

Son 20 pruebas y no necesitan la base de datos prendida:

| Archivo | Qué revisa |
|---|---|
| `tests/test_conciliacion.py` | Las 4 reglas por separado, la orilla de la tolerancia y los datos de ejemplo completos |
| `tests/test_limpieza.py` | Que las facturas sucias queden igual a las limpias |
| `tests/test_reporte.py` | Que el Excel traiga sus 2 hojas, también cuando no hay diferencias |

Si la misma parte de un pedimento viene repartida en varias facturas, primero se suman y luego se comparan contra el pedimento.

## Apagar

```bash
podman compose down
```

Los datos se quedan guardados en el volumen `datos-sql`. Si quieres borrar todo y empezar de cero, usa `podman compose down -v` (esto **borra la base**).

## Estructura

```
datos/entrada/   CSV de ejemplo (pedimentos, facturas e inventario)
datos/salida/    reporte en Excel (se genera, no se sube)
datos/sucios/    las mismas facturas, pero sucias, para practicar la limpieza
docs/            conceptos de comercio exterior y notas de SQL, pandas, conciliación, reporte y pruebas
sql/             scripts de la base de datos
src/             código de Python (limpieza, conciliación y reporte en Excel)
tests/           pruebas con pytest
compose.yaml     contenedor de SQL Server
pyproject.toml   dependencias de Python (las maneja uv)
```
