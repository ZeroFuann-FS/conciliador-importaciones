USE conciliador;
GO
-- 1. Faltantes: lo declarado en el pedimento no coincide con lo que llegó al inventario
SELECT p.pedimento,
       p.numero_parte,
       p.cantidad      AS declarada,
       i.cantidad_recibida  AS recibida,
       p.cantidad - i.cantidad_recibida        AS diferencia
FROM pedimentos p
JOIN inventario i
  ON  p.pedimento    = i.pedimento
  AND p.numero_parte = i.numero_parte
WHERE i.cantidad_recibida <> p.cantidad;

-- 2. Precio distinto: el valor del pedimento no coincide con lo que cobra la factura
SELECT p.pedimento,
       p.numero_parte,
       p.valor_usd,
       f.cantidad * f.precio_unitario_usd AS total_factura,
       p.valor_usd - (f.cantidad * f.precio_unitario_usd) AS diferencia

FROM pedimentos p
JOIN facturas f
  ON  p.pedimento    = f.pedimento
  AND p.numero_parte = f.numero_parte
WHERE ABS((f.cantidad * f.precio_unitario_usd)-p.valor_usd)>1; 

-- 3. Parte fantasma: viene en la factura pero no está en el pedimento
SELECT f.factura,
       f.pedimento,
       f.numero_parte,
       p.numero_parte AS en_pedimento
FROM facturas f
LEFT JOIN pedimentos p
  ON  f.pedimento    = p.pedimento
  AND f.numero_parte = p.numero_parte
WHERE p.numero_parte IS NULL;

-- 4. Fracción inconsistente: la misma parte con distinta fracción en diferentes pedimentos
SELECT numero_parte,
       COUNT(DISTINCT fraccion) AS fracciones_distintas
FROM pedimentos
GROUP BY numero_parte
HAVING COUNT(DISTINCT fraccion) > 1;