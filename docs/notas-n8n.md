# Notas de n8n

Lo que vi en la sesión 9 (automatización), con ejemplos de este proyecto. El flujo está en `n8n/conciliacion-diaria.json`.

## Qué es n8n

Un programa para automatizar con cajitas. Cada cajita es un **nodo** que hace una sola cosa y le pasa su resultado al siguiente. Todos juntos son un **flujo** (workflow).

| Nodo | Tipo | Qué hace |
|---|---|---|
| Cada día hábil a las 8 | Schedule Trigger | Arranca solo, de lunes a viernes |
| Probar a mano | Manual Trigger | Arranca cuando le pico |
| Conciliar | HTTP Request | Le pide a la API que corra |
| ¿Hay diferencias? | IF | Si el total es mayor que 0 se va por `true`, si no por `false` |
| Armar resumen | Edit Fields | Escribe cuántas diferencias hay y cuáles |
| Todo cuadra | Edit Fields | Avisa que no hubo diferencias |

## Por qué hay una API

n8n corre en su propio contenedor y no puede ejecutar el Python del proyecto. La API (`api.py`) es la ventanilla: n8n pide `POST /conciliar` y le contestan con las diferencias en JSON.

- **Por qué `http://api:8000` y no `localhost`:** dentro de un contenedor, `localhost` es él mismo. `api` es el nombre del servicio en `compose.yaml`, y así se encuentran entre ellos.
- **GET y POST:** GET solo pregunta y no cambia nada (`/salud`). POST hace algo, aquí genera el Excel (`/conciliar`).
- **Sin puerto publicado:** en `compose.yaml` la API no tiene `ports`, por eso no se puede abrir desde la laptop ni desde la red, solo desde n8n.

## Leer un nodo por dentro

Con doble clic se ve en tres partes: a la izquierda lo que entró (**Input**), en medio la configuración y a la derecha lo que salió (**Output**). Si algo falla, ahí se ve en qué nodo fue.

`{{ $json.total_diferencias }}` es una expresión: toma ese dato de lo que mandó el nodo anterior.

## Si algo falla

- El nodo Conciliar lo intenta hasta 3 veces, con 2 segundos entre cada una, y espera máximo 60 segundos por respuesta.
- La API contesta 500 sin decir el detalle. El error completo queda en `podman logs conciliador-api`.
