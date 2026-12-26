import pandas as pd

from conciliador_importaciones.limpieza import leer_sucio, limpiar


def test_el_archivo_sucio_queda_igual_al_limpio():
    esperado = pd.read_csv("datos/entrada/facturas.csv", parse_dates=["fecha"])
    resultado = limpiar(leer_sucio()).reset_index(drop=True)
    pd.testing.assert_frame_equal(resultado, esperado, check_dtype=False)
