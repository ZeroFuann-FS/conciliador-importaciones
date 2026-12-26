# Notas de pruebas con pytest

Lo que vi en la sesión 8 (pruebas), con ejemplos de este proyecto. Las pruebas están en `tests/`.

## Para qué sirven

Una prueba corre el código con datos de los que ya se sabe la respuesta y revisa que salga esa. Si después un cambio rompe una regla, la prueba falla y avisa.

```bash
uv run pytest        # todas
uv run pytest -v     # con el nombre de cada una
uv run pytest -k tolerancia   # solo las que lleven esa palabra
```

pytest busca solo los archivos `test_*.py` y corre las funciones que empiezan con `test_`.

## Por qué el código pasó a funciones

Antes `conciliacion.py` corría completo al importarse y siempre leía los mismos CSV. Con funciones, cada regla recibe sus tablas y se puede probar sola:

```python
def buscar_faltantes(pedimentos, inventario):
    ...
    return cruce[cruce["diferencia"] != 0]
```

```python
if __name__ == "__main__":
    main()
```

Esto quiere decir: corre `main()` solo si ejecutaron este archivo directamente, no si otro lo importó.

## Cómo es una prueba

```python
def test_faltan_piezas():
    resultado = buscar_faltantes(pedimento(cantidad=10), almacen(recibida=8))
    assert resultado["diferencia"].tolist() == [2]
```

- `pedimento()`, `factura()` y `almacen()` hacen tablas de una sola parte donde todo cuadra. Cada prueba cambia solo lo que quiere romper.
- `assert` revisa que algo sea verdad. Si no lo es, la prueba falla y pytest enseña qué salió.

## Varios casos en una prueba

`@pytest.mark.parametrize` corre la misma prueba con cada caso de la lista. La tolerancia se prueba justo en la orilla, que es donde más fácil hay errores: $101.00 no sale y $101.01 sí.

## Carpeta temporal

`tmp_path` es una carpeta que pytest crea para cada prueba. El Excel de prueba se guarda ahí y no pisa el reporte real.

## Lo que cambió en el código

`cantidad_recibida` ahora lleva `.astype(int)`. Cuando una parte no llegaba, pandas pasaba toda la columna a decimales y el detalle decía «recibidas 0.0».

## Un error que salió al probar

Si la misma parte de un pedimento venía repartida en dos facturas, la regla 2 comparaba cada factura por separado contra el total y marcaba un error que no existía. Ahora primero se suman:

```python
totales = facturas.groupby(LLAVE, as_index=False)["valor_facturado"].sum()
```

En la regla 3 pasaba algo parecido: la misma parte fantasma salía dos veces. Se arregló con `drop_duplicates()`. Los dos casos ya tienen su prueba.

## Preguntas para repasar

1. ¿Qué hace `assert`?
2. ¿Para qué sirve `if __name__ == "__main__":`?
3. ¿Por qué se prueba con $101.00 y $101.01?
4. ¿Por qué el Excel de prueba se guarda en `tmp_path`?

<details>
<summary>Respuestas</summary>

1. Revisa que algo sea verdad, y si no, la prueba falla.
2. Para que `main()` corra solo al ejecutar el archivo y no al importarlo.
3. Porque son los dos lados de la tolerancia de $1.
4. Para no pisar el reporte real.

</details>
