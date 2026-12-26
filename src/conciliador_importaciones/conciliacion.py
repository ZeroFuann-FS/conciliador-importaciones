import pandas as pd

# Lo que identifica cada renglón en las 3 tablas
LLAVE = ["pedimento", "numero_parte"]
COLUMNAS = ["error"] + LLAVE + ["detalle"]
TOLERANCIA_USD = 1


def leer_tablas(carpeta="datos/entrada"):
    """Lee los 3 CSV."""
    pedimentos = pd.read_csv(f"{carpeta}/pedimentos.csv")
    facturas = pd.read_csv(f"{carpeta}/facturas.csv")
    inventario = pd.read_csv(f"{carpeta}/inventario.csv")
    return pedimentos, facturas, inventario


def buscar_faltantes(pedimentos, inventario):
    """Regla 1: lo declarado contra lo que llegó al almacén."""
    cruce = pedimentos.merge(inventario, on=LLAVE, how="left")
    cruce["cantidad_recibida"] = cruce["cantidad_recibida"].fillna(0).astype(int)
    cruce["diferencia"] = cruce["cantidad"] - cruce["cantidad_recibida"]
    return cruce[cruce["diferencia"] != 0]


def buscar_precios(pedimentos, facturas):
    """Regla 2: el valor declarado contra lo que cobró el proveedor."""
    facturas = facturas.assign(
        valor_facturado=facturas["cantidad"] * facturas["precio_unitario_usd"]
    )
    # La misma parte puede venir repartida en varias facturas: primero se suman
    totales = facturas.groupby(LLAVE, as_index=False)["valor_facturado"].sum()
    valores = pedimentos.merge(totales, on=LLAVE, how="inner")
    valores["diferencia"] = (valores["valor_facturado"] - valores["valor_usd"]).round(2)
    return valores[valores["diferencia"].abs() > TOLERANCIA_USD]


def buscar_fantasmas(pedimentos, facturas):
    """Regla 3: partes que están en la factura o en el pedimento, pero no en los dos."""
    # Sin repetidas, para que una parte en 2 facturas salga una sola vez
    facturadas = facturas[LLAVE].drop_duplicates()
    presencia = pedimentos[LLAVE].merge(facturadas, on=LLAVE, how="outer", indicator=True)
    presencia["_merge"] = presencia["_merge"].map({
        "left_only": "solo en pedimento",
        "right_only": "solo en factura",
        "both": "en los dos",
    })
    return presencia[presencia["_merge"] != "en los dos"].rename(columns={"_merge": "donde_esta"})


def buscar_fracciones(pedimentos):
    """Regla 4: la misma parte declarada con fracciones distintas."""
    cuantas = pedimentos.groupby("numero_parte")["fraccion"].transform("nunique")
    return pedimentos[cuantas > 1]


def juntar(faltantes, precios, fantasmas, fracciones):
    """Junta las 4 reglas en una sola tabla: qué regla falló y el detalle."""
    faltantes = faltantes.assign(
        error="Cantidad",
        detalle="declaradas " + faltantes["cantidad"].astype(str)
        + ", recibidas " + faltantes["cantidad_recibida"].astype(str),
    )
    precios = precios.assign(
        error="Valor",
        detalle="declarado $" + precios["valor_usd"].astype(str)
        + ", facturado $" + precios["valor_facturado"].astype(str),
    )
    fantasmas = fantasmas.assign(error="No está en los dos", detalle=fantasmas["donde_esta"])
    fracciones = fracciones.assign(error="Fracción", detalle=fracciones["fraccion"])
    return pd.concat(
        [tabla[COLUMNAS] for tabla in (faltantes, precios, fantasmas, fracciones)],
        ignore_index=True,
    )


def conciliar(pedimentos, facturas, inventario):
    """Corre las 4 reglas y regresa la tabla de diferencias."""
    return juntar(
        buscar_faltantes(pedimentos, inventario),
        buscar_precios(pedimentos, facturas),
        buscar_fantasmas(pedimentos, facturas),
        buscar_fracciones(pedimentos),
    )


def main():
    pedimentos, facturas, inventario = leer_tablas()

    print("Regla 1: cantidades que no cuadran")
    faltantes = buscar_faltantes(pedimentos, inventario)
    print(faltantes[LLAVE + ["cantidad", "cantidad_recibida", "diferencia"]])

    print("\nRegla 2: valores que no cuadran")
    precios = buscar_precios(pedimentos, facturas)
    print(precios[LLAVE + ["valor_usd", "valor_facturado", "diferencia"]])

    print("\nRegla 3: partes que no están en los dos lados")
    print(buscar_fantasmas(pedimentos, facturas))

    print("\nRegla 4: partes con más de una fracción")
    print(buscar_fracciones(pedimentos)[LLAVE + ["fraccion"]])

    print("\nTabla de diferencias")
    print(conciliar(pedimentos, facturas, inventario).to_string())


if __name__ == "__main__":
    main()
