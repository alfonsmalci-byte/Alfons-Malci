# GGUF offline: candidata de laboratorio
Mantiene el paquete Android `org.luna.autonoma` y la API de LiteRT. No cambia la versión
de producción, no se firma ni publica. La integración con el selector de usuario vive
en la rama de coordinación; el motor por sí solo no activa un cambio de motor.

## Preparación reproducible
```bash
bash android-autonoma/release/prepare-cognitive-engine.sh
gradle -p android-autonoma -PlunaCognitive=true :app:assembleRelease :app:lintRelease
```
La variante optativa lleva un asset GGUF completo sin comprimir. Descarga única en el
entorno de construcción, no en el móvil. El primer uso verifica SHA-256 y copia a un
archivo privado (hasta ~520 MB libres extra); luego se abre con mmap. Conserva todos los
LiteRT y datos existentes. El modo QA de emulador requiere añadir `-PlunaCognitiveQaAbi=x86_64`;
ese binario no sustituye al ARM64. Java invoca JNI sin servicio, proceso de shell ni API
remota. El build base sin flag mantiene LiteRT y no incluye GGUF.

- [llama.cpp v1.1.1](https://github.com/ggml-org/llama.cpp/tree/1579b02545274244eb159d204218d8dfab37baf0),
  licencia MIT, tar SHA-256 `4dbb399c78926173db017bf6305c2293193d6701def327ecb886790ec8016862`.
- [Qwen2.5 0.5B Instruct GGUF Q4_K_M oficial](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67),
  Apache 2.0, 491400032 B, SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
  Se incluyen ambos textos de licencia y no se incluyen pesos binarios en Git.
- Contexto 1024 tokens, máximo 160 de salida, batch 128, CPU 1–2 hilos, mmap y sin mlock.
  Compuertas de RAM y temperatura del móvil antes de inferir; cancelación durante
  preparación, carga y computación. El motor y el contexto se liberan tras cada respuesta.
  El modelo aplica el tramo sin herramientas de su plantilla ChatML, confirmado en el
  GGUF: roles system/user/assistant y prefijo de generación. Los delimitadores suministrados
  por el usuario se neutralizan. No hay ejecución de herramientas dentro del motor.

## Evidencia y límites
El mismo núcleo C++ ejecutó el GGUF en x86-64 Linux, con seccomp y un intento de socket
rechazado antes de inferir: 7,79 s para siete consultas sintéticas, pico RSS 556496 KiB
(~543 MiB), CPU 2 hilos. Recuperó el nombre y el color del historial sintético, respondió
sobre el termómetro y obtuvo 7 en aritmética. No siguió exactamente la capitalización
solicitada («Luna» frente a «LUNA») y dijo que el cielo despejado es blanco. El cálculo
determinista de Luna es otra ruta; estos números no son una medida de precisión general,
ni latencia/RAM Android. La prueba conserva los resultados deficientes y no aprueba un cambio
de motor. Falta abrir el modelo en Android 15/ARM64, medir rendimiento y hacer la comparación
de calidad necesaria antes de promoverlo. No habilitar proveedores ni dependencia de red
en la fase final; las capacidades de red preexistentes pertenecen al APK base.

**Distribución bloqueada con LUNA Installer 1.1.2**: el modelo solo ya supera su tope de
96 MiB antes de sumar código y bibliotecas. No alterar o eludir el tope, ni degradar a un
modelo insuficiente únicamente para que el paquete quepa. No se generó APK firmado,
no se modificó Installer, Files o Control, ni se cambió una app instalada.
