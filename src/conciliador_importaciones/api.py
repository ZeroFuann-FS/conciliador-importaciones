"""API chiquita para que n8n pueda pedir la conciliación."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from conciliador_importaciones.conciliacion import conciliar, leer_tablas
from conciliador_importaciones.reporte import SALIDA, guardar
from conciliador_importaciones.resumen import a_texto, resumir

PUERTO = 8000


def explicar(diferencias):
    """El resumen de Claude, o None. Si falla, la conciliación sale igual."""
    if not diferencias or not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    try:
        return a_texto(resumir(diferencias))
    except Exception as error:
        print(f"Sin resumen de Claude: {error!r}", flush=True)
        return None


def correr(carpeta="datos/entrada", salida=SALIDA):
    """Concilia, guarda el Excel y regresa el resultado listo para JSON."""
    pedimentos, facturas, inventario = leer_tablas(carpeta)
    diferencias = conciliar(pedimentos, facturas, inventario)
    guardar(diferencias, salida)
    lista = diferencias.to_dict(orient="records")
    return {
        "renglones_revisados": len(pedimentos),
        "total_diferencias": len(diferencias),
        "por_error": diferencias["error"].value_counts(sort=False).to_dict(),
        "diferencias": lista,
        "resumen_claude": explicar(lista),
        "reporte": str(salida),
    }


class Peticiones(BaseHTTPRequestHandler):
    def responder(self, codigo, datos):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        """GET /salud: solo dice si la API está viva."""
        if self.path == "/salud":
            self.responder(200, {"ok": True})
        else:
            self.responder(404, {"error": "No existe esa ruta"})

    def do_POST(self):
        """POST /conciliar: corre todo. Es POST porque escribe el Excel."""
        if self.path != "/conciliar":
            self.responder(404, {"error": "No existe esa ruta"})
            return
        try:
            resultado = correr()
        except Exception as error:
            # El detalle se queda en los logs; a n8n solo le llega que falló
            self.log_error("Falló la conciliación: %r", error)
            self.responder(500, {"error": "No se pudo conciliar, revisa los logs"})
            return
        self.responder(200, resultado)


def main():
    print(f"API lista en el puerto {PUERTO}", flush=True)
    HTTPServer(("0.0.0.0", PUERTO), Peticiones).serve_forever()


if __name__ == "__main__":
    main()
