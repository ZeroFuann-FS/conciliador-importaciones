"""La conciliación en AWS: cuando ya están los 3 CSV en S3, Lambda concilia y deja ahí el Excel."""
import tempfile
from pathlib import Path
from urllib.parse import unquote_plus

import boto3

from conciliador_importaciones.conciliacion import conciliar, leer_tablas
from conciliador_importaciones.reporte import guardar

ARCHIVOS = {"pedimentos.csv", "facturas.csv", "inventario.csv"}


def leer_ruta(ruta):
    """De entrada/2026-12-30/facturas.csv saca 2026-12-30, o None si no es uno de los 3 CSV."""
    partes = ruta.split("/")
    if len(partes) == 3 and partes[0] == "entrada" and partes[2] in ARCHIVOS:
        return partes[1]
    return None


def faltan(s3, bucket, carpeta):
    """Cuáles de los 3 CSV todavía no se suben a esa carpeta."""
    prefijo = f"entrada/{carpeta}/"
    lista = s3.list_objects_v2(Bucket=bucket, Prefix=prefijo).get("Contents", [])
    return ARCHIVOS - {objeto["Key"].removeprefix(prefijo) for objeto in lista}


def conciliar_carpeta(s3, bucket, carpeta):
    """Baja los 3 CSV, concilia y sube el Excel."""
    pendientes = faltan(s3, bucket, carpeta)
    if pendientes:
        return {"carpeta": carpeta, "estado": "esperando", "faltan": sorted(pendientes)}

    # En Lambda solo se puede escribir en /tmp; esta carpeta se borra sola al terminar
    with tempfile.TemporaryDirectory() as temporal:
        for archivo in ARCHIVOS:
            s3.download_file(bucket, f"entrada/{carpeta}/{archivo}", f"{temporal}/{archivo}")
        diferencias = conciliar(*leer_tablas(temporal))
        excel = Path(temporal) / "reporte.xlsx"
        guardar(diferencias, excel)
        # Va en salida/ y no en entrada/, para que el reporte no vuelva a disparar la Lambda
        destino = f"salida/{carpeta}/reporte_conciliacion.xlsx"
        s3.upload_file(str(excel), bucket, destino)

    return {
        "carpeta": carpeta,
        "estado": "conciliado",
        "total_diferencias": len(diferencias),
        "reporte": destino,
    }


def al_subir(evento, contexto):
    """Lo que ejecuta Lambda. S3 le avisa en `evento` qué archivos se subieron."""
    s3 = boto3.client("s3")
    carpetas = set()
    for aviso in evento.get("Records", []):
        # S3 manda la ruta codificada: un espacio llega como +
        carpeta = leer_ruta(unquote_plus(aviso["s3"]["object"]["key"]))
        if carpeta:
            carpetas.add((aviso["s3"]["bucket"]["name"], carpeta))

    # Si algo truena no se atrapa: así Lambda lo marca como fallido y lo reintenta
    resultados = [conciliar_carpeta(s3, bucket, carpeta) for bucket, carpeta in sorted(carpetas)]
    print(resultados)
    return resultados
