"""Ninguna de estas pruebas llama a Claude: usan un cliente falso, así no cuestan ni necesitan clave."""
from types import SimpleNamespace

import pytest

from conciliador_importaciones import api
from conciliador_importaciones.resumen import Pendiente, Resumen, ResumenNoConfiable, a_texto, resumir

DIFERENCIAS = [
    {"error": "Cantidad", "pedimento": "P1", "numero_parte": "ARN", "detalle": "declaradas 500, recibidas 480"},
    {"error": "Fracción", "pedimento": "P1", "numero_parte": "ARN", "detalle": "8544.30.02"},
    {"error": "Valor", "pedimento": "P2", "numero_parte": "TOR", "detalle": "declarado $720.0, facturado $900.0"},
]


def pendientes(*llaves):
    return [Pendiente(pedimento=p, numero_parte=n, que_revisar="Abre la factura") for p, n in llaves]


def falso(revisar, stop_reason="end_turn"):
    """Un cliente que contesta lo que le digamos y guarda lo que le pidieron."""
    pedido = {}

    def parse(**datos):
        pedido.update(datos)
        return SimpleNamespace(stop_reason=stop_reason, parsed_output=Resumen(resumen="Hay 3 diferencias.", revisar=revisar))

    return SimpleNamespace(messages=SimpleNamespace(parse=parse), pedido=pedido)


def test_resume_y_manda_solo_las_diferencias():
    cliente = falso(pendientes(("P1", "ARN"), ("P2", "TOR")))
    texto = a_texto(resumir(DIFERENCIAS, cliente))
    assert "Hay 3 diferencias." in texto
    assert "- TOR (pedimento P2): Abre la factura" in texto
    assert "recibidas 480" in cliente.pedido["messages"][0]["content"]


@pytest.mark.parametrize("llaves", [
    [("P1", "ARN"), ("P2", "TOR"), ("P9", "INVENTADA")],
    [("P1", "ARN")],
])
def test_rechaza_si_inventa_o_se_le_olvida_una_parte(llaves):
    with pytest.raises(ResumenNoConfiable):
        resumir(DIFERENCIAS, falso(pendientes(*llaves)))


@pytest.mark.parametrize("motivo", ["max_tokens", "refusal"])
def test_rechaza_respuestas_incompletas(motivo):
    with pytest.raises(ResumenNoConfiable):
        resumir(DIFERENCIAS, falso(pendientes(("P1", "ARN"), ("P2", "TOR")), motivo))


def test_sin_clave_no_llama_a_claude(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(api, "resumir", lambda _: pytest.fail("no debía llamarlo"))
    assert api.explicar(DIFERENCIAS) is None


def test_si_claude_falla_la_conciliacion_sale_igual(monkeypatch, tmp_path):
    def truena(_):
        raise TimeoutError

    monkeypatch.setenv("ANTHROPIC_API_KEY", "de-mentiras")
    monkeypatch.setattr(api, "resumir", truena)
    datos = api.correr(salida=tmp_path / "reporte.xlsx")
    assert datos["total_diferencias"] == 5
    assert datos["resumen_claude"] is None
