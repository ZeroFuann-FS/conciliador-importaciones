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
