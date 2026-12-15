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

## Tablas

| Tabla | Llave | Qué guarda |
|---|---|---|
| `pedimentos` | pedimento + número de parte | Lo que se declaró en la aduana: fracción, cantidad y valor en dólares |
| `facturas` | factura + número de parte | Lo que cobró el proveedor: cantidad y precio unitario |
| `inventario` | pedimento + número de parte | Lo que de verdad llegó al almacén |

- El dinero va en `DECIMAL` y no en `FLOAT`, porque `FLOAT` guarda los decimales aproximados y al comparar montos saldrían diferencias que no existen. El valor lleva 2 decimales y el precio unitario 4, porque hay piezas que cuestan centavos.
- Las cantidades no pueden ser negativas (`CHECK`). En inventario se acepta 0, porque puede pasar que de una parte no llegue nada.
- `pedimento` es del mismo tipo en las 3 tablas, porque así se van a unir en las consultas.

## Apagar

```bash
podman compose down
```

Los datos se quedan guardados en el volumen `datos-sql`. Si quieres borrar todo y empezar de cero, usa `podman compose down -v` (esto **borra la base**).

## Estructura

```
datos/entrada/   CSV de ejemplo (pedimentos, facturas e inventario)
docs/            conceptos de comercio exterior
sql/             scripts de la base de datos
compose.yaml     contenedor de SQL Server
```
