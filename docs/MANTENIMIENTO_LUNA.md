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

Estado actualizado: la consulta histórica de Auditoría devolvió HTTP 404. El volumen A1 del 18 de septiembre sigue siendo el candidato histórico más sólido, pero su contenido no se verificó. El arranque del disco conservado está bloqueado en esta rama. La recuperación elegida es una instalación limpia, conservando ambos discos y validando una copia de Termux en aislamiento antes del traspaso. No configurar secretos de arranque, repetir la auditoría ni ampliar permisos a ciegas; el 404 original no está explicado.

## Condiciones para recuperar Luna en Oracle sin coste

- Aprovisionar solo recursos **Always Free** en la región principal. No contar con una promoción, ampliar a un plan de pago ni recuperar recursos que exijan hacerlo. Esta restricción no explica por qué desapareció la instancia antigua.
- Los [límites oficiales de Oracle](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) para A1 son 1.500 horas-OCPU y 9.000 GB-hora al mes, equivalentes a 2 OCPU y 12 GB continuos. Los volúmenes de arranque y de bloque comparten 200 GB gratuitos en la región principal. Conservar los dos discos de 47 GB: un único volumen nuevo de 50 GB daría un total previsto de 144 GB; confirmar el inventario completo, el tamaño real y la estimación de coste cero, incluida la imagen elegida. No deducir capacidad física de la cuota ni del catálogo. Si no se verifica capacidad, coste y compatibilidad concretos, no lanzar.
- Conservar el archivo histórico de Termux como recurso de recuperación. [La comparación sin extracción](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48594121028) se probó con datos de prueba, no con la copia del teléfono. Que una copia antigua difiera del estado actual no implica corrupción; si el archivo supera el límite de lectura de la herramienta, queda sin verificar por esa vía. No subir al repositorio la copia completa, que puede contener credenciales. Para el traspaso, pausar los procesos que escriben, verificar una copia consistente de propietario, historial y cursor en aislamiento y documentar cómo volver a Termux.
- **Criterio de aceptación:** arrancar de forma controlada un solo consumidor en la nube y verificar una respuesta real y persistencia de un turno de prueba. Tras reiniciar el servicio, comprobar que recupera la revisión aprobada, ese turno y el cursor, y responde con Termux inactivo. Un reinicio de la VM o una recreación se verifican por separado y solo si el retorno ya está probado. Para sobrevivir a una futura retirada de la VM, conservar y probar una copia cifrada de los datos indispensables en un lugar independiente, sin publicar secretos ni contratar servicios. El arranque, la respuesta y la recuperación siguen pendientes.

## Inventario opcional de Luna Trabajo antes de restaurar

- En una copia autorizada, buscar solo `negocio_luna/trabajo.sqlite3`, con tablas `trabajos`, `caja`, `config` y `respuestas`, archivos `negocio_luna/revision_*.json` y borradores generados del mismo directorio. `caja.csv`, si está presente, es una exportación, no la base. La instalación antigua podía residir en la nube: «no está en esta copia» no significa que se perdió. Conservar ambas fuentes; no iniciar el sistema antiguo ni ejecutar su instalador.
- Distinguir «encontrado», «ausente en esta copia» y «presente pero no verificable». Revisar formato y esquema sobre una copia aislada; no registrar borradores, nombres, referencias, importes, configuración ni contenidos de las tablas. Con un origen SQLite activo, usar la [API de copia de SQLite](https://www.sqlite.org/backup.html) para crear una instantánea en un destino privado nuevo; no copiar solo el archivo principal si el diario puede contener cambios. Para una copia histórica, preservar archivos auxiliares que existan y no usar el original para reparación. Verificar por separado los borradores externos a la base. No subir copias a GitHub.
- La recuperación base de Luna/Telegram no depende de este inventario ni demuestra que `/negocio`, `/encargo` o `/producir` hayan vuelto. Antes de declarar recuperada Luna Trabajo, probar en aislamiento un encargo ficticio y tres borradores en albanés, persistencia tras reinicio y revisión que localice cada corrección en el borrador original. Si no puede localizarla, conservar el texto sin cambios. No confundir presupuestos ni cobros declarados con ingresos verificados. [Seguimiento en el PR](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-7579298051). No se ha inspeccionado una copia real.

## Estado vigente: Oracle y Android

- **Oracle:** [inventario de solo lectura](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48553979543): cero instancias visibles, dos discos conservados y cuota A1 visible en Milán. [Informe de capacidad física](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48557505639) devuelve HTTP 404 para Micro y A1 (2 OCPU / 12 GB). No confirma disponibilidad ni falta de capacidad. Sin arranque, reserva ni cambio de acceso; no repetir la consulta sin evidencia nueva. Para preparar el servidor limpio sigue siendo necesario comprobar capacidad física, coste cero, compatibilidad de imagen, red y permisos.
- **Android:** [rama del cliente](https://github.com/alfonsmalci-byte/Alfons-Malci/tree/luna-android-mvp) con APK de vista previa y [destino de texto gratuito aislado](https://github.com/alfonsmalci-byte/Alfons-Malci/commit/80dbe3290cbaca90345f0d6b38f33dc75f4f8617), deshabilitado por defecto. [Prueba del proceso completo](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48569065382) en `8f2deba9de00`: cubre reinicio, exclusión de un segundo consumidor, historial, propietario y cursor con HTTP local y servicios externos simulados. Aún no verificado en Termux real. No reemplazar el APK entregado por uno con distinto certificado de depuración ni ejecutar el instalador general para probar el puente. Antes de activar en el móvil: verificar revisión y compatibilidad en una copia, inventariar configuración privada sin imprimirla, identificar y poder recuperar el servicio actual, mantener un solo consumidor y comprobar la ruta gratuita sin recargar saldo. Ante tiempo de espera, comprobar el historial antes de repetir.

## Luna AI Autónoma, instalación independiente

El nuevo paquete `org.luna.autonoma` reside en la [rama nativa](https://github.com/alfonsmalci-byte/Alfons-Malci/tree/luna-autonoma/android-autonoma); no es un cambio del APK cliente ni inicia otro consumidor de Telegram. [La versión 1.0](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-7600080162) pasó compilación, lint y firma v3. El modelo produjo una respuesta en [Linux](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48644783933). Después, el vídeo del propietario mostró respuestas locales de la 1.0 en el Redmi, con confusión de identidades y repeticiones. No se publica el vídeo. El APK firmado de 1.0 se entregó por ZIP en el canal privado tras un problema del enlace. Conservar su certificado; no publicar copias de firma y no volver a firmar con una clave temporal.

La variante compacta candidata no sustituye al APK ya entregado. Mantener el ID y aumentar el código de versión en próximas publicaciones. Comprobar el tamaño de descarga, alineación nativa, preservación de SQLite tras actualizar y una respuesta en modo avión antes de declarar éxito en Android. Sin cambios en la Luna de Termux ni en Oracle.

## Corrección de Luna AI Autónoma (1.1.0)

La [candidata Android](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48661679457) conserva `org.luna.autonoma`, SQLite y la ubicación del modelo. El gestor descarga Qwen2 en una red sin medición y valida el archivo antes de instalarlo. No admite GGUF. Las pruebas cubren identidad y repetición; el [enrutador respondió con el motor local en Linux](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48661326704). Falta probar la descarga, el chat y la conservación del historial tras instalar la 1.1.0 en el móvil. Las conexiones externas no generan respuestas sin una política gratuita verificable.

La 1.1.0 está compilada y entregada en un ZIP para firmar en el móvil; la firma definitiva y la actualización instalada todavía no se han confirmado. Para actualizar la instalación existente se requiere desbloquear el respaldo de firma del propietario en un entorno privado y comprobar que el certificado coincide; la clave pública SSH no desbloquea el respaldo. No solicitar la clave privada ni contraseñas por chat, no crear otra firma ni desinstalar. [Evidencia y seguimiento](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-7600080162).

### Firma local de Luna Autónoma 1.1.0 (Dot, 22:36 UTC)

Alfons recibió un solo ZIP privado de actualización con el APK sin firmar del [build Android](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48661679457), SHA-256 `acea85aa965d3073c3b4fa833476600761c7ec8520c58f3406edec55e36214d1`, y un instalador Termux. Termux no es dependencia de ejecución de Luna. El instalador comprueba paquete `org.luna.autonoma`, versión instalada 1 y nueva 2, hash del APK, huella del certificado instalado y certificado del nuevo APK. El respaldo solo se recupera en el móvil con la clave local. No desinstala, transmite secretos ni cambia permisos de Android.

Prueba en Linux: certificado de la publicación 1.0 real comprobado; APK real 1.1.0 firmado y verificado con un respaldo `age` y un certificado desechables, validación ELF ARM64 de 16 KiB, rechazo de certificado y clave incorrectos y limpieza de temporales privados. Las llamadas Android se simularon para el arnés; no se usó la clave del propietario. Falta prueba en el Redmi: actualización sobre la existente, historial conservado, diálogo multivuelta y descarga automática por Wi-Fi. Proveedores externos siguen desactivados sin garantía de coste cero. No se modificó Oracle, Telegram, producción ni la rama principal.

### Búsqueda gratuita sin cuenta (Dot, 23:31 UTC)

[La API oficial de Tavily sin clave](https://docs.tavily.com/documentation/keyless) acepta `POST /search` con `X-Tavily-Access-Mode: keyless`, sin cabecera de autorización. Una solicitud real básica con la consulta pública «W3C WCAG 2.2 W3C Recommendation accessibility» devolvió HTTP 200 y dos resultados de W3C, uno de ellos [la recomendación oficial](https://www.w3.org/TR/WCAG22/). No se enviaron datos del propietario, claves ni historial. La prueba fue desde el entorno de verificación, no en la aplicación. La cuota anónima puede agotarse y no se debe convertir el límite en un intento con cuenta o cargo.

Siguiente cambio en `luna-autonoma`: herramienta de búsqueda explícita y opcional, con vista previa del texto exacto que se enviará y confirmación; enviar solo esa consulta por HTTPS al endpoint fijo, sin leer claves, contexto ni memoria. No seguir redirecciones ni instrucciones de resultados, no alternar automáticamente a un modo con clave, no reintentar límites; mostrar enlaces y citas como datos no confiables. Probar en aislado respuestas válidas, límites y errores sin filtración, y después en Android antes de ofrecer otra actualización. OpenRouter y otros modos con cuenta conservan el bloqueo de coste. No duplicar el instalador 1.1.0 ni interrumpir la comprobación en el Redmi.

La rama cliente separada avanzó en aritmética local (`e61ecb7`); [su comprobación de CI](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/48670550492) pasó, sin despliegue. Sin cambio en `main` ni nueva evidencia de capacidad OCI en Milán; no se reintentó ni se aprovisionaron recursos.
