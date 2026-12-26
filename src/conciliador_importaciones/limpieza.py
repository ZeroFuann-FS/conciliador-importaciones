import pandas as pd

RUTA = "datos/sucios/facturas_sucio.csv"


def leer_sucio(ruta=RUTA):
    """Lee el CSV (utf-8-sig se come el BOM que mete OnlyOffice)."""
    return pd.read_csv(ruta, encoding="utf-8-sig")


def limpiar(df):
    """Regresa una copia limpia de las facturas, sin tocar la original."""
    df = df.copy()

    # Limpiar los nombres de las columnas
    df.columns = (
        df.columns
        .str.strip()                # 1. quita espacios de los lados
        .str.lower()                # 2. todo a minúsculas
        .str.replace(" ", "_")      # 3. espacio → guion bajo
    )

    # Quitar filas vacías y duplicadas
    df = df.dropna(how="all")       # tira las filas donde TODO está vacío
    df = df.drop_duplicates()       # tira las filas repetidas idénticas

    # Limpiar texto: número de parte y pedimento
    df["numero_parte"] = df["numero_parte"].str.strip().str.upper()
    df["pedimento"] = df["pedimento"].str.split().str.join(" ")

    # Convertir cantidad y precio a números
    df["cantidad"] = df["cantidad"].str.replace(",", "").astype(int)
    df["precio_unitario_usd"] = (
        df["precio_unitario_usd"]
        .str.replace("$", "")
        .astype(float)
    )

    # Convertir la fecha (viene MM-DD-YY)
    df["fecha"] = pd.to_datetime(df["fecha"], format="%m-%d-%y")
    return df


def main():
    sucio = leer_sucio()
    print("Filas al leer:", len(sucio))
    limpio = limpiar(sucio)
    print("Filas después:", len(limpio))
    print(limpio)
    print(limpio.dtypes)


if __name__ == "__main__":
    main()
