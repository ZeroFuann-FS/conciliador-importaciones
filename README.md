# Conciliador de importaciones

Compara los papeles de una importación contra lo que de verdad llegó al almacén, y avisa qué no cuadra.

**Hecho con** Python, pandas, SQL Server, n8n, Podman y pytest. Preparado también para S3 y Lambda de AWS.

[El problema](#el-problema) · [Por qué lo hice](#por-qué-lo-hice) · [Cómo funciona](#cómo-funciona) · [Pruébalo](#pruébalo-rápido) · [Las partes](#las-partes-del-proyecto) · [Qué está probado](#qué-está-probado-y-qué-no)

## El problema

Cuando una empresa importa piezas, la misma compra queda anotada en tres lugares:

| Documento | Qué dice | Archivo |
|---|---|---|
| **Pedimento** | Lo que se declaró en la aduana | `pedimentos.csv` |
| **Factura** | Lo que cobró el proveedor | `facturas.csv` |
| **Inventario** | Lo que llegó al almacén | `inventario.csv` |

Los tres deberían decir lo mismo, pero no siempre pasa. Este es un caso de los datos del proyecto:

![La parte ARN-2045 dice 500 piezas en la factura y en el pedimento, pero 480 en el inventario: faltan 20](docs/img/problema.png)

Con 10 renglones eso se encuentra a mano. Con miles ya no, y un error así puede acabar en una multa o en pagar piezas que nunca llegaron.

## Por qué lo hice

Quería aprender SQL Server, pandas y n8n resolviendo un problema completo, y no con ejercicios sueltos. Elegí las importaciones porque el problema es real y se entiende rápido: tres papeles que deberían decir lo mismo, y un error que cuesta dinero si nadie lo ve.

## Qué encuentra

| Error | Ejemplo de los datos |
|---|---|
| **Cantidad**: no llegó lo que se declaró | ARN-2045: 500 declaradas y 480 recibidas |
| **Valor**: la factura cobra otra cosa | TOR-M8: $720 declarados y $900 facturados |
| **No está en los dos**: la parte aparece en un solo documento | BOL-30: viene en la factura, pero no en el pedimento |
| **Fracción**: la misma parte se declaró con dos códigos de aduana distintos | ARN-2045: 8544.30.02 y 8544.42.99 |

Las diferencias de hasta $1 no se marcan, porque casi siempre son centavos de redondeo.

Así queda el reporte en Excel:

![Reporte en Excel con las 5 diferencias: error, pedimento, número de parte y detalle](docs/img/reporte.png)

Puede correr solo con n8n, y también está preparado para la nube de AWS. Tiene un paso opcional para que Claude explique las diferencias en español.

> Es un proyecto de práctica y los datos son 100 % inventados.

## Cómo funciona

El trabajo siempre es el mismo: leer los 3 archivos, compararlos con 4 reglas y dejar un Excel. Lo que cambia es **quién lo arranca**, y hay dos formas:

| | n8n | S3 y Lambda |
|---|---|---|
| **Cuándo corre** | Con un horario o un clic | Cuando llegan los archivos |
| **Dónde** | En tu computadora, que debe estar prendida | En la nube de AWS |
| **Además** | Arma un resumen según el resultado | Solo deja el Excel |
| **Estado** | Funcionando | Probado en un AWS simulado |

Son dos caminos separados: n8n no necesita a Lambda, ni Lambda a n8n.

![Diagrama completo: n8n o S3 con Lambda arrancan las mismas 4 reglas, que dejan un Excel. Limpieza y SQL Server se corren aparte](docs/img/diagrama.png)

### Camino 1: n8n

```mermaid
flowchart LR
    A["Horario o clic<br>(n8n)"] -->|pide conciliar| B["API<br>(Python)"]
    C[("3 archivos CSV")] --> B
    B --> D["Compara con<br>4 reglas"]
    D --> E["Reporte<br>en Excel"]
    D -->|regresa las diferencias| F{"¿Hay<br>diferencias?<br>(n8n)"}
    D -.->|opcional| I["Claude explica<br>las diferencias"]
    I -.-> F
    F -->|sí| G["Arma un resumen"]
    F -->|no| H["Avisa que<br>todo cuadra"]
```

1. **n8n lo arranca**, con un horario o con un clic. No sabe nada de aduanas, solo le pide a la API que concilie.
2. **Python lee los 3 archivos** y los une por pedimento y número de parte, para comparar siempre la misma pieza.
3. **Aplica las 4 reglas**, una por cada tipo de error.
4. **Guarda el Excel** y le regresa las diferencias a n8n.
5. **n8n decide**: si hay diferencias arma un resumen, y si no, avisa que todo cuadra.

Cada herramienta hace solo su parte: n8n decide **cuándo** corre y Python decide **qué** está mal. Por eso las reglas se pueden probar y cambiar sin tocar el flujo.

### Camino 2: S3 y Lambda

```mermaid
flowchart LR
    A["Subes un CSV"] --> B[("S3<br>entrada/")]
    B -->|avisa| C{"¿Ya están<br>los 3?<br>(Lambda)"}
    C -->|no| D["Espera al<br>siguiente"]
    C -->|sí| E["Compara con<br>las mismas 4 reglas"]
    E --> F[("S3<br>salida/<br>Excel")]
```

1. **S3 guarda los archivos** y avisa cada vez que llega uno.
2. **Lambda corre el código** con cada aviso. Si falta algún archivo, termina y espera el siguiente aviso.
3. **Cuando ya están los 3**, concilia y deja el Excel en otra carpeta.

### Lo que se corre aparte

Hay dos partes que no son de ninguno de los dos caminos:

- **SQL Server**: las mismas 4 reglas, pero escritas como consultas.
- **Limpieza**: arregla una factura con los problemas típicos de un archivo real, como fechas cambiadas o filas repetidas.

## Pruébalo rápido

### Solo el reporte

Es lo más corto. Únicamente necesitas [uv](https://docs.astral.sh/uv/), que instala Python y las librerías sin tocar el Python de tu computadora.

```bash
git clone https://github.com/ZeroFuann-FS/conciliador-importaciones.git
cd conciliador-importaciones
uv run python src/conciliador_importaciones/reporte.py
```

Debe salir esto:

```
Revisé 10 renglones de pedimento
Reporte guardado en datos/salida/reporte_conciliacion.xlsx
```

Abre ese Excel y ahí están las diferencias.

### Con n8n

Para ver el flujo completo necesitas [Podman](https://podman.io/) con `podman compose`. La primera vez tarda, porque descarga n8n.

1. Prende el socket de Podman (se hace una sola vez, sin `sudo`):

   ```bash
   systemctl --user enable --now podman.socket
   ```

2. Levanta la API y n8n:

   ```bash
   podman compose up -d --build --no-deps api n8n
   ```

   Si avisa que falta `MSSQL_SA_PASSWORD`, no pasa nada: esa contraseña es de la base de datos y aquí no se usa.

3. Mete el flujo a n8n:

   ```bash
   podman exec conciliador-n8n n8n import:workflow --input=/flujos/conciliacion-diaria.json
   ```

   Si marca error, n8n todavía está arrancando. Espera unos segundos y repítelo.

4. Abre <http://localhost:5678>, crea tu usuario (se queda en tu computadora), entra a «Conciliación diaria» y ejecuta **Probar a mano**.

El resultado sale en el nodo **Armar resumen**: 5 diferencias en 10 renglones.

## Las partes del proyecto

| Parte | Qué hace | Dónde está |
|---|---|---|
| [Limpieza](#1-limpieza-con-pandas) | Arregla un archivo que llega mal | `limpieza.py` |
| [SQL Server](#2-consultas-en-sql-server) | Busca los errores con consultas | `sql/` |
| [Conciliación](#3-conciliación-con-pandas) | Busca los mismos errores con Python | `conciliacion.py` |
| [Reporte](#4-reporte-en-excel) | Pone las diferencias en un Excel | `reporte.py` |
| [n8n](#5-automatización-con-n8n) | Lo corre solo | `api.py` y `n8n/` |
| [Resumen con Claude](#6-resumen-con-claude) | Explica las diferencias en español | `resumen.py` |
| [S3 y Lambda](#7-s3-y-lambda) | Concilia cuando llegan los archivos | `nube.py` |
| [Pruebas](#8-pruebas) | Revisa que las reglas sigan bien | `tests/` |

Los archivos de Python están en `src/conciliador_importaciones/`.

### 1. Limpieza con pandas

**Qué hace:** toma una factura mal hecha (`datos/sucios/facturas_sucio.csv`) y la deja igual a la buena.

**Por qué está:** en la vida real los archivos casi nunca llegan limpios. Alguien los abre en Excel, los vuelve a guardar, y cambian fechas o se repiten filas. Si se comparan así, salen errores que no existen y se escapan los que sí.

```bash
uv run python src/conciliador_importaciones/limpieza.py
```

Entran **13 filas y salen 11**: una estaba vacía y otra repetida.

<details>
<summary><b>Qué problemas arregla y cómo</b></summary>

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

</details>

### 2. Consultas en SQL Server

**Qué hace:** guarda los 3 archivos en tablas y busca los errores con 4 consultas, una por cada tipo.

**Por qué está:** en muchas empresas los datos ya viven en una base de datos, y ahí mismo se pueden comparar sin sacarlos. Corre en un contenedor, así no se instala nada en la computadora.

<details>
<summary><b>Cómo levantarla, paso a paso</b></summary>

Necesita Podman, con el socket prendido (paso 1 de [Con n8n](#con-n8n)).

1. Copia `.env.example` a `.env` y ponle tu contraseña. Debe tener mínimo 8 caracteres y al menos 3 de estos: mayúsculas, minúsculas, números y símbolos (con símbolos es más segura).

   ```bash
   cp .env.example .env
   ```

   El `.env` tiene la contraseña, por eso **nunca se sube a GitHub**.

2. Levanta el servidor:

   ```bash
   podman compose up -d sql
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

</details>

<details>
<summary><b>Qué guarda cada tabla</b></summary>

| Tabla | Llave | Qué guarda |
|---|---|---|
| `pedimentos` | pedimento + número de parte | Lo que se declaró en la aduana: fracción, cantidad y valor en dólares |
| `facturas` | factura + número de parte | Lo que cobró el proveedor: cantidad y precio unitario |
| `inventario` | pedimento + número de parte | Lo que de verdad llegó al almacén |

- El dinero va en `DECIMAL` y no en `FLOAT`, porque `FLOAT` guarda los decimales aproximados y al comparar montos saldrían diferencias que no existen. El valor lleva 2 decimales y el precio unitario 4, porque hay piezas que cuestan centavos.
- Las cantidades no pueden ser negativas (`CHECK`). En inventario se acepta 0, porque puede pasar que de una parte no llegue nada.
- `pedimento` es del mismo tipo en las 3 tablas, porque así se van a unir en las consultas.

</details>

<details>
<summary><b>Cómo busca cada error</b></summary>

En `sql/03_consultas.sql` hay una consulta por cada error de [`ERRORES.md`](ERRORES.md):

| # | Busca | Cómo |
|---|---|---|
| 1 | **Faltantes**: lo declarado no coincide con lo que llegó | `JOIN` de pedimentos con inventario y `WHERE` con cantidades distintas |
| 2 | **Precio distinto**: el pedimento no coincide con la factura | `JOIN` con facturas, total = cantidad × precio unitario, y `ABS(diferencia) > 1` como tolerancia |
| 3 | **Partes fantasma**: vienen en la factura pero no en el pedimento | `LEFT JOIN` de facturas con pedimentos y `WHERE … IS NULL` |
| 4 | **Fracción inconsistente**: la misma parte con distinta fracción | `GROUP BY` por parte y `HAVING COUNT(DISTINCT fraccion) > 1` |

- Las tablas se unen siempre por pedimento **y** número de parte, porque la misma parte puede venir en varios pedimentos.
- La tolerancia de $1 en la consulta 2 es para no marcar como error las diferencias de centavos por redondeo.

</details>

### 3. Conciliación con pandas

**Qué hace:** aplica las mismas 4 reglas, pero en Python, y junta todo en una sola tabla.

**Por qué está:** no necesita la base de datos prendida, y el resultado se puede mandar directo al Excel o a n8n. Con estos datos las dos formas encuentran los mismos errores, así que una sirve para comprobar la otra.

```bash
uv run python src/conciliador_importaciones/conciliacion.py
```

- Cubre tres casos que las consultas de SQL todavía no:
  - una parte repartida en varias facturas (primero se suman),
  - una que está en el pedimento, pero no en la factura,
  - una que ni siquiera aparece en el inventario.
- Encuentra 4 errores, pero son 5 filas, porque el de la fracción ocupa una por cada pedimento.
- **Lo que le falta:** todavía no detecta lo que llegó al almacén sin declararse, porque la regla de cantidades parte del pedimento.

### 4. Reporte en Excel

**Qué hace:** guarda las diferencias en `datos/salida/reporte_conciliacion.xlsx`, con dos hojas:

| Hoja | Qué trae |
|---|---|
| Resumen | Cuántas partes tienen cada tipo de error |
| Diferencias | Cada diferencia con su pedimento, número de parte y detalle |

**Por qué está:** quien revisa las importaciones casi nunca usa Python, pero sí Excel. Por eso lleva filtros, encabezado fijo y un color por tipo de error.

```bash
uv run python src/conciliador_importaciones/reporte.py
```

El reporte no se sube a GitHub, porque se vuelve a generar cada vez.

### 5. Automatización con n8n

**Qué hace:** corre la conciliación con un horario o con un clic, y según el resultado arma un resumen o avisa que todo cuadra.

**Por qué está:** para que nadie tenga que acordarse de escribir el comando.

n8n vive en su propio contenedor y no puede ejecutar el Python del proyecto. Por eso le pide el trabajo a una API chiquita (`api.py`):

| Dirección | Para qué |
|---|---|
| `GET /salud` | Pregunta si la API está viva |
| `POST /conciliar` | Concilia, guarda el Excel y regresa las diferencias |

- La API no se puede abrir desde fuera, solo la ve n8n.
- Si falla, n8n lo intenta hasta 3 veces.
- El horario es de lunes a viernes a las 8:00 y **viene apagado**. Para prenderlo hay que publicar el flujo en n8n, y la computadora debe estar encendida a esa hora.

Los pasos para levantarlo están en [Con n8n](#con-n8n).

### 6. Resumen con Claude

**Qué hace:** toma las diferencias que ya encontraron las reglas y las explica en unas frases, con qué documento revisar en cada caso.

**Por qué está:** una tabla dice qué no cuadra, pero quien la recibe tiene que interpretarla.

Claude **no busca errores ni decide**, eso lo hacen las reglas. Antes de usar su respuesta, el código revisa que hable de todas las partes con diferencias y de ninguna otra. Si no, la descarta. El texto de todos modos puede equivocarse, por eso la lista original siempre va abajo.

> **Es opcional y aquí está apagado.** La API de Claude se paga por uso y este es un proyecto de práctica, así que no la contraté. El código está completo y probado con respuestas simuladas, pero todavía no lo he corrido con la API real.

Sin clave nunca se llama a Claude y no se cobra nada: la conciliación, el Excel y n8n funcionan igual. Si Claude falla, también.

Si tú sí quieres prenderlo, necesitas una clave de la [API de Claude](https://platform.claude.com/):

1. Copia `.env.example` a `.env`, si no lo has hecho, y pon la clave en `ANTHROPIC_API_KEY`.
2. Pruébalo solo:

   ```bash
   uv run --env-file .env python src/conciliador_importaciones/resumen.py
   ```

3. Para verlo en n8n, vuelve a levantar la API con `podman compose up -d --build --no-deps api n8n` e importa otra vez el flujo (paso 3 de [Con n8n](#con-n8n)).

Con la clave puesta, las diferencias se mandan a Anthropic. Aquí los datos son inventados; con datos reales hace falta permiso de la empresa.

### 7. S3 y Lambda

**Qué hace:** cuando los 3 archivos ya están en una carpeta de S3 (los archivos en la nube de AWS), una función de Lambda los concilia y deja ahí el Excel.

**Por qué está:** con n8n la computadora debe estar prendida. Así bastaría con subir los archivos.

```bash
uv run python src/conciliador_importaciones/probar_nube.py
```

Los sube uno por uno: con los dos primeros la función contesta «esperando», y con el tercero concilia y encuentra las 5 diferencias. El Excel queda en `datos/salida/reporte_nube.xlsx`.

> **Corre en un AWS simulado** ([moto](https://docs.getmoto.org/)), sin cuenta, sin internet y sin costo. Todavía no lo he corrido en AWS real. Lo que faltaría está en [`docs/notas-nube.md`](docs/notas-nube.md).

### 8. Pruebas

**Qué hace:** corre el código con datos de los que ya se sabe la respuesta y revisa que salga esa.

**Por qué está:** si después un cambio rompe una regla, la prueba avisa antes de que alguien confíe en un reporte equivocado.

```bash
uv run pytest
```

Son 43 y no necesitan la base de datos, n8n ni AWS:

| Archivo | Qué revisa |
|---|---|
| `test_conciliacion.py` | Las 4 reglas, y que la tolerancia de $1 funcione justo en la orilla |
| `test_limpieza.py` | Que las facturas sucias queden igual a las limpias |
| `test_reporte.py` | Que el Excel traiga sus 2 hojas, también cuando no hay diferencias |
| `test_api.py` | Que la API regrese las diferencias, y qué contesta cuando algo falla |
| `test_resumen.py` | Que se descarte el resumen si Claude inventa u olvida una parte, sin llamarlo de verdad |
| `test_nube.py` | Que la Lambda espere los 3 archivos, no mezcle carpetas y no se dispare a sí misma |

## Decisiones importantes

| Decisión | Por qué |
|---|---|
| Las reglas deciden, no la IA | Con los mismos datos siempre sale lo mismo, y se puede probar |
| Tolerancia de $1 | Para no llenar el reporte de centavos por redondeo |
| Unir por pedimento **y** número de parte | La misma parte puede venir en varios pedimentos |
| Las reglas separadas de quien las arranca | n8n y Lambda usan el mismo código, sin copiarlo |
| Errores puestos a propósito en los datos | Se sabe de antemano qué debe salir ([`ERRORES.md`](ERRORES.md)) |

## Qué está probado y qué no

| Parte | Estado |
|---|---|
| Limpieza, SQL Server, reglas, Excel y n8n | Corridos de verdad en mi computadora |
| S3 y Lambda | Solo en un AWS simulado |
| Resumen con Claude | Solo con respuestas simuladas |

**Lo que sigue pendiente:** detectar lo que llegó al almacén sin declararse, y correr S3 y Lambda en AWS real.

## Apagar

```bash
podman compose down
```

Los datos se quedan guardados en los volúmenes `datos-sql` y `datos-n8n`. Si quieres borrar todo y empezar de cero, usa `podman compose down -v` (esto **borra la base, y también tu usuario y tus flujos de n8n**).

## Estructura

```
datos/entrada/   CSV de ejemplo (pedimentos, facturas e inventario)
datos/salida/    reporte en Excel (se genera, no se sube)
datos/sucios/    las mismas facturas, pero sucias, para practicar la limpieza
docs/img/        imágenes de este README
docs/            conceptos de comercio exterior y notas de SQL, pandas, conciliación, reporte, pruebas, n8n, Claude y la nube
n8n/             flujo de n8n para importar
sql/             scripts de la base de datos
src/             código de Python (limpieza, conciliación, reporte en Excel, resumen con Claude, API y Lambda)
tests/           pruebas con pytest
Containerfile    contenedor de la API
compose.yaml     contenedores de SQL Server, la API y n8n
pyproject.toml   dependencias de Python (las maneja uv)
```

## Autor

Jose Juan Juarez Martinez, [ZeroFuann-FS](https://github.com/ZeroFuann-FS) · [Portafolio](https://zerofuann.vercel.app)
