# Comprobación local de transición v3 → v4

Este chequeo no genera, firma ni publica archivos. No usa claves privadas.
Trabaja sobre copias locales, incluidos pares JSON/firma que se hayan leído de
GitHub si se quiere verificar lo servido. No comprueba qué versión recibe un
teléfono ni acredita por sí solo el orden efectivo de publicación.

1. Pasar los verificadores de par (revisado/sellado) por separado a Installer
   y Luna. No sustituir esa prueba comparando solo identidad y certificado.
2. Conservar como referencia el par v3 público del 14 de diciembre. Los dos
   bytestrings se fijan por SHA-256; es válido como referencia histórica,
   aunque caduque. Preparar un v3 firmado vigente con sólo Files y Control
   intactos y el puente 1.1.3. Pasar este preflight sin argumentos de v4.
3. Preparar el v4 con esos tres registros idénticos y Luna adicional.
   Pasar el preflight con los cuatro archivos del nuevo catálogo y la referencia.
4. Antes de anunciar disponibilidad, contrastar en el origen ambos pares
   completos (no se confía en un nombre de archivo o en una sola respuesta), los
   APK y el camino v3 con Installer 1.1.2 y v4 con Installer 1.1.3.
   Mantener v4 ausente hasta esa transición. Un JSON v4 existente con firma
   ausente, antigua o inválida **no** vuelve a v3. No reemplazar sólo un
   archivo de un catálogo vivo esperando que los clientes acepten el par
   mezclado. Este verificador no demuestra un mecanismo atómico para rotar v3.

```sh
python3 release/verify-catalog-transition.py \
  --archived-v3 old-v3.json old-v3.sig \
  --bridge-v3 bridge-v3.json bridge-v3.sig \
  --tools /ruta/build-tools/35.0.0 --installer-apk LUNA-Installer.apk \
  --candidate-v4 new-v4.json new-v4.sig --luna-apk Luna.apk
```

Para las pruebas, guardar la pareja pública v3 fijada en el directorio de
fixture como `live.json` y `live.sig`. Ejecutar
`python3 release/test_catalog_transition_qa.py /ruta/fixture`. Además de
autenticar el v3 real, genera una clave de prueba temporal para los casos
sintéticos de transición; esa clave no es aceptada por el CLI de producción.
No se prueban APK de propietario ni la disponibilidad de su firma.
