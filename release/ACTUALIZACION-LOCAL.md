# Preparar una actualización Luna Autónoma (no publicar automáticamente)

Solo para `org.luna.autonoma`. No usar para el cliente Termux ni para otra aplicación.
Conservar el ID de paquete, incrementar `versionCode` y comprobar el SHA-256 del APK construido
en el job Android de la revisión aprobada. No subir aquí el APK firmado, el respaldo cifrado,
la clave SSH, el almacén, las contraseñas ni datos del teléfono.

```bash
python3 release/pack-luna-update.py APK_SIN_FIRMAR SHA256_REVISADO Actualizar-Luna.zip \
  --identity-name NOMBRE_ACORDADO --aapt RUTA_BUILD_TOOLS/aapt --apksigner RUTA_BUILD_TOOLS/apksigner
```

El ZIP se prepara sin secretos. Con el mismo APK, plantilla y versión de compresión, los bytes
son reproducibles. Contiene la plantilla resuelta y el APK sin firmar; no es una actualización
instalable hasta la firma local. El script valida el certificado del APK instalado y de la copia
firmada antes de abrir el instalador normal de Android. Rechaza una versión más antigua, no
reinstala una versión igual y no desinstala nada. La firma de publicación no se reemplaza.

Al empaquetar, `--identity-name` fija solo el nombre acordado del archivo en `~/.ssh`, no lee
la clave ni publica su ubicación. El instalador conserva `LUNA_SIGNING_IDENTITY` como ajuste
local explícito; nunca intenta descifrar con una clave alternativa por su cuenta. Se descifra el respaldo únicamente en el almacenamiento privado de Termux;
el APK firmado es el único resultado que se guarda en Descargas. No se requiere Termux para
ejecutar Luna instalada. La actualización debe conservar el historial: comprobarlo en el dispositivo
del propietario y comprobar dos turnos consecutivos sin red, incluidos un prompt que dependa del anterior y
una respuesta del modelo, no solo una consulta de identidad, antes de declarar éxito. El resultado
de CI y las pruebas con claves desechables no demuestran la instalación sobre datos reales.

### Diagnóstico previo en Termux

El instalador distingue un fallo de consulta a Android (`ANDROID_QUERY_FAILED`), la ausencia
de resultado visible o válido (`ANDROID_PACKAGE_NOT_VISIBLE` / `ANDROID_PACKAGE_PATH_INVALID`),
un APK ilegible (`ANDROID_APK_UNREADABLE`) y una firma no verificable o no coincidente
(`ANDROID_SIGNER_UNVERIFIED` / `ANDROID_SIGNER_MISMATCH`). Se detiene antes de descifrar
en todos esos casos; no aconsejar desinstalar ni reemplazar la clave.

En Linux con el `script` de util-linux, ejecutar `bash release/test-installer-preflight.sh`
para verificar las rutas de diagnóstico simuladas. El acceso de `adb shell` al paquete no
sustituye a comprobar la consulta y lectura desde Termux sin root en Android 15/ARM64.

### Comprobación del manifiesto sin `aapt` en el teléfono

El instalador lee el manifiesto con el analizador binario del propio `apksigner.jar` que
Termux ya instala como dependencia de firma, usando Java. Comprueba paquete, versión y
`extractNativeLibs` sin invocar el ejecutable nativo que puede fallar por bibliotecas
incompatibles. Conserva el cotejo de la huella y la alineación de 16 KiB, y se detiene si
faltan el lector o un manifiesto compatible. El empaquetador de escritorio conserva
`aapt` como comprobación independiente previa a armar el ZIP. No se requiere actualizar
todo Termux para esta vía.
