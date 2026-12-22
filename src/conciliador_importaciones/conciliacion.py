import pandas as pd

# Leer las 3 tablas
pedimentos = pd.read_csv("datos/entrada/pedimentos.csv")
facturas = pd.read_csv("datos/entrada/facturas.csv")
inventario = pd.read_csv("datos/entrada/inventario.csv")

# Lo que identifica cada renglón en las 3 tablas
LLAVE = ["pedimento", "numero_parte"]

# Regla 1: lo declarado contra lo que llegó al almacén
cruce = pedimentos.merge(inventario, on=LLAVE, how="left")
cruce["cantidad_recibida"] = cruce["cantidad_recibida"].fillna(0)
cruce["diferencia"] = cruce["cantidad"] - cruce["cantidad_recibida"]
faltantes = cruce[cruce["diferencia"] != 0]

print("Regla 1: cantidades que no cuadran")
print(faltantes[LLAVE + ["cantidad", "cantidad_recibida", "diferencia"]])

# Regla 2: el valor declarado contra lo que cobró el proveedor
TOLERANCIA_USD = 1

facturas["valor_facturado"] = facturas["cantidad"] * facturas["precio_unitario_usd"]
valores = pedimentos.merge(facturas[LLAVE + ["valor_facturado"]], on=LLAVE, how="inner")
valores["diferencia"] = (valores["valor_facturado"] - valores["valor_usd"]).round(2)
precios = valores[valores["diferencia"].abs() > TOLERANCIA_USD]

print("\nRegla 2: valores que no cuadran")
print(precios[LLAVE + ["valor_usd", "valor_facturado", "diferencia"]])

# Regla 3: partes que están en la factura o en el pedimento, pero no en los dos
presencia = pedimentos[LLAVE].merge(facturas[LLAVE], on=LLAVE, how="outer", indicator=True)
presencia["_merge"] = presencia["_merge"].map({
    "left_only": "solo en pedimento",
    "right_only": "solo en factura",
    "both": "en los dos",
})
fantasmas = presencia[presencia["_merge"] != "en los dos"].rename(columns={"_merge": "donde_esta"})

print("\nRegla 3: partes que no están en los dos lados")
print(fantasmas)

# Regla 4: la misma parte declarada con fracciones distintas
cuantas = pedimentos.groupby("numero_parte")["fraccion"].transform("nunique")
fracciones = pedimentos[cuantas > 1]

print("\nRegla 4: partes con más de una fracción")
print(fracciones[LLAVE + ["fraccion"]])

# Juntar las 4 reglas en una sola tabla: qué regla falló y el detalle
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

COLUMNAS = ["error"] + LLAVE + ["detalle"]
diferencias = pd.concat(
    [tabla[COLUMNAS] for tabla in (faltantes, precios, fantasmas, fracciones)],
    ignore_index=True,
)

print("\nTabla de diferencias")
print(diferencias.to_string())
