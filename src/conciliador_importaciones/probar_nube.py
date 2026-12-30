"""Corre la Lambda en esta computadora con un S3 simulado (moto). No usa cuenta de AWS ni cobra."""
from pathlib import Path

import boto3
from moto import mock_aws

from conciliador_importaciones.nube import al_subir

BUCKET = "conciliador-de-prueba"
CARPETA = "2026-12-30"
SALIDA = Path("datos/salida/reporte_nube.xlsx")


def aviso(ruta, bucket=BUCKET):
    """El mensaje que S3 le manda a Lambda, solo con lo que usamos."""
    return {"Records": [{"s3": {"bucket": {"name": bucket}, "object": {"key": ruta}}}]}


@mock_aws
def main():
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=BUCKET)

    for archivo in ("pedimentos.csv", "facturas.csv", "inventario.csv"):
        ruta = f"entrada/{CARPETA}/{archivo}"
        s3.upload_file(f"datos/entrada/{archivo}", BUCKET, ruta)
        print(f"Subí {archivo}")
        # moto simula S3, pero no dispara la Lambda: aquí la llamamos nosotros
        resultado = al_subir(aviso(ruta), None)[0]

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    s3.download_file(BUCKET, resultado["reporte"], str(SALIDA))
    print(f"Reporte guardado en {SALIDA}")


if __name__ == "__main__":
    main()
