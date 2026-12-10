# LUNA AI AUTÓNOMA

Proyecto Android nativo e independiente: `org.luna.autonoma`. No reemplaza
`org.luna.client`, ni toca la Luna anterior, Termux, Telegram u Oracle. Esta
primera revisión está destinada a Android 15/ARM64. La aplicación no solicita
permiso de Internet.

## Alcance de la primera compilación

- Chat nativo, historial privado SQLite, utilidades locales de fecha, hora y
  cálculo, dictado y voz en español solo si hay recursos instalados sin red,
  importación de texto UTF-8 breve al borrador y copia cifrada de historial.
- Inferencia local con LiteRT-LM 0.16.1, CPU, máximo dos hilos y una única
  generación a la vez. Comprobaciones de RAM disponible, temperatura y batería
  antes de procesar. No contar RAM virtual como memoria física.
- Modelo de inicio: [Qwen2 0.5B Instruct de LiteRT Community](https://huggingface.co/litert-community/Qwen2-0.5B-Instruct/blob/6412f2b6afabca3cc299dcac80740dc856ef298d/Qwen2_0.5B_Instruct.litertlm)
  (647 MB, Apache 2.0). No va dentro del APK y no se descarga automáticamente.
  Se importa desde el selector privado de Android; solo se acepta la huella
  SHA-256 `0f01cc004b8eb62b92ba6be85ed05a248ba0d2f78af94c4949b313eccfb4c157`.
  Tras importar no se necesita Internet para inferencia.
- Cámara e imágenes: lectura OCR local de texto latino, no análisis visual. PDF:
  texto de documentos de confianza, no OCR de PDF escaneados. DOCX no incluido. La sección
  «Aplicaciones y herramientas» lista las utilidades locales reales. APIs
  externas, navegación, OAuth, OpenAPI/MCP, permisos y claves de proveedores no
  están implementados. No confundir la respuesta del modelo con una acción.
- Las pruebas JVM, compilación y lint no sustituyen apertura del APK, inferencia
  con un modelo válido, SQLite, voz o medición de memoria/temperatura en un
  Android físico. Los backups deben probarse antes de reemplazar datos o instalar.

## Firma y distribución

CI de esta rama construye un APK sin firmar. No se publica como instalable.
Conservar el ID; antes de la primera instalación, generar una única clave de
publicación, con respaldo cifrado verificable y custodia privada. Firmar tras
verificar los bytes, registrar solo la huella pública del certificado y probar
que una segunda versión con `versionCode` mayor actualiza sin perder memoria.
No usar la clave de depuración de un runner ni subir un almacén de firma, su
contraseña, credenciales, modelo, copia o historial a GitHub.
