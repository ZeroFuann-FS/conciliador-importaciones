# Errores a propósito

Datos 100 % inventados. Estos son los errores que el conciliador debe encontrar.

## Deben salir
1. **Faltante**: inventario.csv, pedimento 6000123, ARN-2045. Se declararon 500 y llegaron 480.
2. **Precio distinto**: facturas.csv, pedimento 6000241, TOR-M8. La factura cobra $0.15 por pieza ($900) y el pedimento declara $720. Diferencia de $180.
3. **Parte fantasma**: facturas.csv, pedimento 6000241, BOL-30. Viene en la factura pero no está en el pedimento ni en el inventario.
4. **Fracción inconsistente**: pedimentos.csv, ARN-2045. En el pedimento 6000123 tiene la fracción 8544.30.02 y en el 6000187 tiene 8544.42.99.

## No deben salir
5. **Diferencia de centavos**: pedimentos.csv, pedimento 6000241, SEN-07. El pedimento dice $2,760.03 y la factura da $2,760.00. Son 3 centavos de redondeo y están dentro de la tolerancia.

