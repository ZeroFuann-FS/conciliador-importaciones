# Conceptos de comercio exterior para el conciliador

Notas de estudio. Están simplificadas para entender el problema que resuelve el proyecto; para algo oficial hay que ir a la Ley Aduanera, las Reglas Generales de Comercio Exterior y el Decreto IMMEX.

## La historia en un ejemplo

Una maquiladora de Saltillo le compra 500 arneses a un proveedor de Texas. Los mete a México, los ensambla dentro de asientos de coche y exporta los asientos.

```
Proveedor (EUA)  →  Aduana  →  Almacén de la maquiladora  →  Producción  →  Exportación
   FACTURA         PEDIMENTO       INVENTARIO (Anexo 24)                   PEDIMENTO de salida
```

Cada flecha genera un documento, y todos tienen que contar la misma historia.

---

## IMMEX

**Industria Manufacturera, Maquiladora y de Servicios de Exportación.** Es un programa del gobierno para empresas que importan insumos, los transforman y exportan el producto.

- **El beneficio**: puede importar los insumos de forma **temporal** sin pagar el impuesto de importación (IGI). Con la certificación en IVA e IEPS tampoco desembolsa el IVA, porque recibe un crédito fiscal.
- **La condición**: tiene que exportar esos insumos ya transformados, o regresarlos, dentro de un plazo. La regla general es de **18 meses**.
- **El riesgo**: si no puede demostrar que lo que entró salió, el SAT asume que lo vendió en México sin pagar impuestos. Le cobra IGI, IVA, multas y recargos, y en casos graves le cancela el programa.

Por eso una empresa IMMEX vive de **demostrar** con papeles qué entró y qué salió.

## Pedimento

El documento oficial que se presenta en la aduana por cada operación de importación o exportación. Es **"lo que le dijiste al gobierno"**: qué mercancía, cuánta, cuánto vale, su fracción arancelaria y qué impuestos se pagaron.

- Lo tramita un **agente aduanal**, que tiene un número de **patente**.
- **El número tiene 15 dígitos**, por ejemplo `26 24 3912 6000123`:

  | Parte | Ejemplo | Qué es |
  |---|---|---|
  | Año | `26` | 2026 |
  | Aduana | `24` | En qué aduana se tramitó |
  | Patente | `3912` | El agente aduanal |
  | Consecutivo | `6000123` | Número de operación de ese agente en el año |

- **La clave de pedimento** dice qué tipo de operación es. Algunas comunes en IMMEX: `IN` (importación temporal para transformar), `RT` (retorno o exportación de lo transformado) y `V1` (transferencias virtuales entre empresas sin que la mercancía cruce la frontera).
- **La fecha de pago** es cuando se pagan las contribuciones. A partir de ahí la mercancía puede cruzar.

## Fracción arancelaria

El código que **clasifica** cada mercancía, según la tarifa de la Ley de los Impuestos Generales de Importación y de Exportación (TIGIE). Sale del Sistema Armonizado, que se usa en casi todo el mundo.

```
8544 . 30 . 02  +  NICO 01
  │      │    │        └─ 2 dígitos extra para estadística (desde 2020)
  │      │    └─ fracción (8 dígitos en total)
  │      └─ subpartida
  └─ capítulo (85) y partida (8544)
```

- **De la fracción depende** cuánto impuesto pagas, si necesitas permisos y si hay cupos o restricciones.
- **Por eso es un error grave** que la misma pieza (el mismo número de parte) tenga fracciones distintas en dos pedimentos: o una está mal clasificada o alguien está pagando menos impuesto del que debe.

## Factura comercial

Lo que te da quien te vende: qué te vendió, cuántas piezas y el **precio por unidad**. Es la base para calcular el valor de la mercancía.

En la vida real, el **valor en aduana** no siempre es igual a la factura, porque se le pueden sumar fletes, seguros y otros cargos hasta la frontera. En este proyecto lo simplificamos: valor del pedimento = cantidad × precio de la factura.

- **COVE** (Comprobante de Valor Electrónico): la versión electrónica de la factura que se transmite a la aduana y se liga al pedimento.

## Anexo 24

El **Sistema de Control de Inventarios Automatizado** que el SAT obliga a tener a las empresas IMMEX. Su nombre viene de que está en el Anexo 24 de las Reglas Generales de Comercio Exterior.

- Registra cada **entrada** (qué llegó y en qué pedimento) y cada **salida**.
- A cada salida (exportación) se le **"descarga"** de una entrada, para demostrar que lo importado se fue. A eso se le llama **descargo**.
- Para saber de qué entrada se descarga se usa normalmente **PEPS** (primeras entradas, primeras salidas): lo primero que entró es lo primero que se considera exportado.
- Si el Anexo 24 no cuadra con los pedimentos, la empresa no puede demostrar nada ante el SAT.

En Grupo SH también vas a oír del **Anexo 31**, el sistema que controla los créditos de IVA e IEPS de las empresas certificadas. Es el primo del Anexo 24.

## Conciliar

**Cruzar fuentes que deberían decir lo mismo y encontrar dónde no cuadran.** En este proyecto son tres:

| Fuente | Dice |
|---|---|
| Factura | "Te vendí 500 arneses a $25" |
| Pedimento | "Declaré 500 arneses por $12,500" |
| Inventario | "Recibí 500 arneses" |

Si cuadran, todo bien. Si no, hay que investigar **antes** de que lo encuentre el SAT en una auditoría.

### Llave y valor a comparar

- **Llave**: lo que sirve para **unir** dos renglones de fuentes distintas. Tiene que ser idéntica en los dos lados y existir en el mundo real. Aquí es **número de pedimento + número de parte**.
- **Valor a comparar**: lo que **revisas** una vez unidos, como la cantidad, el precio o el valor.
- **Regla**: unes por lo que identifica y comparas lo que puede estar mal. Si unes por precio y el precio está mal, ni siquiera encuentras el renglón y el error se esconde.

### Tipos de diferencia

| Diferencia | Qué significa |
|---|---|
| **Faltante** | Llegó menos de lo declarado. El SAT asume que lo vendiste sin pagar impuestos. |
| **Sobrante** | Llegó más de lo declarado: entró mercancía sin declarar. |
| **Diferencia de valor** | El precio de la factura no cuadra con el valor declarado: se pagaron impuestos sobre un valor equivocado. |
| **Parte no declarada** | Está en la factura pero no en el pedimento. |
| **Fracción inconsistente** | La misma pieza clasificada distinto en dos pedimentos. |
| **Fecha imposible** | Entró al almacén antes de pagar el pedimento: dato mal capturado. |
| **Duplicado** | El mismo renglón dos veces: cuentas doble. |

### Tolerancia

Un margen dentro del cual una diferencia **no** se reporta, por ejemplo menos de $1 USD. Existe porque el tipo de cambio y los redondeos generan diferencias de centavos que no son errores reales. Sin tolerancia, un archivo de 5,000 renglones escupe cientos de alertas falsas y nadie le hace caso al reporte.

## Otros términos que vas a oír

| Término | Qué es |
|---|---|
| **Agente aduanal** | La persona con patente que tramita los pedimentos. |
| **IGI** | Impuesto General de Importación, el arancel. |
| **IVA** | En importación, 16 % sobre el valor en aduana más el IGI. |
| **DTA** | Derecho de Trámite Aduanero, una cuota por usar la aduana. |
| **Tipo de cambio** | Para convertir dólares a pesos se usa el oficial que publica el Banco de México en el DOF. Aquí nacen muchas diferencias de centavos. |
| **Número de parte** | El código interno de cada pieza, como `ARN-2045`. |
| **Retorno** | Sacar del país lo que entró temporalmente, transformado o no. |

## Lección práctica: los datos llegan sucios

Al editar los CSV con OnlyOffice pasaron dos cosas:

1. **Volteó las fechas**: `2026-11-04` se guardó como `11-04-26`. Ya no se sabe si es 4 de noviembre o 11 de abril.
2. **Metió un BOM**, un carácter invisible al inicio del archivo. Algunos programas leen la primera columna como `﻿fecha_entrada` en vez de `fecha_entrada`.

Los Excel de los clientes llegan así. Por eso, antes de conciliar, siempre hay que **limpiar**: fechas en un solo formato, sin espacios de más, sin duplicados y con los tipos correctos.

Regla: **los CSV se editan con un editor de texto, nunca con una hoja de cálculo.**

---

## Preguntas de repaso

1. ¿Qué beneficio da IMMEX y qué condición pone?
2. ¿Qué es un pedimento y qué significan las 4 partes de su número?
3. ¿Por qué es grave que una pieza tenga dos fracciones arancelarias distintas?
4. ¿Qué es el Anexo 24 y qué es un descargo?
5. Si en el inventario hay **menos** piezas que en el pedimento, ¿qué asume el SAT?
6. ¿Cuál es la llave para unir factura, pedimento e inventario? ¿Por qué no se puede unir por precio?
7. ¿Para qué sirve la tolerancia?
8. ¿Por qué el valor en aduana puede ser distinto al total de la factura?

<details>
<summary>Respuestas</summary>

1. Importar insumos temporalmente sin pagar IGI (y sin desembolsar IVA si está certificada), con la condición de exportarlos transformados en un plazo, normalmente 18 meses.
2. El documento que se presenta en la aduana por cada operación. Año, aduana, patente del agente y consecutivo.
3. Porque de la fracción dependen los impuestos y permisos: una de las dos está mal y se pudo pagar menos impuesto del debido.
4. El sistema de inventarios que el SAT exige a las empresas IMMEX. Un descargo es ligar una salida (exportación) con la entrada (importación) de la que salió.
5. Que esa mercancía se vendió en México sin pagar impuestos. Cobra IGI, IVA, multas y recargos.
6. Número de pedimento + número de parte. El precio es justo lo que se quiere revisar: si está mal, el renglón no se encuentra y el error se esconde.
7. Para ignorar diferencias de centavos por tipo de cambio y redondeo, y que el reporte solo muestre errores reales.
8. Porque al valor de la factura se le pueden sumar fletes, seguros y otros cargos hasta la frontera.

</details>
