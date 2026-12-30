"""Usan un S3 simulado (moto): no necesitan cuenta de AWS, internet ni dinero."""
import boto3
import pandas as pd
import pytest
from moto import mock_aws

from conciliador_importaciones.nube import al_subir, leer_ruta
from conciliador_importaciones.probar_nube import BUCKET, aviso

TODOS = ("pedimentos.csv", "facturas.csv", "inventario.csv")


@pytest.fixture
def s3(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    with mock_aws():
        cliente = boto3.client("s3")
        cliente.create_bucket(Bucket=BUCKET)
        yield cliente


def subir(s3, archivos=TODOS, carpeta="2026-12-30"):
    for archivo in archivos:
        s3.upload_file(f"datos/entrada/{archivo}", BUCKET, f"entrada/{carpeta}/{archivo}")


def rutas(s3, prefijo):
    return [o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET, Prefix=prefijo).get("Contents", [])]


def test_con_los_3_archivos_deja_el_excel(s3, tmp_path):
    subir(s3)
    [resultado] = al_subir(aviso("entrada/2026-12-30/inventario.csv"), None)
    assert resultado["estado"] == "conciliado"
    assert resultado["total_diferencias"] == 5

    s3.download_file(BUCKET, "salida/2026-12-30/reporte_conciliacion.xlsx", str(tmp_path / "r.xlsx"))
    assert len(pd.read_excel(tmp_path / "r.xlsx", sheet_name="Diferencias")) == 5


def test_si_falta_un_archivo_espera(s3):
    subir(s3, ["pedimentos.csv", "facturas.csv"])
    [resultado] = al_subir(aviso("entrada/2026-12-30/facturas.csv"), None)
    assert resultado["estado"] == "esperando"
    assert resultado["faltan"] == ["inventario.csv"]
    assert rutas(s3, "salida/") == []


def test_no_mezcla_carpetas(s3):
    subir(s3, ["pedimentos.csv", "facturas.csv"], "2026-12-30")
    subir(s3, ["inventario.csv"], "2026-12-31")
    [resultado] = al_subir(aviso("entrada/2026-12-31/inventario.csv"), None)
    assert resultado["faltan"] == ["facturas.csv", "pedimentos.csv"]


def test_entiende_carpetas_con_espacios(s3):
    subir(s3, carpeta="30 dic")
    [resultado] = al_subir(aviso("entrada/30+dic/facturas.csv"), None)
    assert resultado["reporte"] == "salida/30 dic/reporte_conciliacion.xlsx"


def test_varios_avisos_de_la_misma_carpeta_concilian_una_vez(s3):
    subir(s3)
    avisos = [aviso(f"entrada/2026-12-30/{a}")["Records"][0] for a in TODOS]
    assert len(al_subir({"Records": avisos}, None)) == 1


@pytest.mark.parametrize("ruta", [
    "salida/2026-12-30/reporte_conciliacion.xlsx",  # si no, el reporte se dispararía a sí mismo
    "salida/2026-12-30/facturas.csv",
    "entrada/facturas.csv",
    "entrada/2026-12-30/foto.png",
])
def test_ignora_lo_que_no_es_de_entrada(ruta):
    assert leer_ruta(ruta) is None


def test_un_csv_malo_hace_fallar_a_la_lambda(s3):
    subir(s3)
    s3.put_object(Bucket=BUCKET, Key="entrada/2026-12-30/facturas.csv", Body=b"otra,cosa\n1,2\n")
    with pytest.raises(KeyError):
        al_subir(aviso("entrada/2026-12-30/facturas.csv"), None)
    assert rutas(s3, "salida/") == []
