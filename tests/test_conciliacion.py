import pandas as pd
import pytest

from conciliador_importaciones.conciliacion import (
    buscar_faltantes,
    buscar_fantasmas,
    buscar_fracciones,
    buscar_precios,
    conciliar,
    leer_tablas,
)


# Tablas chiquitas de una sola parte, donde todo cuadra.
# Cada prueba cambia solo lo que quiere romper.
def pedimento(parte="A-1", cantidad=10, valor=100.0, fraccion="1111.11.11", numero="P1"):
    return pd.DataFrame([{
        "pedimento": numero, "numero_parte": parte, "fraccion": fraccion,
        "cantidad": cantidad, "valor_usd": valor,
    }])


def factura(parte="A-1", cantidad=10, precio=10.0):
    return pd.DataFrame([{
        "pedimento": "P1", "numero_parte": parte,
        "cantidad": cantidad, "precio_unitario_usd": precio,
    }])


def almacen(parte="A-1", recibida=10):
    return pd.DataFrame([{
        "pedimento": "P1", "numero_parte": parte, "cantidad_recibida": recibida,
    }])


def test_si_todo_cuadra_no_hay_diferencias():
    assert conciliar(pedimento(), factura(), almacen()).empty


# Regla 1: cantidades
def test_faltan_piezas():
    resultado = buscar_faltantes(pedimento(cantidad=10), almacen(recibida=8))
    assert resultado["diferencia"].tolist() == [2]


def test_parte_que_nunca_llego_cuenta_como_cero():
    resultado = buscar_faltantes(pedimento("A-1"), almacen("OTRA"))
    assert resultado["cantidad_recibida"].tolist() == [0]
    assert resultado["diferencia"].tolist() == [10]


def test_el_detalle_no_lleva_decimales_en_las_piezas():
    resultado = conciliar(pedimento(), factura(), almacen("OTRA"))
    assert resultado["detalle"].tolist() == ["declaradas 10, recibidas 0"]


# Regla 2: valores. El pedimento siempre declara $100
@pytest.mark.parametrize("facturado, sale", [
    (100.00, False),   # igual
    (100.03, False),   # centavos de redondeo
    (101.00, False),   # justo en la tolerancia
    (101.01, True),    # un centavo arriba
    (99.00, False),    # justo en la tolerancia, cobrando de menos
    (98.99, True),     # cobraron de menos
])
def test_tolerancia_de_un_dolar(facturado, sale):
    resultado = buscar_precios(pedimento(valor=100.0), factura(cantidad=1, precio=facturado))
    assert (len(resultado) == 1) == sale


@pytest.mark.parametrize("segunda_cantidad, diferencias", [
    (5, []),        # 5 + 5 piezas de $10 = $100: cuadra
    (7, [20.0]),    # 5 + 7 piezas de $10 = $120: sobran $20
])
def test_parte_repartida_en_dos_facturas(segunda_cantidad, diferencias):
    facturas = pd.concat([factura(cantidad=5), factura(cantidad=segunda_cantidad)])
    resultado = buscar_precios(pedimento(valor=100.0), facturas)
    assert resultado["diferencia"].tolist() == diferencias


# Regla 3: partes que no están en los dos
def test_partes_en_un_solo_lado():
    resultado = buscar_fantasmas(pedimento("A-1"), factura("B-2"))
    donde = dict(zip(resultado["numero_parte"], resultado["donde_esta"]))
    assert donde == {"A-1": "solo en pedimento", "B-2": "solo en factura"}


def test_parte_fantasma_en_dos_facturas_sale_una_vez():
    facturas = pd.concat([factura("A-1"), factura("B-2"), factura("B-2")])
    assert buscar_fantasmas(pedimento("A-1"), facturas)["numero_parte"].tolist() == ["B-2"]


# Regla 4: fracciones
@pytest.mark.parametrize("segunda_fraccion, filas", [
    ("1111.11.11", 0),   # misma fracción en 2 pedimentos: está bien
    ("2222.22.22", 2),   # fracción distinta: salen los 2 pedimentos
])
def test_misma_parte_en_dos_pedimentos(segunda_fraccion, filas):
    pedimentos = pd.concat([
        pedimento(numero="P1"),
        pedimento(numero="P2", fraccion=segunda_fraccion),
    ])
    assert len(buscar_fracciones(pedimentos)) == filas


# Todo junto, con los CSV del proyecto
def test_datos_de_ejemplo():
    resultado = conciliar(*leer_tablas())
    assert list(zip(resultado["error"], resultado["numero_parte"])) == [
        ("Cantidad", "ARN-2045"),
        ("Valor", "TOR-M8"),
        ("No está en los dos", "BOL-30"),
        ("Fracción", "ARN-2045"),
        ("Fracción", "ARN-2045"),
    ]
