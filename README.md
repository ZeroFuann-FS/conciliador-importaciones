# Conciliador de importaciones

Proyecto de práctica para conciliar importaciones: compara los pedimentos contra las facturas y el inventario para encontrar diferencias (faltantes, precios distintos, partes que no cuadran). Los datos son 100 % inventados.

## Requisitos

- [Podman](https://podman.io/) con `podman compose`.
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

## Apagar

```bash
podman compose down
```

Los datos se quedan guardados en el volumen `datos-sql`. Si quieres borrar todo y empezar de cero, usa `podman compose down -v` (esto **borra la base**).

## Estructura

```
datos/entrada/   CSV de ejemplo (pedimentos, facturas e inventario)
docs/            conceptos de comercio exterior y notas de SQL
sql/             scripts de la base de datos
compose.yaml     contenedor de SQL Server
```
