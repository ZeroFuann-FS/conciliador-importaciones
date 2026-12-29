# Notas del resumen con Claude

Lo que vi en la sesión 10, con ejemplos de este proyecto. El código está en `resumen.py`.

## Quién hace qué

- **Python encuentra los errores**, con las 4 reglas. Con los mismos datos siempre da lo mismo y se puede probar.
- **Claude solo los explica** en español. No busca errores, no hace cuentas y no decide quién está mal.

Si Claude decidiera, un día podría contestar distinto con los mismos datos, y en una revisión de aduanas eso no sirve.

Para acordarme: Python es el **contador**, que revisa y encuentra los errores. Claude es **el que redacta**, que recibe la lista ya terminada y la explica.

## Está apagado, y es a propósito

La API de Claude se paga por uso, aparte de cualquier plan de Claude, y no la contraté. Sin clave en `.env`, `explicar()` regresa `None`, nunca se llama a Claude y no se cobra nada. Lo demás funciona igual.

## Las partes de `resumen.py`

| Parte | Qué hace |
|---|---|
| `INSTRUCCIONES` | Las reglas para Claude: usar solo esos datos, no inventar y no culpar a nadie |
| `Pendiente` y `Resumen` | El formulario que debe llenar, para saber dónde viene cada dato |
| `resumir()` | Manda las diferencias y recibe el formulario lleno |
| `comprobar()` | Tira la respuesta si inventó una parte o se le olvidó una |
| `a_texto()` | Lo convierte en texto normal |

Y en `api.py`, `explicar()` revisa si hay clave antes de llamar a `resumir()`.

## El camino de los datos (cuando está prendido)

1. `conciliar()` saca la tabla de diferencias.
2. `resumir()` manda a Claude solo esas diferencias, no los 3 archivos completos.
3. Claude contesta con una forma fija: un `resumen` y una lista `revisar`.
4. `comprobar()` revisa que hable de todas las partes con diferencias y de ninguna otra. Si inventó o se le olvidó una, se tira la respuesta.
5. n8n pone el resumen arriba de la lista de siempre.

## Por qué está hecho así

- **Forma fija (pydantic):** si contestara texto libre habría que adivinar dónde está cada dato.
- **Lo que no se comprueba:** solo se revisan pedimentos y partes. El texto puede traer un error, por eso la lista original siempre va abajo.
- **Es opcional:** sin clave, sin internet o si Claude falla, la conciliación y el Excel salen igual.
- **La clave va en `.env`:** nunca en el código, porque el repo es público y con ella cualquiera gastaría mi saldo.
- **Sin reintentos y 40 segundos máximo:** n8n espera 60, y si repitiera la llamada se cobraría otra vez.
- **Privacidad:** lo que se manda sale de la computadora. Aquí todo es inventado. Con datos reales primero hay que pedir permiso a la empresa.

## Cómo se prueba sin pagar

Con un **cliente falso**: un objeto que contesta lo que yo le diga. Así puedo revisar qué pasa si Claude inventa una parte, sin llamarlo ni esperar a que se equivoque.

## Preguntas de repaso

<details><summary>1. ¿Por qué Claude no busca los errores?</summary>

Porque las reglas dan siempre el mismo resultado y se pueden probar. Claude solo los explica.
</details>

<details><summary>2. ¿Qué pasa si Claude menciona una parte que no existe?</summary>

`comprobar()` lo detecta, se tira la respuesta y la conciliación sale sin resumen.
</details>

<details><summary>3. ¿Qué pasa si no hay clave?</summary>

`explicar()` regresa `None` y todo lo demás funciona igual.
</details>

<details><summary>4. ¿Por qué las pruebas usan un cliente falso?</summary>

Para que no cuesten, no necesiten internet y se puedan provocar los errores a propósito.
</details>

<details><summary>5. ¿Ya lo corriste con Claude de verdad?</summary>

No. Está integrado como paso opcional y probado con respuestas simuladas, porque la API se paga por uso.
</details>

<details><summary>6. ¿Por qué usar un formato fijo y no texto libre?</summary>

Porque así el código sabe dónde viene cada pedimento y cada parte, y los puede comparar con las diferencias reales.
</details>
