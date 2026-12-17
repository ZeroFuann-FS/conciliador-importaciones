# Notas de pandas

Lo que aprendí en la sesión 5 (limpieza), con ejemplos de este proyecto.

## Qué es un DataFrame

`df` es una tabla, igual que una tabla de SQL: tiene filas, columnas y cada columna tiene un tipo. La diferencia es que vive en la memoria de Python y no en una base de datos.

```python
import pandas as pd

df = pd.read_csv("datos/sucios/facturas_sucio.csv", encoding="utf-8-sig")
```

`import pandas as pd` es para escribir `pd` en vez de `pandas` cada vez. Es la costumbre y casi todos lo escriben así.

## Para ver la tabla

| Qué escribo | Qué me da |
|---|---|
| `df.head()` | Las primeras 5 filas (`df.head(10)` para 10) |
| `df.columns` | Los nombres de las columnas |
| `df.dtypes` | El tipo de cada columna |
| `len(df)` | Cuántas filas hay |
| `df["cantidad"]` | Una columna |
| `df[["numero_parte", "pedimento"]]` | Varias columnas. El corchete de afuera es para seleccionar y el de adentro es la lista |

Lo primero que hago con un archivo nuevo es ver `dtypes`. Si una columna que debería ser número sale `str` u `object`, quiere decir que viene sucia.

## Método contra atributo

- Si **hace** algo, lleva paréntesis: `df.head()`, `df.drop_duplicates()`. Es un **método**.
- Si nada más **es** algo, va sin paréntesis: `df.columns`, `df.dtypes`. Es un **atributo**, un dato que la tabla ya trae guardado.

## El BOM

Algunos programas (OnlyOffice, Excel) meten 3 bytes invisibles al inicio del archivo para marcar que está en UTF-8. Se llama BOM. Si leo con el encoding normal, la primera columna se llama `'\ufeffFactura'` en vez de `'Factura'`, y `df["Factura"]` truena aunque en pantalla se vea igual.

`encoding="utf-8-sig"` lee el archivo y se come el BOM. Si el archivo no trae BOM, también funciona, por eso conviene ponerlo siempre.

## .str: texto a toda la columna de una vez

```python
df["numero_parte"] = df["numero_parte"].str.strip().str.upper()
```

`.str` aplica una función de texto **a todos los valores de la columna**, sin hacer un `for`. Se pueden encadenar una tras otra, y se ejecutan de izquierda a derecha.

| Función | Qué hace | Ejemplo |
|---|---|---|
| `strip()` | Quita espacios de los lados | `" arn-2045 "` → `"arn-2045"` |
| `upper()` / `lower()` | A mayúsculas / minúsculas | `"arn-2045"` → `"ARN-2045"` |
| `replace(a, b)` | Cambia `a` por `b` | `"4,000"` → `"4000"` |
| `split()` | Corta en los espacios y da una lista | `"26 24  3912"` → `["26", "24", "3912"]` |
| `join(" ")` | Pega una lista con lo que le digas | `["26", "24", "3912"]` → `"26 24 3912"` |

Con los encabezados el **orden** importa: primero `strip()` y luego `replace(" ", "_")`. Al revés, `" Factura "` queda como `"_factura_"`.

`split()` sin nada adentro junta todos los espacios seguidos como si fueran uno. Por eso `split().join(" ")` arregla el pedimento con doble espacio. Con `split(" ")` el doble espacio deja un pedazo vacío `""` en medio.

## Quitar filas

```python
df = df.dropna(how="all")
df = df.drop_duplicates()
```

- Cuando pandas lee una celda vacía la llena con `NaN` («aquí no hay nada»), que es como el `NULL` de SQL.
- `dropna(how="all")` tira la fila solo si **todas** sus celdas están vacías, como `,,,,,,`.
- `dropna(how="any")` tira la fila si **cualquier** celda está vacía. Es peligroso: una factura buena a la que solo le falta un dato desaparecería.
- `drop_duplicates()` deja una sola copia de las filas idénticas en **todas** sus columnas.

### Por qué `df = ...`

Casi todas las funciones de pandas **no cambian la tabla**: regresan una **copia** con el cambio. Si escribo solo `df.drop_duplicates()`, la copia sin duplicados se pierde y mi `df` sigue igual, sin ningún error que me avise. Por eso siempre se guarda el resultado: `df = df.drop_duplicates()`.

### El índice no se renumera

La columna de números de la izquierda es el **índice**. Al tirar filas, pandas no las vuelve a numerar: en este proyecto el índice brinca del 2 al 4 y del 4 al 6, porque se fueron la fila 3 (duplicada) y la 5 (vacía). Sirve para ver cuáles se tiraron. Si quiero numerar otra vez desde 0: `df.reset_index(drop=True)`.

## Convertir tipos

```python
df["cantidad"] = df["cantidad"].str.replace(",", "").astype(int)
df["precio_unitario_usd"] = df["precio_unitario_usd"].str.replace("$", "").astype(float)
```

- `astype(int)` para números enteros. La cantidad son piezas.
- `astype(float)` para números con decimales, como el precio.
- Si queda algo que no sea número (la coma, el `$`), `astype` **truena con `ValueError`**. Es bueno que truene: prefiero un error a un dato mal metido sin que nadie se entere.

`float` guarda los decimales aproximados (`0.1 + 0.2` da `0.30000000000000004`). En SQL por eso usé `DECIMAL`. En pandas lo normal es `float`, y la tolerancia al comparar (la S6) evita que esos centavos salgan como error.

## Fechas

```python
df["fecha"] = pd.to_datetime(df["fecha"], format="%m-%d-%y")
```

| Código | Qué es | En `10-30-26` |
|---|---|---|
| `%m` | Mes, 2 dígitos | `10` |
| `%d` | Día, 2 dígitos | `30` |
| `%y` | Año corto (y minúscula) | `26` → 2026 |
| `%Y` | Año completo (Y mayúscula) | `2026` |

Siempre poner `format`. Con `10-30-26` no hay duda porque no existe el mes 30, pero `11-06-26` puede ser 6 de noviembre o 11 de junio. Sin `format` pandas adivina y no avisa, y en una conciliación ese es de los peores errores, porque nadie lo ve.

Después de convertir, la fecha sale como `2026-10-30` (formato ISO, el de `datos/entrada/`) y su tipo es `datetime64`.

## Lo que me tocó corregir

| Qué pasó | Por qué | Cómo se arregla |
|---|---|---|
| `LookupError: unknown encoding: utf-8-sing` | Typo, es `utf-8-sig` (de *signature*) | Revisar el nombre exacto |
| Esperaba 14 filas y salieron 13 | El encabezado no cuenta como fila | `wc -l` da renglones, contando el encabezado |
| El pedimento quedó todo pegado | `replace(" ", "")` quita todos los espacios | `split().join(" ")` deja uno entre bloques, igual que en los otros archivos |
| `pedimento` salió `object` en vez de `str` | `split().join()` le cambia el tipo | Sigue siendo texto y funciona igual |

## Cómo saber que la limpieza quedó bien

Imprimir los conteos antes y después de cada paso, y al final comparar contra el archivo bueno. En este proyecto el sucio limpio queda igual a `datos/entrada/facturas.csv`: 11 filas, mismas columnas y mismos valores.

## Preguntas para repasar

1. ¿Por qué `cantidad` salía como `str` al leer el archivo? ¿Qué pasa si hago `astype(int)` sin quitar la coma?
2. ¿Qué diferencia hay entre `dropna(how="all")` y `dropna(how="any")`? ¿Por qué `any` es peligroso aquí?
3. ¿Por qué hay que escribir `df = df.drop_duplicates()` y no solo `df.drop_duplicates()`?
4. ¿Qué puede pasar con `11-06-26` si no le pongo `format`?
5. ¿Por qué `split().join(" ")` y no `replace(" ", "")` para el pedimento?
6. ¿Para qué sirve `encoding="utf-8-sig"`?
7. ¿Por qué el índice brinca del 2 al 4?
8. (Repaso de la S4) ¿Por qué SEN-07 no sale como error? ¿La tolerancia es de un porcentaje o de una cantidad fija?

<details>
<summary>Respuestas</summary>

1. Por la coma de miles: `"4,000"` no es número para pandas, así que deja toda la columna como texto. Sin quitar la coma, `astype(int)` truena con `ValueError`.
2. `all` tira la fila solo si todas sus celdas están vacías. `any` la tira si una sola está vacía, y podría borrar una factura buena a la que le falta un dato.
3. Porque `drop_duplicates()` no cambia la tabla, regresa una copia. Si no la guardo en `df`, se pierde.
4. Puede leerla como 6 de noviembre o como 11 de junio, sin avisar.
5. Porque en los otros archivos el pedimento lleva un espacio entre bloques. Pegado no haría match.
6. Para que se coma el BOM y la primera columna no se llame `'\ufeffFactura'`.
7. Porque al tirar filas pandas no renumera: la 3 era la duplicada y la 5 la vacía.
8. Porque la diferencia es de $0.03 y la tolerancia es una cantidad fija de $1 (`ABS(dif) > 1`). La tolerancia por porcentaje también existe, y se ve en la S6.

</details>
