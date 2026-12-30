# Notas de S3 y Lambda

Lo que vi en la sesión 11, con ejemplos de este proyecto. El código está en `nube.py`.

## Qué es cada cosa

- **AWS** es la nube de Amazon: computadoras y servicios que se rentan por uso.
- **S3** guarda archivos. Es como una carpeta en internet. A cada espacio se le dice *bucket*.
- **Lambda** corre una función solo cuando pasa algo, y luego se apaga. No hay que tener una computadora prendida.

Para acordarme: S3 es el **buzón** y Lambda es **quien lo revisa** cuando cae una carta.

## Está probado en simulado, no en AWS

Lo corrí en mi computadora con `moto`, una librería que imita a S3. No abrí cuenta de AWS, así que no sé todavía cómo se porta en la nube real.

## El camino de los datos

1. Alguien sube los 3 CSV a `entrada/2026-12-30/`.
2. Por cada archivo, S3 le avisa a Lambda y corre `al_subir()`.
3. Si todavía falta alguno, contesta «esperando» y termina.
4. Cuando ya están los 3, los baja, concilia y sube el Excel a `salida/2026-12-30/`.

## Las partes de `nube.py`

| Parte | Qué hace |
|---|---|
| `leer_ruta()` | Saca la carpeta de la ruta e ignora lo que no sea uno de los 3 CSV |
| `faltan()` | Revisa cuáles de los 3 no se han subido |
| `conciliar_carpeta()` | Baja, concilia y sube el Excel |
| `al_subir()` | Es la que ejecuta Lambda: recibe el aviso y llama a las demás |

Las reglas no cambiaron: usa las mismas `conciliar()` y `guardar()` de antes.

`probar_nube.py` crea el S3 simulado, sube los archivos uno por uno y llama a la Lambda, porque `moto` no la dispara solo.

## Por qué está hecho así

- **Entrada y salida separadas:** si el reporte cayera donde Lambda está escuchando, se podría disparar a sí misma sin parar, y eso se cobra.
- **Una carpeta por entrega:** así no se mezclan las facturas de un día con el inventario de otro.
- **Carpeta temporal:** en Lambda solo se puede escribir en `/tmp`.
- **Los errores no se esconden:** si un CSV viene mal, la función falla. Así Lambda lo marca y lo vuelve a intentar.
- **Repetir no hace daño:** S3 puede avisar dos veces. El reporte se escribe encima, no se duplica.
- **Sin claves en el código:** en AWS, la Lambda recibe permisos con un *rol*.

## Qué faltaría para usarlo de verdad

1. Una cuenta de AWS, con una alerta de gasto antes que nada.
2. Un bucket privado.
3. Un rol que solo pueda listar el bucket, leer `entrada/` y escribir en `salida/`.
4. Subir el código con pandas y openpyxl, por ejemplo en un contenedor. `boto3` aquí se instala junto con `moto`; si se usa contenedor propio hay que agregarlo.
5. Conectar el aviso de S3, solo para `entrada/`.

## Preguntas de repaso

<details><summary>1. ¿Qué diferencia hay entre S3 y Lambda?</summary>

S3 guarda archivos y Lambda ejecuta código.
</details>

<details><summary>2. ¿Por qué la función a veces contesta «esperando»?</summary>

Porque corre con cada archivo que se sube, y para conciliar necesita los 3.
</details>

<details><summary>3. ¿Por qué el reporte no se guarda en `entrada/`?</summary>

Para que no vuelva a disparar la Lambda y se quede dando vueltas.
</details>

<details><summary>4. ¿En qué se diferencia de n8n?</summary>

n8n corre con un horario o un clic, y la computadora debe estar prendida. Lambda corre cuando llega el archivo, en la nube.
</details>

<details><summary>5. ¿Ya lo corriste en AWS?</summary>

No. Está probado con un S3 simulado en mi computadora.
</details>
