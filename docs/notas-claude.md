# Notas del resumen con Claude

Lo que vi en la sesión 10, con ejemplos de este proyecto. El código está en `resumen.py`.

## Quién hace qué

- **Python encuentra los errores**, con las 4 reglas. Con los mismos datos siempre da lo mismo y se puede probar.
- **Claude solo los explica** en español. No busca errores, no hace cuentas y no decide quién está mal.

Si Claude decidiera, un día podría contestar distinto con los mismos datos, y en una revisión de aduanas eso no sirve.

## El camino de los datos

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
