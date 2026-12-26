from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

from conciliador_importaciones.conciliacion import conciliar, leer_tablas

SALIDA = Path("datos/salida/reporte_conciliacion.xlsx")

# Un color por tipo de error, para ubicarlo de un vistazo
COLORES = {
    "Cantidad": "FCE4D6",
    "Valor": "FFF2CC",
    "No está en los dos": "F8CBAD",
    "Fracción": "DDEBF7",
}


def hacer_resumen(diferencias):
    """Hoja 1: cuántas partes tienen cada error."""
    resumen = (
        diferencias.groupby("error", sort=False)
        .agg(partes=("numero_parte", "nunique"), filas=("numero_parte", "size"))
        .reset_index()
    )
    return resumen.rename(columns={
        "error": "Error",
        "partes": "Partes con error",
        "filas": "Filas en el detalle",
    })


def hacer_detalle(diferencias):
    """Hoja 2: el detalle, con encabezados para gente y no para código."""
    return diferencias.rename(columns={
        "error": "Error",
        "pedimento": "Pedimento",
        "numero_parte": "Número de parte",
        "detalle": "Detalle",
    })


def dar_formato(hoja):
    """Encabezado oscuro y fijo, filtros, ancho de columnas y color por error."""
    for celda in hoja[1]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="1F2937")
        celda.alignment = Alignment(horizontal="center")

    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = hoja.dimensions

    for columna in hoja.columns:
        mas_largo = max(len(str(celda.value)) for celda in columna)
        hoja.column_dimensions[columna[0].column_letter].width = mas_largo + 4

    for fila in hoja.iter_rows(min_row=2):
        color = COLORES[fila[0].value]
        fila[0].fill = PatternFill("solid", fgColor=color)


def guardar(diferencias, salida=SALIDA):
    """Escribe el Excel con las 2 hojas."""
    salida.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(salida, engine="openpyxl") as archivo:
        hacer_resumen(diferencias).to_excel(archivo, sheet_name="Resumen", index=False)
        hacer_detalle(diferencias).to_excel(archivo, sheet_name="Diferencias", index=False)
        for hoja in archivo.sheets.values():
            dar_formato(hoja)


def main():
    pedimentos, facturas, inventario = leer_tablas()
    guardar(conciliar(pedimentos, facturas, inventario))
    print(f"Revisé {len(pedimentos)} renglones de pedimento")
    print(f"Reporte guardado en {SALIDA}")


if __name__ == "__main__":
    main()
