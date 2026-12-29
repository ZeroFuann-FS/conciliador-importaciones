import json
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import pytest

from conciliador_importaciones import api


@pytest.fixture
def servidor(tmp_path, monkeypatch):
    """Prende la API en un puerto libre y guarda el Excel en una carpeta temporal."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)  # que nunca llame a Claude de verdad
    original = api.correr
    monkeypatch.setattr(api, "correr", lambda: original(salida=tmp_path / "reporte.xlsx"))
    http = HTTPServer(("127.0.0.1", 0), api.Peticiones)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{http.server_port}"
    http.shutdown()
    http.server_close()


def pedir(url, metodo="GET"):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method=metodo), timeout=10) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def test_salud(servidor):
    assert pedir(f"{servidor}/salud") == (200, {"ok": True})


def test_conciliar_regresa_las_diferencias(servidor, tmp_path):
    codigo, datos = pedir(f"{servidor}/conciliar", "POST")
    assert codigo == 200
    assert datos["renglones_revisados"] == 10
    assert datos["total_diferencias"] == len(datos["diferencias"]) == 5
    assert datos["por_error"] == {"Cantidad": 1, "Valor": 1, "No está en los dos": 1, "Fracción": 2}
    assert (tmp_path / "reporte.xlsx").exists()


@pytest.mark.parametrize("ruta, metodo", [("/otra", "GET"), ("/otra", "POST"), ("/conciliar", "GET")])
def test_ruta_que_no_existe(servidor, ruta, metodo):
    assert pedir(servidor + ruta, metodo)[0] == 404


def test_si_truena_regresa_500_sin_detalles(servidor, monkeypatch):
    def truena():
        raise FileNotFoundError("ruta/privada.csv")

    monkeypatch.setattr(api, "correr", truena)
    codigo, datos = pedir(f"{servidor}/conciliar", "POST")
    assert codigo == 500
    assert "privada" not in str(datos)
