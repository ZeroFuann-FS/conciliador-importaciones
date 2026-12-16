# Notas de SQL

Lo que aprendí en la sesión 4 (consultas), con ejemplos de este proyecto.

## Cómo se arma una consulta

```sql
SELECT  columnas que quiero ver
FROM    tabla de donde salen
WHERE   condición para quedarme con algunas filas;
```

Se escribe en ese orden, pero SQL lo ejecuta en otro:

| Orden en que se escribe | Orden en que SQL lo ejecuta |
|---|---|
| 1. `SELECT` | 1. `FROM` / `JOIN` (aquí aprende los apodos) |
| 2. `FROM` / `JOIN` | 2. `ON` (empareja filas) |
| 3. `WHERE` | 3. `WHERE` (filtra filas) |
| 4. `GROUP BY` | 4. `GROUP BY` (arma los grupos) |
| 5. `HAVING` | 5. `HAVING` (filtra grupos) |
| | 6. `SELECT` (elige columnas y les pone nombre con `AS`) |

Por eso conviene empezar a pensar una consulta por el `FROM`: primero de qué tablas salen los datos y luego qué columnas quiero ver.

## Apodos de tabla

```sql
FROM pedimentos p
JOIN inventario i
```

La letra que va después del nombre de la tabla es su apodo y la invento yo. Sirve para escribir `p.cantidad` en vez de `pedimentos.cantidad`, y es obligatoria cuando las dos tablas tienen una columna con el mismo nombre (por ejemplo `cantidad` en pedimentos y en facturas). Aunque no sea obligatoria, es buena costumbre ponerla siempre.

## JOIN y LEFT JOIN

| | Qué hace |
|---|---|
| `JOIN` | Deja solo las filas que tienen pareja en las dos tablas. Las que no tienen pareja **desaparecen sin avisar**. |
| `LEFT JOIN` | Deja **todas** las filas de la tabla de la izquierda (la del `FROM`). Si no tienen pareja, las columnas de la otra tabla salen en `NULL`. |

```sql
-- Facturas que no están en el pedimento
SELECT f.factura, f.numero_parte
FROM facturas f
LEFT JOIN pedimentos p
  ON  f.pedimento    = p.pedimento
  AND f.numero_parte = p.numero_parte
WHERE p.numero_parte IS NULL;
```

`LEFT JOIN … WHERE … IS NULL` sirve para encontrar lo que está en un lado y no en el otro: clientes sin pedidos, productos sin ventas, pagos sin factura.

El `ON` dice cómo emparejar. Aquí siempre son dos llaves (pedimento **y** número de parte), porque ARN-2045 viene en dos pedimentos distintos. Si solo uniera por número de parte, se mezclarían filas de pedimentos diferentes.

## ON contra WHERE

- `ON` dice **cómo juntar** las tablas. El `ON` y su `AND` son una sola condición y van juntos.
- `WHERE` dice **con cuáles filas quedarme**, ya juntas. Va después de todo el `ON`.

## NULL

`NULL` significa «no hay dato» o «no sé qué hay». No es cero ni texto vacío.

- Se pregunta con `IS NULL` o `IS NOT NULL`.
- `= NULL` nunca es verdadero, ni siquiera contra otro `NULL`, porque no se puede comparar algo con «no sé». Con `= NULL` la consulta corre sin error, pero sale vacía.

## Tolerancia con ABS

`ABS()` quita el signo: `ABS(-180)` da `180` y `ABS(0.03)` da `0.03`.

```sql
WHERE ABS(p.valor_usd - (f.cantidad * f.precio_unitario_usd)) > 1
```

Se lee: «quédate con las filas donde la diferencia, sin importar si sobra o falta, sea mayor a un dólar». Así no salen como error los centavos de redondeo (SEN-07: $0.03), que en la vida real pasan todo el tiempo al convertir monedas o redondear impuestos. Si cada centavo saliera como error, nadie le haría caso al reporte.

Dentro de `ABS()` va un **número** (una resta), no una comparación. `ABS(a <> b)` truena, porque `a <> b` da sí o no.

## GROUP BY, COUNT(DISTINCT) y HAVING

```sql
SELECT numero_parte,
       COUNT(DISTINCT fraccion) AS fracciones_distintas
FROM pedimentos
GROUP BY numero_parte
HAVING COUNT(DISTINCT fraccion) > 1;
```

1. `GROUP BY numero_parte` junta en un solo renglón todas las filas de la misma parte, como cajitas.
2. `COUNT(DISTINCT fraccion)` cuenta cuántas fracciones **diferentes** hay en cada cajita. `COUNT(fraccion)` contaría filas, y ESP-120 y TOR-M8 saldrían con 2 aunque su fracción sea la misma.
3. `HAVING` filtra cajitas ya contadas. `WHERE` no sirve aquí, porque filtra antes de armar los grupos, cuando el conteo todavía no existe.

## Errores que tuve y qué significan

| Error | Por qué pasó | Cómo se arregla |
|---|---|---|
| `Invalid column name 'pendimento'` | Typo en el nombre de la columna | Revisar el nombre en `sql/01_tablas.sql` |
| `Invalid object name 'factura'` | La **tabla** se llama `facturas`, en plural | Las tablas van en plural y sus columnas en singular (`facturas.factura`) |
| `Invalid column name 'facturas'` | Puse el nombre de la tabla como si fuera columna | `f.factura` |
| `Invalid column name 'total_factura'` | Usé un apodo de columna (`AS`) dentro del mismo `SELECT` | Repetir el cálculo completo. El `AS` solo le pone nombre al resultado y existe hasta el final |
| `Incorrect syntax near ')'` | Metí una comparación dentro de `ABS()` | Dentro de `ABS()` va la resta |
| Coma antes del `FROM` | La coma significa «viene otra columna» | La última columna del `SELECT` no lleva coma |

Si un archivo tiene un error, SQL Server no corre nada de ese bloque, ni las consultas que sí estaban bien. Revisa todo antes de ejecutar.

## Preguntas para repasar

1. ¿Qué diferencia hay entre `JOIN` y `LEFT JOIN`? ¿Cuál uso para encontrar lo que falta?
2. ¿Por qué el `ON` lleva dos llaves en este proyecto?
3. ¿Qué pasa si escribo `WHERE x = NULL`?
4. ¿Para qué sirve `ABS()` en la consulta del precio?
5. ¿Por qué no puedo usar `total_factura` en el mismo `SELECT` donde lo definí?
6. ¿Cuándo uso `HAVING` y cuándo `WHERE`?
7. ¿Por qué `COUNT(DISTINCT fraccion)` y no `COUNT(fraccion)`?
