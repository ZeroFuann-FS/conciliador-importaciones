# Notas de conciliación con pandas

Lo que aprendí en la sesión 6 (reglas de conciliación), con ejemplos de este proyecto. El código está en `src/conciliador_importaciones/conciliacion.py`.

## De SQL a pandas

| En SQL | En pandas |
|---|---|
| `INNER JOIN` | `a.merge(b, on=LLAVE, how="inner")` |
| `LEFT JOIN` | `a.merge(b, on=LLAVE, how="left")` |
| `FULL OUTER JOIN` | `a.merge(b, on=LLAVE, how="outer")` |
| `WHERE` | `tabla[condición]` |
| `COALESCE(x, 0)` | `.fillna(0)` |
| `GROUP BY` + `COUNT(DISTINCT x)` | `.groupby(...)["x"].nunique()` |
| `UNION ALL` | `pd.concat([...])` |

La llave siempre es `["pedimento", "numero_parte"]`. Con el puro número de parte se mezclarían los dos pedimentos que traen ARN-2045.

## Regla 1: lo declarado contra lo que llegó

```python
cruce = pedimentos.merge(inventario, on=LLAVE, how="left")
cruce["cantidad_recibida"] = cruce["cantidad_recibida"].fillna(0)
cruce["diferencia"] = cruce["cantidad"] - cruce["cantidad_recibida"]
faltantes = cruce[cruce["diferencia"] != 0]
```

- `left` conserva todo lo del pedimento. Con `inner`, una parte que nunca llegó desaparecería del resultado, y ese es el error más grave.
- Lo que no llegó queda en `NaN`, y `fillna(0)` lo cuenta como 0 recibidos.
- **Límite:** no ve lo que llegó al almacén sin declararse, porque parte del pedimento. Para eso haría falta un `outer`.

## Regla 2: el valor y la tolerancia

```python
valores["diferencia"] = (valores["valor_facturado"] - valores["valor_usd"]).round(2)
precios = valores[valores["diferencia"].abs() > TOLERANCIA_USD]
```

- La factura trae cantidad y precio por pieza, y el pedimento trae el total. Primero se multiplica para comparar lo mismo.
- Aquí va `inner`, porque solo se puede comparar el valor de lo que está en los dos lados.
- Si la misma parte viene en varias facturas, primero se suman con `groupby(LLAVE)` (se agregó en la sesión 8).
- `abs()` quita el signo. Sin él, una factura de $180 **de menos** (−180) no se detectaría.
- La tolerancia es una **cantidad fija** de $1. $10,000 contra $10,005 sí sale, aunque sea el 0.05 %. También existe la tolerancia por porcentaje, pero en montos grandes deja pasar diferencias grandes: el 1 % de $10,000 son $100.

## Regla 3: partes que no están en los dos lados

```python
presencia = pedimentos[LLAVE].merge(facturadas, on=LLAVE, how="outer", indicator=True)
```

`facturadas` son las partes de las facturas sin repetir. `indicator=True` agrega la columna `_merge`, que dice de dónde salió cada fila:

| `_merge` | Qué quiere decir |
|---|---|
| `both` | Está en los dos |
| `left_only` | Solo en el pedimento: se declaró y no se facturó |
| `right_only` | Solo en la factura: se cobró y no se declaró (BOL-30) |

## Regla 4: la misma parte con dos fracciones

```python
cuantas = pedimentos.groupby("numero_parte")["fraccion"].transform("nunique")
fracciones = pedimentos[cuantas > 1]
```

- `nunique` cuenta valores **diferentes**. TOR-M8 viene en dos pedimentos, pero con la misma fracción, así que cuenta 1 y no sale.
- `transform` repite el conteo en cada fila original. Sin él quedaría una fila por parte y no se vería en cuáles pedimentos está el problema.
- No lleva `merge` porque el error está dentro de una sola tabla. El programa avisa, no decide cuál fracción es la correcta.

## Juntar todo

- `assign(error=..., detalle=...)` regresa una copia con esas columnas nuevas.
- `astype(str)` convierte el número a texto, porque no se puede sumar texto con números.
- `concat` pega las tablas hacia abajo y `merge` las pega de lado.
- `ignore_index=True` vuelve a numerar las filas desde 0.

Salen 5 filas para 4 errores, porque el de la fracción ocupa una por pedimento.

## Preguntas para repasar

1. ¿Por qué la regla 1 usa `left` y no `inner`?
2. Si se declararon 150 piezas de SEN-07 y no llegó ninguna, ¿qué sale en `diferencia`?
3. ¿Para qué sirve `abs()` en la regla 2?
4. Se declaró $10,000 y se facturó $10,005. ¿Sale en el reporte?
5. ¿Por qué la regla 2 no encuentra a BOL-30?
6. TOR-M8 viene en dos pedimentos. ¿Por qué no sale en la regla 4?
7. ¿Qué diferencia hay entre `merge` y `concat`?
8. ¿Qué error se le escapa a la regla 1?

<details>
<summary>Respuestas</summary>

1. Porque con `inner` una parte que nunca llegó desaparecería del resultado.
2. 150: todo lo declarado menos 0 recibidos.
3. Para detectar la diferencia sin importar si cobraron de más o de menos.
4. Sí, porque pasa de $1. La tolerancia es fija, no un porcentaje.
5. Porque no está en el pedimento, y el `inner` solo deja lo que está en los dos lados.
6. Porque en los dos tiene la misma fracción, 7318.15.99.
7. `merge` pega de lado usando una llave. `concat` apila una tabla debajo de otra.
8. Lo que llegó al almacén sin estar declarado en el pedimento.

</details>
