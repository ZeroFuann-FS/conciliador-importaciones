import pandas as pd

from conciliador_importaciones.conciliacion import conciliar, leer_tablas
from conciliador_importaciones.reporte import guardar


# tmp_path es una carpeta temporal que da pytest: así no se pisa el reporte real
def test_el_excel_trae_las_dos_hojas(tmp_path):
    ruta = tmp_path / "salida" / "reporte.xlsx"
    guardar(conciliar(*leer_tablas()), ruta)

    hojas = pd.read_excel(ruta, sheet_name=None)
    assert list(hojas) == ["Resumen", "Diferencias"]
    assert len(hojas["Diferencias"]) == 5

    resumen = hojas["Resumen"].set_index("Error")
    assert resumen.loc["Fracción"].tolist() == [1, 2]   # 1 parte, 2 filas


def test_sin_diferencias_tambien_se_genera(tmp_path):
    ruta = tmp_path / "reporte.xlsx"
    guardar(conciliar(*leer_tablas()).head(0), ruta)
    assert pd.read_excel(ruta, sheet_name="Diferencias").empty
