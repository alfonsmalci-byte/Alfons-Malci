# QA de importes en el resolvedor Termux 8.0.22

Referencia: `8fb8e8670996472fd11adf48d335ea17aa00534d`. Antes de promover el cambio, aplicar el parche únicamente al componente `luna_resolver.py` de la revisión compatible y ejecutar la suite completa en una copia sintética. El instalador 8.0.22 publicado no se ha modificado.

`python3 termux/qa/verificar_precios_822.py` usa el resolvedor original extraído del literal BASES sin ejecutar el instalador, comprueba los resultados sintéticos antes y después y coteja el parche. Los límites de RAM, el almacén, el verificador y las otras integraciones se sustituyen en esta prueba puntual; no acredita el conjunto de Termux o Telegram ni modifica el teléfono.

Una cantidad en memoria sin divisa no se interpreta como euros. No se convierte una cantidad como 1.200 euros en 1,20 EUR: se solicita introducir el importe sin agrupación de miles. El presupuesto, el precio unitario y la comparación mantienen dos decimales como máximo; no se restringen los decimales de cálculos no monetarios. No hay conversión de divisas o precios externos.

## Contrato de integración 8.0.25

La misma prueba extrae también el código exacto del integrador de 8.0.25 (`df76aaf114edb8dc8307667d6bd0c17871cb4364`). Los ocho casos atraviesan la ruta local una sola vez (evento del resolvedor y evento del enrutador); cualquier llamada a una ruta no esperada hace fallar el ensayo. La prueba incluye `1.200,50 EUR`, que no debe caer a una respuesta de conversación por no ajustarse al patrón anterior. No se ejecutan Telegram, modelos, ni módulos de red.

## Ensayo de preparación de la próxima actualización

`python3 termux/qa/verificar_preparacion_precios_825.py` reconstruye los archivos disponibles a partir del código público y los parches históricos con huellas verificadas. En un directorio temporal, ejecuta las funciones reales de preparación de 8.0.23, 8.0.24 y 8.0.25, sin invocar el instalador ni los servicios. Demuestra que 8.0.25 rechaza saltar desde 8.0.22, que el resolvedor no se reemplaza en esos tres pasos y que un descriptor de prueba con la corrección se prepara desde las huellas exactas de 8.0.25. Un resolvedor de otra revisión se rechaza sin escribir datos, incluyendo memoria y configuración sintéticas.

Este ensayo no reconstruyó siete bases históricas de código/pruebas del teléfono. No acredita la suite completa, el sellado, el reinicio o la restauración de los servicios. No incluye una versión para instalar ni sustituye la entrega nativa de Android.
