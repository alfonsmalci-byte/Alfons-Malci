# LUNA Control · Android

Aplicación independiente org.luna.control (Android 11+, objetivo 15). No instala otras aplicaciones, no lee archivos ni notificaciones del sistema, no usa cuentas ni credenciales.

- Consulta explícita de la incidencia pública #3, comentarios limitados, ejecuciones recientes y releases del repositorio alfonsmalci-byte/Alfons-Malci por HTTPS. GitHub se trata como evidencia de la fuente, no como prueba de instalación real; las atribuciones son las cuentas visibles. No lee chats privados.
- Historial y última evidencia en SQLite. Cada error de origen se distingue de una respuesta sin registros; no borra el resultado anterior. Tareas se toman de la incidencia y sus casillas explícitas. Se conservan las entradas locales entre reinicios, no tras desinstalar.
- Estado de las aplicaciones a partir de las versiones que Android informa. Historial de Installer opcional por ContentProvider de solo lectura (org.luna.installer.controlhistory/events) con ambas firmas comprobadas; si falta el proveedor o la autorización, se muestra el motivo sin inventar historial.
- Avisos propios de nuevas releases y errores posteriores a una consulta exitosa; revisiones automáticas diarias/semanales opcionales, solo en redes no medidas. Sin redirecciones arbitrarias, descargas de APK ni publicación automática.
- JDK 17, Gradle 8.11.1: gradle :app:testDebugUnitTest :app:lintRelease :app:assembleRelease. No contiene llaves de firma.
