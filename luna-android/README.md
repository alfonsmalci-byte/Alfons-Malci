# LUNA AI AUTÓNOMA para Android

Aplicación Android 15 nativa para arm64-v8a y x86_64. El paquete `org.alfonsmalci.luna.autonoma` guarda la configuración, los GGUF, las conversaciones y la memoria en el almacenamiento privado de Android. El directorio Android convive con la Luna anterior del repositorio.

## Uso

1. Instala el APK firmado y abre **Modelos → Preparar recomendado**. En un teléfono de 4 GB se selecciona Qwen2.5 0.5B Instruct Q4_K_M (469 MiB). La descarga integrada verifica tamaño y SHA-256. También puedes importar el GGUF desde el selector de archivos de Android y empezar sin conexión.
2. En **Chat**, envía un mensaje, dicta mediante un reconocedor local Android disponible o adjunta un documento de texto. Puedes usar `/recordar nota`, `/memoria` y `/diagnóstico` con o sin modelo.
3. En **Aplicaciones y herramientas**, configura una URL HTTPS y una credencial opcional. **Conectar** habilita el acceso y cada petición externa muestra el destino y solicita autorización. Puedes escribir `usa Groq para …` si esa integración está conectada, `/buscar consulta` para buscar o `/leer URL` para leer texto y enlaces de una página.
4. En **Ajustes**, puedes exportar o restaurar conversaciones y memoria. Las copias JSON son legibles y omiten claves, modelos y conexiones. Para actualizar, selecciona un APK posterior. Luna valida identidad de paquete y firma antes de pasar el archivo al instalador de Android.

El motor llama.cpp trabaja en un hilo de ejecución separado de la interfaz, mapea el GGUF y limita el contexto y los hilos de inferencia. La aplicación comprueba memoria física disponible, temperatura y batería. En modo de ahorro reduce hilos y longitud de respuesta. Una alarma térmica severa cancela la generación.

## Integraciones de esta versión

- REST HTTPS con una cabecera de autenticación y operaciones GET, POST, PUT y DELETE. OpenAPI 3 JSON permite descubrir operaciones GET sin parámetros de ruta en el mismo origen. MCP utiliza Streamable HTTP, protocolo 2025-03-26, con descubrimiento y llamadas autorizadas. Las credenciales y los perfiles se cifran mediante AES-GCM con Android Keystore.
- Wikipedia ofrece búsqueda en español sin clave. Brave y Tavily permiten búsqueda web con credenciales opcionales. La lectura HTTPS procesa HTML estático y texto.
- Groq, Gemini, Cerebras, OpenRouter y Hugging Face tienen adaptadores de consulta. OpenRouter se limita a identificadores con sufijo `:free`. Configura credenciales con cuota gratuita en el proveedor. Luna no crea cuentas, suscripciones ni recursos facturables por sí sola.
- GitHub, Drive, Gmail, Render y Railway tienen plantillas REST. Supabase, Oracle y Replit admiten perfiles REST con URL y credenciales configuradas. La autenticación OAuth con código y renovación automática requiere una implementación y registros de cliente específicos.
- Adjuntar fotos y cámara habilita una vista previa. El motor local de esta versión procesa texto. La síntesis usa una voz Android instalada en el dispositivo y el dictado usa el servicio de reconocimiento de voz en el dispositivo de Android.

## Compilación y actualizaciones

En Linux, instala JDK 21, CMake, ZIP y Android SDK Platform 35, Build Tools 36.0.0 y NDK 28.2.13676358. Usa llama.cpp en el commit `bc091a4dc585af25c438c8473285a8cfec5c7695` (tag `b5124`).

Establece `ANDROID_SDK_ROOT`, `LLAMA_DIR`, `JAVA_HOME`, `LUNA_KEYSTORE` y `LUNA_PASS_FILE` y ejecuta `./build.sh`. El script compila JNI y Java, empaqueta, alinea, firma y verifica el APK. El resultado y su SHA-256 quedan en `build/`.

Para publicar una actualización compatible, aumenta `android:versionCode` y conserva el identificador de paquete y el mismo keystore y alias `luna`. Guarda el PKCS#12 cifrado y su contraseña por separado bajo control del propietario. El repositorio excluye las claves de firma.

### Prueba del motor en Linux

Con un JDK completo, un compilador C++ y el GGUF oficial de 0.5B Q4_K_M:

```bash
cmake -S src/native -B build/native-host -DLLAMA_DIR="$LLAMA_DIR" \
  -DCMAKE_POSITION_INDEPENDENT_CODE=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build/native-host --target luna --parallel 3
mkdir -p build/test-classes
javac -encoding UTF-8 -d build/test-classes src/java/org/alfonsmalci/luna/Engine.java tests/EngineSmoke.java
java -Djava.library.path=build/native-host -cp build/test-classes org.alfonsmalci.luna.EngineSmoke /ruta/al/modelo.gguf
```
