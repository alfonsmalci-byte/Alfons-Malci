# LUNA Files · fase 1

Aplicación Android independiente, org.luna.files. No modifica Installer ni Luna. Objetivo Android 15 (API 35). No solicita Internet ni acceso a todos los archivos.

- **Explorar:** selecciona una subcarpeta en el selector de Android. Solo puede leer y, si el proveedor lo permite, escribir dentro de las carpetas autorizadas. Busca por nombre/extensión, no por contenido. Limita la búsqueda a 320 elementos y seis niveles de carpetas. Los filtros agrupan documentos, imágenes, vídeo, APK, comprimidos y modelos.
- **Duplicados:** compara SHA-256 y tamaño real. Solo reporta coincidencias; nunca elimina duplicados. Límite de 32 MiB por archivo y 96 MiB de lecturas declaradas, con las omisiones a la vista.
- **Inspección:** lee metadatos APK con la API de Android o hasta 24 bytes de cabecera de un modelo. No instala APK, no ejecuta modelos ni garantiza compatibilidad.
- **Copiar, renombrar y compartir:** ninguna operación pretende sobrescribir. Copia a un archivo temporal nuevo, vuelve a leerlo para verificar SHA-256 y solo entonces intenta aplicarle el nombre final. Comparte con el selector de Android y acceso de lectura. Algunos proveedores no admiten creación o renombrado seguro. Un fallo de proveedor puede dejar la copia temporal visible; el original no se borra.
- **Mover y papelera:** se exige una copia de destino o recuperación verificada antes de presentar la confirmación separada **Quitar original**. Al confirmar, vuelve a comprobar ambas huellas, la pertenencia al directorio y la respuesta del proveedor. Nunca elimina carpetas. Cancelar conserva ambos archivos. No es la papelera del proveedor.
- **Papelera y copias:** el respaldo privado de la app se conserva al cerrarla y se puede restaurar en una carpeta elegida, sin sobrescribir. Máximo 64 MiB por archivo y 192 MiB en total. Desinstalar la app elimina las copias privadas. No hay sincronización de nube.
- **Almacenamiento:** muestra espacio del volumen local de la app y tamaños informados de los archivos visibles, no de todo el dispositivo.

JDK 17 y Gradle 8.11.1: gradle :app:testDebugUnitTest :app:lintRelease :app:assembleRelease. No incluye llaves de firma.
