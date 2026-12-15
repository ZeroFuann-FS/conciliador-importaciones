USE conciliador;
GO

IF OBJECT_ID('pedimentos') IS NULL
CREATE TABLE pedimentos (
    pedimento VARCHAR(20) NOT NULL,
    fecha_pago DATE NOT NULL,
    numero_parte VARCHAR (30) NOT NULL,
    fraccion VARCHAR (20) NOT NULL,
    cantidad INT NOT NULL CHECK (cantidad>0),
    valor_usd DECIMAL (18,2) NOT NULL CHECK (valor_usd >=0),

    PRIMARY KEY (pedimento,numero_parte)
);

GO

IF OBJECT_ID('facturas') IS NULL
CREATE TABLE facturas (
    factura VARCHAR(20) NOT NULL,
    proveedor VARCHAR(40) NOT NULL,
    fecha DATE NOT NULL,
    pedimento VARCHAR (20) NOT NULL,
    numero_parte VARCHAR(30) NOT NULL,
    cantidad INT NOT NULL CHECK (cantidad > 0),
    precio_unitario_usd DECIMAL(18,4) NOT NULL CHECK (precio_unitario_usd >= 0),

    PRIMARY KEY (factura,numero_parte)
);

GO

IF OBJECT_ID('inventario') IS NULL
CREATE TABLE inventario (
    fecha_entrada DATE NOT NULL,
    pedimento VARCHAR(20) NOT NULL,
    numero_parte VARCHAR(30) NOT NULL,
    cantidad_recibida INT NOT NULL CHECK (cantidad_recibida >= 0),
    PRIMARY KEY (pedimento,numero_parte)
);

GO