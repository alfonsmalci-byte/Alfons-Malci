# Mantenimiento de Luna

Trabajar sobre el repositorio existente. Revisar la rama predeterminada, las ramas con cambios pendientes y los PR de Luna antes de elegir una base. Conservar referencias a revisiones verificadas. Coordinar con Dot a través de cambios o comentarios atribuibles cuando exista un canal autorizado.

## Estado de Oracle

El 10 de diciembre de 2026 el inventario de solo lectura de Milán encontró cero instancias y dos volúmenes de arranque disponibles. La revisión de compatibilidad distingue el volumen de 47 GB del 18 de septiembre de 2026, apto para Ampere A1, del volumen del día anterior, apto para E2.1.Micro. Los metadatos de ambos volúmenes carecen de una coincidencia con «Luna». El contenido de los discos sigue sin verificar.

El intento anterior desde `main` llegó a la llamada de arranque y recibió `404 NotAuthorizedOrNotFound`. Los registros no identifican un recurso concreto como causa. Comprobar la identidad y las políticas aplicables al arranque desde volumen existente y a la subred/VNIC. Validar que la operación concreta queda en Always Free antes de modificar Oracle. Evitar reintentos ciegos, crear discos nuevos o reemplazar los candidatos. El workflow de lanzamiento pasa a ejecutarse manualmente y usa solo la previa por defecto al integrar el PR.

- [Inventario de solo lectura](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48438712130)
- [Compatibilidad, red y cuotas](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48430169710)
- [Intento de arranque rechazado](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48431164984)
- [Revisión auditada recuperable](https://github.com/alfonsmalci-byte/Alfons-Malci/commit/17abf5a664237056fb81f0678607c6b25b048c75)

## Próximas verificaciones

1. **Oracle y Termux.** Resolver el bloqueo de acceso y verificar el servicio real por SSH. Hacer el traspaso de un solo consumidor de Telegram conservando propietario, historial y cursor, con una única copia activa escribiendo. Verificar el retorno controlado a Termux.
2. **Memoria y selección de modelos.** Probar la recuperación de conversaciones con historiales representativos y medir latencia por modelo. La búsqueda actual es léxica y local. El historial conserva el formato JSON, acumula turnos hasta 8 MiB y mantiene el contexto del modelo acotado. Al alcanzar el límite se conserva el historial y se informa al propietario. La transferencia en el traspaso precede a una futura réplica continua.
3. **Internet, documentos y medios.** Mantener consultas públicas reproducibles y mostrar sus fuentes. Probar documentos largos y cifrados. Añadir navegación segura por páginas, vídeo y voz de salida por separado, con pruebas locales y servicios de coste cero comprobado.
4. **Razonamiento y trabajos útiles.** Añadir evaluaciones repetibles de lógica, análisis y calidad de entregables. Empezar por tareas locales reversibles. Para acciones externas, conservar la trazabilidad y la autorización del propietario. Cualquier uso comercial debe ser legal y verificable.
5. **Diagnóstico y seguridad.** Revisar privacidad de entradas, errores y secretos. Probar recuperación con archivos temporales y una revisión estable conocida. Distinguir resultados de pruebas simuladas, validaciones contra servicios reales y trabajo pendiente.

## Comprobaciones automáticas

Las ramas reciben pruebas sin red tras cada subida y los PR hacia `main` reciben su propia comprobación. El workflow de búsqueda pública ejecuta pruebas y un caso real semanal en la rama predeterminada. Se usan runners estándar de un repositorio público, sin modelos de IA externos ni claves de búsqueda. Los diagnósticos OCI usan operaciones de lectura y registran estados, sin exponer claves ni identificadores. Las pruebas programadas de un workflow se activan desde la rama predeterminada de GitHub.

## Registro de integración del 10 de diciembre de 2026

Codex integró las dos líneas de desarrollo en el [PR de Luna](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1). La revisión concurrente de coordinación en `AGENTS.md` se conservó como parte del mismo PR. La automatización semanal **Mantener Luna** retoma este registro cuando disponga de acceso. Dot puede coordinarse mediante el PR y este registro.

- [Inventario integrado](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48440461290). Verificó en Oracle ambos volúmenes, su compatibilidad, la red candidata y la ausencia de instancias.
- [Búsqueda pública en GitHub Actions](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48440509699). La consulta de referencia devolvió ocho resultados. El workflow se reactivó tras una desactivación por inactividad.
- [Previa de arranque](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48440538576). Se solicitó con el arranque desactivado.

## Identidad del volumen de recuperación

Codex asumió en el [PR #1](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1) la implementación señalada por Dot. El arranque real requiere que el candidato coincida exactamente con el secreto de repositorio `LUNA_VERIFIED_BOOT_VOLUME_OCID`. La previa conserva su modo de solo lectura y puede ejecutarse sin ese secreto.

Cuatro pruebas simulan el SDK de OCI y ejecutan el código del workflow. Cubren la ausencia de identificación, una identificación distinta, la previa sin identificación y el paso del volumen verificado a la llamada simulada. La suite local completa pasó 140 pruebas.

Sigue pendiente contrastar el evento de Auditoría OCI y la asociación histórica del volumen con la instancia de Luna. Solo después de comprobar esa asociación se debe configurar el secreto por el canal privado de GitHub. El 404 del intento anterior sigue sin causa confirmada. Este cambio no modifica permisos en Oracle ni solicita el arranque.

## Android y Oracle · 10 de diciembre

En `luna-android-mvp`, la compilación [48549720342](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48549720342) corrigió el fallo de lint de [48546710860](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48546710860). Codex añadió verificación de firma antes de publicar el APK y un puente de texto optativo al proceso de Luna existente. Solo escucha en `127.0.0.1:8765`, exige un token propio y usa la memoria del propietario ya vinculado en Telegram. Un fallo del puente deja funcionando el consumidor de Telegram. Las peticiones del puente y los mensajes de Telegram se procesan de uno en uno para compartir el historial.

Para verificarlo en un Android con el Termux existente, se configura `LUNA_ANDROID_TOKEN` en el archivo privado del servicio con un valor aleatorio de 32 a 128 caracteres ASCII alfanuméricos, guiones o guiones bajos. La app usa ese mismo valor y `http://127.0.0.1:8765`. El flujo se comprueba primero con «Comprobar conexión» y luego con una conversación de texto. El test local realiza peticiones HTTP reales al puente y verifica la persistencia del turno. Telegram y el proveedor de IA están simulados en esa prueba. Quedan pendientes la prueba en un Android con Termux real, el puente de adjuntos y la validación de voz en dispositivo.

El [inventario OCI de solo lectura](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48553979543) volvió a indicar cero instancias y dos volúmenes de arranque conservados en Milán. La zona consultada enumera E2.1.Micro y A1.Flex, con compatibilidad de imágenes históricas y cuota Ampere de 2 OCPU y 12 GB. El diagnóstico carece de una medida de capacidad física para instalación limpia. No hay instancia visible donde verificar SSH. El siguiente paso de Oracle requiere una fuente autorizada de capacidad física y comprobar la imagen limpia antes de pedir autorización de aprovisionamiento.

### Prueba Android de texto sin rutas facturables

Con el token privado del puente, `/health` comprueba la vinculación local. `chat_enabled` indica si está configurado el único destino de texto gratuito; **no** confirma acceso al modelo ni cuota disponible. Por defecto `/chat` está deshabilitado. Para una prueba autorizada, verificar primero que la clave existente de OpenRouter permite la [ruta de precio cero](https://openrouter.ai/openrouter/free) y activar `LUNA_ANDROID_OPENROUTER_FREE=1` en la configuración privada. No comprar ni recargar saldo para probar. La primera prueba utiliza solo una pregunta sintética y el texto de sistema, sin historial previo. La ruta fija `openrouter/free` exige `zdr: true` y `data_collection: deny`; sin proveedor elegible falla sin alternativa. No usa búsqueda, vuelos, herramientas, memoria privada complementaria, redirecciones ni cambio de proveedor. El historial sigue guardado localmente; solo se puede compartir contexto de conversación previo con consentimiento y una opción explícita independiente (`LUNA_ANDROID_SHARE_HISTORY=1`). Telegram conserva su configuración y se comparte su historial bajo el mismo bloqueo de escritura.

Con cuota agotada u otro fallo, `/chat` devuelve error, no una confirmación. Si la respuesta se pierde por tiempo de espera, el resultado es incierto: verificar historial antes de repetir. No se ha implementado deduplicación persistente; no activar reintentos automáticos. No se ha realizado una prueba real con la clave o el móvil del propietario.

### Diagnóstico de conexión en el cliente Android

El cliente distingue token rechazado, propietario sin vincular, chat gratuito desactivado y fallo temporal al responder. «Comprobar conexión» solo constata el estado del puente y de la configuración. Si se agota la espera al enviar, la app indica que el turno pudo guardarse y evita el reintento automático. GitHub Actions comprueba los mensajes de diagnóstico antes de compilar y verificar la firma del APK. Sigue pendiente probar desde el Android del propietario con el Termux real.

### Pausa supervisada antes de preparar Termux

No aplicar el instalador general para esta prueba. Verificar los servicios y scripts reales (incluido `luna-automejora` y cualquier otro escritor). Registrar estados del supervisor; detener primero actualizador/reparador y confirmar que está abajo, luego detener el consumidor y verificar que no queda otro escritor antes de capturar el estado. `.luna_mantenimiento_local` impide nuevos ciclos/reinicio en esta revisión; **no detiene** un ciclo en curso ni protege frente al código anterior. La reparación automática solo recupera si runit indica explícitamente `want up`. Después de la copia y preparación supervisadas, arrancar únicamente el consumidor previamente activo, verificar Android con `/health` y chat deshabilitado y comprobar Telegram antes de restituir los estados originales de los demás servicios. El primer sondeo del proveedor, si procede, no debe leer ni enviar memoria real. No se ha ejecutado este procedimiento en el móvil.

### Lectura de respuestas en Android

La app usa el motor de voz de Android con una voz española instalada que declara funcionar sin red. Si la voz del sistema cumple esas condiciones, conserva esa elección. Si el dispositivo no tiene una voz apta, la app muestra el motivo y no solicita síntesis. Android no ofrece una propiedad de género en sus voces: una voz femenina se elige en los ajustes del dispositivo, si está instalada. Las respuestas largas se dividen dentro del límite del motor. La compilación y lint verifican la integración; la reproducción y la voz elegida siguen pendientes de prueba en dispositivo. Para un teléfono con un APK de prueba instalado, conserva esa instalación hasta comprobar que el certificado de la nueva compilación coincide.

### Inventario previo de Termux, sin cambiar el servicio

`comprobar_termux_luna.py` emite una sola línea `LUNA-PREFLIGHT`. Solo lee el estado runit, la revisión y huellas de tres módulos, y comprueba localmente la estructura de propietario, memoria y cursor. No imprime sus valores ni lee `.env`; no hace consultas de red, no toca el servicio ni confirma que el respaldo sea restaurable. La coincidencia del PID del bloqueo con runit identifica el consumidor local supervisado, no excluye otro consumidor en la nube. Usar una revisión fijada y verificar la huella del script antes de ejecutarlo. Con el resultado, comparar compatibilidad y preparar un respaldo consistente antes de proponer cualquier cambio sobre Termux.

### Prueba de voz local sin chat

En la rama Android, «Probar voz» reproduce una frase española fija usando una voz offline instalada. No necesita Termux, credenciales ni una respuesta previa. La app distingue encolado, reproducción, fallo, interrupción y tiempo agotado mediante eventos de Android. No trata la aceptación en la cola como audio reproducido. Incluso cuando el motor comunica que terminó, una persona tiene que oír la frase para confirmar el altavoz o los auriculares. El APK ya instalado se mantiene para verificar el puente; una compilación con certificado distinto no es una actualización directa.

### Comparación previa del respaldo de Termux

Con los escritores detenidos y una copia existente, `python comprobar_termux_luna.py --comparar-copia /ruta/privada/copia` compara con `~/luna` los bytes del propietario, historial de Telegram, cursor y memoria privada opcional. Informa si esos archivos coinciden y si propietario, historial y cursor tienen estructura válida. No lee `.env`, no muestra valores ni huellas de datos privados y no crea ni restaura archivos. Un enlace simbólico, archivo ilegible, diferencia o cambio observado en el origen impide aprobar la copia. El resultado compara archivos en reposo. La consistencia entre varios archivos depende de la pausa supervisada y la comprobación no certifica una restauración completa.

Las pruebas usan directorios temporales y valores sintéticos. Queda pendiente la verificación de un respaldo real en el Termux del propietario. No hay cambios de producción.

### Comprobar un respaldo tar.gz sin descomprimirlo a disco

`comprobar_termux_luna.py --comparar-archivo ARCHIVO.tar.gz` admite el formato guardado con `tar -czf … -C "$HOME" luna`. Compara propietario, historial, cursor y memoria privada opcional con los archivos locales, sin extraer archivos a disco, leer el valor de `.env` ni mostrar datos privados. Rechaza rutas inseguras, duplicados, enlaces en campos requeridos, CRC gzip inválido y archivos que superen 128 MiB descomprimidos o 20 000 entradas. Si la copia anterior difiere, consérvala: puede reflejar un momento anterior y no debe sobrescribir el estado actual. Una coincidencia indica solo igualdad de los archivos verificados; antes de un traspaso hay que confirmar los escritores detenidos, la compatibilidad de destino y la restauración aislada. No subir el respaldo a GitHub.

### Dictado local en Android

El botón «Dictar sin conexión» requiere Android 12 o posterior, un reconocedor local con español disponible y el permiso de micrófono. Usa exclusivamente la API de reconocimiento en el dispositivo y no recurre a un servicio online ni descarga modelos. La transcripción final se añade al borrador para revisión, sin enviarla automáticamente. El dictado se cancela al salir de la pantalla, al pulsar de nuevo el botón o al iniciar otra acción de voz o envío. Las pruebas Java comprueban el manejo del borrador y del límite Unicode. Queda pendiente probar micrófono, reconocimiento de español y salida de voz en un Android real. Conservar cualquier APK instalado si el certificado de la compilación de prueba difiere.

### Importar un documento de texto en Android

«Añadir documento de texto» abre el selector estándar de Android con filtro de texto plano y preferencia por archivos locales. Lee solo el documento elegido, con límite de bytes y decodificación UTF-8 estricta. Añade el contenido al borrador para revisión, preservando lo que ya se escribió. Un archivo inválido o un borrador combinado demasiado largo dejan el texto anterior intacto. La app no conserva un permiso de lectura permanente ni envía nada al importar. Si el usuario decide enviarlo, se aplica la configuración habitual del puente de texto. La prueba Java cubre Unicode, UTF-8 inválido, controles binarios y límites. La prueba del selector en un teléfono y la compatibilidad con PDF y otros formatos quedan pendientes.

### Inventario aislado de Luna Trabajo

Para seguir el [inventario legado acordado en el PR](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1), `python comprobar_termux_luna.py --inventario-trabajo /ruta/privada/copia/luna` comprueba si la copia contiene el esquema esperado de `negocio_luna/trabajo.sqlite3`. Solo consulta si existen las tablas esperadas. Cuenta los archivos de revisión regulares y señala si hay una exportación de caja, sin abrirlos ni listar sus nombres. La base se abre en modo de solo lectura e inmutable. Si hay auxiliares SQLite, enlaces, archivos dañados o una base que excede 128 MiB, no confirma el esquema. Este modo requiere una copia aislada que ningún servicio esté modificando.

Las pruebas usan SQLite y archivos temporales sintéticos. Identificar el esquema no verifica las filas, los borradores ni la restauración del sistema. Sigue pendiente aplicarlo a una copia autorizada del propietario. No se inicia otro bot ni se modifica la instalación activa.

### Previa segura del instalador del puente

Tras la prueba de HTTP local en el Termux del propietario registrada en el PR, `instalar_puente_luna8.py` ejecuta por defecto una comprobación que no lee el contenido de la configuración ni llama al supervisor. Compila el parche en memoria y exige la revisión prevista, archivos regulares y una configuración privada. Rechaza un puente anterior o un marcador de pausa. El modo de escritura exige `--aplicar`, no muestra el token, se detiene ante un estado del supervisor que no reconoce y exige detener al consumidor y obtener el bloqueo antes de restaurar archivos. También se abstiene si detecta un gestor de claves que requiere coordinación previa.

Las pruebas ejercitan la previa con archivos sintéticos y un supervisor simulado. La instalación, el rollback en Termux y la aceptación del APK frente al servicio habitual siguen pendientes. No ejecutar el modo de escritura hasta revisar esas condiciones y obtener la autorización del propietario.

### Ensayo de reversión del puente

Se ensayaron la instalación de solo salud y su reversión con archivos temporales, runit simulado y respuestas HTTP simuladas. Si el canario falla, se comprueba la recuperación del código, sus permisos, la configuración y los estados de Telegram y del actualizador. Los archivos de propietario, historial y cursor conservan sus bytes. El respaldo de estado se guarda en un directorio privado y rechaza archivos no regulares. También se comprobó la huella y compilación en memoria del archivo público de Luna 8 en `f9d10c683d74`. Esto no verifica la instalación ni la reversión en el teléfono real.

### Respuestas locales de fecha y hora en Telegram

La rama de trabajo conecta a Telegram el módulo determinista de fecha y hora que ya existía. Para una pregunta directa de fecha u hora local en español, Luna usa su reloj local antes de evaluar búsquedas o modelos. Las peticiones sobre otros lugares y los adjuntos conservan su ruta habitual. Las pruebas fijan el reloj, verifican la respuesta y bloquean una llamada accidental a búsqueda o modelo. El cambio no habilita el chat del puente Android, no requiere claves y no se ha desplegado en Telegram.

### Cálculos locales de dos enteros en Telegram

La rama de trabajo amplía su enrutador local. Una petición explícita como «¿Cuánto es -9 × 7?» o «calcula 18 / 12» usa aritmética exacta con dos enteros de hasta nueve cifras. La división devuelve una fracción reducida o explica la división por cero. Una fecha aislada, una frase más larga o una expresión fuera del formato conserva su flujo anterior. El camino local no solicita un proveedor ni usa búsqueda y guarda el turno por el canal existente. Las pruebas invocan el controlador con un bot simulado. No se habilitó en el servicio de producción.

### Recuperar términos aportados por Luna

La recuperación del historial encuentra también los turnos antiguos en los que un término aparece solo en la respuesta de Luna. Da mayor peso a las palabras de la pregunta original del usuario y conserva los límites de contexto y la separación por chat. La selección no reescribe el historial. En Android se usa esta selección únicamente si el propietario ya habilitó la opción independiente de compartir historial. Las pruebas sintéticas verifican un término acentuado, aislamiento entre chats y que el archivo se conserve byte a byte. Este cambio no se ha desplegado.

### Comprobación del puente mientras Luna responde

El puente puede atender `/health` mientras un turno Android espera a un proveedor. Acepta hasta cuatro conexiones locales simultáneas y mantiene un máximo de un turno Android en curso. Si llega otro turno, devuelve «Luna está ocupada» antes de llamar al proveedor. El bloqueo existente de la memoria y del único motor se conserva. El cierre espera a los trabajadores activos antes de liberar el proceso.

La prueba abrió conexiones HTTP reales en loopback con un proveedor detenido deliberadamente mediante un evento de prueba. Verificó la respuesta inmediata de salud y el rechazo del segundo turno. No se usaron proveedores reales ni se activó en producción. Falta el canario en el teléfono.

### Diagnóstico independiente en el cliente Android

«Comprobar conexión» puede abrir una consulta de salud mientras la conversación espera una respuesta. El resultado aparece en Conexión y ajustes, separado del estado del mensaje y del borrador. La consulta tiene un límite de espera de ocho segundos para leer su respuesta. El botón Enviar sigue bloqueado durante su propio turno. Las pruebas Java distinguen ambos mensajes de tiempo agotado. La prueba previa por HTTP local verificó las peticiones simultáneas contra el puente con proveedor simulado. Queda pendiente probar los controles y el único motor en el teléfono real.

### Protección del cursor de Telegram

Un cursor ausente permite un primer arranque. Un cursor existente ilegible o inválido detiene el inicio antes de pedir actualizaciones y conserva el archivo para recuperación. La escritura usa un archivo temporal privado, sincroniza su contenido y lo sustituye atómicamente. Si falla, conserva el cursor anterior, detiene el sondeo y no confirma ningún cursor posterior. Esto no garantiza que un mensaje ya respondido no reaparezca tras un fallo del disco. Las pruebas simulan un archivo corrupto y un fallo de sincronización con datos sintéticos. No se hizo una prueba de producción.

### Prueba privada de conexión desde Termux

Con un puente ya iniciado y autorizado, ejecutar `python comprobar_termux_luna.py --comprobar-puente` en Termux. Pide el token en un terminal sin eco y hace dos consultas GET de solo lectura a `127.0.0.1:8765/health`: primero debe rechazar la falta de token y luego contestar a la autenticación. Informa por separado si el propietario está vinculado y si el chat figura configurado. No lee `.env`, no recibe el token por argumentos, no usa proxies ni redirecciones y no envía mensajes ni llama a proveedores. Es una comprobación del puente desde Termux. La apertura desde el APK y la generación de respuestas requieren sus propias pruebas. El ensayo de CI usa sockets de loopback reales y un proveedor que no puede ser invocado.

### Conexión directa al puente local de Android

Para `localhost` y `127.0.0.1`, el cliente abre la conexión directa, aunque Android tenga un proxy configurado. El token del puente se usa solo después de validar el destino. HTTPS remoto conserva la configuración de red del dispositivo y siguen deshabilitadas las redirecciones. Las pruebas JVM comprueban ambas rutas y que una URL local seleccione explícitamente `NO_PROXY`. Queda pendiente probarlo en el teléfono con Termux.

### Validación del texto en el puente

El puente valida la longitud declarada y la codificación UTF-8 del cuerpo antes de llamar al motor. Rechaza JSON truncado y caracteres Unicode aislados que no puedan codificarse para el proveedor. Conserva la compatibilidad con mensajes UTF-8 normales, incluidos emojis. Las pruebas usan sockets HTTP locales, entradas sintéticas y un proveedor simulado para demostrar que ningún cuerpo rechazado llega al motor. No se cambió ni recompiló el cliente Android.

### Lectura segura de estado privado durante un traspaso

Al iniciar, Luna solo lee archivos regulares de propietario, historial y cursor. Rechaza enlaces simbólicos y canales especiales sin seguirlos ni bloquearse. Comprueba el tamaño del archivo abierto y acota también la lectura, para que un archivo que crezca no supere el límite. La ausencia mantiene el comportamiento del primer arranque; un archivo inválido se conserva y detiene la lectura. Las pruebas usan archivos y enlaces sintéticos, incluido un FIFO, sin tocar copias reales ni iniciar otro consumidor. Una copia preparada para el traspaso debe usar archivos regulares.

### Seguimiento local de un cálculo en Telegram

Una instrucción explícita como «al resultado súmale 3» o «al resultado réstale 1» usa el cálculo directo inmediatamente anterior del mismo chat. Luna recalcula la expresión y verifica la respuesta guardada antes de usarla. Si falta un resultado local válido, pide que se indique la operación original. No consulta modelos, búsqueda ni conversaciones de otros chats. La prueba guarda el turno sintético `2 + 5`, vuelve a abrir el historial y obtiene `10` al sumar tres. También comprueba fracciones y aislamiento entre chats. La prueba no mide un modelo generativo ni se desplegó en Telegram.

Al comparar directorios, un archivo con los mismos bytes puede seguir apuntando al mismo objeto del sistema de archivos. El verificador rechaza ese caso como `mismo_archivo`, incluso si el resto del respaldo coincide. Un enlace duro que comparte el cursor del original no sirve como copia independiente. Se verificó con dos directorios y un enlace duro sintético en Linux. Falta comprobar el respaldo real del teléfono con los escritores detenidos.

### Validación de un respaldo cuando falta el origen

`python comprobar_termux_luna.py --validar-archivo /ruta/privada/copia.tar.gz` verifica la estructura del respaldo y la presencia y formato del propietario, historial y cursor sin necesitar la instalación original. También informa si existe memoria privada opcional. No extrae archivos a disco, no interpreta `.env` y solo imprime estados y presencia. Una validación correcta de la estructura no demuestra que el archivo esté actualizado ni que el servicio se pueda restaurar. Las pruebas usan respaldos sintéticos válidos, incompletos y dañados. Falta validar la copia real y hacer un ensayo aislado de restauración.

La validación también comprueba que cada mensaje del historial tenga un rol que el bot conserva (`user` o `assistant`) y texto que se pueda codificar en UTF-8. Un JSON legible con turnos incompatibles queda sin aprobar aunque la copia y el origen coincidan byte a byte. La comprobación deja intactos el respaldo y el estado original. Las pruebas usan historiales sintéticos con roles ausentes o no admitidos, contenido no textual y Unicode inválido.

El verificador rechaza también historiales con claves JSON duplicadas, que podrían ocultar un chat completo o reemplazar el contenido de un mensaje al cargarlo. Exige la misma codificación UTF-8 que el servicio. Las pruebas cubren claves repetidas de chat y de mensaje y un historial en UTF-16. Se usaron copias sintéticas, que permanecieron intactas. No se modificó el lector del servicio en producción ni se restauró una copia real.

El lector del servicio que se inicia desde esta rama aplica la misma protección ante claves duplicadas. Si encuentra un chat o un campo de turno repetido, se detiene antes de iniciar el sondeo de Telegram para evitar que una escritura posterior pierda datos. Las pruebas demuestran que el archivo sintético queda idéntico. Esta protección queda en la rama de trabajo, sin cambiar el servicio del propietario.

El arranque también rechaza historiales que contienen sustitutos Unicode aislados, incluso en campos antiguos que se conservan al guardar. Las pruebas locales usan datos sintéticos y comprueban que los bytes inválidos se conservan y que un emoji válido sobrevive a una escritura y reapertura. Pasaron las 175 pruebas de la suite, incluidas las conexiones HTTP de loopback con proveedores simulados. La prueba del teléfono con Termux sigue pendiente.

El verificador de copias de Termux aplica la misma comprobación UTF-8 que el lector de Telegram al revisar claves y campos históricos. Con una copia sintética, se comprobó que tres modos de verificación (archivo, comparación y directorio) rechazan sustitutos aislados en metadatos y aceptan un emoji válido. Tanto el archivo comprimido como el historial original conservaron sus bytes. Pasaron 175 pruebas locales, incluidas conexiones de loopback con proveedores simulados. La copia real y la restauración aislada siguen pendientes.

### Ensayo aislado de restauración de Termux

Dos regresiones reproducen la restauración de propietario, historial y cursor desde un tar.gz sintético. Usan el lector de respaldos existente y los lectores reales del motor en un directorio temporal nuevo. Tras guardar un turno y volver a abrir la memoria, se verifican el historial, el propietario y el cursor. El respaldo y el origen conservan los datos. El ensayo rechaza un destino existente sin escribir y no copia la configuración. Pasaron 177 pruebas locales. El ensayo solo existe en las pruebas, sin arranque de Telegram ni restauración en el teléfono. Siguen pendientes la copia real y su aceptación en Termux.

La comparación de directorios valida el formato sobre los mismos bytes que acaba de comparar y usa las mismas reglas que para un tar.gz. Dos copias idénticas con memoria privada opcional truncada quedan rechazadas en ambos modos. La regresión usa datos sintéticos y comprueba que el archivo dañado se conserva. Pasaron 178 pruebas locales.

### Inventario de vuelos desactivado hasta verificar coste cero

La ruta de Telegram analiza los datos del viaje localmente. Una clave SerpAPI por sí sola no habilita solicitudes de inventario y el estado de Luna lo indica. La búsqueda de solo ida rechaza peticiones explícitas de ida y vuelta antes de consultar al proveedor. Las pruebas de regresión usan una clave sintética, comprueban cero solicitudes y verifican con respuestas simuladas que se descartan ofertas en la dirección inversa. No se consultó ninguna cuenta ni se desplegó el cambio.

El diagnóstico de Telegram y `--check` y `--check-real` informan que el inventario está desactivado sin consultar la cuenta SerpAPI. Las peticiones completas reciben el mismo mensaje haya o no una clave configurada. Pasaron 181 pruebas locales, con credenciales sintéticas y servicios simulados para las tres rutas de diagnóstico.

La comparación de dos directorios toma una lectura del origen antes y otra después de leer la copia completa. Así detecta, por ejemplo, que el propietario cambió mientras se leía el cursor de la copia. La regresión modifica un archivo sintético durante la lectura y comprueba que la copia se conserva y no se aprueba. La comprobación sigue requiriendo detener los escritores para validar un respaldo real. Pasaron 182 pruebas locales.

El diagnóstico local del puente rechaza respuestas de salud con campos repetidos o codificación distinta de UTF-8. Así evita informar que el propietario o el chat están disponibles si una respuesta contradictoria repite esos campos. Las respuestas inválidas se simularon y la prueba de conexión HTTP de loopback sigue comprobando el contrato válido con el motor simulado. Pasaron 183 pruebas locales. Queda pendiente la prueba en el teléfono.

El cliente Android del puente exige indicadores de salud booleanos y coherentes con HTTP 200 o 503 antes de mostrar que el puente está conectado. La prueba JVM cubre respuestas incompletas, estados contradictorios y rechazo del token. Sigue pendiente la aceptación en Termux desde el teléfono.

Cuando el propietario ya habilitó la conversación del puente Android, el motor responde localmente a cálculos exactos y preguntas directas de fecha u hora, igual que en Telegram. Guarda esos turnos en la memoria compartida sin llamar al proveedor. Una solicitud fuera de ese conjunto sigue su flujo habitual. Se comprobó por HTTP de loopback real que `calcula 18 / 12` devuelve y persiste `3/2` sin llamada remota. La prueba usó estado sintético y un proveedor simulado para el resto del flujo. Sigue pendiente comprobarlo desde el teléfono.

Si el propietario habilitó compartir el historial, el puente Android también resuelve localmente «al resultado súmale…» sobre un cálculo exacto inmediatamente anterior del mismo chat. Reutiliza la comprobación de Telegram y guarda la respuesta en la memoria compartida. El ensayo HTTPS simulado confirmó cero llamadas al proveedor para ese turno, y la petición HTTP de loopback volvió a abrir el resultado guardado sin tomar un cálculo de otro chat. Pasaron 183 pruebas locales. Pendiente la prueba en Termux desde el teléfono.

Si compartir historial está desactivado, una repregunta de cálculo reconocida pide la operación original. El puente no lee los turnos previos ni envía al proveedor una pregunta que depende de ellos. La regresión por HTTP de loopback bloquea el acceso al historial y comprueba cero llamadas remotas. Pasaron 183 pruebas locales. La aceptación en el teléfono sigue pendiente.

El motor local que comparten Telegram y el puente Android admite peticiones explícitas como «¿Cuánto es 15 % de 25?». Calcula con fracciones exactas y permite la repregunta sobre el turno anterior cuando el historial está habilitado. Se probaron el resultado 15/4, su continuación hasta 19/4 y el rechazo de expresiones con instrucciones adicionales. Pasaron 183 pruebas locales sin consultar proveedores.

El puente admite `LUNA_ANDROID_LOCAL_ONLY=1` para habilitar una conversación de prueba sin clave de modelo. Conserva el token del puente, la vinculación del propietario y el bloqueo compartido con el único consumidor Telegram. El modo local tiene prioridad sobre cualquier proveedor configurado. Atiende cálculos, fecha, hora y repreguntas compatibles; para otras peticiones explica el alcance sin guardar un turno ni llamar a Internet. El ensayo de reinicio recuperó un cálculo del historial sintético y respondió por HTTP de loopback después de retirar la clave simulada. Pasaron 183 pruebas locales. La instalación y la prueba en el teléfono siguen pendientes de autorización.

La comprobación autenticada de solo lectura de Termux indica `solo_local: true` cuando el chat está habilitado exclusivamente para las respuestas del motor local. La prueba del puente por HTTP real verifica esa señal tras el reinicio y las regresiones rechazan indicadores contradictorios o de tipo incorrecto. El campo adicional solo aparece en ese modo, por lo que el APK de prueba y el canario de solo salud siguen aceptando sus respuestas. Pasaron 183 pruebas locales con estado sintético. Queda pendiente la aceptación desde el teléfono.

El cliente Android muestra «Puente conectado en modo local» cuando el modo sin proveedor está activo. La comprobación acepta el contrato anterior del puente y rechaza un indicador local incompatible con el estado del chat. Las pruebas JVM cubren los tres casos. Pendiente comprobar el mensaje desde el teléfono.

El puente rechaza cuerpos de conversación con claves JSON duplicadas antes de ejecutar el turno. La prueba por HTTP de loopback envía dos campos `message` y verifica que el motor simulado no recibe ninguno. Un mensaje UTF-8 normal con emoji sigue llegando intacto. Pasaron 183 pruebas locales.

Los cálculos locales de Telegram y del puente aceptan decimales con coma o punto, con hasta seis cifras decimales y sin separadores de miles. Usan fracciones exactas para operaciones, porcentajes y repreguntas. Las pruebas verifican 0,1 + 0,2 = 3/10 y la continuación hasta 1/4 al restar 0,05. Se conservan los resultados históricos de los cálculos enteros. Pasaron 183 pruebas locales sin llamar a proveedores.

Android decodifica las respuestas del puente como UTF-8 estricto antes de interpretar el JSON. Conserva el límite de un MiB y los caracteres válidos, incluidos emojis. La prueba JVM comprueba respuestas válidas, bytes mal codificados y el rechazo de una respuesta demasiado grande. Pendiente comprobar el intercambio desde el teléfono.

El puente valida las respuestas del proveedor antes de incorporarlas al historial. Rechaza claves duplicadas, codificación distinta de UTF-8 y sustitutos Unicode aislados en el texto. El ensayo HTTP de loopback usó respuestas HTTPS simuladas y confirmó que las inválidas no modifican la memoria, mientras un emoji válido se devuelve y se guarda. Pasaron 183 pruebas locales. Sigue pendiente verificar la conexión desde el teléfono.

La escritura de la memoria compartida devuelve un error controlado si un turno nuevo contiene texto imposible de codificar en UTF-8. El archivo anterior y el estado en memoria se conservan. La regresión guarda un turno sintético, rechaza el siguiente con Unicode inválido y verifica que otro turno válido sí puede guardarse y recuperarse. Pasaron 184 pruebas locales.

Cuando el puente obtiene una respuesta pero falla la escritura de memoria, entrega la respuesta con el aviso que ya usa Telegram. Así el usuario puede leerla y sabe que el turno no se recuperará del historial. El ensayo HTTP local simuló un fallo de disco para un cálculo y una respuesta del proveedor simulado, conservó el archivo anterior y comprobó que no se repite la consulta. Pasaron 184 pruebas locales.

El arranque normal del único motor permite el modo local Android con un token de puente válido aunque no esté configurado ningún proveedor de modelos. El arranque habitual y las comprobaciones de proveedores conservan sus requisitos. En el ensayo de reinicio, el segundo arranque se ejecutó con la lista de proveedores vacía, autenticó el puente por HTTP de loopback y recuperó el cálculo anterior. Telegram y el estado fueron simulados. Pasaron 184 pruebas locales.

La comprobación `--check-telegram` del traspaso termina después de autenticar Telegram con `getMe`. Puede comprobarse la credencial antes de configurar modelos. La regresión verifica con Telegram simulado que no se construye el motor, no se toma el bloqueo del consumidor y no se inicia el sondeo. Pasaron 185 pruebas locales. No se consultó el bot activo.

La precomprobación `--check-telegram` consulta también `getWebhookInfo` antes de aprobar un traspaso por sondeo. Si detecta un webhook activo o una respuesta incompleta, se detiene sin publicar la URL, retirar el webhook ni consumir mensajes. Un webhook ausente no demuestra que el consumidor anterior esté detenido. Se simularon los tres estados y pasaron 186 pruebas locales. El bot real no se consultó.

El arranque normal del consumidor comprueba el webhook de Telegram en modo lectura antes del sondeo. Si hay un webhook activo o su estado es indeterminado, se detiene, libera el bloqueo y deja el webhook y los mensajes pendientes intactos. Las regresiones simulan la API para confirmar que la preparación usa solo `getWebhookInfo` y que el arranque abortado no inicia el vigilante ni consulta actualizaciones. Pasaron 187 pruebas locales. No se consultó el bot real.

El traspaso y el arranque validan que `getMe` devuelva una identidad de bot completa antes de anunciar autenticación. Un resultado vacío, sin nombre, con identificador inválido o sin confirmación de que se trata de un bot se rechaza. Pasaron 188 pruebas locales con respuestas sintéticas. No se consultó el bot real.

El consumidor de Telegram descarta actualizaciones anteriores al cursor y las que carecen de identificador entero válido. Así evita volver a escribir turnos o retroceder el cursor durante la recuperación. La prueba de reinicio con Telegram simulado entregó una actualización antigua, una válida y su duplicado, y comprobó que se guardó un solo turno y se mantuvo el cursor correcto. Pasaron 188 pruebas locales.

El consumidor distingue una cola de Telegram vacía de una respuesta inválida. Solo anuncia sondeo disponible cuando `getUpdates` devuelve una lista de actualizaciones verificable. Un resultado ausente, un indicador de éxito con tipo incorrecto o un lote mal formado pasan por el reintento existente sin escribir el cursor. Pasaron 189 pruebas locales con respuestas simuladas. No se consultó el bot activo.
