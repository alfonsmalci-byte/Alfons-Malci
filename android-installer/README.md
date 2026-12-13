# LUNA Installer

Aplicación Android independiente, org.luna.installer. Implementa el instalador autorizado en el issue #3 sin reemplazar org.luna.autonoma. Android 11 o superior, objetivo API 35. Compilación con JDK 17 y Gradle 8.11.1 desde esta carpeta: gradle :app:testReleaseUnitTest :app:lintRelease :app:assembleRelease.

- **Instalaciones:** selección explícita por el selector de archivos de Android. Ruta ZIP autenticada (descrita abajo); además, la ruta APK local acepta solo la aplicación Luna con el certificado fijado de su línea 1.2. La ruta APK local no afirma una huella de publicación: Android comprueba la firma y el instalador verifica paquete, certificado y versión. No admite APKs de otras aplicaciones.
- **Actualizaciones:** en la ruta oficial, verifica primero el manifiesto y solo descarga el binario por confirmación separada en la app. Sin credenciales, facturación, permisos amplios de archivos ni instalación silenciosa. PackageInstaller pide confirmación del usuario.
- **Historial:** SQLite privado, excluido del backup automático. Conserva intentos y resultados al cerrar o reiniciar la app; la desinstalación de Installer sí retira sus datos locales. La app no desinstala Luna ni borra sus datos.
- **Notificaciones:** requiere permiso de Android. Consultas automáticas opcionales solo en red no medida; WorkManager comprueba catálogos, no instala ni descarga APKs. Los resultados siguen disponibles en el historial sin permiso de notificaciones.

## Contrato de publicación

La compilación de producción fija la clave RSA pública de publicación con la propiedad Gradle lunaManifestSpki (SPKI X.509 DER en Base64 sin saltos). Sin esa clave, la app bloquea manifiestos y consultas automáticas; la ruta APK local mantiene su pin Android independiente. No introducir llaves privadas en Gradle, GitHub ni la aplicación.

El canal fijo es la ruta releases/latest/download del repositorio alfonsmalci-byte/Alfons-Malci. Publicar juntos tres assets que coincidan byte a byte; los mismos tres nombres, sin directorios, se aceptan como ZIP local autenticado:

1. luna-manifest.json: UTF-8, sin campos extras, esquema indicado abajo.
2. luna-manifest.sig: firma RSA PKCS#1 v1.5 con SHA-256 en binario sobre todos los bytes exactos del manifiesto. Clave de 2048 a 8192 bits.
3. Luna.apk: compilación firmada y previamente verificada de org.luna.autonoma.

    {"schema":1,"packageName":"org.luna.autonoma","versionCode":7,"versionName":"1.2.4","apkSha256":"<64 caracteres hexadecimales minúsculos>","apkSize":19685012,"issuedAt":1800000000,"expiresAt":1800003600}

El ejemplo es ilustrativo, no un catálogo válido ni desplegado. Los tiempos se expresan en segundos Unix; la ventana máxima es 31 días. El certificado del APK se comprueba por separado; una firma de publicación válida no autoriza otra firma Android. Se rechazan versiones iguales o anteriores a las instaladas y las regresiones registradas. El certificado de LUNA Installer es independiente.

Depuración únicamente: las propiedades lunaQaManifestSpki y lunaQaApkCertSha256 habilitan una ruta ZIP sintética para org.luna.installer.fixture. Estas propiedades no afectan al APK release. No hay un ajuste de confianza editable por el usuario ni un importador de claves privadas.
