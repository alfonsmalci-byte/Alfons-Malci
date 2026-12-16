# QA de importes en el resolvedor Termux 8.0.22

Referencia: `8fb8e8670996472fd11adf48d335ea17aa00534d`. Antes de promover el cambio, aplicar el parche únicamente al componente `luna_resolver.py` de la revisión compatible y ejecutar la suite completa en una copia sintética. El instalador 8.0.22 publicado no se ha modificado.

`python3 termux/qa/verificar_precios_822.py` usa el resolvedor original extraído del literal BASES sin ejecutar el instalador, comprueba los resultados sintéticos antes y después y coteja el parche. Los límites de RAM, el almacén, el verificador y las otras integraciones se sustituyen en esta prueba puntual; no acredita el conjunto de Termux o Telegram ni modifica el teléfono.

Una cantidad en memoria sin divisa no se interpreta como euros. No se convierte una cantidad como 1.200 euros en 1,20 EUR: se solicita introducir el importe sin agrupación de miles. El presupuesto, el precio unitario y la comparación mantienen dos decimales como máximo; no se restringen los decimales de cálculos no monetarios. No hay conversión de divisas o precios externos.
