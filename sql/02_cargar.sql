USE conciliador;
GO

DELETE FROM dbo.facturas;
BULK INSERT dbo.facturas
FROM '/datos/facturas.csv'
WITH (
    FORMAT = 'CSV',     -- entiende comas y comillas
    FIRSTROW = 2        -- se salta la fila 1 (los encabezados)
);
GO

DELETE FROM dbo.pedimentos;
BULK INSERT dbo.pedimentos
FROM '/datos/pedimentos.csv'
WITH (
    FORMAT = 'CSV',     -- entiende comas y comillas
    FIRSTROW = 2        -- se salta la fila 1 (los encabezados)
);
GO

DELETE FROM dbo.inventario;
BULK INSERT dbo.inventario
FROM '/datos/inventario.csv'
WITH (
    FORMAT = 'CSV',     -- entiende comas y comillas
    FIRSTROW = 2        -- se salta la fila 1 (los encabezados)
);
GO

SELECT COUNT(*) AS pedimentos FROM dbo.pedimentos;
SELECT COUNT(*) AS facturas   FROM dbo.facturas;
SELECT COUNT(*) AS inventario FROM dbo.inventario;
GO