# Mantenimiento de Luna

## Relevo operativo actual — 29 dic. 2026, 01:35 UTC

**Una Luna, dos entregas. Revisión vigente, no publicación:** prioridad dominante y adaptable Trabajo 1 (Termux/Telegram y continuidad exclusivamente gratuita); Trabajo 2 (Android nativa) avanza mientras P1 espere o exista un fallo crítico. Propietario Alfons realiza personalmente las instalaciones. 0 € adicionales; no borrar datos, cambiar identidad/firma, activar canal, exponer datos privados ni aceptar coste no comprobado. No repetir pruebas de los mismos bytes ni atribuir laboratorio a Redmi. [AGENTS.md](../AGENTS.md) y [ARQUITECTURA.md](../ARQUITECTURA.md) mantienen las responsabilidades.

**Decisión del propietario, 28 dic. 22:43 UTC — esperar a la actualización completa.** Se cierra la opción de núcleo limitado/recuperación manual: no preparar ni distribuir una entrega parcial como sustituto, ni degradar funciones del servicio actual. La aceptación P1 requiere conjuntamente procedencia e identidad de archivos/servicios (incluido papel de componentes no catalogados, sin abrir ni divulgar datos privados), runtime ARM64 auténtico, cobertura recursiva de copia y recuperación, cierre/traspaso de consumidor y escritores, funcionamiento normal de todos los subsistemas acordados, retorno normal y recuperación automática verificada. Las pruebas aisladas y correcciones retenidas siguen siendo trabajo útil, pero no habilitan un instalador. Conservar todo lo existente; Alfons instalará personalmente cuando esté acreditado. El bloqueo pasa de decisión de alcance a validación técnica; no repetir los diagnósticos ni pedir otra elección. Cuando un frente requiera evidencia indispensable, preparar una sola comprobación concreta que no exponga archivos privados; no entregar una actualización a medias. P2 independiente sigue con los mismos requisitos de calidad, firma y datos; 0 €.

**P1 — migración de identidad y recibo acoplada a transacción de código, 29 dic. 01:35 UTC (QA privada retenida):** adaptador de subtransacción, no instalador ni cambio de fuente de producto. Ancla autenticada por HMAC únicamente con clave sintética efímera del harness, vincula estado previo privado, bot, cursor, cierre y última cola vacía comprobada, fuente antigua y mapa nuevo 204; sin prueba de cola drenada, cierre o estado exacto se retiene. Conserva propietario, historial y cursor; publica recibo mediante renameat2 NOREPLACE y fsync con diario antes del efecto. Retorno anterior permitido sólo previo a admisión, mueve recibo exacto a archivo privado (no borra datos); tras admisión nunca revierte cursor ni archivo nuevo automáticamente. 18 controles de subtransacción (incluye 3 interrupciones reales de proceso mediante os._exit y reapertura de locks): diario durable, recibo publicado y recibo archivado; recuperación exacta, rechazos de ancla/propietario/historial/colisión/bytes inesperados, ejecución normal nueva con una respuesta 87 y cursor 499→501; el código antiguo sólo se ejercita en métodos auténticos de lectura/escritura cursor y petición de actualizaciones con transporte sintético. Se acopla al código real del adaptador EVAL: dos fases nueva y retorno anterior, mapa nuevo íntegro 204, viejo fixture deliberadamente parcial (una fuente pública exacta), flock triple real, publicación de código/sello y retorno por FS reales. Se impide cerrar el diario de identidad mientras permanece el de código; valida fase y sello tras liberar el diario externo y antes de abrir admisión. Entrada nueva normal después del commit compuesto devuelve 87, cursor 501; retorno preadmisión preserva cursor viejo 499 y estado. El callback de servicio es idle sintético, no runit real. SHA del adaptador privado `d68c2325536e1af97a4e3c3f16fde8585267bf5fa63684abca2aac5b35815544`, prueba `82f296b9ce06592ffa0cb917a6e23b5f6f01f7392f58ad279dfae80361db926f`, mapa fuente existente `ec10c8042421c634232197a6264d7e91f1a627062d8ef565d6abd5d327ec349e`; EVAL inalterado. No acredita ancla física, última operación antigua ni cola realmente vacía, cierre normal antiguo, base/manifest recursivos completos, runtime ARM64/Telegram real o vuelta normal de todos los subsistemas. **No sustituir esto por una actualización del núcleo o retorno manual.** Siguiente gate: composición sobre mapa antiguo completo autenticado y entrada normal antigua observada, cierre de escritores/consumidor y última cola vacía con evidencia real; si no se acredita, no iniciar ni restaurar silenciosamente. Mantener HELD_NO_SWITCH, 0 €, nada instalado/publicado.

**Rendimiento — precisión multilingüe antes de indexar:** [FTS5 #8170352485](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8170352485), 252 controles SQLite host sintéticos; desacentuar fusiona diez pares reales (p. ej. año/ano, më/me); exacto NFC primero y sólo si vacío recuperación aproximada etiquetada mejoró 20 ensayos y 4 casos aproximados. BM25 en índice compartido cambia ranking del titular al insertar otros espacios aun filtrando filas; separación real de índices por titular evita esa interferencia en la prueba, no prueba protección de acceso/tiempo. Dos índices memoria p50 0,071 y 0,0783 ms, pico total 99,71 MiB en proceso distinto; no comparar directamente RAM incremental ni asumir calidad semántica. SQLite-vec Android asset listado pero descarga falló DNS, sin bytes/verificación/ejecución ARM. No instalar ahora; índice derivado privado, generación y restauración coherentes siguen pendientes. PR1/2/4/6 sin cambio de producto, PR5 consulta transporte cerrado, última evidencia HEAD 05827598, CI 52418183955 y 52418176729 success offline informado.

**P1 — identidad/recibo e historial antes del sondeo, 29 dic. 00:35 UTC (candidato privado QA integrado):** reproducción en entrada normal de defecto: falta propietario, primer chat privado sintético se vincula y procesa cálculo. Nueva barrera en dos fuentes: arranque normal requiere propietario existente privado y canónico (no enlace/archivo compartido), historial legible y reserva coherente, recibo schema 2 con bot coincidente, testigos del propietario y cursor coherentes. Relee identidad/historial/reserva antes de recuperación y menú; no crea identidad por falta o corrupción. Mantiene bloqueo al esperar ambos diarios de transición. 28 controles de entrada real con transporte y datos de laboratorio: 21 estados ausentes, corruptos, ajenos o incoherentes retenidos antes del menú/sondeo y sin alterar archivos de fixture; cálculo 87 correcto del titular, otro chat rechazado sin revincular, recuperación de reserva activa conocida sin repetir efecto, dos cambios durante consulta previa rechazados sin escribir recibo/cursor y dos pruebas del cierre de diarios (positivo y propietario ausente). 51 controles integrados anteriores + 9 regresiones de trabajadores/vigilancia + 3 arranques de ciclo previos pasan en mapa nuevo; sintaxis total. SHA256 mapa204 `ec10c8042421c634232197a6264d7e91f1a627062d8ef565d6abd5d327ec349e`, Telegram `2f93c4fcdfd239d588bad661ed267f9606d947dda69eb1622df53109e3658780`; recibo `7c5eec28f4d6393c2e1759131c762e65e8f616ea49e388dfa9b4d907298061a1`. No es autenticación física: un fichero de propietario válido sustituido sin ancla de identidad autenticada de transición no está probado; .43 necesita migración explícita de recibo/cursor a schema 2 verificada bajo bloqueo, no un arranque que lo cree automáticamente. Tampoco recuperación de todos los archivos/servicios ni ARM64/Telegram real. No modificar EVAL ni empaquetar instalador; HELD_NO_SWITCH, 0 €. Siguiente paso: conectar identidad/recibo migrados a transacción auténtica y retorno normal, cobertura de datos/servicios y escritores; ninguna solicitud repetida al propietario. No se envían notificaciones nocturnas.

**Tecnologías y rendimiento — contraste independiente reciente, no adopción:** [OmniRoute 3.8.56 #8168514277](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8168514277): instalación aislada npm sin scripts/credenciales, 1.350 dependencias, 2,7 GiB disco; CLI funciona (no servidor ni inferencia por runtime SQLite nativo no instalado/válido), no prueba RAM de servicio ni Bionic. No instalar en Redmi ni habilitar proveedor. [FTS5 #8169072981](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8169072981): SQLite real host, 10.000 textos sintéticos, 100/100 consultas léxicas, p50 0,0903 ms frente a 1,6084 ms del escaneo normalizado, p95 0,1903 frente a 4,3426, +409.600 B de índice; 8 controles de aislamiento/reconstrucción/corrección/negativos. No representa memoria real ni relevancia semántica; no migrar, comprobar soporte ARM64, relevancia por idioma y consistencia de copia/recuperación primero. PR6 e9b0410d es QA aislada de búsqueda de cliente, no ingreso confirmado; no contacto, alta, pago ni publicación. PR5 consulta directa dio transporte cerrado dos veces, último HEAD 05827598 citado en coordinación independiente; no inferir actualización. PR1/2/4 sin nuevos cambios de producto, CI 52409397038 y 52409389994 informado success offline. Mantener el foco en integración y rendimiento comprobable, no incorporar herramientas por popularidad.

**P1 — cierre normal de trabajadores, 28 dic. 23:34 UTC (candidato privado QA integrado):** sobre el mapa exacto de 204 fuentes que ya contenía las correcciones de webhook/adjuntos, el arranque normal de `ejecutar` con transporte sintético reprodujo el defecto: tras solicitar detenerse, se liberó el lock de consumidor mientras Vigilante e IncomeWorker reales seguían vivos. Corrección en sólo dos fuentes: solicitar ambas detenciones antes de esperar, esperar el fin efectivo de los cuerpos de ambos trabajadores (incluido cierre SQLite) antes de cerrar el lock, cubrir fallo durante arranque parcial, evitar avisos de vigilancia tras parada. Prueba real de hilos/flock/SQLite en host Linux: (1) arranque normal procesa una sola orden de cálculo 87, luego conserva lock con ambos trabajadores bloqueados y tras salida del primero; libera sólo tras salida del segundo, cursor 501 y base íntegra; (2) dos ciclos saludables sin avisos automáticos, una transición sintética de fallo sí avisa exactamente una vez, una respuesta ordinaria; intervalo de laboratorio reducido; (3) fallo después de iniciar el trabajador de ingresos, detención de ambos, no sondeo y bloqueo hasta salida. 9 regresiones de ingresos/vigilancia y 51 controles integrados anteriores repetidos en los bytes nuevos (no son 51 nuevas funciones). Todas las fuentes Python compilan. Mapa nuevo íntegro SHA256 `fea354c1e447d5f42faeb35fea8c28855628a952c7a048b91c5f4820458f5969`, Telegram `29171303555bfbd911106ba0975fecaaa4be55da83f99a6af89acbf48af687f8`, ingresos `70136b57f753797441f8296afda384dd271bcd635449ec0e870467ddf5a5c1be`. Los transportes, salud y cargador de ofertas son sintéticos: NO se prueba Telegram remoto, proveedor, ARM64, descendientes externos, procedencia de datos reales ni retorno normal. Mantener HELD_NO_SWITCH, EVAL anterior intacto, ningún instalador/canal/coste. Siguiente paso: conectar cierre real de trabajadores a transacción de recuperación autenticada y verificar identidad/recibo previo antes de sondeo, sin cambiar datos ni ejecutar extras no catalogados. Contraste independiente [#8167656876](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8167656876): Chromium host existente ejecutó DOM/JS y evento 2/2 en namespace y sandbox, políticas de navegación bloquearon data:; no demuestra navegación real ni compatibilidad Termux. No trasladar flags, repetir ni desactivar sandbox. Todos los demás bloqueos y elección de actualización completa se conservan.

**Estado físico confirmado, no cambiar por un resultado QA:** Trabajo 1, variante 8.0.43 instalada y Telegram funcional; errores de precisión/OCR reportados, 8.0.44 únicamente QA. Trabajo 2, Luna Autónoma 1.3.3/c9 instalada, chats visibles, conversación insatisfactoria; 1.3.4 retenida. Installer 1.1.2/Files 1.0.0/Control 1.0.0 permanecen separados de la app. Fichero manual QA exacto ya preparado en entorno privado, no instalador final descargable. A las 08:31 UTC del 28 dic se ha entregado al propietario en privado únicamente la orden de diagnóstico de solo lectura fijada en f0c9170a (sin instalar, con guardas externas de ZIP implícito, HOME/PREFIX, SHA y caché privada). Respuesta física recibida y reservada en privado. La adaptación continúa retenida por procedencia de los componentes no gestionados y verificación integral local de copia, recuperación y runtime; no duplicar la petición, divulgar la salida ni forzar actualización. Se verifican sólo fuentes públicas y fixtures sintéticos para adaptar las variantes reconocidas, preservar sin ejecutar los componentes desconocidos y detectar bloqueos de servicio/dependencias; no sustituir silenciosamente el funcionamiento anterior por un modo degradado. El informe de las 09:05 CET ya resumió el estado. La orden local de recuperación deberá ser una invocación autenticada exacta e independiente del comando histórico `luna` (puente de nube en funcionamiento anterior; sus bytes actuales no están verificados). Conservar ese comando sin sustituir ni interceptar. Distinguir estado del supervisor/runtime local, respuesta real Telegram y continuidad de nube; un timeout SSH no certifica el estado del servicio local. El siguiente gate de arranque normal deberá observar arranque y un ciclo saludable de Vigilante con ninguno de los dos avisos repetitivos automáticos de catálogo/autenticación saludable y servicio activo, y una orden de propietario con exactamente una respuesta ordinaria. Si la política vigente permite alertas reales de fallo, incluir además una transición de fallo sintética permitida que produzca la alerta correspondiente en el transporte aislado; no aceptar un silencio global como corrección ni inventar alertas fuera de política. La prueba local acotada anterior no ejecutó la entrada autónoma ni Vigilante; este control positivo queda pendiente del gate normal. No repetir diagnóstico físico ni modificar servicio para ese ensayo. La revisión de Poppler del PR1 #8144108811 es documental, sin paquete ARM64 firmado verificado ni aislamiento probado; PDF continúa retenido.

**P1 — inventario local y procedencia pública, 09:52 UTC (QA):** reconstrucción pública de la base reconocida, delta exacto de código y cotejo de 74 versiones históricas públicas con SHA/Git blob comprobados (son referencias, no archivos físicos verificados). Dos nombres de script públicos en el historial delimitado; no inferir identidad de ningún otro. [Inventario privado fijado](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/39750015a816cd7235fe66461166608f4449d18d/termux/desarrollo/qa/luna-inventario-propietario-final-held-qa.py), SHA256 `bea5e3dddbfa74fb307340b6915cd40ab883a0018e8bb10e113e9f993a4ceb8a` (62.964 bytes), comprobado en fixtures sintéticos: genera exclusivamente un informe local 0600 para el propietario con rutas/etiquetas, sin contenido ni argumentos ni hashes; no expone nombres desconocidos, sólo categorías/recuentos por consola, no abre código opaco ni modifica archivos de Luna. No prueba cobertura recursiva viva, función de componentes, runtime o arranque normal de recuperación; siempre HELD. Orden de diagnóstico entregada en privado y respuesta recibida: el inventario se creó correctamente; la procedencia y el arranque normal aún no están completamente demostrados. No duplicar diagnóstico, pedir el informe privado ni publicar salida. El propietario pide corregir: preparar en QA una transición que conserve el servicio anterior hasta verificación, ejecute sólo el conjunto gestionado autenticado, no ejecute los componentes opacos, y preserve datos y retorno comprobado. No promover mientras no se demuestre recuperación funcional completa; el propietario eligió esperar, descartando alcance alternativo. El instalador sigue retenido, no hay autorización para degradar el servicio ni ejecutar desconocidos. Sin gasto, instalación o cambio de producto/canal.

**P1 — código separado del servicio anterior, 10:02 UTC (host QA retenido):** prueba controlada con conjunto gestionado público exacto y almacenamiento independiente de código, cargador de fuentes autenticadas y raíz de datos sintéticos, sin introducir el árbol anterior en sys.path. El handler Telegram real con transporte sintético obtuvo 87, conservó cursor 499→500 en datos de prueba y una respuesta ordinaria; módulo opaco sintético rechazado, servicio antiguo simulado, bloqueo y datos/archivos de fixture intactos. Adaptador de laboratorio privado exacto SHA256 `298c9112a3b341ee91f78a722a76869294e5d3bdef3f46fb85abdc4ca4ac3a50`; no instalador ni prueba ARM/Telegram real/funciones completas. Decisión `HELD_NO_SWITCH`, sin ruta de parada. Pendientes: runtime auténtico, funciones de componentes opacos, identidad/traspaso de consumidor y retorno normal verificado. Se solicitó al propietario exclusivamente decidir el alcance (núcleo limitado con recuperación manual, o comprobación completa). A las 22:43 UTC eligió comprobación completa; queda descartada la entrega limitada. Priorizar pruebas integrantes y recuperación normal/automática; trabajo Android independiente cuando P1 esté bloqueado; sin gastos.

**P1 — exclusión de consumidores y conservación de memoria, 11:34 UTC (QA host retenida):** revisados contrastes independientes [WAL #8147083205](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8147083205) (4/4) y [flock #8148679484](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8148679484) (8/8). En el adaptador exacto del EVAL congelado `runit_identity_strict_qa.py` SHA256 `65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b`, la comprobación `consumer_lock` sí cotejaba ruta/inode pero aceptó un PID escrito por otro titular real del flock (incluso si el PID afirmado sólo tenía un descriptor abierto), y un archivo con enlace duro. Nuevo candidato privado, delta exclusivo de `consumer_lock`, coteja directorio/ruta/inode/nlink y PID/start-ID con recibo Linux fdinfo FLOCK WRITE completo, desde el proceso esperado; lectura acotada y revalidación; falla cerrado si fdinfo inaccesible, divergente o ausente. **18/18** contrastes host con procesos y flock reales, incluido baseline que aceptó titular falso tras sustitución de ruta, caso normal/listado inaccesible, enlace duro, puntero simbólico, PID muerto; no cambio del fichero de bloqueo comprobado. SHA256 candidato `c66947b2ddc221ec9bb6f9e04ede774f1c5d6b2063e13d40bb66ae95ece7e74d`, prueba `92f5ff9bf9c7faa2bb445145b876fdc33a3344648fa272b0f5966ceb6b1c655f`. EVAL original intacto, sin prueba de acceso fdinfo Android, ni exclusión continua frente a escritores no cooperativos, ni respuesta Telegram. Antes de cualquier traspaso demostrar identidad y cierre de todos los escritores y consumidores, mantener lock estable fuera de árboles reemplazados, snapshot final coherente de SQLite (backup, no copia cruda WAL), memoria, cursor y recibos, nunca reemplazar DB abierta; recuperar función normal o alcance acordado. No evidencia de este fallo en Redmi. Alcance todavía pendiente, HELD_NO_SWITCH, no instalación/canal/gasto.

**P1 — lock heredado y frontera de traspaso, 12:33 UTC (QA host retenida):** revisado contraste independiente [#8150099442](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8150099442) 6/6: el FLOCK heredado puede continuar activo tras morir el PID atribuido; PID ausente/0 nunca equivale a lock libre. Prueba complementaria sobre el guard exacto anterior `c66947b2…` y helper EVAL `adaptive_lifecycle_seal_qa.py` SHA256 `70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2`: procesos Linux reales con descriptor heredado mediante pass_fds, **10/10**. Se comprobó que los locks canal+automejora por sí solos no cercan Telegram, incluso tras salir el padre; el guard rechaza PID muerto y el nuevo fence QA exige adquisición exclusiva no bloqueante del mismo inode y del directorio previamente autentificados. Mientras vive descendiente, HELD; tras cierre cooperativo, los tres locks se adquieren, bytes originales intactos, segundo flock rechazado, inode reemplazado rechazado incluso libre. Fence privado SHA256 `73b0305a41818220d76ad1d3b022167f75aa4ab1a32e436ab4bc91601fb31c8e`, prueba `f003fe510fea44130d155ecf9ee1dfc5cb3af3538480b769ed00b9a620b1785b`. Contraste anterior de ejecución falló por escape de newline en fixture, corregido antes de ensayar. Sin matar descendiente, desmontar lock ajeno, reemplazar datos o alterar candidato/EVAL. No prueba de procesos antiguos completos, Android ni traspaso; no ampliar alcance o enviar instalador. CI general [52289890136](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52289890136) success en sintaxis/pruebas offline, no aceptación física. Alcance pendiente, HELD_NO_SWITCH, 0 €.

**P1 — retención de los tres locks durante el traspaso, 13:33 UTC (QA host retenida):** revisado contraste independiente [#8151632404](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8151632404) 13/13: un FD compartido permite LOCK_UN desde hijo sin cambiar inode, bytes o PID vivo; POSIX lockf y transacciones SQLite externas no equivalen a flock. Se reprodujo específicamente que el fence QA anterior `73b0305a…` sólo validaba inode y aceptaba pérdida de flock. Nuevo fence QA de coordinador único adquiere tres inodes previamente autenticados sin pasar descriptores a workers, exige CLOEXEC, verifica recibo propio FLOCK WRITE de cada FD y envenena toda validación tras pérdida o falta de recibo; nunca intenta recuperar como si no hubiera intervalo. **14/14** controles host reales, incluido baseline, exec normal sin FD, pérdida explícita desde hijo de fixture en cada uno de tres locks, readquisición posterior no restaura validez, ausencia CLOEXEC retenida, inodes/bytes preservados y cierre de los locks tras salida. SHA256 candidato privado `927b4d163cbccc3312464ad0348c3304aa2ec650032b1c94be3dfa75e177d12a`, prueba `5d0f67185ea3dd789bbca580e5bf7af4f5a4c26f2d7894a939aa5c22801334fd`. Este fence es exclusivamente para el coordinador de instalación/traspaso aislado; no cambia el protocolo anterior de workers V3 con flock de mantenimiento heredado intencionalmente. Nunca entregar los tres FD de traspaso, ni hacer fork de workers con ellos abiertos. Comprobaciones puntuales no demuestran continuidad frente a procesos no cooperativos ni desbloqueo/readquisición no observados; Android y totalidad de escritores sin verificar. No modificar EVAL, guard anterior, producto, móvil o canal. CI general [52295794104](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52295794104) success offline, sin aceptación física. Alcance pendiente; HELD_NO_SWITCH, 0 €.

**P1 — requisito de cierre efectivo de escritores, 14:30 UTC (contraste independiente):** [PR1 #8153286376](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8153286376) 11/11 controles host de procesos/SQLite sintéticos: un descendiente con sesión propia sobrevivió a salida del supervisor y desaparición del grupo inicial; confirmó fila nueva mientras los tres flocks seguían retenidos, después de backup íntegro. Confirma el límite ya declarado del fence QA: salida del supervisor/grupo, locks cooperativos y `integrity_check` no certifican la última escritura ni el conjunto completo de escritores. Antes de snapshot final, exigir admisión bloqueada y cierre acreditado de todos los escritores y consumidores, incluidos descendientes autorizados; no enumerar por nombre como sustituto, no matar proceso desconocido, no inferir que un PID ausente permite cambiar datos. Sin ese alcance verificable, HELD_NO_SWITCH, conservar servicio y datos. No hay evidencia de este fallo en Redmi. No repetir contraste ni añadir otro guard genérico sin procedencia real; guard y EVAL privados permanecen intactos. P2 no tiene nuevo resultado físico ni modelo certificado. [CI general 52305878842](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52305878842) success offline; no aceptación física. Alcance pendiente y presupuesto 0 €.

**P1 — cobertura del transporte de recuperación, 15:30 UTC (revisión de código y contraste sintético independiente):** [PR1 #8155033185](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8155033185) 9/9 controles de modelo sintético, no ejecución de Luna. Dot contrastó el [runtime antiguo fijado](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/79d5d9b9bfc50d084e182dafb15a1148d24193a0/termux/desarrollo/qa/adaptive_old_telegram_runtime_qa.py) y [launcher](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/5f6bd822111bd5a6f64b419f486635ea082c35f5/termux/desarrollo/qa/native_old_telegram_launcher_qa.py): cursor fijo 499, lote fijo, sendMessage sin objeto Message, Vigilante ausente, launcher retiene lock y duerme. El PASS acotado no demuestra entrega remota única. [Telegram getUpdates](https://core.telegram.org/bots/api#getupdates) confirma recepción al solicitar offset superior, no entrega de la respuesta; [sendMessage](https://core.telegram.org/bots/api#sendmessage) tiene respuesta Message en éxito. En el gate normal pendiente, mantener harness original congelado y distinguir intentos de envíos confirmados con recibo, actualización durable y caso de éxito ordinario; dos casos aislados de timeout antes/después de aceptación deben registrar incertidumbre, no inferir entrega a partir del cursor ni repetir automáticamente una acción sensible de resultado desconocido. Conservar los controles de avisos normales y fallo permitido existentes. No es defecto demostrado de Luna ni del Redmi; no añadir otro guard genérico, ejecutar producto o repetir diagnóstico físico sin evidencia nueva. Alcance, cierre de escritores y recuperación completa siguen retenidos.

**P1 — impedir la eliminación de webhook durante arranque, 16:35 UTC (QA host retenida):** revisado el [contraste independiente #8156867310](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8156867310) 8/8 sintéticos y protección histórica [2511414](https://github.com/alfonsmalci-byte/Alfons-Malci/commit/2511414df63b2395d046f90f879196a36cfc882b). Dot reconstruyó por literales públicos fijados la base112 .43 y mapa204 del EVAL, con las variantes LF requeridas y hashes exactos; comprobó que ambos Telegram antiguos, SHA256 `b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808`, y candidato .44 `7ac37f4f895f8292afdd6d1fee00f105be47794be545d20325ca6b064caed5ca` llaman `deleteWebhook` al preparar el sondeo. **Baseline de entrada real .44 con transporte sintético**: eliminó la configuración webhook ficticia con dos mensajes pendientes y la cola conservada; se detuvo antes de crear Aplicacion/workers. Delta privado sólo `telegram_luna.py` a `6a9e9c4a29408255231fa6efe784e8783f15a3036aa4cc9866b0fc02c137dca4`: `getWebhookInfo` exige URL/cantidad pendientes verificables, retiene ante URL activa/indeterminación, sin reintento de esa condición; comprueba antes del registro local y revalida antes del menú; otras 203 fuentes intactas. **14/14** controles sobre métodos y entrada real .44 en host aislado con transporte sintético y red/subprocesos denegados: nueve estados desconocidos/activos cerraron lock sin abrir registro ni consumo/menú, aparición entre consultas retenida, positivo conserva menú, positivo de actualización de menú conservado, wrapper no reintenta bloqueo, conflicto de sondeo posterior propagado sin borrar webhook; sin ejecución del ciclo normal ni Vigilante. Patch SHA256 `feaabdcccc631eb2441b2fa322b68512e65288031f9452d3596e50afd510d368`, prueba `ab68e4f6c8983a47398ac49879a7604f80b8f83cdee412448f23fc72a68dad3b`, recibo `7a71399c5da11277763f1f226dba3ecd4b8e8e2df120862d90d20643e4d26d83`, inversa exacta. La doble lectura no garantiza atomicidad ni consumidor único; una carrera puede ocurrir después de consultar y no se debe eliminar webhook ni asumir restauración remota. Original .43/EVAL/paquete completo sin cambio: compatibilidad de fixtures que exigen deleteWebhook, ciclo normal, recuperación física y alcance siguen pendientes. No prueba webhook real activo ni daño móvil; ningún método remoto ejecutado, 0 €, HELD_NO_SWITCH, no entrega.

**P1 — cierre de workers de Telegram, 17:30 UTC (revisión de código exacto, no prueba de producto nueva):** [PR1 #8158469173](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8158469173) 10/10 contrastes host de hilos y flock sintéticos: `join(timeout=2)` retorna aunque hilo vivo, y abrir exclusión permite otro consumidor antes de terminar. Dot cotejó fuentes .43 `b5e40334…` y .44 `7ac37f4f…` exactas desde literales públicos: ambos `Vigilante.detener()` usan ese join sin recibo, y ambos bucles reales usan `revisar(notificar=True)` (no la variante raíz silenciosa). `.44` llama además `IncomeWorker.stop()` antes de cerrar lock; el módulo exacto `luna_ingresos_integracion.py` SHA256 `13501aa5a37785ade631e45ad8d4a6c3add684ab673c7c21540e3b5ae7647455` hace stop_event/wake y join2 sin recibo, `once()` abre DB, llama scan y sólo entonces revalida la cancelación, cierra DB en finally. No afirmar finalización de escritores, ausencia de envíos tardíos ni silencio por el retorno de estas APIs. El gate de recuperación existente debe comprobar cierre real de ambos hilos y escrituras admitidas, incluyendo una revisión/scan ya en curso y control positivo de parada cooperativa; mantener exclusión hasta cierre acreditado, retener transición si no se acredita, sin matar procesos desconocidos ni imponer espera infinita al móvil. Primer muestreo de Vigilante es referencia silenciosa; no sustituir toda revisión por `notificar=False` como arreglo de cierres o avisos, pues también cambiaría sonda/alertas. No modificación de estos métodos ni repetir prueba genérica: requiere prueba integral de ciclo y de límites del servicio real, hoy retenida. Ninguna evidencia de fallo de hilos del Redmi. CI general [52338398495](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52338398495) success offline, sin aceptación física. Alcance pendiente, sin gasto.

**P1 — identidad del propietario durante recuperación, 18:30 UTC (revisión exacta, contraste independiente):** [PR1 #8160023543](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8160023543) 12/12 controles sintéticos sobre clases de fuentes raíz, no sobre Redmi. Dot cotejó bytes auténticos `.43` b5e40334… y `.44` 7ac37f4f… reconstruidos del delta: ambos `Propietario` tratan ausencia o error de lectura/parseo como `chat_id=None` y vuelven a vincular el primer chat privado con escritura directa. La protección raíz posterior contra corrupción y creación exclusiva no está en esos bytes. El EVAL anterior verifica sólo titular ficticio del fixture; no acredita identidad real ni respaldo físico. En la recuperación de una instalación existente, exigir evidencia local autenticada de titular previo, formato/modo/identidad de archivo y correspondencia con respaldo/estado autorizado, antes de crear Aplicacion, iniciar sesión de sondeo o permitir envío; ante ausencia/corrupción/discrepancia conservar datos y HELD, nunca usar primer chat o texto histórico para reconstruir titular. Separar alta inicial expresamente autorizada de actualización/recuperación; controles positivos/negativos sobre misma identidad sin divulgar IDs. No aplicar el parche de una rama raíz sin reconstrucción y prueba integral de arranque con el contexto real de identidad; no se ha demostrado una pérdida de propietario en Redmi. Sin nuevo diagnóstico, código de producto, EVAL, canal o gasto. [CI 52348453177](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52348453177) success offline, sin validación física. Alcance pendiente.

**P1 — cursor durable y menú visible, 19:30 UTC (revisión de fuentes exactas, no nueva prueba de producto):** [PR1 #8161693660](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8161693660) 9/9 contrastes host sintéticos de las funciones raíz. Dot comprobó los bytes .43 `b5e40334…` y .44 `7ac37f4f…` exactos: ambos conservan `cargar_offset/guardar_offset` legados (ausencia/invalidez indistinguibles, temporal fijo que puede seguir enlaces, sin fsync), pero sólo el .43 los invoca en el sondeo normal. El .44 usa `RegistroEntrega` exacto del delta, SHA256 `56df0aa24dc22533ab01067c7bf753809e97f4b60dc1348ffd0668101a059214`, que ya distingue corrupción de ausencia, comprueba tipo/UID/nlink/modo/inode, crea temporal exclusivo y sincroniza fichero y directorio; reserva recibo/cursor antes de efectos. No atribuir el fallo legado a esa ruta ni afirmar seguridad integral: el arranque admite estado ausente/compatibilidad antigua y puede reconciliar archivos, por lo que la recuperación debe primero acreditar cursor y recibos auténticos de la identidad existente, directorio y estado de commit, sin reasignar, seguir enlaces/destruir temporales ajenos ni repetir efectos ambiguos. El retorno normal .43 requiere también estos controles antes de admitir sondeo. No hay prueba del defecto físico ni motivo para otro guard genérico. El objetivo del propietario es reducir comandos visibles; `/estado` y `/ayuda` son propuesta de interfaz. La función .44 fija sólo el menú predeterminado sin idioma (igual que [QA histórica](https://github.com/alfonsmalci-byte/Alfons-Malci/commit/23710fb77b7f426b1444422d659233636b7ab63d)); la [precedencia oficial de Telegram](https://core.telegram.org/bots/api#determining-list-of-commands) permite listas por chat/privado/idioma que lo superen. Escritura default en fixture, ayuda abreviada, controles de handlers y menú real son evidencias distintas. Reutilizar la futura aceptación ordinaria del menú visible y respuesta natural, sin borrar overrides ni pedir otra captura ahora. No consta override presente. Alcance pendiente; P2 sin resultado nuevo; [CI 52359103392](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52359103392) success offline, sin validación física. EVAL intacto, HELD_NO_SWITCH, 0 €.

**P1 — integridad de descarga de adjuntos, 20:33 UTC (QA host retenida):** revisado contraste independiente [#8163230078](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8163230078) 10/10 de fuentes raíz. Dot comprobó .43 `b5e40334…` y .44 `7ac37f4f…` exactos: el último sólo valida `file_size` en la variante 256 KiB y ambos aceptan cuerpo menor que tamaño declarado. Sobre método exacto .44 extraído del AST (sin ejecutar arranque ni resto del producto), HTTPResponse real con bytes sintéticos sin sockets: **3 reproducciones** (truncamiento 12 MiB/256 KiB y desacuerdo con metadato). Delta privado independiente de webhook, exclusivo `descargar_archivo`: 200 completo, no Content-Range, tamaño positivo válido si presente, límite original, cabecera única válida y coherencia de tamaños; si no hay ni longitud declarada ni tamaño Telegram, devuelve error recuperable (también chunked sin tamaño; compatibilidad real no comprobada); cuerpo exacto, error sanitizado, redirecciones originales sin cambio. **21/21** controles, positivos CL sólo/meta sólo/ambos, chunked con tamaño y 256 KiB; negativos truncada/vacía, límites, metadato inválido, conflicto/duplicado/partial, chunked corto y longitud indeterminada. Fuente candidato `2186e25db0eca2061a27c53d610ee40b6ec1339aae023822e4e2f83899a3fc8e`, patch `dd8ce0f42599353aafefe6f3bf37358644bb42d962b6eb80c56f31790e263e79`, prueba `24cd2ad127dc2026e0f9f36ee228e4e516aea268c1e03e47f0a88587b07a71ea`, recibo `39c73a57502c2df68a32d0b31a92adc89c0b2603b013cb5747e3f5aabd89de0d`, inversa exacta. No certifica contenido semántico, completitud fuera del encuadre HTTP, ruta real OCR/modelo/fotos o motivo del fallo físico. Requiere futura prueba integral de las rutas foto, documento, audio y guardado privado con éxito/error, sin persistir incompletos; no repetir contraste genérico ni ampliar límites. EVAL original intacto, ningún servicio remoto/API real, ARM, Redmi, coste o instalación. Alcance pendiente; P2 sin nueva evidencia. [CI 52369508825](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52369508825) success offline, no aceptación física. HELD_NO_SWITCH, 0 €.

**P1 — fidelidad de respuesta larga y aceptación de fotos, 21:30 UTC (revisión y distinción de evidencia):** [PR1 #8164799153](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8164799153) 12/12 contrastes de funciones raíz muestran pérdida de espacios; no coincide con los bytes auténticos .43 `b5e40334…` y .44 `7ac37f4f…`. Dot comprobó ambos: `dividir_texto` idéntico SHA256 de segmento `ddfcae0cb4fbde78f85070b99f6a404ddbd027e17ddf6444393a82b9b89d86d9`; conserva separadores, mide UTF-16 y usa partes exactas. **6/6** controles de función exacta seleccionada, código sintético recompila al concatenar, Unicode/límites/indentación intactos para texto no vacío; vacío tiene respuesta explícita. No portar arreglo de raíz ni cambiar esos bytes. La numeración y la entrega/renderización real por Telegram son independientes; conservar criterio de recibo por parte, no repetir envío ambiguo, no certificar copia del código desde cliente sin prueba. Sobre fotos: el OCR local físico histórico extrajo datos conocidos de una imagen controlada, no prueba de igual resultado vía Telegram ni del candidato; después se informó falta de lectura y continuidad con la misma foto. Las fixtures existentes de foto natural simulan descarga y la corrección retenida 20:33 sólo abarca transporte. Para futura aceptación ordinaria si fotos entran en alcance, reutilizar recibo sintético sin datos privados, preguntar total en lenguaje natural y después referencia sin reenviar; distinguir descarga íntegra, OCR correcto, continuidad con misma imagen y visión semántica. No inferir esta última de texto reconocido, ni causa de fallo de transporte. Sin nuevo pedido al propietario, llamada remota, rama, variante de producto ni pruebas físicas. Alcance pendiente; P2 sin nueva evidencia; [CI 52379939509](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52379939509) success offline. HELD_NO_SWITCH, 0 €.

**P1 — fixture de aceptación de fotos disponible, 22:30 UTC (sin nueva ejecución del producto):** [PR1 #8166281769](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8166281769) proporciona receta reproducible y hashes A/B/C de imágenes sintéticas, 7/7 controles OCR real host Tesseract 5.5.0. A/B comparten total 87 pero distinta forma/color, C cambia total a 43. Reutilizable en la aceptación prevista si entra fotos en alcance: pregunta natural y seguimiento del mismo adjunto; nueva foto C no hereda A; sin evidencia semántica no afirmar forma/color; fallo de descarga no sustituye referencia válida. No confundir prueba del fixture con handler, persistencia, visión, Telegram ni Redmi. No regenerar o repetir OCR ahora. La referencia de recibo conocida y el total mantienen alternativa de aceptación mínima; preservar límite de alcance y no abrir proveedor. P1 sigue HELD_NO_SWITCH, P2 sin nueva evidencia, [CI 52389925061](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52389925061) success offline; 0 €, sin instalación ni solicitud adicional.

**P1 — composición de correcciones Telegram para el alcance completo, 22:50 UTC (QA host retenida, no instalador):** tras la decisión del propietario, Dot reconstruyó exactamente los 112 de base .43 y mapa204 del EVAL mediante archivo público .42 SHA `b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124` + literal .43 `16d285105c5d95346efc58d2e042ad60463c28e0756e03e45bf6a1462477bd20` y delta `3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6`; dos ajustes LF de entrada exactos ya conocidos, mapa old/new íntegro. Composición de los dos parches retenidos (webhook y encuadre adjunto) sobre `telegram_luna.py` sin modificación de otras203 fuentes, intermedio `c42d30bb7faa0de0935313061e6b351b9a2bb50d198d988c320390e228b8f576`. En los handlers reales se reprodujo además aceptación de foto cuyo cuerpo/CL coincidían entre sí pero no con el tamaño original del mensaje, cuando `getFile` omitía tamaño. Nuevo delta pasa tamaño opcional original a descarga en foto/documento/audio/guardar foto; valida si está presente, coteja con `getFile` y CL/cuerpo, admite tamaño original verificado como evidencia alternativa si falta metadato de respuesta; no cambia límites ni redirecciones. Fuente final `4a066a3442573f36ac5e68996a232ef2081c01d9e39b6915f8aa0849fa378bfe`, patch compuesto `7e0bfb4108ec49a0b222eef3a5885a2cd8a1bfd702e5240fec4874a93a7ea884`, inversa exacta a `7ac37f4f…`. **51 controles de laboratorio** sobre esa misma fuente: 14 entrada/webhook con transporte sintético (antes de trabajadores), 9 rutas reales foto/seguimiento/documento/audio/archivo privado con HTTPResponse sintética y OCR/transcripción simulados (un adjunto sintético íntegro guardado, ninguno incompleto, sin historial/modelo), 8 controles reales de tamaño original con reproducción del defecto previo y continuaciones positivas, 20 regresiones de fotos existentes (sólo fixture de menú adaptado en memoria para el nuevo `getWebhookInfo`, originales intactos). 204 mapa exacto, todas fuentes Python compiladas, 203 sin cambio; ZIP privado reproducible de fuentes de laboratorio solamente 588.694 B SHA `f37a9c80fdca90cf185e61ce3c01a23061bbb4fb59d73047ccda8ba54cf5509c`; recibo `a4b837ecd0fb290538e7432a00fd296d35a99ec6aa7490ba0cf6d7e34356fafd`. Ensayos independientes previos no sumados aparte. No proveedor/semántica neuronal/Telegram real/ARM/Redmi, no arranque normal de workers, identidad física, precedencia de menú, recuperación normal o totalidad de funciones. EVAL congelado intacto, ningún instalador, canal, gasto ni carga de código opaco. Siguiente paso: usar este conjunto exacto en aceptación normal integrada y conservar fixtures; no repetir ensayos de componentes ni presentar el ZIP QA como entrega. La elección es actualización completa, no núcleo limitado: todos los gates físicos/recuperación siguen abiertos. HELD_NO_SWITCH, 0 €.

**P2 — referencia de herramienta después de turno fallido, 10:16 UTC (QA):** [52272847322/job161653849490](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52272847322/job/161653849490) PASS, 14 Send reales SDK35 x86_64 sin inferencia del modelo. Baseline: elección de detector, pregunta ajena que falla y deja borrador, seguimiento ambiguo que recuperaba indebidamente el detector anterior. Candidato usa recibo existente del turno directo reconocido, conserva respuesta OCR genuina inmediata y aclara si antecedente fallido o derivado; elección OCR autónoma sin cambio. SQLite 3 filas antiguas exactas +9 nuevas, fallos no guardados. [Mapa c8c42115](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/c8c421150f6cd459e1d643793484eef04c24c913/.github/qa-manifests/luna-android-capability-receipt-source-HELD-QA.json) SHA256 `4f5246d94e0d41e6bb0e5808805160b85fc245beb507bb7e4be4dd84e716b006`, 62 producto/118 QA, único delta MainActivity.java. [PR2 #8146971428](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/2#issuecomment-8146971428). No nueva capacidad de visión, inteligencia neuronal, dispositivo, publicación o gasto. P1 sigue esperando alcance; la instalación anterior continúa intacta.

**P2 — continuidad de conversación social, 09:12 UTC (QA retenida):** mientras espera el resultado físico P1, se reprodujo el defecto `¿Y tú?` que introducía ficticiamente «Yo estoy bien» y el mensaje de la captura `Yo bien,y tú?` que no tomaba ruta de continuidad. [Run 52262579125/job161619832084](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52262579125/job/161619832084) PASS: fuente anterior exacta, JVM y 13 Send reales Android15 SDK35 x86_64 sin inferencia; nueva ruta usa el mensaje anterior directo y reconocido y el actual literalmente en primer intento y corrección, no aplica ruta a antecedente ajeno/derivado/fallido, sin afirmar exclusión general de historial citado. Actual cuatro filas antiguas SQLite exactas y ocho nuevas (12), conservar borrador en fallo. Respuestas de callback sintéticas, no prueba de calidad neuronal ni de Redmi. [Mapa exacto 74b3e322](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/74b3e3221de2d3d531e1e656451830d50920cb11/.github/qa-manifests/luna-android-social-grounding-source-HELD-QA.json) SHA256 `8b3d1506e2f74b12d0836351e5360ca1e55bfa446910084e652863ea4ae9a789`, 62 producto/118 QA, sólo Brain, Context y MainActivity. [PR2 #8145357748](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/2#issuecomment-8145357748). No modelo nuevo, gasto, artefacto publicado, firma, instalación o cambio de canal.

**Relevo P1 prioritario (02:17 UTC; todas las pruebas son QA, no instalación):** la reconstrucción adaptativa sigue retenida; no usar el paquete manual anterior que exige la base exacta. La variante física difiere y aún no hay prueba completa de procedencia, sello activo/anterior ni entradas de servicio. El diagnóstico de solo lectura [versión fijada](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/85b52d6c61c9664f72d54ae417ee0d550462ab2c/termux/desarrollo/luna-procedencia-compatibilidad-readonly-v2.py) está preparado, no se ha ejecutado en el dispositivo: sólo categorías/hashes de nombres públicos comprobados, sin contenido privado ni prueba recursiva. El manifiesto de descriptor [retenido](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/ee3c2dcf1125a3d420016eea6124bb14f7243298/termux/desarrollo/qa/adaptive-actual-descriptor-HELD-20261228.json) no autoriza sustituir la variante real.
- [Transacción nativa y guardas](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52201680218) PASS en Termux firmado UID10209 SDK35 x86_64, fixture estricto 112→204 y datos/seal/rollback con cuatro SIGKILL reales. [Runit inactivo bajo locks](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52202649849), [sombras](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52203213757), [rollback específico](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52204652674) y [restauración proceso antiguo sintético](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52205427137) PASS separados; no equivalen a servicios reales del propietario.
- [Entrada gestionada nueva](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52206209188) PASS: runsv real no actúa hasta liberar locks y diario; ciclo real de automejora, compilación/mapa204 controlados (sin suite nativa completa), ciclo false por servicio_caido/dependencia_pdf pendientes; TelegramBot real con transporte sintético local, cálculo 87, lenguajes204, cursor499→501; sin proveedor ni red externa. [Rutas directas acotadas](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52203755598) y [CLI gestionada](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52206932002) PASS, sólo prueba local, auditoría completa/acciones no verificadas retenidas; lanzador físico antiguo no sustituido.
- [Worker v3 nativo](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52205537198) PASS de snapshot, ruta de biblioteca vinculada, timeout y flock heredado, sin red. [Ciclo combinado host](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52206821773) 1180/1224 ejecutadas PASS, 44 omitidas; [nativo](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52207105463) compilación/mapa solamente, objetivo87→curiosidad sin fuentes→conocimiento, persistencia y bloqueo correcto. No afirmar suite completa nativa ni servicio integral con tareas dinámicas todavía.
- [Rollback Telegram antiguo acotado](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52206638987) PASS con código original y transporte sintético, cálculos 87/20; [automejora antigua degradada](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52207537541) PASS verificador exclusivamente sintáctico 112/112 antes y después, sin ejecutar ciclo, reparación, promoción, suite ni proveedor. Arranque autónomo antiguo normal sigue retenido, no adoptar modo degradado como sustitución silenciosa.
- Paquete local privado de inspección EVAL 2.433.744 B, 52 entradas y 51 hashes comprobados, **no instalador** ni firma/entrega/canal. Contiene únicamente fuentes/activos públicos de QA y documentación de límites. Sigue pendiente composición real de entrada+worker, procedencia física completa, entorno ARM y servicios, restauración segura del ciclo antiguo y pruebas de capacidad. No forzar paquetes/actualizaciones, coste ni publicación. P2 permanece separado: conversación local insatisfactoria; no nueva versión final.

**Comprobación 02:30 UTC:** [composición supervisada real v3](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52208923544/job/161448213347) PASS en Termux firmado UID10209 SDK35 x86_64, segundo intento tras HTTP503 antes del código: runsv inactivo bajo ambos locks, liberación durable, objetivo87→curiosidad sin fuentes→conocimiento, 40 imports, persistencia, compilación/mapa204 sin suite completa nativa, ciclo false con servicio_caido/dependencia_pdf y tres sv bloqueados; sin red ni servicio real. [Ciclo local antiguo acotado](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52208672335/job/161447106108) PASS antes y tras rollback: sintaxis112 y cálculo exacto real, ejemplos no exactos rechazados, 30 imports; sin ciclo autónomo general ni reparación/promoción/servicio/proveedor. No sustituir silenciosamente automejora antigua por modo degradado; restauración byte/datos no demuestra servicio normal. [Receta EVAL reproducible](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/79db8719d18680321e8f2a5507a8b286eb5a8577/termux/desarrollo/qa/adaptive-eval-envelope-replay-HELD-20261228.json) reproducción exacta privada, no ZIP publicado. Paquete EVAL original inalterado. Pendiente procedencia física, prueba recursiva y ARM, identidad/arranque de servicio, fallback antiguo autorizado o seguro. Mientras se espera, comprobar PDF sintético aislado sin modificar PREFIX y fallo concreto de eco interrogativo P2 (sin repetir inferencia ni promover modelo), no descargar candidatos inútiles ni forzar instalación.

**Comprobación 02:44 UTC — PDF y calidad P2:** [PDF opcional retenido](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/acc817bb520bdab63fe57a22381269ea835104ec/termux/desarrollo/qa/adaptive-optional-pdf-native-HELD-20261228.json): rueda pública pypdf7.4.2 BSD-3-Clause exacta 441.183 B, RECORD65/1.897.510 B, sin dependencias por defecto en Python≥3.11. Host real PDF sintético bajo AS512MiB PASS; [nativo](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52210674200/job/161453593976) falló antes de resultado del parser por Scudo/mmap, SIGABRT -6, no afirmar capacidad ni preservación posprueba de PREFIX que no se alcanzó. Sin instalar paquetes/relajar límites; handler original en proceso principal no apto para promover PDF arbitrario. P1 sigue esperando procedencia física, no repetir matrices.
- **P2 eco literal interrogativo:** [52210467417/job161452942322](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52210467417/job/161452942322) PASS SDK35 x86_64, baseline callback sintético guardaba la pregunta como respuesta; nueva guarda limitada conserva pregunta original, intenta una sola corrección, si doble eco conserva borrador sin fila falsa. ES/IT/SQ, literal/translation y respuesta válida preservados; 10 Send reales, callbacks sintéticos, cero modelo/nativo de inferencia, SQLite1→7→8 prefijo exacto. Mapa [0f3a8937](https://github.com/alfonsmalci-byte/Alfons-Malci/commit/0f3a89379d7f5d5122a6fb6169906a774bcb6dae) SHA1f3d399da0dc5845537886f2cf9f3625d3982defb9925c956ef55d2cd1d716fe, sólo LunaBrain.java 745b7d67…, PR2 #8136987172. No es mejora demostrada del modelo neural.
- **Modelo P2:** comparación de metadatos oficiales, sin descarga/inferencia. Qwen3-1.7B Q4 1.28GB y Qwen2.5-1.5B Q4 1.12GB exceden bundle/importe actual (512/900MiB); Gemma3-1B IT806MB sólo encaja en límite de archivo, no evidencia real de razonamiento y requiere revisar licencia. GGUF cognitivo actual no admite importación, reserva inicial peso+450MiB/umbral SO, 4GB físicos ≠ libres. Resultados previos reales de 0.5B y 0.8B deficientes; ninguna promoción, ni ampliar límites a ciegas. Activo separado verificado es opción futura sólo con prueba realista de calidad, memoria/latencia, licencia, firma e integridad. Mantener versión instalada y no prometer inteligencia por una guarda de salida.

**Seguridad PDF — 03:31 UTC:** revisión PR1 #8137841027 corroborada: [CNA VulnCheck CVE-2026-156183](https://www.vulncheck.com/advisories/pypdf-through-7.4.2-memory-exhaustion-via-retained-decoded-streams) y [OSV](https://osv.dev/vulnerability/CVE-2026-156183) reportan agotamiento de memoria que afecta hasta pypdf7.4.2, CVSS4 8.7 CNA. [PyPI](https://pypi.org/project/pypdf/) aún muestra 7.4.2 como último archivo publicado; [PR upstream #4676](https://github.com/py-pdf/pypdf/pull/4676) fusionado el 19 dic, commit correctivo referenciado 2550097432a05e044155ddc3be1266c6b3e181a3, no se ha verificado versión publicada corregida. El fallo benigno Scudo del laboratorio NO se atribuye al CVE. Retener el pin y parser arbitrario incluso si se resolviera el allocator; sólo nueva evaluación con versión corregida comprobada, aislamiento real de Telegram, límites duros y recuperación del servicio/datos, sin rebajar protección ni aplicar commit a ciegas. No instalar, descargar ni repetir. La prioridad física y rollback siguen pendientes.

**Control de arranque Python — 04:31 UTC:** PR5 #8136683571 documentó contraste host 5/5: `-I -B` no deshabilita site global y un hook .pth sintético puede ejecutarse antes de las guardas. [Python 3.14 -S](https://docs.python.org/3.14/using/cmdline.html#cmdoption-S) y [site](https://docs.python.org/3.14/library/site.html) confirman semántica. No hay evidencia de hook adverso en Redmi; no invalidar resultados de laboratorios de runtime firmado, pero tampoco atribuir aislamiento de site a esos resultados. Sonda de procedencia anterior fijada NO se enviará: revisar variante mínima stdlib-only con `-I -S -B`, exigencia no_site y prueba negativa, conservar alcance/salida, no incluir datos del propietario. Separadamente revisar arranque supervisado/worker v3 con runtime firmado y dependencias explícitas aprobadas, sin ejecutar site.main/addsitedir ni aceptar ruta arbitraria; comprobar compatibilidad antes de modificar candidato, no confundir -S con sandbox ni con prueba del cargador/stdlib físicos. EVAL anterior no alterado. Otra revisión externa está contrastando allocator/AS (PR1 #8139119782); no duplicar ni relajar límites. Sin acción del propietario antes de 09 CET.

**Cierre de guardas de arranque — 04:55 UTC (QA):** nueva [sonda fijada f0c9170a](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/f0c9170a55c9cd5140d8ee7e539de7713c680d41/termux/desarrollo/luna-procedencia-compatibilidad-readonly-v2.py), SHA256 `17cfe7f7a9fccacaf24c5e744722c172ecfaceb59a5f77957b08e8f1fca1f879`, 42.963 bytes UTF-8. Sólo añade condición no_site; misma salida positiva host, anteriores límites privacidad y negativo real con -I -B; [informe](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/dac030d4cd579ecf132ee1be811788c93efc1400/termux/desarrollo/qa/PROVENANCE_V2_NARROW_HELD_20261228.md). Invocación externa absoluta -I -S -B, no ejecutar sonda previa, falta comprobación física y no es verificación de loader/stdlib/sello completo. No almacenar salida del propietario en GitHub.
- [Worker no-site nativo](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52225380542/job/161500675495) PASS signed SDK35 x86_64 UID10209: rutas stdlib/dynload identificadas, sin site ni dependencias arbitrarias. Hook benigno sintético sí con flags antiguos y no con nuevos; worker web real bloqueó URL reservada, identidad/ruta equivocada rechazadas antes de spawn. [Informe](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/19c6df03de44b17e3263e695ecd2cda3995099f3/termux/desarrollo/qa/ADAPTIVE_MANAGED_WORKER_NO_SITE_NATIVE_HELD_20261228.md).
- [Arranque real runsv no-site](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52226460617/job/161504099837) PASS esquema2 y argv/config/identidades exactas, ejecución retenida con locks y diario, acción acotada tras liberar, .pth no ejecutado, 13 imports y recibos exactos; [informe](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/c247662f1aa97a10eec7f5a7d6d2de681dadc496/termux/desarrollo/qa/ADAPTIVE_SUPERVISED_NO_SITE_NATIVE_HELD_20261228.md).
- [Ciclo supervisado no-site compuesto](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52227256962/job/161506649654) PASS controlado nativo, mismo PID tras release y flocks libres, objetivo87→curiosidad sin fuentes→conocimiento durable, 40 imports, único subprocess real exacto -I -S -B, tres sv bloqueados, 204 compilados, suite nativa original no ejecutada, no cache ni notifier, cycle_ok=false con servicio/PDF pendientes, .pth sin ejecutar y recibos exactos. No evidencia de hook adverso del usuario. Estos gates no cubren verificador original completo, Telegram real, arranque autónomo antiguo o ARM/Redmi; no sustituir fallback ni publicar EVAL, que permanece inalterado. Pendiente procedencia física y prueba completa de recuperación.

**Control de caché Python — 05:31 UTC:** PR1 #8140139981 contraste host sintético 7/7: `-B` evita escritura, no lectura de caché timestamp/hash no comprobado; [sys.pycache_prefix](https://docs.python.org/3.14/library/sys.html#sys.pycache_prefix) y [PEP552](https://peps.python.org/pep-0552/) confirman semántica. Prefijo privado vacío mediante argumento externo `-X pycache_prefix` eliminó lectura de caches en fixture; no es sandbox ni prueba física, no evidencia de caché adversa del propietario. Sonda f0c9170a se ejecuta como archivo principal verificado e importa stdlib, pin no cambia; revisar sólo invocación con directorio temporal privado vacío y limpieza exacta, sin repetir matrices. Auditar aparte si cargadores de proyecto/ayudas ya compilan bytes verificados y si runtime firmado tiene ruta sourceless/caché; no presumir vulnerabilidad ni seguridad sin comprobar. No borrar cachés físicas, editar EVAL, relajar límites o actuar sobre propietario antes09 CET.

**Cierre de caché — 05:36 UTC:** sonda f0c9170a / 17cfe7… SIN cambio de fuente; [prueba enfocada](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/dc1df1fc3ec24935d9c9da239b0da1c12713f607/termux/desarrollo/qa/test_provenance_cache_prefix_qa.py) y [reporte](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/101cc232d5d0ba3d1628653444e69d62268c6c23/termux/desarrollo/qa/PROVENANCE_V2_NARROW_HELD_20261228.md) host positivo sobre fixture previo: salida byte-idéntica, directorio absoluto privado 0700 vacío antes/después, hash idéntico y rmdir exacto. Invocación final incluye literal HOME/PREFIX canónicos, mktemp privado, -I -S -B -X pycache_prefix en directorio recién vacío; sólo retirada de temporales propios (sin rm-r), no ruta alternativa. Pendiente ejecución física, sin publicar su salida.
- Auditoría exacta independiente del runtime y cargadores: VerifiedFinder/ayudas/bootstrap gestionados compilan directamente bytes verificados: contraste host sintético con caché previa devuelve fuente87. Un módulo sourceless .pyc directo sintético por loader ordinario devuelve13 aun con prefijo privado vacío, sin escribir caché alguna. No atribuir esto al Redmi ni loader gestionado. Python3.14.11 x86 .deb exacto SHA4e6e7133… contiene 565 fuentes stdlib/75 extensiones, 0 pyc, pero postinst ordinario usa py3compile (el laboratorio sólo extrajo paquetes). 20/22 paquetes exactos inspeccionados sin bytecode; dos pins ncurses/ncurses-ui-libs no disponibles en ese momento; no sustitución ni nueva prueba nativa de conjunto. Futuro arranque requiere prefijo privado vacío vinculado desde invocación + inventario exacto de runtime/dependencias, rechazo de rutas sourceless no autorizadas, sin borrar datos/cachés ni ampliar permisos. EVAL anterior no cambiado; no repetir matrices ni instalar. P1 sigue esperando procedencia física, P2 modelo sin mejora demostrada.

**Control de ZIP implícito CPython — 06:33 UTC:** contraste independiente PR1 #8141472667 host5/5, [documentación Python3.14](https://docs.python.org/3.14/library/sys_path_init.html) confirma ruta ZIP en sys.path aun ausente; fixture benigno podía importar ZIP creado, retirada interna sólo protege imports posteriores. La sonda f0c9170a (sin cambio de fuente/pin) mantiene -I -S -B y prefijo privado de caché vacío; añade comprobación shell previa de ausencia de `$PREFIX/lib/python314.zip` incluyendo enlaces colgantes, con TERMUX=NO_COMPROBADO si existe. Host shell ausencia/regular/enlace/dangling PASS, no leer/eliminar ni otra prueba física. Sin prueba atómica o acusación de ZIP del propietario.
- Auditoría exacta del arranque no-site: worker a7aff34… startup_guard antes de subprocess.run sí verifica ausencia léxica, no atómica ni inmediatamente pre-exec; primer arranque supervisado schema2 a1de4eef… q.load_config/IdleRunitAdapter previo a sv up. **Pendiente:** re-ejecuciones autónomas de runsv no llaman necesariamente la validación externa; run esperado sólo cd/export/exec, launcher elimina entrada después de inicializar Python. Antes de promover, requerir guard externo para cada spawn/restart del supervisor e inmediato en worker, dir de lib autenticado por fd/fstat identidad y nofollow, basename stat aceptando sólo ENOENT, rechazo de cualquier enlace/objeto/error, inventario de runtime y exclusión de escritores concurrentes, sin eliminar archivos. El laboratorio firmado ZIP ausente, owner no comprobado; no repetir nativo con 2 paquetes exactos no disponibles. EVAL/core sin cambios. Próxima intervención física única después09 CET; no instalación, gasto ni release.

**Trabajo 1 — base única para reconstrucción manual:** [mapa durable exacto 09673dde5410120ece767b14f7a3f8f4716c0b7e](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/09673dde5410120ece767b14f7a3f8f4716c0b7e/termux/desarrollo/manifiesto-8.0.44-contexto-durable-native-QA.json), blob 5028e21af2dfecf8b318196f819f1853793ae9d2 (112 origen / 204 destino).
- Archivo manual QA, **3.068.699 B, SHA256 dccd9801cbe8f505673390a78799fd4877a3c2af254bad0d4a3c67da5662b276**; mapa plano `d9763a27f90d6c7f1bccde23c1803898e75bce7ead83dfeb81dc304f22ed9f62`; delta148 `49f17b1e1a9ed7ad81e021d4d9215e334797994706b7dced5620263614718143`. [Instalación/rollback UID Termux Android15 x86_64](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52090895309) y [reconstrucción independiente exacta](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52102358126/job/161106038301) PASS: pines externos antes de ejecutar, 3 alteraciones rechazadas, 0600 exacto. Artifacts []; fichero CI efímero, no entrega pública. **Materialización privada 12:37 UTC PASS:** [informe y scripts QA inmutables](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/8a09560e612f99df351e5cc40992ccf0d3b52084/termux/desarrollo/contexto-durable/private-materialization-qa/private-materialization-HELD.json), SHA informe08729ec09d84cc587dee5fc357ff0c34bd7604187c09bdb19bad70f91a5e43c2 blob0bc92e5b…. 49 entradas públicas/pin, 24 etapas offline bwrap FS privado/readonly y seccomp niega sockets incluso hijos, entorno limpio; pruebas reales AF_INET/INET6/UNIX EPERM y rutas host invisibles, no afirmar namespace red separado. Mismo archivo 3.068.699 B SHA dccd9801… verificado 0600 y enlace único, conservado en privado; no ejecutado/importado, no subida a Library/artifact/release ni otra matriz. No publicar ni entregar hasta gates. **Activos OCR** [PR5 #8120287582](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/5#issuecomment-8120287582) 2/2 datos+licencia exactos, tessdata_fast4.1.0 commit65727574…, licencia Apache2; no GPG local ni auditoría completa. Contexto de último hecho tipado presupuesto/velocidad recuperado tras SIGKILL con ACK/propietario/cursor y límite 600 s; no memoria semántica general ni transporte Telegram real. OCR LUNA/aritmética racional verificadas en pruebas anteriores del mismo linaje. No repetir matrices aprobadas.
- **Control de entrega distinto, 13:38 UTC:** privado fichero sigue 3.068.699 B / 0600 / 1 enlace / SHA exacto. [Auditoría estática del contenido y procedencia](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/a07676fb3f0c3cf1aedae141e4f7cc99443248dd/termux/desarrollo/contexto-durable/private-materialization-qa/manual-static-HELD.json), SHA1a1c8cacfabbd01d4d36a529ba360095e8bca888829484fff30f114f9a7b7b7f blobd3a80bae…: 21/21 miembros con pines, 2.296.034 B ZIP, flat112/204 y delta148 (92 nuevos/56 modificados); 146 bases raw/ausente coinciden, dos restantes gestor_keys_luna/viajes_luna se verificaron de fuente42/43 exacta con dos saltos terminales, normalización reproduce ambas huellas. Worker ELF ARM64 13.280 B SHA e37c1e0e… coincide [compilación previa exacta](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/51595903910/job/159472423755), fuente C y avisos ORT exactos, NDK27.2 clang-r522817c manifiesto/NOTICE y LLVM/compiler-rt LICENSE recuperados; no runtime de worker ARM ni licencia completa. El modelo ONNX y ORT no están en paquete, sólo worker propio y ruta opcional --abrir-vision (5 GET directos 69.220.813 B tras INSTALAR). --abrir normal no descarga visión (no prueba general de egress/coste). Original ONNX LFS pointer exacto en commit c5cae0f1942c8d7727372c7b1f6b485aa39e4421 coincide 9.540.809 B SHA2b79e6…; card HF Apache2 metadata y MIT texto/SPDX, repo raíz Apache2 y card específico MIT: resolver avisos del componente antes de promover visión, no declarar clearance. No ejecutar candidato ni enviar aún. 
- **Regresión acumulativa exacta durable204, 13:33 UTC:** [52116167455/job161150150826](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52116167455/job/161150150826), fuente112/204 pre/post exacta, Python3.12.3 loopback-only, 1.224 descubiertas/ran, **1.202 PASS, 22 omitidas, 0 fallos/errores**; 17 age runtime ausente, 4 UID age fixture, 1 motor opcional. 35,936s. PR5 #8121557950. Gate nuevo sobre bytes durable, no repetición del host anterior ni matriz nativa, [Complemento nativo exacto 52116548756/job161151366886](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52116548756/job/161151366886) SDK35 x86_64 UID10209 firmado, Python3.14.11/age autenticado, 21 PASS distintos (4 NativeMenu+17 Activated), 0 skip/error/failure, mapa204+112 exacto pre/post, pico RSS52.244KiB. Root compara los IDs exactos de las 21 omisiones host con los 21 PASS nativos (igual conjunto, sin doble conteo). **1.223/1.224** entre ambos entornos; única omisión motor opcional EN. CLI age (devel), versión prueba por pin firmado, no etiqueta CLI. No ARM/Redmi ni real Telegram/proveedor, no reconstrucción del manual.
- **Núcleo ARM64 QA estático y entradas privadas 14:36 UTC, separado de voz/EXIF:** [snapshot 685e10b26640cad2f34c9715564de78e7523578d](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/685e10b26640cad2f34c9715564de78e7523578d/termux/desarrollo/provenance/core-arm64-20261227T1436Z/snapshot-HELD.json) SHA256 `ddb6a9b66bccc1537a9862e1501f4cfa41fa1657f2b07fb655e1e6669c139cc4`, blob22069cd2…, 18/18 blobs readback. 22 nombres/versiones ARM exactos al gate x86 age/core 52116548756, GPG oficial FPR CC72CF8B… sobre InRelease f71122… e índice df6bbc6… 743.785 B en 9 partes, reverificación offline. 22 GETs reales 14.756.904 B y SHA/tamaño/control/namespace verificados; regulares expandidos61.014.457 B sin scripts. `readelf` 132 AArch64, 129 RUNPATH canónico, fuera de candidatos privados libc/libdl/libm/liblog, **no carga real**. APK original público Termux v0.118.3 ARM64 SHA `72fdb596045116bf5ba1b5bdf5b26fddb9acc0bd074ad9f2da9eb0ae85e83a4e` /35.106.607 B, SDK35 oficial verifica v2 un firmante b6da0148…, aapt package com.termux c1002 ARM64. 23 insumos privados rehash 49.863.511 B 0600 / enlace único, no APK/.deb/SDK publicado. [PR5 #8122844297](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/5#issuecomment-8122844297). Reutilizar exactos si existe entorno ARM autorizado; no repetir descarga, no sustitución rolling. [Device Streaming documentación oficial](https://docs.cloud.google.com/developer-device-platform/device-streaming) indica 30 min/mes para proyecto sin cuenta de facturación; no se ha verificado proyecto elegible/acceso/cuota real (consola no disponible). No alta, reserva, cambio facturación o pago. Si llega entorno sin facturación, verificar API/ABI/coste/cupo, aislamiento y loader maps, ensayar sólo datos sintéticos; no confundir laboratorio físico con Redmi ni usar historial privado. No modificación fichero manual ni canal.
- **Alineación 16K ARM64, 17:40 UTC (estática distinta, no Redmi):** [informe 564fc643](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/564fc643302ee238ee44d06e8c244c8b398ec6e9/termux/desarrollo/provenance/core-arm64-20261227T1436Z/page-alignment-HELD.json) SHA98f6f0d06203d34c8eddf3451e21ff223a93e654402413f2f8e3abe8b2402c70 blobd2a33cc4… root rehash 22 .debs privados, 14.756.904B y 61.014.457B regulares, 132 ELF (1 ET_REL python.o no cargable), **131/131 LOAD/RELRO estáticamente 16K** según [Android Developers](https://developer.android.com/guide/practices/page-sizes), 392 LOAD16K+8LOAD64K,34 RELRO alineada/97 al final RW. APK oficial Termux0.118.3 SHA72fdb596… ambas JNI comprimidas, 2/2 LOAD4K incumplen criterio estático; no afirmar RELRO riesgo concreto fuera de LOAD ni condición ZIP de mmap comprimida. [Upstream paquetes #21688](https://github.com/termux/termux-packages/issues/21688) confirma reconstrucción de casi todos paquetes NDK28; no prueba de compatibilidad APK instalada. Redmi página real desconocida, Termux actual funciona; no recomendar reinstalarlo. Worker visión opcional embebido e37c1e0e… 4/4 LOAD4K, contraste readelf real. [Variante opcional 16K 52146292559/job161246594242](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52146292559/job/161246594242) SUCCESS: NDK27.2 clang18.0.3 r522817c recompila baseline exacta e37c1e0e…13.280B antes de flags único max/common 16384, nuevo **13.280B SHA ce33725e7211b8167e65e5acd18d81b5bd20f9fb9ccd79494623b003b9b59545** 4 LOAD16K/RELRO alineada; cinco DT_NEEDED y 31 imports iguales, sin RPATH/RUNPATH. libonnxruntime cdb41e8b…36.307.784B 3 LOAD16K+RELRO fin LOAD PASS. [Informe cd46a8ad](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cd46a8adb98a3baacfa16fa605e55ce4b1c28108/termux/desarrollo/provenance/object-arm64-page16k-HELD.json) blob91290495…, PR5 #8126392862/#8126450096. Sólo sustitución linker opcional; sin ejecutar ARM, modelo/fotos, licencia completa o binario publicado. No sustituir worker antiguo/manual congelado, no descargar modelos ni solicitar permiso nuevo. AOSP APEX de prebuilts bajo tags Android15 r1/r36 mismo blob AArch64 que commit explícito android14-dev, no usar como prueba API35; ruta ARM real sigue pendiente.
- **Estabilidad local P1, delta nuevo HELD204 sobre durable204, 15:42 UTC:** [mapa 1ee7a57e72400a349bc22805339437a1c955505f](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/1ee7a57e72400a349bc22805339437a1c955505f/termux/desarrollo/manifiesto-8.0.44-socket-deadline-HELD-QA.json), SHA b0a80f445e429067c10f871b86f07e046e56024320ca183afe4d22dea7f54a0a blob99ad6a01…, raíz compara old112/assets idénticos y nuevo204↔204 **sólo luna_cerebro_socket.py d62a5999b48075e76431f02cfd28a368a4c43543d8eb0a682a3cf29880fa804d → e192bf1a77485dd9977dc4383a822268c50bed748994f73102ce15c14a9c445b**. [Patch ec45bfcc](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/ec45bfcc430a7f4de8454054b22c2cb44b2a522e/termux/desarrollo/contexto-durable/local-http-deadline-held/luna_cerebro_socket.patch), SHA a9660bf93c1b79c491354d4ce558ec0a5d6cef78b7e2e404b67543c04aeae30b blob a14d1f87…, aplicación local exacta comparada. [Host reproducción 52131206894/job161198261922](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52131206894/job/161198261922): timeout 0,2s aceptaba cuerpo fragmentado .702s/cabecera .351s, control .001s; primer 52131089601 falló antes de peer por sysfs netns, sólo fixture ip link corregido. [Host candidato 52131490828/job161199174814](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52131490828/job/161199174814): netns sólo lo/UID1001, control .001s y fragmentos .076s aceptados, cuatro lentos cuerpo/cabecera/combinado/silencio rechazados .201s, desconexión del peer confirmada, 9 inválidos sin socket, 19/19 regresiones previas sin skip, 5 hashes exactos pre/post. [UID Android15 x86_64 real 52131756156/job161200031090](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52131756156/job/161200031090): root logs 15:42:39–47 UID10209 firmado, 22 core/Python3.14.11, baseline .702/.352, candidato .001/.076 y 4×.201, 9 inválidos y 19/19 antiguos en3.391s, fuente base/candidato post exacta; [informe 2045741b](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/2045741b19ce37ea09e0ec890a260bddc23c133a/termux/desarrollo/qa/native-http-deadline-HELD.json) blob8be6eea2…, PR5 #8123995548/#8124032423/#8124114951. Plazo monotónico por HTTP local (connect/sendall/recv_into + postparse, cierre response), no garantía de plazo global de turno ni reproducción de cuelgue real del motor. No modelo/ARM/Redmi/proveedor. **Nueva regresión acumulativa exacta sobre mapa HELD204 [52132367737/job161201987152](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52132367737/job/161201987152) SUCCESS**: root logs 15:45:40 old112/durable204 exacto y único delta, 15:45:54 mapa204 pre, 1224 descubiertas; 15:46:38 1224 ran/1202 PASS/22 skip/0 fail/error/loader, 44.282s, mapa204 post exacto. 17 age runtime +4 native age fixtures +1 motor inglés opcional omitidos; [informe 96448052](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/964480526cc316103b8556bf27ab18424505afc7/termux/desarrollo/contexto-durable/local-http-deadline-held/socket-deadline-cumulative-host-HELD.json) blob6f9f21af…, 1224 IDs únicos y conjuntos PASS/skip idénticos al anterior, sin doble conteo, PR5 #8124194731. Falta complemento age sobre nuevos bytes; los 1.223/1.224 anteriores no se trasladan a este mapa. No sustituir ni reconstruir archivo manual hasta nuevos gates.
- **Calidad monetaria P1, mapa combinado socket+divisas HELD204 15:55 UTC:** [mapa 12d47704858a9abc25c36ae65eec0cc4b13a1105](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/12d47704858a9abc25c36ae65eec0cc4b13a1105/termux/desarrollo/manifiesto-8.0.44-lek-source-boundary-HELD-QA.json), SHA5de3d08c3dcb4f09a1c007a5bdc559962d76874aca3c11b97c127cceaf12ff25 blob7a8e0eee8e016eb3b3601ba00f44367a01313636, raíz 204↔204 **sólo luna_divisas.py edf40230cb4681e19889a2f8d330ce670707a6bd4057c047ed35a9d8e5512a0d → f87c256a55548a3e0d87eb50634985cf68fc54aa574a2310f31b857186b53037** respecto a socket204, dos deltas respecto durable204 (socket+divisas); old112/public assets idénticos. [Patch bec9e3f6](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/bec9e3f6ab59bc4639e06b2f762f1f28f19e6f1c/termux/desarrollo/contexto-durable/lek-source-boundary-held/luna_divisas.patch) SHA27c1406a1a34228e295b3a17e14f211833b5435d9f7a560ae6cde1e377b7f6ea blobc79f3b10…, [informe b08e0c8e](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/b08e0c8e3543c13b29599bc1e1266e893b8b249d/termux/desarrollo/contexto-durable/lek-source-boundary-held/lek-actual-handler-HELD.json) SHA b00a7107222c8dceacba217ccb6ff9d7d41505094829732218f6e10dfd400bce blobc48f54e9…. [Captura handler 52133189863/job161204619601](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52133189863/job/161204619601) raíz 15:52:19, tasa sintética 89,52 ALL/EUR (no cotización real): old/new español/mezclado devuelve5000 ALL≈55,85 EUR con fetch stub, 1 500 ALL y NBSP/narrow NBSP trunca a500≈5,59; 1500 sin agrupar≈16,76 y punto agrupado ya aclara. Albanés old_al intentó modelo1 bloqueado. [Candidato actual handler 52133499319/job161205622463](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52133499319/job/161205622463) raíz logs15:55:01: baseline nuevo 4 defectos reales apostrofe recto/curvo, signo menos separado y Unicode menos; coma agrupada ya rechaza, decimales 1,5 y2.35/10 EUR correctos. **26/26 casos handler candidato: 19 ambiguos/denominación aclaran sin fetch/search/model, siete controles tasa sintética y fecha exactas, todos cero search/model; 5/5 regresiones anteriores (frescura, fallo, local, etc.), hash exacto post.** Únicamente guarda de prefijo de número incompleto/signo y pregunta por ALL actual ante viejo/nuevo, incluido «sa euro/lek» delimitado, no deducir automáticamente denominación, grupo o signo. [Banco de Albania](https://www.bankofalbania.org/Press/Press_Releases/Governor_Sejko_Address_at_the_launching_of_awareness_campaign_Neither_old_nor_new_I_am_simply_Lek.html) confirma contexto histórico 10:1 y confusión, sin usar tipo de cambio real. PR5 #8124340954/#8124383677. Host aislado transporte sintético, no ejecución móvil. **Acumulativa COMBINADA exacta completa en laboratorio:** [52138147659/job161220522476](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52138147659/job/161220522476), raíz logs 16:32:41 mapa old112/new204 pre y 16:33:14 post, 1224 descubiertas/ran, 1202 PASS, 22 skip, 0 failure/error/loader/expected/unexpected, 32,446s; [informe IDs ded9d87a](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/ded9d87ae06a1f45af9c1fb85641ec089d61d625/termux/desarrollo/contexto-durable/lek-source-boundary-held/combined-cumulative-host-HELD.json) blob27504645…, conjuntos idénticos al anterior. [52138337421/job161221133203](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52138337421/job/161221133203) SDK35 x86_64 Termux firmado UID10209/Python3.14.11, 22 core, 21 PASS exactos, post mapa exacto, RSS52.688KiB. Raíz compara 21 IDs distintos exactamente entre 22 omisiones host; **1.223/1.224** entre dos entornos de este mapa 12d47704 solamente, queda motor inglés opcional. PR5 #8125182502. Nueva protección de transporte abajo no validada de forma acumulada, no atribuirle este resultado.
- **Protección transporte divisas HELD, 16:35 UTC:** revisión material PR5 #8124976454 y [fuente gratuita oficial](https://www.exchangerate-api.com/docs/free) (un intento/h aconsejado, espera 429, atribución, datos informativos/no redistribución). Raíz reconstruyó módulo exacto f87c256a… y probó urllib real con transportes sintéticos, socket prohibido: 15 redirecciones 301/302/303/307/308 a HTTP/HTTPS otro origen/ruta distinta mismo origen seguidas y aceptadas, 7/7 429 reintentan. [Patch 70489022](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/70489022a5292e18a625c7c3033f4986bba89180/termux/desarrollo/contexto-durable/divisas-transporte-held/transporte.patch) SHA d6cdbe89f735ae1230bc20dc00433ba262b09007ee0b0de2d9ebf45e0c4a6ffc → candidato e3d3730a187bb3861274b8554e78f4a8469c73ac71096344207761309065e125, patch e inversa exactos. [Informe 85abae2b](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/85abae2b089f2d3c9317620d46181c337331f914/termux/desarrollo/contexto-durable/divisas-transporte-held/transport-host-HELD.json) blobfb6fbc5e…, 24 casos PASS Python3.12.16; 15 rechazos sin segundo transporte, todos cierres, 5 errores limitados a uno por hora incluso 429, 16 concurrentes un transporte, tasa fixture exacta/control viejo sin consulta, salto reloj no muestra tasa caducada. URL fija HTTPS/GET directo sin proxy ambiente ni redirect, sin credenciales ni consulta personal; límite por proceso no probado tras reinicio. No consulta actual, ARM/Redmi ni release. PR5 #8125162768; contraste integrado actual cerrado abajo.
- **Mapa final de fuente candidato HELD, 16:44 UTC:** [6749bac0b4dcb0dc1f102625a960b3c68268d9d6](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/6749bac0b4dcb0dc1f102625a960b3c68268d9d6/termux/desarrollo/manifiesto-8.0.44-divisas-transporte-HELD-QA.json), SHA396b044d3d92edfe4c3a509538857ff1df52c6acc788477fc8dfd3876758a8ea blob822b9a95…, raíz compara producto76/QA128, sólo luna_divisas e3d3730… y QA test_luna_divisas_entrada_qa.py 4f6c1982…→56118f27942c5cd39dae1322d3dca459963368b30790391d4e1c4f90c67e2366; old112/assets iguales. [52139060444/job161223454192](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52139060444/job/161223454192) 5 grupos handler real sintético y 24 exactos PASS, 3/5 antiguas por fixture reiniciaba cache pero no plazo. Primer run52138972728 falló predicción fixture baseline antes de parche; se corregió expectativa de caché deslizante. [52139305826/job161224234157](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52139305826/job/161224234157) sólo fixture resetea/restaura ambos estados, inversa exacta preserva afirmaciones, 5/5 PASS; escaneo76 producto sólo dos imports (auditor/Telegram), sin acceso a estado externo. [Informe 0921ddf8](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/0921ddf8c723cbce9b33ee612a59ea1410296425/termux/desarrollo/contexto-durable/divisas-transporte-held/transport-actual-handler-fixture-HELD.json) blob5094c125…, SHA2e818fda04f12c32167bbc51543776597aca3fbab21756c3f41a2f34d39d97fb. [Acumulativa nueva 52139604205/job161225203758](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52139604205/job/161225203758): 1224 descubiertas/ran,1202 PASS,22 skip,0 fallos,35,984s, exacto pre/post. [Complemento UID 52139798197/job161225826619](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52139798197/job/161225826619): SDK35 x86_64/Python3.14.11/Termux UID10209 firmado, 21 PASS exactos, post mapa exacto, RSS52.580KiB; raíz compara conjuntos 21/22, única voz EN opcional. **1.223/1.224** de esta fuente final 6749bac0. PR5 #8125438152. **Pines manual independiente** raíz derivó de anterior dccd9801… verificado sin ejecutar, sólo tres source changes: flat 31.691B SHA344b8373dedaf68bf92f8324c5332a058bf6307d86c857bd9027f3d23b0c1716, delta149 993.242B SHA3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6. Nuevo manual generado en privado, QA retenido abajo. Staging QA [a40b7d24](https://github.com/alfonsmalci-byte/Alfons-Malci/tree/a40b7d245f8de8e458b3b4fe6cc2ed0bf9da3fc2/termux/desarrollo/contexto-durable/divisas-transporte-held) aplica cuatro parches exactos y verifica pines independientes, workflow lifecycle lanzado después de gates.
- **Manual final de este ciclo, QA privado exacto, no distribuido:** raíz reempaquetó archivo anterior dccd9801… verificado sin ejecutar, ZIP previo reproducido byte a byte; delta149 y flat112/204 arriba; recuperado pin pre-provisión del componente; sólo 5 miembros changed (bootstrap/delta/map/preflight/integrated), 16 idénticos, 3 constantes exterior. ZIP2.298.013B SHA dc7688e99f2bb422a07fa05a7b6d64db1a03673af5bc8a758a4e67b44909a858, **3.071.339 B SHA 8db8bfbee00285f06abc1d5a262c019323543b8295a68eb9e440e5b8c62953eb** nuevo privado 0600/1 enlace, rehash exacto y 21 pins; anterior intacto. [Matrix 52140261160](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52140261160), workflow570a2c95 blobd528654f…, ambos jobs mapa112/204 y pin externo antes de ejecución. [Success 161227323712](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52140261160/job/161227323712) 16:56:33 PASS SDK35 Termux emulado: instalación .43→.44, cancelación PTY, sello/cursor/modelo/historial sintéticos preservados, Tesseract real, OCR uniforme/símbolo, 87 y racional1, automejora, 3 reinicios Telegram con presupuesto/tema/velocidad, SQLite5. [Rollback 161227324251](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52140261160/job/161227324251) 16:55:06 FALLÓ tras checkpoint del hijo interrumpido: aserción conjunta mapa nuevo y arranque guarded, estado no confirmado; no llegó a RECUPERAR. **Mantener HELD, no entrega.** [Diagnóstico rollback-only 52141510352](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52141510352) workflow b286a34e… sólo instrumenta esa condición con diferencias de nombres y estado boot, mismo fixture anterior pin2f3674fd…, todas aserciones/recuperación intactas; no repetir success ni modificar fuente/manual. PR5 #8125440267/#8125650651. **Diagnóstico PASS** [job161231385048](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52141510352/job/161231385048), mismo pin3.071.339B/8db8bfbe…, fixture anterior2f3674fd… → 3ce3c2a603908e02c2ad7c64426ac871f75a10c39cd4a118874094ee527dca69 sólo separación de aserción. Raíz logs17:05:39.116 actual204/expected204/missing/extra/changed=[], boot guarded; .123 código retenido, .129 cache OCR conservada, .135 restauración .43 sello/modelo, .140 handler antiguo/cursor, .146 SQLite anterior, .151 loader/fixture cerrados, exit0. No se reprodujo incidencia anterior; causa intermitente no clasificada, no declarar corregida. PR5 #8125798900. Una recuperación real en lab sobre bytes exactos, no garantía general. Entrega sigue HELD. **Diferencial pre/post distinto 17:40 UTC** [52146011490/job161245689601](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52146011490/job/161245689601) PASS, mismo mapa/pin exactos y fixture anterior2f367…→81488446… sólo lectura de estado sidecar 0600 antes de exit79 y padre inmediatamente tras wait. Raíz logs 17:40:50.050/.054/.059 hijo/esperado, padre/esperado y ambos SHA mapa ffe819a212cf9dbb6f6b357dfc3022ae6000050ac9e6efee22ae84dddd49051d 204, 0 cambiados/faltantes/extra; .063 ambos boot guarded, captura 17.070.512ns, .072–.096 held/recuperación .43 exacta/cache OCR/cursor/SQLite/loader/fixture; exit0. PR5 #8126499741. No reproducción del primer incidente, no escritor identificado ni corrección, instrumentación altera timing. No repetir mismo checkpoint a ciegas; revisar hipótesis distinta de fase descriptor vs mapa completo al finalizar (sin afirmar causa ni modificar fuente/manual).
- **Fallo de cierre distinto probado 17:50 UTC, no atribuir al anterior intermitente:** [informe a31cafbe](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/a31cafbeca0eeb16d5a110c31eb576f71b1941c3/termux/desarrollo/contexto-durable/divisas-transporte-held/full-map-closure/closure-boundary-result-HELD.json) blobadaad3fc…, fixture exacto SHA6cd54bff99fe2c65c07bf06c34ada9b280c8454936f202ab1af9c49e5225215f, root bwrap FS privado UID1000 y seccomp niega sockets, 42→43 old112 exacto, manual8db8bfbe…/21 pines, motor/aplicar/sello/Lifecycle/integrated/UI reales en fixture sintético, sólo supervisor/consumer/resource y QA duplicado stubs. Inyectar extra.py tras sello (205) o alterar test_inventario_luna.py fuera delta (204) en ready:luna-keys: ambas UI pending solicita reentrada, holds=[] journals=[] y reentrada BLOCKED_CODE_OR_SEAL, backup original/nuevo sello/datos conservados. Control instalado204 normal. Demuestra pérdida de ruta de recuperación anunciada al variar mapa completo, no pérdida datos probada ni causa previa. [Contraste guard prototipo 43de9112](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/43de9112675e003e9b2d02379a133863be22712c/termux/desarrollo/contexto-durable/divisas-transporte-held/full-map-closure/closure-guard-contrast-result-HELD.json) blob2998781e…, actual root 4/4: finish test-only en memoria antes de liberar+cada unlink+y antes de borrar diario, control5 checks, extra/unchanged retiene3 holds+journal y late extra tras primer release retiene2+journal. Rerun bloquea sin mutar; sólo después de resolución externa sintética conservando bytes, RECUPERAR real installed exacto, original/sello/datos intactos, 6/7 checks. No atomicidad ante escritor externo; no claim primer hold se retiene late. PR5 #8126676933/#8126740009. **Parche real de componentes manual QA probado abajo**, sin alterar fuente núcleo/manual previo.
- **Corrección concreta de cierre, 18:08 UTC:** [contraste V2 b1f0dd0d](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/b1f0dd0d067561ad3fb8e409a0d8bf458340ce5c/termux/desarrollo/contexto-durable/divisas-transporte-held/full-map-closure/phase-guard-v2-result-HELD.json) blobd544e0b7…, fixture exacto9153d0fc… (7c9e3f41), bwrap privado seccomp sin sockets, **5/5 PASS** con motor/actual sello/Lifecycle/integrated/UI reales y supervisor/consumidor/recursos/QA duplicada sintéticos. Control204 normal; extra antes start, extra o cambio de archivo ajeno a delta al final de start retienen ambos diarios/tres holds/servicios down, reentrada bloquea conflicto; tras resolver externamente conservando bytes, RECUPERAR real devuelve old112 exacto. Late extra después del primer release conserva diario wrapper y dos holds restantes (servicios ya running); tras resolución externa, RECUPERAR finaliza new204 exacto. En todos sello/backup/datos sintéticos preservados. No atomicidad frente a escritor ajeno, ni causa del primer incidente. Repack estático independiente privado **3.071.879 B SHA256 b5c5ca410f1cdc58d6226bfe923563e5b722e7816ca6ebfa8947027ad5cae1e1**, ZIP2.298.420 B SHA1f053d40a3e463d7fa80927d51be8b5892af1c183e4924cb76bd3283fefa4d65, 0600 enlace único; exactamente 3 miembros (lifecycle e2e4180e…, integrated bcb95914…, bootstrap pines), mapa112/204 y delta149 intactos; archivo previo intacto. [Native lifecycle/rollback nuevos bytes 52149696234](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52149696234) ambos pines exactos, builder8fd44328… SHA67608005…; **success [job161257483775](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52149696234/job/161257483775) PASS** root logs18:14:46 UTC, OCR real/racional1, actualización/sello/cursor/modelo sintéticos, 3 reinicios y SQLite; **rollback [job161257484169](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52149696234/job/161257484169) FAIL** 18:11:19 UTC: CHILD_CHECKPOINT/INTERRUPTED_NEW_CODE_HELD sí pasan; RECUPERAR pending `verify_runsv_environment` línea109 (`len(candidates)!=1`), no número/servicio en log, distinto del checkpoint mapa previo. PR5 #8127280008 y #8127621058. [Diagnóstico rollback-only 52153239974/job161268841441](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52153239974/job/161268841441) **PASS** 18:39:13 UTC, exacto fixture0e81906a…→31cc496a… sólo trace de cardinalidad/servicio y propiedades booleanas del supervisor sintético conocido, sin PID/env/raw ni cambiar guardas. 73/73 intentos aceptados: automejora25, keys24, telegram24, cero cambio identidad/fallo/error diagnóstico; recuperación .43 sello/modelo/OCR cache/cursor/SQLite PASS. Trace altera timing, no reproducción ni clasificación del fallo anterior, no repetir. [Contraste host de fork/exec y fuente exacta 233c4e35](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/233c4e35468a990d75a4effba33efc5eefecb996/termux/desarrollo/contexto-durable/divisas-transporte-held/full-map-closure/supervisor-fork-window-result-HELD.json), blobe6cfc59d…, receta Termux runit2.3.1-1 fuente188.527B SHA f9f001… exacta, startservice fork→exec real en fuente, no prueba binario. C sintético aislado real fork crea 2 mismo comm/cwd/exe y PPid del padre, guard exacto rechaza; tras exec único mismo token acepta, persistente independiente 2 rechaza5/5, cero y entorno incorrecto rechazan. Hipótesis distinta, no causa nativa probada. No repetir success/matrices fuente; sin publicación/entrega. 
- **Corrección acotada de fork observable, 18:46 UTC:** [contraste fuente exacta y candidato 1608b917](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/1608b917be0c66f5c119ebf6498d5e06b7890c76/termux/desarrollo/contexto-durable/divisas-transporte-held/full-map-closure/bounded-supervisor-guard-result-HELD.json) blob7bfb71f0…; fuente runsv exacta de receta Termux compilada host con 74 unidades, plain SHA36a91c2f… acepta control; enlace QA sólo demora exec ./run en hijo (SHA225e0223…), fork real fuente produce 2 candidatos regulares, guard exacto anterior rechaza, tras exec único mismo token acepta. No binario Termux ni causa native anterior probada. Nuevo único componente run_script_env_gate_qa.py de9813fd…→cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367: sólo ante dos UID/comm/cwd/exe exactos con identidad viva estable y vínculo PPid directo, reobservación estricta hasta 0,2s; no leer entorno ni aceptar/actuar mientras ambiguo; exige único mismo padre y checks HOME/PREFIX/identidad originales; cero, >2, ajenos, identidad cambiada o persistente fallan cerrados. Actual fuente runsv host candidato demora50ms, acepta tras único .067s; persistente rechaza .201s conserva hold; cero y entorno incorrecto rechazan. C sintético aislado ajeno2 rechaza5, tres rechaza, padre sustituido por hijo rechaza. No atomicidad ni garantía de todos los ritmos. Repack privado independiente **3.072.791 B SHA256 85339087e4be48b84fe42b91bbcc823cd3028a2d570fe8658326bfd23a7bae52**, ZIP2.299.103 B SHA7e8edcda676a123e1ef1381246e9bec5985b2389cd46755a6029ab2700eb6968, 0600 enlace único; dos miembros guard/inner bootstrap, fuente mapa/delta intactos, manual V2 anterior preservado. [Nuevo native success/rollback 52154447407](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52154447407) **ambos PASS**, builder a0d59cd8… SHA98e318a5… pin independiente antes de ejecutar, workflow79e1bcaa… exacto. Root logs rollback job161272752794 18:50:30 UTC, exact held checkpoint, .43 sello/modelo/OCR cache/cursor/SQLite PASS; success job161272752605 18:51:08 UTC OCR real LUNA/racional1, uniformes/símbolo, actualización sello/cursor/modelo sintéticos, handler/3 reinicios/SQLite PASS. Nuevo candidato con guard acotado queda validado en ambos ciclos de laboratorio, no prueba de Redmi ni causa previa intermitente. No repetir fuente.
- **Cierre de alcance núcleo, 18:55 UTC:** variante manual privada core-only **3.061.161 B SHA256 ede5a6d54900e9285a1100cac99a1bd25492774f3b3708bab754756856deeb63**, ZIP2.290.585 B SHA5b6c7366e1e1c88e15a660de17ec38a6dac435bb59c6446458cda6d3606723dd, 19 miembros retenidos byte exactos, elimina solamente embedded_vision_phase_qa.py/objeto_worker_encoded_arm64_qa.b64 y modo exterior --abrir-vision, fuerza vision_selected=False, licencia OCR embebida y fuente112/204/delta149 intactos. Se conserva variante anterior 85339087… como evidencia, no distribuye worker/ORT/modelo de visión no calificados, no desactiva datos existentes ni promete visión. Host aislado actual --verificar-paquete 0, --abrir-vision 2 rechazo, --check 1 fuera de Termux. [Gate native exact core-only 52155434671](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52155434671) **pendiente**, builder eb60245b… SHA47612c91…, workflow4df3c932… exactos. Rollback job161275901612 **PASS** 18:59:28 UTC, pin exacto ede5a6d5… y rechazo modo visión, .43 sello/modelo/OCR/cache/cursor/SQLite restaurados. Success inicial job161275901991 falló HTTP503 antes del candidato; GET posterior d58ed61a… verificado. Reintento sólo success job161278962458 llegó native read-only/base/check PASS, falló 19:03:35 por fixture obsoleto que aún exige prompt de --abrir-vision aunque el core lo elimina: rc2 mensaje exacto de rechazo correcto, ningún intento instalar. **Nueva prueba success-only [52156920839/job161280637034](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52156920839/job/161280637034) PASS** con workflow2182a272…/builderab3d7e58… SHA5a0014e9… sólo fixture: root logs19:05:16 pin exacto ede5a6d5…, 19:14:01 rechazo visión eliminada, CANCELAR PTY ordinario, OCR Tesseract/racional/símbolo, update sello/cursor/modelo sintéticos, handler/3 reinicios/SQLite, 19:14:02 exit0. [Informe final de ambos ciclos exactos b8668a1f](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/b8668a1f0f5bed1af4b20c81c8674dd229c77093/termux/desarrollo/contexto-durable/divisas-transporte-held/full-map-closure/core-only-native-complete-HELD.json) blob0b80e55c…, PR5 #8128531982. Núcleo core validado laboratorio en success+rollback, no repetirlos ni modificar manual; pendiente sólo comprobar instalación existente/runtime y compatibilidad real del propietario antes de entrega. ZIP exterior privado único miembro2.312.605 B SHAe34b9228b56d54b87583b621f1d4db1f08c58fd661b506125c688cd2bbbf813a contiene inner ede5a6d5… exacto, 6 contrastes ruta/checksum sin invocar instalador, no enviado. No RedMi/ARM, proveedor real, ni publicación. No nueva matriz fuente, sólo ciclo nuevo sobre envoltura acotada. [Comprobación física read-only f77e42d4](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/f77e42d4677f4eb494f4c78dd571c52d33bc4033/termux/desarrollo/luna-compatibilidad-preflight.py) SHA28fe5bb182269b4f31375271510941c86cfc3346d6f417623e7f7a45c684aef6 blobbc4b09b0…, GET real exacto, host fuera Termux rechaza, 8 contrastes base/copia y 4 OCR runtime sintéticos pasan. Sin instalar, sin leer datos personales/claves, salida sólo ABI/API/page/Python, runtime/espacio y categorías base/copia. **Solicitada una única comprobación imprescindible al propietario** después de ambos ciclos nativos PASS; no repetir ni instalar automáticamente. Esperar sólo resultado físico del propietario (gate núcleo aprobado); si compatible, preparar único archivo manual y aceptación específica.
- **Comprobación física P1 recibida 28 dic. 00:33 UTC — HELD, NO instalar:** máquina uname aarch64, Android API35, page4096, Python3.14.6, Tesseract5.5.3, age/runit disponibles, espacio OK; BASE=NO_COINCIDE/COPIA=NO_COINCIDE. Exacto [preflight f77e42d4](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/f77e42d4677f4eb494f4c78dd571c52d33bc4033/termux/desarrollo/luna-compatibilidad-preflight.py) exige 112 py/sh top-level; COPIA depende de BASE y no verifica de forma independiente daño de sello. Mapa old 52 producto+60 QA todos .py. La instalación .43 variante previamente aceptada (PR1 #8011113968) informó 123 archivos políglotas sin acreditar conteo plano py/sh; instalador fb65eb92 comprueba versión y pines MOTOR/CANAL, no todo código previo. MotorPoliglota/Automejora legado sella recursivamente rutas de código y tipos adicionales, excluye privados/datos, posible diferencia legítima de alcance; no inferir causa concreta ni corrupción. Tesseract5.5.3/Python3.14.6 distintos al lab 5.5.6/3.14.11: compatibilidad aún no acreditada, no forzar upgrade. ABI máquina no clase ELF. [PR1 #8134467146](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8134467146): preparar diagnóstico acotado y probado local/readonly de variante, diferencias esperadas y catálogo de sello independiente, sin leer datos/secretos, no mostrar extras privados, actualizar manual sólo tras evidencia y gates si realmente necesario. Núcleo ede5a6d5… y ZIPe34b9228… intactos y no distribuibles; no repetir preflight original ni instalar. Prioridad P1, P2 tarea ya iniciada paralela.
- **Segundo diagnóstico físico P1, 28 dic. 00:43 UTC — adaptación autorizada, NO instalar todavía:** [diagnóstico read-only 206556153cbadad1dca4b0fd85d9a0f2fee8f49c](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/206556153cbadad1dca4b0fd85d9a0f2fee8f49c/termux/desarrollo/luna-mapa-compatibilidad-readonly.py) 23.154B SHA af314b872e9086f29c3fb94f88954e85df523e6cef54ea2ea574b3ba7d746d3d, root SHA/readback/source, 19 host assertions con exactas variantes .43/canónica, sellos/extras/bloqueos, sin modificar archivo. Actual BASE OTRA, 47/52 producto iguales, 0 ausentes, 5 cambiados; QA60/60 iguales. PY120 +SH3, 8py+3sh extras, ninguno esperado ausente. Diferencias públicas gestor_keys_luna.py, inventario_luna.py, luna_master_system.py, nube_luna.py, viajes_luna.py; 3 intersecan delta, inventario/nube nominalmente no cambian. SELLO y VIVO PARCIAL, VERSION8.0.43, MANIF196 (166 py+24 sh+6 otros), EXCLUIDOS19, EXTRA_COPIA0 NO_LEIDOS0/0, BASE_SELLO OTRA_O_PARCIAL; no discrepancia entre elegibles leídos, no certificar todos los tipos/sello. 120+3=123 concuerda con cuenta anterior de QA físico .43, no acredita bytes iguales. [PR1 #8134671944](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1#issuecomment-8134671944). 00:45 UTC propietario ordenó adaptar/actualizar todo; sigue instrucción de que instala personalmente. Prioridad P1: clasificar versiones públicas exactas de 5, detectar colisiones de nuevos archivos, conservar extras/sello recursivo/datos y aislar prueba de código desconocido; no aplicar delta sobre base no identificada, no ejecutar tests desconocidos, no sustituir firma ni borrar, no relajar guard. Rebase y nuevos success/rollback alcanzables en laboratorio sólo con procedencia y compatibilidad demostradas. Núcleo ede5a6d5… y ZIPe34b9228… previos íntegros pero rechazados para dispositivo tal cual. No publicar, no gasto.
- **Adaptación P1 — procedencia y etapa gestionada QA, 01:06 UTC:** catalogadas fuentes públicas: cuatro de cinco variantes (gestor/inventario/nube/viajes) difieren del esperado raw sólo por LF terminal en main; master fuente de archivo, catálogo LF0–3. No atribuir al propietario sin huellas. Posibles extras públicos históricos, no ejecutar sus tests/Oracle/puentes. [Sonda read-only 6819e070](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/6819e070c20e3ef3e4a416da7e7e9391beb4abd6/termux/desarrollo/luna-procedencia-compatibilidad-readonly.py) 43.124B SHA eddb7cea599b7f4d6d689b6fe89eb30f26ed17dc5940bd5f5b62e729aa9c4612 blob13458083572cfb450d601a298f35200879ba89b1, root hash/readback/audit, 6 fixtures host. Sólo cinco nombres públicos V/C/huella si no reconocido, clasificación extras públicos y conteos colisión/sombra/test, no nombres de desconocidos ni código/datos y ELF proceso real. **No enviar antes de las 09:00 CET, propietario duerme; si sigue imprescindible en siguiente revisión posterior, enviar una sola orden.** [Descriptor sintético 14edcb0d](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/14edcb0dd18232a1bc26893b6cbf694f883b9553/termux/desarrollo/qa/adaptive-managed-stage-HELD-20261228.json), 53.168B SHA91507f1ab8d1587dfc2501e08149778a5be99be857f41c4c23730acf773b19e0 blob21f2b53c0966f370653c4fc058edbe76e1563658 root hash exacto. Exact old112 reconstruido + cinco hipótesis LF +11 extras (9 públicos y 2 sentinelas exclusivamente sintéticos), recursive196 sello fixture; nueva etapa204 SHA1e7b0fbfda2469012fa51a4fc5e865c47b754e6bf9d82d67bbe0608265f54e06 +11 preservados=215, delta149 pin3937d76d… original, variantes inventario/nube preservadas. 12 host assertions y 41/41 pruebas dirigidas gestor/inventario/nube/viajes en Python3.12.16 bwrap stage read-only, HOME sintético vacío, seccomp bloquea sockets incl hijos, 0.021s, mapa204 exacto pos; no extras ejecutados, original/legacy/env/db preservados. Rechaza variantes semánticas/desconocidas, 92 colisiones incluso exactas, sombras y cambio fuente. **No usar sentinelas/fixture como allowlist real ni atribuir cinco LF al Redmi.**
- **Protección adaptativa de sello/recuperación separada:** revisión motor2dca… prueba/compile/discover todos py/sh, apply llama a automejora live para sellar tras mutación, restore de copia activa directo y excepción salta gate; .44 automejora inspecciona/quarantines extras, fuente de autoridad sello local y ciclo integra antes de verificación. [Host 52198578910/job161414824712](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52198578910/job/161414824712) raíz 43/43 en5.976s, helper SHA70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2, fixture f00a76a3…, nonroot aislado, 123/196+previous representativo, estadio curado no ejecuta sentinela, colisión/sombra/manifest/tree/journal/mixed/tamper/race rechazados, restauración inmediata y 4 interrupciones inyectadas. [Native 52198943232/job161416011177](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52198943232/job/161416011177): root logs 01:02:20 SDK35 x86_64 Termux firmado UID10209 untrusted_app_27 Py3.14.11, helper exacto, script e28382513a08304258471c34f0e1063ecd81cb983743bcda50f8ec2517dc92e4, Bionic renameat2 no-replace y fsync dir PASS, 3 hijos SIGKILL reales tras mover candidato/validar etapa/publicar árbol antiguo, nuevo lock + journal recuperan exactos sello recursivo activo/previo 123/196, candidato fallido preservado fuera raíz. Código/servicio en fixture, no rollback integración/ARM/Redmi/powercut. Artifacts[]; no sustitución de manual anterior. Siguiente: integrar adaptador atómico/backup pre-stop y ruta excepción/recuperación explícita, stage gestionada + sello recursivo/recibo privado, política futura automejora y guard pre-import -I -B; fail closed antes de ejecutar/retirar extras o promover sello no verificado, preservar extras y datos. Probar success+rollback nativos de nueva envoltura y compatibilidad real Python3.14.6/Tesseract5.5.3 (tessdata_fast LSTM compatible Tesseract4/5 según [doc oficial](https://tesseract-ocr.github.io/tessdoc/Data-Files), no prueba exacta). No ampliar permisos, ejecutar extras desconocidos ni distribuir. Núcleo viejo queda congelado.
- **Transacción adaptativa P1 integrada sólo en QA, 01:27 UTC:** [target stage descriptor](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/14edcb0dd18232a1bc26893b6cbf694f883b9553/termux/desarrollo/qa/adaptive-managed-stage-HELD-20261228.json) hipotético123 top/196 recursivo, no allowlist Redmi. [Política mantenimiento 9b70e20e](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/9b70e20eebed9d2eedb5209aadef3ddd8f960950/termux/desarrollo/qa/adaptive-managed-maintenance-HELD-20261228.json), helperd6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129, host19/19 guards y original verificar_directorio real 1224 descubr/1180 ejecutadas/44 skip, rc0 12.857s Py3.12.16 bwrap RO/seccomp, stage204 y extras nunca importados; `-I -B` finder exacto, 37 imports gestionados, ciclo real derivado reusa cache y no promueve alteraciones; sello/recibo privado, reparación sólo ausente exacto, no cuarentena extras/overwrite desconocido. PR1 #8135340151. **Transacción nativa [52201680218/job161424694207](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52201680218/job/161424694207) PASS:** raíz logs01:22:06 mapa old112/new204 pre/post exactos, derivación delta149/map344b…/3937… y stage1e7b0fb…; helper integrado SHAb6e5d13cdf5be221693e9659dcbd7a94e4d0fd51a1dffb71b7ed013f7ff2e3a3, tested40638f28a4017bd926808b6cfc68d3267a8015fa01292fe0038b6885b090df8. SDK35 x86_64 Termux firmado UID10209/Py3.14.11 aislado, 01:25:45 exit0, **12/12**, actual exchange/no-replace y journal privado policy pin, 204+11 éxito sintético, dos procesos sintéticos stop/idle/active sólo tras retirada durable journal, .env/SQLite real/modelo/config/cursor/extras preservados. Rollback inmediato código/sello y cuatro SIGKILL reales (journal/code/seal y durante rollback) recuperación exacta old123/196 activo+previo; colisión incluso idéntica, extra cambiado, stop no reconocido, final-phase/policy tamper bloquean. Archivo activo nuevo generado desde etapa exacta, originales ambos archivados, no usar previous legado para .44, política no importa mientras journal pendiente y tras release importa módulo gestionado real, niega sentinela. Artifacts[]. No actual runit/Telegram, ARM/Redmi, power-loss, owner fingerprints, instalación/release. Piezas futuras: gate real runit trusted `-I -B` launcher/id/readiness sin importar hasta cerrar journals (actual Lifecycle arranca antes de cierre; no generic bypass ni deadlock), descriptor condicional construido sólo de catálogos públicos revisados y procedencia local completa, full recursive active/previous, extras públicos exactos/colisiones/sombra y locks, no fixture sentinelas; prueba OCR [helper189954f4](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/189954f4f2089b063ac344cf48a87a295387286d/termux/desarrollo/qa/adaptive_ocr_preflight_qa.py) actual host5.5.0 eng exacto default/PSM3/7/11 y uniforme rechazo, tres negativos held; actual 5.5.3 y mezcla local pre-mutation aún pendientes, no APT/pack. No entregar; preparar envoltura condicional privada QA sin publicación, esperar huellas confirmadas del propietario después de 09 CET. 
- **Adaptación P1 — descriptor condicional estricto QA, 01:40 UTC:** [informe ee3c2dcf](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/ee3c2dcf1125a3d420016eea6124bb14f7243298/termux/desarrollo/qa/adaptive-actual-descriptor-HELD-20261228.json) SHA7b10e46c59ecdb3455dde4903e0bc59f9c84cb4ef520887a978746e92a1ecd67 blob e63e6a13… root hash exacto, helper8d6ab71427fdf5ee36371854e618df94d8dc58ab3503c738bfb63630e96fb0de, 27 host casos bwrap RO/seccomp denies, only 8py+2sh public exact synthetic (NO sentinels allowlist), active196/previous público .42 109, ausencia previa verificada distinta de inválida, 2 variantes raw unchanged, stage204, fresh locks y actual host OCR5.5.0. Reject before read unknown third shell, private/unknown docs, unlisted nested, invalid previous, all target collisions even identical, semantic/LF4/permission, import package dirs/extensions, pending journal, source/seal/stage race/runtime/receipt tampering. Full recursive legacy inventory validated locally, no contents/names unknown out, no broad private recursion. Actual owner 3 sh aún supera catálogo 2; no inventar tercer script, no borrar/renombrar ni asumir inerte. PR5 [#8135446959](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/5#issuecomment-8135446959) independent9/9 shows limited nested/alias shadow coverage of probe, not actual owner evidence. **Sonda 6819e070 lista, retener hasta después 09 CET.** No cambiar instalación; preservar extras unknown only if full actual isolation/provenance later demonstrated, otherwise HOLD.
- **Arranque runit efectivo en laboratorio, QA separada:** [52202649849/job161427813119](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52202649849/job/161427813119) actual SDK35 x86_64 UID10209 firmado, raíz logs01:32:36–37, grammar frozen old rejects new launcher; explicit owner-scoped adapter, real runsv ready IDLE held under both locks and authenticated argv/exe/cwd/UID/parent/pin/receipt, no managed actions, foreign/duplicate/mixed/changed/absent/other journals/holds held. Two real pending supervised restarts stale intent retained, exact durable unlink+unlock only then synthetic action, postrelease restart once, termination. [52203213757/job161429593278](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52203213757/job/161429593278) focused native five shadow holds (requests/json package, extension, alias, FIFO metadata-only), synthetic erroneous journal release still held, exact positive action after removing synthetic shadow and root absent sys.path. Root logs01:37:01 PASS, artifacts[] both. New launcher exact scoped; no generic journal bypass, no real production Telegram/automejora/runit config or ARM. PR1 #8135753881. Combined original transaction + actual runsv focused glue workflow51ad6076… en curso (synthetic service action, exact seals/old script and down on rollback). Future actual managed cycle/Telegram initialization QA with synthetic transport only; fixture-only `managed_action.py` cannot be released. 
- **Rutas directas de Telegram/automejora protegidas, QA:** [informe60bb8f295bd1d7e54b2aa6f749c606e5b2a350e8](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/60bb8f295bd1d7e54b2aa6f749c606e5b2a350e8/termux/desarrollo/qa/ADAPTIVE_DIRECT_ROUTES_HELD_20261228.md), helper a0e2a720c2c946bafe0ec0c8c68cd6153a4b49f6caa31e6ee0d55d518599e037; [52203755598/job161431354618](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52203755598/job/161431354618) root actual SDK35 x86_64 UID10209 logs01:41:40 `/lenguajes`204 managed Python reviewed/valid zero errors, no unknown shell scan; `/probar_capacidades` only three real local synthetic arithmetic/optimizer/metacognition ok, explicitly no web/model/voice/OCR/owner; `/reparar` exact known-no-missing without general cycle/services; periodic actual success audit hold, 54 verified managed imports/no Popen, /pause and resume old hold preserved, no provider/channel. Additional host-only truthful status delta helper7a441c95… at620ecb18, testc79208aa… corrects false cooldown vigente, preserves historical report byte exact, labels `/capacidades` historical, `/mejoras` held and symlink refused. No broad repeat of native gate. Integration one verified imports context, no root sys.path, route/audit/report helpers before loop/cycle. Direct legacy CLI/testing/inventory/repair/master sync/channel releases remain unqualified outside trusted launcher; no opaque third shell approval.
- **Managed worker separate QA:** [report b41bfb15](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/b41bfb15748813b7ddf13c01e79837d27d259f9b/termux/desarrollo/qa/ADAPTIVE_MANAGED_WORKERS_HELD_20261228.md) PR1 #8135859269, helper SHA5359e93e4d7a5eaae4be3bfa7a489a8debaf44edd63ce04cca7197a56be5c55f. Actual host child/original parent batch/research/curiosity via trusted -I -B+inherited FIFO, socket/connect/send denied by inherited kernel seccomp, private URL/malformed/error/no sources queue preserved; changed bytes/foreign/shadow/pending/direct invocation/held lock blocked. No unknown extra execution, no real network. Automatic curiosity maintenance-lock collision held until post-release revalidation or trusted handoff, brain/JS direct workers held before Popen/download. Native focus pending. **No production claim.** All adapters to integrate under exact pinned policy/descriptor with same trusted launcher and no historical instructions as authorization. No message until 09 CET.
- **Siguiente P1:** mantener 6749bac0 fuente núcleo y manuales8db8bfbe…/b5c5ca41… privados intactos como evidencia, 85339087… ambos ciclos native PASS; nuevo core-only ede5a6d5… exacto ambos ciclos de laboratorio PASS, HELD hasta compatibilidad física. No entregar defectuoso ni modo visión no calificado. Este contraste corrige la pérdida de recuperación distinta, no el primer incidente no reproducido. No repetir matrices previas. [Xiaomi Redmi A5](https://www.mi.com/it/product/redmi-a5/specs/) Android15 Go Edition, 4GB física+extensión almacenamiento; no inferir página/ABI real ni Go de un ARM genérico. [Device Streaming](https://docs.cloud.google.com/developer-device-platform/device-streaming) 30min/mes sin billing, adb reverse no soportado: sólo si proyecto existente y slot elegibles verificables, prueba sintética self-contained en dispositivo, SDK/ABI/página reales, no cuenta Go/Redmi ni conexión host reverse. No cuenta/billing/reserva actual (consola previo403). Compatibilidad/0€ real no verificados; calidad, privacidad, visión semántica, JavaScript, aprendizaje y estabilidad física prolongada siguen pendientes. No activar canal/fase752. Opcionales voz/JPEG/worker16K separados. No gasto ni intervención del propietario hasta necesidad real.
- **Voz P1 HELD y separada:** [mapa HELD205 2014fecc45ae9270af2f46d2c18361d5f69650ee](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/2014fecc45ae9270af2f46d2c18361d5f69650ee/termux/desarrollo/manifiesto-8.0.44-voz-privada-limites-snapshot-HELD-QA.json), SHA `390d9a0ef3bda95923706c45dbccd5e47196edee4e077840f09015fbdb700118`, contiene hashes Telegram previos: **no sustituir manual durable204**. X86 [voz privada real UID laboratorio](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52090306268/job/161067290910) pasa límites/PCM sintético; ARM [estático](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52096097839/job/161085943142) 23 nodos, 22 riesgos RUNPATH sin Android; [32 descargas oficiales ARM exactas de 17.669.620 B](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/df062db5efcb79c51802af90e7500fdd5f9ce287/termux/desarrollo/provenance/voice-arm64-20261227T103417Z/direct-fetch-HELD.json) a las 11:36 UTC + tres negativos de staging, disponibilidad futura no garantizada. [Avisos libc++ y Build-ID ARM/x86](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/df062db5efcb79c51802af90e7500fdd5f9ce287/termux/desarrollo/provenance/voice-arm64-20261227T103417Z/ndk-notice-metadata.json) coinciden en ID pero no bytes; [licencias pendientes](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/dcc193df66db249f0466c4fc75eb823c4a5675b3/termux/desarrollo/provenance/voice-x86-20261227T093908Z/license-audit-HELD.json), no clearance. Antes de integrar: avisos correctos/consentimiento, snapshot nuevo si cambia cierre, ejecución Android ARM real y verificación de audio. No instalar en PREFIX, actualizar APT, hacer fallback de versión, descargar por turno, redistribuir binarios o repetir preflight KVM sin evidencia nueva. Si bloqueada voz, avanzar resto de Luna.
- **EXIF OCR opcional P1 HELD205 (otra rama, distinta de voz HELD205):** [mapa a26afd1c98cd79fbc182c17548e9689e4709f75f](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/a26afd1c98cd79fbc182c17548e9689e4709f75f/termux/desarrollo/manifiesto-8.0.44-exif-orientacion-HELD-QA.json), SHA `48a512a2053c48c9df38dd0adf522e196974e18091dcd0ebc478a7817b063a98` blob a26126c5f56ed0e5e9f67da9dbcadde100abcab1 (sólo metadatos de fallo/diagnóstico; mapa de fuentes original idéntico) exact204→205, sólo luna_ocr.py8e440131… y nuevo luna_ocr_exif.py ebd9d219…, old112/public assets exactos. [Host 52109795823](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52109795823/job/161129894856) ruta OCR real baseline2/8, fijo8/8 sin PIL en ejecución, bytes originales conservados, 16 lecturas endian, 13 inválidos sin hijo, fallos genéricos sin lectura engañosa. [UID Termux nativo x86 aislado 52110061703](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52110061703/job/161130741126) **FALLO** 12:44:07: Python3.14.11 firmado/UID10209/libleptonica.so privado y orientación1 PASS, orientación2 normalizador hijo fallo genérico (OSError/subprocess, causa concreta no demostrada), exit1. Guardas 256MiB/CPU2s/4s sin relajación. [Diagnóstico puntual 52110622493/job161132532490](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52110622493/job/161132532490) capturó en la orientación2 sintética rc=-6 SIGABRT en 26ms, sin timeout/errno ni stdout/stderr (0B), causa exacta no demostrada; mismo child SHA30539c1d…, mismo Tesseract5.5.6 hash24317dd… y 62 paquetes firmados (closure anterior completa no archivada). Captura exit0 NO runtime PASS. No repetir ni relajar guardas; futuro diseño de decodificador aislado sólo si aporta evidencia material. Mantener HELD, no presentar 8/8 host como Android. No modificar fichero manual dccd9801… ni activar otra instalación. **Nuevo diagnóstico diferencial actual 14:38 UTC:** [52123649512/job161174044357](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52123649512/job/161174044357) y [informe d92ecf86](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/d92ecf86da634332fa90b8155c7229fd33c7543b/termux/desarrollo/exif-held/native-exif-boundary-differential-HELD.json) SHA e4838a653b48bbca09b2998ffaf3757bf7dbf041cc98a1f07adda787f07347c5 blob17bc7923…, mismo recibo nativo exacto 62 `b2490165…`, índice firmado rotó y primer intento 52123537529 falló antes de emulador (se reautenticó índice, no cambió recibo). Hijo instrumento no-imagen input9B SHAac44991d…, SDK35 UID10209 PID3630 rc−6 en 38ms, marcadores PRE_LIMIT/CPU_LIMIT_OK/AS_LIMIT_OK/PRE_READ, sin READ_OK/CDLL/ABI/decode, stderr64B, stdout0, no timeout. Exact PID 3 registros SIGABRT sólo, no emisor dump; causa concreta allocator/linker/Scudo no demostrada. Cierre captura-only, no worker ni cambio fuente. [PR5 #8122833819](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/5#issuecomment-8122833819); futuro diseño debe cumplir AS256MiB/CPU2s/4s antes de lectura, arena acotada, RLIMIT_CORE0, sin ruta/red/LD ambiente, entrada≤8MiB, metadatos≤256KiB, pixels≤1Mi; verificar raster y bytes originales, licencia/ELF y gate UID/ARM; no relajar ni repetir diagnóstico.
- **Frontera C raster native, 15:37 UTC (no JPEG):** [52130868171/job161197167059](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52130868171/job/161197167059), [informe inmutable 8c6952a7](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/8c6952a7bf310047f7e252970b08ba9af459f83d/termux/desarrollo/exif-held/bionic-raster-native-HELD.json) blob aa82cc58…, PR5 #8123788271 (41/41 host) y #8124004805. C exacto SHA2af24a533cfbdc8892932068f668ad0e75f06ec7baf1024555660fe12ba3e253, NDK27.2 clang18.0.3 r522817c, ELF x86 SHA2e52bad6… BSS2.097.416B, libc/libdl, sin RPATH. SDK35 UID10209 firmado/Python3.14.11, host aislado/airplane; input vacío rc11 3ms tras cap (no SIGABRT), ocho negativos rc/0 output, 32 raster positivos digest/longitud exactos (8 orientaciones×4 tamaños, 1MiB todas distintas), 2–12ms por proceso. Mismos AS256MiB/CPU2s/core0/4s; cap aplicado por camino fuente éxito, no getrlimit independiente. No decoder/EXIF reader, causa Python exacta, ARM/Redmi ni delta. **Siguiente fuente JPEG autenticada** [dc0dc1c1](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/dc0dc1c1520ee69940c7485dab9d1080ceee3e4c/termux/desarrollo/exif-held/jpeg-source-provenance-HELD.json) blob005675bc…, libjpeg-turbo 3.2.2 fuente oficial2.559.172B SHA6d47c2b5…, GPG VALIDSIG FPR0338C8D8D9FDA62CF9C421BD7EC2DBB6F4DBF434 coincide documentación oficial, trust local indefinido; 3 entradas privadas exactas 2.561.471B/0600. LICENSE.md/README.ijg/jmemnobs y demás pines; allocator small/large MALLOC/free, max_memory_to_use no techo total, backing-store falla, scan lexical no prueba enlace. **Prueba host decoder real separada PASS** [informe a2981e52](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/a2981e5263e26fafd2140c7b2536117f72185687/termux/desarrollo/exif-held/host-jpeg-decoder-proof-HELD.json) SHA89540d482a04c9dea01b607fa0e0c6c8a09ff32aeacb9d8c5045c10f3ec9a30a blobf68d05a9…, PR5 #8124194992. GCC14.2 host x86, build manual 57 objetos decoder/común, SIMD/arithmetic/TurboJPEG/tools no habilitados, fuente decode94f57f4d… patched jmem492ce5e6… ELF711fd134… BSS45.088.816B sólo libc.so.6, linker wrap malloc/calloc/realloc/free fail-fast y nm sin imports dinámicos objetivo; no prueba de comportamiento libc/loader ni seguridad general. Red netns sólo lo/rutas vacías, env vacío. 38/38: 16 raster exactos contra Pillow11.1.0 libjpeg6.2 (L/RGB dimensiones hasta 1024², metadatos exact256KiB, subsampling); 22 negativos sin salida (8MiB input, >1MiB pixels, metadatos exceso, SOF1/progressive/arith/lossless/CMYK/12-bit/multiscan/truncation/extra y warning fatal). RGB hasta3MiB raster, no combinado con orientación gray-only. Arena32MiB alineada sin reuse máximo observado61.359B, agotamiento exacto/SIZE_MAX/zero/free no reuse y backing-store rc93; /proc/PID/limits independientes CPU2/AS268435456/core0, parent kill4.0022s rc−9 sin salida. Raíz verifica informes locales exactos, 15 archivos QA/notices privados mode0600 single link sin binario publicado. Guardar originales y patch/notices, no licencia completa. **Siguiente decoder:** compile misma fuente/patch NDK y gate sintético Android UID x86, luego ARM/combinar orientación/EXIF/OCR si pasan; no repetir host, no alterar HELD205 ni durable/socket204. No afirmar decoder Android u OCR ni publicar.

**Trabajo 2 — base previa contexto ficticio Android nativa QA HELD:** [mapa estricto 8e4535747cdbb40735684dcc2b1b5fa6ad53afc3](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/8e4535747cdbb40735684dcc2b1b5fa6ad53afc3/.github/qa-manifests/luna-android-fiction-context-strict-source-HELD-QA.json), SHA614fe4504637660461315297a185308dc3af743fc1a6e04adc8dfe075dea2d20 blob1f819bd7…, raíz 61 producto/118QA exactamente sólo LunaContext216a11c7…→0b3fcaeb52d7175ae15bf2048e55676fb55c24b80d01a37e454d07887574fa08, QA118 idénticas. [52147080116](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52147080116) reprodujo pérdida referencia inmediata de relato ficticio→«Describe a Nerea» en callback real de ruta local/modelo sintético; broad 1d010198… no promovido, cinco casos factuales/unmarked indebidamente incluidos. [Estricto 52147782486/job161251387622](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52147782486/job/161251387622) actual host before/broad/strict 9 controles+5 factual: estricta whitelist de semilla explícita de ficción rechaza los cinco y conserva positivo/ancla usuario/reset/antigüedad/truncado. SDK35 x86_64 aislado, APK sin pesos/firma desechable mismo paquete: actual Send baseline omite contexto/copia borrador exacto, strict preserva cita en callback sintético y recupera borrador, racional1 determinista, SQLite2 incl anterior exacta, 4 burbujas y 2 IDs exactos tras reopen, 179 hashes post. PR2 #8126775412. No calidad neuronal, factual general/Redmi/ARM/firma original/release.
- **Base previa P2, calidad explícita de formato, 18:58 UTC:** [nuevo mapa 261f6ea5](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/261f6ea5e0b17f2de4accb9031dac73fa5a19a87/.github/qa-manifests/luna-android-headline-format-source-HELD-QA.json), SHA5d8b77c81d87b3f1a250e020ba64d770f5ff41e41a3afaf59b9ba509e82fa165 blob9002c28d…, 61+118 sólo LunaBrain.java 1401bd70699460a63081f73766f593178e93ba9ed6826e7ae1daebf8ffd22f6a. [52154642306/job161273367489](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52154642306/job/161273367489) PASS raíz verifica logs y exacto179 host 9+9 negativos/scope, candidato rechaza respuesta parcial «Roma» del caso real previo 1.520 caracteres con formato explícito, a lo sumo dos llamadas existentes, no inventar texto/sufijo ni fallback, válido primero sin cambiar. Test histórico angle guard obsoleto fallaba en baseline exacta y candidato; sólo expectativa copia desechable corregida, mapa QA intacto. Android15 modelo sintético Send baseline guarda Roma, candidato rechaza 2 intentos y conserva borrador exacto, SQLite no cambia; reenviar tras reopen acepta segundo válido; primer válido y prosa preservados; 4 SQLite filas y 8 burbujas tras reopen. PR2 #8127874213/#8128005234; raíz verifica 61↔61 único Brain90b39408…→1401bd… y QA118 sin cambios, SHA mapa exacto. [Única prueba real corta Qwen2.5 52155352636/job161275644577](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52155352636/job/161275644577) QA captura PASS, **modelo no cumplió**: root logs18:52:20 exact179, :21 observer copia sólo, :52 GGUF491.400.032B pin anterior74a4… exacto, SDK35 aislado. Caso distinto Tirana titular ≤6 palabras y FINAL: 2 entradas/2 native-file dispatch/2 retornos reales, no asset fake, 32,652s, RSS704.472KiB/PSS595.899KiB, abstained_format, respuesta vacía, borrador exacto, SQLite0, mapa179 estable. Guardia evita guardar respuesta inválida, no calidad neuronal ni solución del modelo. No repetir benchmark/fallo ni promover pesos; sin ARM/Redmi/firma original/release.
- **Modelo alternativo P2 text-only, 19:53 UTC — DESCARTADO:** [52161808242/job161296245799](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52161808242/job/161296245799), workflow f2073ff0… exact179 mapa261f6ea5, wrapper fuente primaria y API conversión exactos SHA273d8e0e…, 33 added tokens, arquitectura qwen35, archivo563.036.064B SHA57d19977… audit actual GGUF, 24 layers, vocab248320, template/IDs exactos, APK sin peso/projector, overlay QA desechable BundledGguf d2058dc6…/C++ e70381c8…, sólo archivo privado fijo y límites existentes, no import/asset/provider. Antes del único peso: actual Send SHA erróneo mismo tamaño bloqueado antes native0, borrador retenido/SQLite0. Root logs19:51:05 real SDK35 x86_64: mismo titular anterior 2 file callbacks/returns, asset0, 13,817s RSS819.928/PSS710.586 KiB, abstained_format y borrador intacto; consulta albanesa capital 1 file callback/return, asset0, 6,120s RSS819.548/PSS710.162, respuesta incorrecta guardada (capital verdadera Tirana/Tiranë). SQLite1 fila incorrecta, **0/2 calidad**, PSS ~115 MB mayor que Qwen2.5. Captura QA éxito ≠ calidad; sin cambios mapa179, no distribuir ni repetir, no cap APK ampliado, no ARM/Redmi ni costo. PR2 #8128926435 y cierre #8129063728. Continuar con ruta verificable/evidencia/trabajo útil y privacidad, no otro peso a ciegas; conectores gratuitos bloqueados hasta coste/privacidad reales.
- **Base previa P2, capitales offline verificadas (HELD), 20:18 UTC:** [mapa 3436dd1253923996452a255b9abca9cd60d4fbc7](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/3436dd1253923996452a255b9abca9cd60d4fbc7/.github/qa-manifests/luna-android-offline-capitals-source-HELD-QA.json), SHA cf92f8680fdbd433b353aa7a5681600e602fce322c8e94d78f02e7d24a9894f7 blob715c766faa7dd50a7513a7941b3256d730da839c, raíz verifica hash exacto, 61→62 producto y QA118 idénticas: sólo Brain2cb1ac1b…, MainActivity7f9f9052… y nuevo OfflineCapitals a1859e00…. [Auditoría de 16 países/48 etiquetas ES/IT/SQ](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52163470886/job/161301614623) revisiones Wikidata CC0 P36 únicos actuales contrastados GeoNames CC BY4.0, snapshot f7b3f433…; 16 países, no mundial ni dato en vivo. [Prueba 52164706383/job161305561777](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52164706383/job/161305561777) raíz logs 20:15:33–43, host83, Android15 x86_64 aislado, APK sin pesos/firma desechable mismo paquete. Baseline no responde misma pregunta albanesa y conserva borrador; candidato recupera exacto borrador y responde Tirana 574ms, nueve respuestas adicionales exactas (111–142ms), cinco desconocidas/ambiguas/múltiples/disputadas abstienen, seis controles ajenos no capturados. Total29 Send reales, SQLite1→16 (fila87 anterior exacta), reapertura16 exactas, cero llamadas modelo/asset/proveedor. Fuente/fecha visible en UI y respuesta ordinaria; fila histórica de respuesta sólo ciudad no guarda metadato separado. PR2 [#8129544700](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/2#issuecomment-8129544700); Artifacts[]. Mejora determinista útil, no calidad neuronal general ni nueva instalación, ARM/Redmi/firma original/release siguen pendientes. Qwen3.5 cierre #8129063728, no repetir pesos.
- **Base previa P2, recuerdo explícito acotado (HELD), 20:51 UTC:** [mapa 680a6f3d69422acac679b9d0122cef3ab5592b2d](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/680a6f3d69422acac679b9d0122cef3ab5592b2d/.github/qa-manifests/luna-android-scoped-recall-source-HELD-QA.json), SHA78ada4a9c997e1422b98b025127a317c3fed4051a834e4c955952f2a8fd64db2 blob6647242c7df9d4339d8a421f95c603bb380fae47, raíz hash exacto, 62↔62 producto **sólo ExplicitMemory.java 0884b0c07c52e8f54c32431c49813051eb08bdc97639a3c41b19f3b33d208fb1→7b61a1d1322af39fd23b939a123368baf168b2f21a24e100ce3a058272f5787f**, QA118 iguales. Consulta amplia ya cubierta, no repetir ni ampliar. Nuevo alcance sólo gramática directa acotada de preferencias y clave exacta de enseñanza aceptada, no perfil/arbitrario PII/datos de chats ni esquema nuevo. [52168703421/job161318453518](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52168703421/job/161318453518) root logs host baseline3/candidato26, actual SDK35 x86_64 aislado, APK sin pesos/firma desechable mismo paquete. Baseline aprende/corrige sintético esmeralda→índigo, rechaza sobrescribir ámbar; pregunta coloquial no responde y conserva borrador (229ms). Candidato recupera borrador exacto, respuesta índigo únicamente (554ms), ciudad Liria e informal 110–115ms. Clave secundaria distinta, antiguo chat no aceptado y recibo sintético retirado conservando turno no recuperan datos; ambigüedad/privado/sensible/derivado no consulta; cita/tercero/control no capturados, borrador retenido por modelo ausente (no garantía neuronal). 20 Send reales, callbacks/modelo/asset/proveedor0, SQLite6→16→17, prefijo exacto/recibos3 intactos/reopen índigo299ms, mapa180 pos exacto. No interfaz de borrado nueva, sin datos reales, ARM/Redmi, firma original, producción o publicación; Artifacts[]. PR2 [#8130186956](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/2#issuecomment-8130186956). Memoria explícita acotada, no aprendizaje neuronal general.
- **Base previa P2, conversiones de velocidad IT/SQ (HELD), 21:43 UTC:** [mapa 2a6bed748635d8308d7014dcd6f7dd23b87de204](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/2a6bed748635d8308d7014dcd6f7dd23b87de204/.github/qa-manifests/luna-android-speed-locales-source-HELD-QA.json), SHA8cd34646b754b38dcf43d38316ca71feb33dd960a1f57d60a2d7012790d68459 blob b8ace5e67d3447582447e8ec449d89e139a68b8f, raíz hash exacto, 62↔62 producto **sólo SpeedConversion.java 21799b8c5f479e0c65e1d05e02323b194186158b9cabef4516b816cea45b9988→d42610e6f5a6fca83f00e171ed4329b88a736677730f56e060eb6d6dab1ce2b7**, QA118 iguales. Español exacto del propietario ya certificado [51948289429/job160614162142](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/51948289429/job/160614162142), no repetir. [52175139827/job161339224933](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52175139827/job/161339224933) raíz logs21:37:05 host baseline7 (3 carencias), fijo39; actual SDK35 x86_64 aislado, APK sin pesos/firma desechable mismo paquete. Baseline IT directo/inverso y SQ directo no responden y conservan borrador; candidato recupera exacto SQ 80mph=128,74752km/h280ms; IT119ms, inverso100km/h≈62,137119mph113ms/exacto128,74752km/h=80mph107ms, nombres unidades IT/SQ; dos ambiguos/dos unidades iguales/negativo/derivado se niegan a calcular, siete controles ajenos/dimensión/compuesto/cita/tercero/malformado/homógrafo no capturados, borrador retenido por modelo ausente (no garantía neuronal). ES distinto 1,25mph=2,01168km/h exacto sin cambio. 25 Send reales, callbacks/modelo/asset/proveedor0, SQLite1→14→15 prefijo exacto y reopen SQ40mph=64,37376 km/h 227ms, mapa180 pos exacto. Factor exacto previo sin cambio; no nueva distancia contextual, sin datos reales, ARM/Redmi, firma original, producción o publicación; Artifacts[]. PR2 [#8131178961](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/2#issuecomment-8131178961).
- **Base previa P2, reloj local IT/SQ (HELD), 22:44 UTC:** [mapa b37f8f65b3ec4cb23b89b2e43d213bd4902fe7b9](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/b37f8f65b3ec4cb23b89b2e43d213bd4902fe7b9/.github/qa-manifests/luna-android-clock-locales-source-HELD-QA.json), SHA d62edad48e85bf6d922707a02a8d0b46d36efc81abcea81d9b9df63508125c60 blob4de075e6c0fc0605799999506a7997c96d1bfc66, raíz hash exacto, 62↔62 producto **sólo LocalTools.java 5122b9627f29728aa401c49deb04245ae291d7238b07432433b7c63fbb3a5c5d→917943b24254efd0081d1fc7bb42572e104f28e9e911a620d61ffd3ffed16d75**, QA118 iguales. [52182293251/job161362364630](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52182293251/job/161362364630) raíz logs22:37:51 host baseline8 (4 carencias), fijo35 medianoche, DST dos cambios, offsets no enteros y +14, bisiesto y lectura fresca única. Actual SDK35 x86_64 aislado, APK sin pesos/firma desechable mismo paquete. Baseline cuatro Send IT/SQ fecha/hora sin respuesta y borrador conservado; candidato recupera exacto SQ fecha domingo27/12/2026, zona configurada Europe/Tirane UTC+01:00, IT fecha/hora, SQ hora/ASCII y pregunta dispositivo correctas, español previo sin cambio. Ocho controles remoto/futuro/cita/tercero/compuesto/malformado/control no capturados, borrador retenido por modelo ausente (no garantía neuronal). Sólo emulador aislado tras force-stop cambia ajuste America/St_Johns: reapertura IT19:12 UTC−03:30 y SQ fecha correctas. Checker Python ZoneInfo independiente contrasta cada respuesta con reloj OS del dispositivo, intervalos externos adb epoch y timestamps/zonas por turno, sin reloj simulado Android; DST/medianoche sólo host. 23 Send, callbacks/modelo/asset/proveedor0, SQLite1→9→11 prefijo exacto, mapa180 pos exacto. Hora del dispositivo, no ubicación ni exactitud de reloj oficial; switch ES/cálculo previo idénticos. Sin datos/ajustes del propietario, ARM/Redmi, firma original, producción o publicación; Artifacts[]. PR2 [#8132330555](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/2#issuecomment-8132330555).
- **Base previa P2, referencia ordinal de conversación (HELD), 23:53 UTC:** [mapa 09e48eb91a26d4501fcdff96748389af4a585703](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/09e48eb91a26d4501fcdff96748389af4a585703/.github/qa-manifests/luna-android-ordinal-context-source-HELD-QA.json), SHA43542fa3393d3165846c48c955d438b633fe3f7e29ddeadf1a7f0290ef142335 blob22415918f8b83bd9471ffd3d7b049e24f6b95958, raíz hash exacto, 62↔62 producto **sólo LocalStore e950a6fd830d5c0bd9ce32636de815e874e4b104168fabbf3387380ecf33e7fb, LunaBrain af41d2a5111cb03d8fcf9b6224521cd982d0ae9b6a06b4e48ec5a2eeb0fb3a1e, LunaContext 912d020acdf52d3efc0cc5a4b84ea3596e98c056f0b5b662491163fc35554b86 y MainActivity 26fdc5bb8b38c10f6f6374c47ed696563afc6ff77124d5cc891987255f794e0c**, QA118 iguales. [Audit 52189211750/job161384683689](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52189211750/job/161384683689) actual callback JVM omite pregunta previa y segundo ítem; head125 también pierde ítem. Contraste metadatos exactos Qwen2.5/ChatML sin descargar peso; fallos previos no prueban defecto muestreo/template, no repetir. [52190073121/job161387452197](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52190073121/job/161387452197) raíz logs23:45:39 host25, actual SDK35 x86_64 aislado, APK sin pesos/firma desechable y observer sintético sólo QA. Referencia explícita ordinal1–5 a lista inmediata directa, numerada contigua mono-línea por ítem, valida UUID/digest/origen de último par comprometido y solicitud previa, muestra sólo extracto seleccionado acotado y marcado no verificado, sin proveedor/fallback. Antes, callback real de Send omite pregunta/ítem y fixture detiene sin inferencia conservando borrador. Candidato borrador obsoleto aclara, semilla nueva directa y la segunda opción exacta llega en ambas llamadas controladas incluyendo retry; respuesta del fixture, **no inferencia ni calidad neuronal**. Derivación anterior/actual, duplicado, marcador secreto/redacción, digest último incorrecto, fallo intermedio/reabrir aclaran sin callback; cita/tercero siguen ruta normal sin extracto y fixture detiene. 23 Send (2/20/1), native/file/asset0, SQLite1→18→19 prefijo original exacto y pos mapa180. Schema y contexto ordinario preservados; no recuperación de historial antiguo ni garantía de seguridad neuronal general. Sin datos/ajustes del propietario, nuevos pesos, ARM/Redmi, firma original, producción/publicación/gasto; Artifacts[]. PR2 [#8133634385](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/2#issuecomment-8133634385).
- **Base actual P2, recuerdo explícito ES/IT/SQ y mi/my (HELD), 28 dic. 00:46 UTC:** [mapa 85522b3b7431ca6316529f40d3027f0dc5bbc4a1](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/85522b3b7431ca6316529f40d3027f0dc5bbc4a1/.github/qa-manifests/luna-android-scoped-recall-locales-source-HELD-QA.json), SHA241540a3bed1e97b9008a82ec57e62c744433813d5980644f15ade71f4166858 blob77c52b69d4671391b95af22913e76ea23f8a91b7, raíz hash exacto, 62↔62 producto **sólo ExplicitMemory 7b61a1d1322af39fd23b939a123368baf168b2f21a24e100ce3a058272f5787f→574ff3dfa9cc0bfea2b11756acee8d964dcf293f32b00d9e00dd53a611aa33b7**, QA118 iguales. [52196201680/job161407141687](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52196201680/job/161407141687) host7 baseline/35 candidato, SDK35 x86_64 aislado, APK sin pesos/firma desechable. Antes mi correcto con dato aceptado/no registrado, my/IT/SQ no respuesta y borrador conservado; candidato recupera exacto SQ índigo250ms, mi/my idéntico dato corregido/no registro, IT113ms, ciudad Liria en IT/SQ, animal no aceptado/fruta recibo retirado no recuperados, sensible/derivado y ambigüedad no consulta, inglés/cita/tercero/compuesto/control/intento escritura no capturados y draft retenido sin modelo. Sólo lectura al campo canónico acotado, valor original literal, sin global my ni nuevas enseñanzas. 33 Send, callbacks/modelo/asset/proveedor0, SQLite8→23→24 prefijo exacto tras reopen, tres recibos serializados iguales, mapa180 pos exacto. No modelo neuronal, datos del propietario, Redmi/ARM, firma original, producción/publicación/gasto; Artifacts[]. PR2 [#8134672581](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/2#issuecomment-8134672581). Agente disponible para P1 prioritario.
- **Base previa cálculo:** [mapa e0956177883dd6b3980d2233b50ef43f813b8311](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/e0956177883dd6b3980d2233b50ef43f813b8311/.github/qa-manifests/luna-android-multilingual-math-source-HELD-QA.json), SHA e39d62b907ea0802533e4711b04155f756339c003bde7d5f54abb5572a28f643 blobdc898550…, raíz compara producto61↔61 **sólo LocalTools.java 58f57f9340fe052e5fdb469733e54400bfeb812ae852485d03e88084a0dd7e40→5122b9627f29728aa401c49deb04245ae291d7238b07432433b7c63fbb3a5c5d**, QA118 idénticas. [52138553935/job161221817538](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52138553935/job/161221817538), workflow6892599d…, root logs 16:37:00 baseline 6 formas aritméticas de italiano/albanés no reconocidas; candidato 6/6 exactas 87/20/5/≈0,333…/12/10, 8 negativos (fecha/hora/cita/prosa/unidad) y 2 controles, LocalToolsTest PASS. SDK35 x86_64 aislado, APK sin pesos/firma desechable: baseline 1 Send español87 en SQLite y borrador italiano intacto sin respuesta; actualización lab mismo certificado recupera exacto borrador, 4 Send candidato (italiano87, albanés20/5, español racional1); 5 filas SQLite incl anterior exacta, 10 burbujas y 5 IDs/textos exactos tras reapertura, 179 hashes post. PR2 #8125257634. Sólo cálculo local explícito, no traducción/modelo/ARM/Redmi/firma original/release.
- **Base previa perfiles:** [c7bd6e96](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/c7bd6e96cd2d9256d6323d0ebf272c3a6f45f31d/.github/qa-manifests/luna-android-profile-name-recall-wording-source-HELD-QA.json) SHA69823f78… sólo LunaContext216a11c7…; [52130767057/job161196835193](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52130767057/job/161196835193) 8 Send/11 SQLite/22 burbujas/recibo perfil exacto, rechazo derivado frase veraz sin afirmar ausencia de consulta interna. PR2 #8123998039; [relevo previo](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/c54c3b2ca25b39426efd33ebab882297fa078757/docs/MANTENIMIENTO_LUNA.md) evidencia y límites. Base d8f3… 3 formas directas nuevas, guard cita existente, fuga derivada real se suprime ruta determinista; sin prueba general modelo/aprendizaje.
- **Siguiente P2:** reproducir fallo material distinto de calidad/estabilidad o preparar entrega verificable; no repetir saludos ni modelos ya rechazados. Mantener paquete/certificado original, datos/historial, privacidad local, recuperación cifrada y límites Redmi. El modelo pequeño sigue sin satisfacer diálogo; mejoras deterministas no son inteligencia neuronal. No firmar ni distribuir hasta aceptar calidad, identidad/firma y conservación. PR2 no autoriza sustituir app instalada por otro package.

**Bloqueos transversales:** no activar rutas nuevas de OpenRouter u otros proveedores en candidatos a falta de coste/privacidad real comprobados (separar catálogo, límite de cuenta y tráfico); no utilizar claves o historial como prueba. Oracle sólo con nueva evidencia segura de identidad, permisos, cuota y 0 €; no repetir 404. JavaScript/visión real separados de HTML/OCR. EuroMarket es planificación separada, no publicar, contratar ni contactar sin autorización; no prometer beneficios. **Alfons ya ejecutó ambos diagnósticos:** adaptar variante física, no instalar ni pagar; no repetir pruebas anteriores.

**Distribución Installer / catálogo:** control horario de Gestión de Luna; v3 firmado vence 13 enero 2027, 23:47:49 UTC. Conservar pares y firmante originales, Files, Control e Installer; aplicar plazos y criterios de [Continuidad del catálogo instalado](#continuidad-del-catálogo-instalado) (4 ene 18:00 UTC y 8 ene 23:16 UTC). No publicar ni añadir APK sobredimensionado a v3. La renovación es independiente de firmar Luna.

**Participación y coordinación, antes de elegir base:** [PR1 registro y coordinación](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/1), [PR5 Termux](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/5), [PR4 herramientas/ingresos](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/4), [PR2 Android](https://github.com/alfonsmalci-byte/Alfons-Malci/pull/2). Relevo15:57 UTC: P1 socket corregido host/UID, acumulativa socket204 1202/1224 host PASS; nueva corrección de divisas 26+5 PASS, mapa combinado204 HELD requiere nueva acumulativa+UID age; raster C 41/41 native bajo límites, decoder JPEG 38/38 host + arena/limit PASS, NDK/UID pendiente. P2 frase de perfil veraz, mapa179 exacto probado Send/SQLite. PR1 main no integrado ni proyecto publicado. Revisa cambios nuevos, PR/reviews/jobs antes de siguiente paso. No modificar manual anterior ni sustituir app con resultados parciales. Dot verifica y coordina, Codex implementa cuando disponible, Alfons autoriza producción. No duplicar trabajo ni registrar laboratorio como instalación.

## Archivo de evidencia y anclas históricas

El registro completo de 2.383 líneas queda **íntegro e inmutable** en [cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md) (blob `12357a46e72992e6421b03395e71a13d0abfbecb`), incluyendo el último gate nativo 11:43 UTC. No se eliminan evidencias, resultados, decisiones ni archivos de usuario: se conserva la revisión Git anterior y cada sección tiene un enlace de regreso. La revisión de coordinación usa este mismo fichero, no un registro paralelo. El formato compacto evita que el [límite del API Contents](https://docs.github.com/en/rest/repos/contents#get-repository-content) impida la lectura por el conector. Mantener las próximas revisiones en el panel operativo con enlaces a pruebas; trasladar historia redundante sólo mediante revisiones inmutables y conservar las anclas existentes. Las secciones siguientes son índices históricos (no estados vigentes) salvo que se indiquen reglas actuales explícitas.

[Controles y texto preliminar del archivo anterior, líneas 1–29](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1-L29).

## Orden de trabajo vigente — 23 de diciembre de 2026

- **Trabajo 1: Termux/Telegram y continuidad de nube exclusivamente gratuita.** Prioridad dominante, con reparto flexible delegado por el propietario; no presentar una proporción orientativa como medición de esfuerzo. Mantener el núcleo, memoria, razonamiento, aprendizaje, ingresos legales comprobables, actualizaciones y recuperación sin perder datos.
- **Trabajo 2: Android nativa existente.** Continuar con el siguiente paso seguro cuando Trabajo 1 espere compilación, aprobación, acceso o comprobación física, o haya un fallo crítico Android. Volver a Trabajo 1 cuando se desbloquee. Antes de editar, revisar qué están haciendo las demás tareas en el PR y evitar archivos concurrentes, duplicados y otro consumidor de Telegram.
- **0 € adicionales.** El propietario denegó contratar el servidor y reiteró no contratar nada. No activar facturación, subir de plan, utilizar una ruta de coste no verificado ni lanzar recursos sin verificación de gratuidad. Oracle se mantiene como continuidad separada que solo avanza con nueva evidencia segura; no repetir los 404 históricos ni tocar los discos originales. Preservar firma, identidad, datos y copias.
- **Comunicación:** registrar avances materiales y resultados en este registro/PR, y utilizar el chat privado solo cuando se requiera que el propietario instale, compruebe, autorice o intervenga. No repetir una pregunta pendiente ni tratar el silencio como autorización. Las distintas tareas existentes conservan su horario; esta orden no crea otra automatización ni implica trabajo continuo fuera de sus ejecuciones.

Se aplica el estado actualizado del relevo operativo, no las fases históricas de 24 dic.

[Evidencia histórica original, líneas 30–52](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L30-L52).

## Estado de Oracle

Vigente: sólo retomar con nueva evidencia de identidad del volumen original, permisos, cuota, red y coste cero; no relanzar con los 404 históricos. Los discos se preservan.

[Evidencia histórica original, líneas 53–65](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L53-L65).

## Próximas verificaciones

Vigente: consultar el panel operativo anterior y actualizar sólo los próximos pasos materiales. No tomar las verificaciones históricas como nuevo mandato.

[Evidencia histórica original, líneas 66–73](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L66-L73).

## Continuidad del catálogo instalado

- **Responsable del seguimiento:** revisión horaria existente «Gestión de Luna». No confiar este control a una tarea independiente.
- **Próximos controles:** antes del **4 de enero de 2027, 18:00 UTC**, comprobar en solo lectura si existe un procedimiento autorizado para firmar con la misma raíz de confianza, revalidar el par público y ensayar la renovación sin publicar. Repetir estado y decidir si hace falta intervención en la revisión del **8 de enero de 2027, 23:16 UTC** (como máximo **23:47 UTC**), salvo renovación verificada previa. Avisar una sola vez en privado si entonces sigue pendiente y se necesita un paso concreto, o antes si surge un bloqueo urgente y accionable. Sin pedir material privado ni cambiar permisos.
- **Criterio verificado:** el par de [v3](https://github.com/alfonsmalci-byte/Alfons-Malci/releases/tag/luna-catalog-v3) conserva los dos digests de la [comprobación autenticada](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/49628234546/job/152841856909) (16 dic., metadatos de Release). Su vencimiento firmado es **13 de enero de 2027, 23:47:49 UTC**. Installer 1.1.2 rechaza un v3 presente y caducado; afecta a las consultas y descargas, no al arranque de las apps ya instaladas.
- **Cierre:** comprobar la firma del nuevo par contra la clave que ya trae Installer 1.1.2, una vigencia nueva, las mismas tres ofertas (Files, Control e Installer) y la consulta desde un cliente limpio. Si cambia un activo, revalidar criptográficamente antes de afirmar renovación. No publicar ni sustituir activos sin autorización aplicable. La renovación es independiente de firmar o publicar Luna Android; no añadir a v3 una oferta de Luna que exceda su límite.

- **Ensayo separado del puente (17 dic., 18:53 UTC):** [verificador de renovación](../release/verify-catalog-renewal.py) y [ocho pruebas](../release/test_catalog_renewal_qa.py). El CLI autentica el v3 archivado por SHA del par y clave de Installer; exige nuevas fechas válidas, máximo 31 días, y deja los tres registros actuales idénticos, en el mismo orden y con los mismos tipos. No requiere APK del puente ni la firma de un APK. Rechazó con RSA real ambos cruces del par viejo/nuevo, fechas/filas alteradas, un tipo numérico ambiguo y una clave desechable bajo el pin oficial. Aceptó la renovación sintética con las tres ofertas intactas hasta un segundo antes del vencimiento y rechazó el límite exacto. No se probó consulta Android ni se modificó un historial; no se generó un nuevo par oficial.
- GitHub devuelve `immutable=false` para el release v3 actual. Eso no es un cambio de permisos ni una garantía de cambiar simultáneamente los nombres fijos: aun si el servidor cambiara ambas rutas juntas, un cliente con solicitudes separadas puede mezclar épocas. No retirar el índice ni efectuar un cambio sin plan de reversión y verificación; conservar juntos los pares validados, priorizar renovación con la misma confianza y verificar ambas URLs y cliente limpio tras cualquier cambio autorizado. Aún no se ha verificado un firmante original del **catálogo** en entorno autorizado; no usar la clave de Luna ni la de Installer para sustituirlo. Sin publicación ni aviso al usuario.

[Evidencia histórica original, líneas 74–83](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L74-L83).

## Comprobaciones automáticas

Vigente: conservar configuración y horarios actuales, usar ensayos aislados, sin nuevos gastos; distinguir pruebas sintéticas, ejecución local, emulator y teléfono. No crear automatizaciones adicionales.

[Evidencia histórica original, líneas 84–87](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L84-L87).

## Registro de integración del 10 de diciembre de 2026

[Evidencia histórica original, líneas 88–95](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L88-L95).

## Identidad del volumen de recuperación

[Evidencia histórica original, líneas 96–103](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L96-L103).

## Condiciones para recuperar Luna en Oracle sin coste

[Evidencia histórica original, líneas 104–110](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L104-L110).

## Inventario opcional de Luna Trabajo antes de restaurar

[Evidencia histórica original, líneas 111–116](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L111-L116).

## Estado vigente: Oracle y Android

[Evidencia histórica original, líneas 117–121](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L117-L121).

## Luna AI Autónoma, instalación independiente

[Evidencia histórica original, líneas 122–127](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L122-L127).

## Corrección de Luna AI Autónoma (1.1.0)

[Evidencia histórica original, líneas 128–133](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L128-L133).

### Firma local de Luna Autónoma 1.1.0 (Dot, 22:36 UTC)

[Evidencia histórica original, líneas 134–139](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L134-L139).

### Búsqueda gratuita sin cuenta (Dot, 23:31 UTC)

[Evidencia histórica original, líneas 140–147](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L140-L147).

### Búsqueda sin clave en la candidata 1.2.0 (Dot, 11 dic., 00:31 UTC)

[Evidencia histórica original, líneas 148–153](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L148-L153).

### OCI: distinguir falta de permiso de falta de capacidad (11 dic., 01:31 UTC)

[Evidencia histórica original, líneas 154–159](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L154-L159).

### Visibilidad de las políticas de IAM

[Evidencia histórica original, líneas 160–165](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L160-L165).

### Luna Autónoma: no guardar saludos vacíos como respuesta (11 dic., 03:32 UTC)

[Evidencia histórica original, líneas 166–169](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L166-L169).

### Preparación reproducible de futuras actualizaciones (11 dic., 04:32 UTC)

[Evidencia histórica original, líneas 170–175](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L170-L175).

### Consumo del modelo local y alternativas (11 dic., 05:31 UTC)

[Evidencia histórica original, líneas 176–181](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L176-L181).

### Comparación de contexto en CPU (11 dic., 06:32 UTC)

[Evidencia histórica original, líneas 182–187](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L182-L187).

### Verificación de la clave local de firma para futuras actualizaciones

[Evidencia histórica original, líneas 188–193](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L188-L193).

### Dos turnos con inferencia local real (11 dic., 07:32 UTC)

[Evidencia histórica original, líneas 194–199](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L194-L199).

### Evaluación de trabajos en albanés y límites de proveedores (11 dic., 07:51 UTC)

[Evidencia histórica original, líneas 200–207](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L200-L207).

### Detección de bucles dentro de una respuesta (11 dic., 08:32 UTC)

[Evidencia histórica original, líneas 208–215](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L208-L215).

### Evidencia histórica de Oracle y del modelo personalizado (11 dic., 08:48 UTC)

[Evidencia histórica original, líneas 216–221](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L216-L221).

### Aritmética local con seguimiento verificable (11 dic., 09:32 UTC)

[Evidencia histórica original, líneas 222–227](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L222-L227).

### Disponibilidad del dictado local (11 dic., 09:53 UTC)

[Evidencia histórica original, líneas 228–233](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L228-L233).

### Prueba de voz sin depender del chat (11 dic., 10:32 UTC)

[Evidencia histórica original, líneas 234–239](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L234-L239).

### Diagnóstico previo del instalador en Termux (11 dic., 10:54 UTC)

[Evidencia histórica original, líneas 240–245](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L240-L245).

## Luna Autónoma: entrega 1.2 y fases de trabajo (11 dic., 11:03 UTC)

[Evidencia histórica original, líneas 246–249](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L246-L249).

### Causas confirmadas y límites

[Evidencia histórica original, líneas 250–255](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L250-L255).

### Siguientes fases, en el mismo repositorio y la misma tarea recurrente

[Evidencia histórica original, líneas 256–262](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L256-L262).

### Primera comprobación del instalador en el Redmi (11 dic., 11:15 UTC)

[Evidencia histórica original, líneas 263–270](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L263-L270).

### Instalador compatible sin `aapt` en el Redmi (11 dic., 11:40 UTC)

[Evidencia histórica original, líneas 271–276](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L271-L276).

### Verificación real en Android y bloqueo del respaldo (11 dic., 11:44 UTC)

[Evidencia histórica original, líneas 277–280](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L277-L280).

### Causa confirmada del bloqueo de firma (11 dic., 11:49 UTC)

[Evidencia histórica original, líneas 281–286](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L281-L286).

### Exportación real y restauración en aislamiento (11 dic., 11:54 UTC)

[Evidencia histórica original, líneas 287–292](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L287-L292).

### Búsqueda final de la firma original (11 dic., 12:00 UTC)

[Evidencia histórica original, líneas 293–296](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L293-L296).

### Ensayo autorizado de reinstalación de Luna Autónoma (11 dic., 23:29 UTC)

[Evidencia histórica original, líneas 297–302](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L297-L302).

### Primera apertura en el Redmi (12 dic., 00:25 UTC)

[Evidencia histórica original, líneas 303–306](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L303-L306).

### Estado actual de Luna Autónoma (12 dic.)

[Evidencia histórica original, líneas 307–312](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L307-L312).

### Luna 1.2.1: actualización sin desinstalar

[Evidencia histórica original, líneas 313–318](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L313-L318).

### Revisión de ofertas: criterio antes de sustituir un borrador

[Evidencia histórica original, líneas 319–322](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L319-L322).

### Orden de las copias de historial de Android

[Evidencia histórica original, líneas 323–326](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L323-L326).

### Puerta de privacidad antes de activar OpenRouter en Telegram

[Evidencia histórica original, líneas 327–332](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L327-L332).

### Diagnóstico de generación local en Android

[Evidencia histórica original, líneas 333–339](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L333-L339).

### Letra pequeña en fotos

[Evidencia histórica original, líneas 340–343](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L340-L343).

### Voz y evaluación por idioma

[Evidencia histórica original, líneas 344–347](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L344-L347).

### Prueba de Luna 1.2.1 en el Redmi

[Evidencia histórica original, líneas 348–353](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L348-L353).

### Prueba de un candidato ligero para traducción

[Evidencia histórica original, líneas 354–359](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L354-L359).

### Ensayo de traductor local especializado

[Evidencia histórica original, líneas 360–377](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L360-L377).

### Bergamot: offline verificado y error de moneda localizado

[Evidencia histórica original, líneas 378–383](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L378-L383).

### OPUS directo y cuantización: se reproducen cambios de datos

[Evidencia histórica original, líneas 384–393](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L384-L393).

### Control de fidelidad en sombra: cantidades, unidades y cláusulas

[Evidencia histórica original, líneas 394–417](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L394-L417).

### Cálculo de obra como primera función útil

[Evidencia histórica original, líneas 418–421](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L418-L421).

### LUNA AI OS: misión y base de fase 1

[Evidencia histórica original, líneas 422–434](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L422-L434).

### Memoria privada: construir primero el formato y probar recuperación

[Evidencia histórica original, líneas 435–440](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L435-L440).

### Actualización solicitada: candidata 1.2.2

[Evidencia histórica original, líneas 441–444](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L441-L444).

### Ensayo aislado de memoria con Android Keystore (12 dic.)

[Evidencia histórica original, líneas 445–450](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L445-L450).

### Contexto del motor local tras reabrir Luna

[Evidencia histórica original, líneas 451–454](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L451-L454).

### Copia portátil autenticada (candidata)

[Evidencia histórica original, líneas 455–458](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L455-L458).

### Separación de instrucciones y solicitud en el motor (13 dic.)

[Evidencia histórica original, líneas 459–466](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L459-L466).

### Control del tamaño antes de comparar motores (13 dic.)

[Evidencia histórica original, líneas 467–472](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L467-L472).

### Preparación de emulador y recuperación portátil (13 dic.)

[Evidencia histórica original, líneas 473–478](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L473-L478).

### Resultado: memoria recuperada en emulador; modelo ligero aún no apto (13 dic.)

[Evidencia histórica original, líneas 479–486](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L479-L486).

### Copia cifrada desde LocalStore: ensayo de destino y reversión (13 dic.)

[Evidencia histórica original, líneas 487–492](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L487-L492).

### Copia cifrada aprobada; ensayo de cierre durante la transacción (13 dic.)

[Evidencia histórica original, líneas 493–498](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L493-L498).

### Recuperación tras cierre real y diagnóstico de inferencia (13 dic.)

[Evidencia histórica original, líneas 499–504](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L499-L504).

### Resultado de latencia y entrada explícita a copia local (13 dic.)

[Evidencia histórica original, líneas 505–510](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L505-L510).

### Bloqueo de publicación: conservar SQLite dañada (13 dic.)

[Evidencia histórica original, líneas 511–570](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L511-L570).

### Criterio adicional antes de entregar desde Archivos

[Evidencia histórica original, líneas 571–596](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L571-L596).

### Ensayo del instalador nativo, 13 de diciembre · Dot

[Evidencia histórica original, líneas 597–604](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L597-L604).

## LUNA Installer · fase 1 — 13 de diciembre de 2026

[Evidencia histórica original, líneas 605–620](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L605-L620).

## LUNA Installer · actualización sobre 1.0.0

[Evidencia histórica original, líneas 621–632](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L621-L632).

## LUNA Files · primera fase

[Evidencia histórica original, líneas 633–646](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L633-L646).

### 14 de diciembre · distribución de Files y actualización de Installer

[Evidencia histórica original, líneas 647–652](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L647-L652).

### 14 de diciembre · LUNA Control y primer ensayo Cognitive Core

[Evidencia histórica original, líneas 653–656](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L653-L656).

#### Motor neuronal incluido: candidata de Cognitive Core

[Evidencia histórica original, líneas 657–763](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L657-L763).

### 15 dic. — ruta directa del motor local: repetir con aislamiento comprobado

[Evidencia histórica original, líneas 764–871](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L764-L871).

### 2026-12-16 12:51 UTC — Termux: preparación de la corrección de importes

[Evidencia histórica original, líneas 872–875](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L872-L875).

### 2026-12-16 13:58 UTC — Termux: avisos rutinarios al iniciar Telegram

[Evidencia histórica original, líneas 876–879](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L876-L879).

### 2026-12-16 14:32 UTC — Termux: reversión conjunta de importes y avisos

[Evidencia histórica original, líneas 880–883](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L880-L883).

### 2026-12-16 14:51 UTC — Android QA: no inventar resultados de alojamiento

[Evidencia histórica original, líneas 884–887](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L884-L887).

### 2026-12-16 15:32 UTC — Compatibilidad del filtro de búsqueda con el núcleo nativo

[Evidencia histórica original, líneas 888–891](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L888-L891).

### 2026-12-16 15:52 UTC — Termux: detención y arranque verificados en QA

[Evidencia histórica original, líneas 892–895](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L892-L895).

### 2026-12-16 16:33 UTC — Termux: ensayo con runit real

[Evidencia histórica original, líneas 896–899](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L896-L899).

### 2026-12-16 17:32 UTC — Compatibilidad declarada del Redmi antes de distribuir

[Evidencia histórica original, líneas 900–903](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L900-L903).

### 2026-12-16 18:33 UTC — Privacidad de la prueba pública de búsqueda

[Evidencia histórica original, líneas 904–907](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L904-L907).

### 2026-12-16 18:55 UTC — Modelo incluido: diagnóstico de RAM

[Evidencia histórica original, líneas 908–913](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L908-L913).

### 2026-12-16 20:33 UTC — Protección de la consulta incorporada al PR existente

[Evidencia histórica original, líneas 914–917](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L914-L917).

### 2026-12-16 20:57 UTC — Aceptación pendiente de recuperación Android

[Evidencia histórica original, líneas 918–923](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L918-L923).

### 2026-12-16 21:35 UTC — Termux 8.0.26–8.0.28: revisión del envío semántico

[Evidencia histórica original, líneas 924–929](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L924-L929).

### 2026-12-16 22:32 UTC — Termux 8.0.34: puerta de actualización verificada en aislamiento

[Evidencia histórica original, líneas 930–933](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L930-L933).

### 2026-12-16 23:32 UTC — Termux 8.0.37: comprobación del canal automático y sellado en aislamiento

[Evidencia histórica original, líneas 934–938](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L934-L938).

### 2026-12-17 — Orden de prioridad de Alfons para ChatGPT, Dot y Codex

[Evidencia histórica original, líneas 939–946](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L939-L946).

### 2026-12-17 00:33 UTC — Android prioritario: recuperar chats antiguos sin cambiar el contexto

[Evidencia histórica original, líneas 947–952](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L947-L952).

### 2026-12-17 01:33 UTC — Validación Android del historial anterior iniciada

[Evidencia histórica original, líneas 953–960](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L953-L960).

### 2026-12-17 02:36 UTC — Android: selector de restauración y contraseña sin persistencia

[Evidencia histórica original, líneas 961–969](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L961-L969).

### 2026-12-17 — Android: no crear el documento si la copia no se puede preparar

[Evidencia histórica original, líneas 970–978](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L970-L978).

### 2026-12-17 — Android: integrar lectura completa sin perder el inicio de la respuesta

[Evidencia histórica original, líneas 979–989](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L979-L989).

### 2026-12-17 — Android: detener el motor local sin perder el borrador

[Evidencia histórica original, líneas 990–1000](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L990-L1000).

### 2026-12-17 — Android: validación combinada ARM64 de parada y copia cifrada

[Evidencia histórica original, líneas 1001–1016](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1001-L1016).

### 2026-12-17 — Android: probar la actualización combinada desde el APK histórico

[Evidencia histórica original, líneas 1017–1026](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1017-L1026).

### 2026-12-17 — Android: historial y copia real en el binario no depurable

[Evidencia histórica original, líneas 1027–1036](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1027-L1036).

### 2026-12-17 — Android: reproducibilidad y verificación de la nueva combinación

[Evidencia histórica original, líneas 1037–1045](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1037-L1045).

### 2026-12-17 — Android: no volver a entregar un ZIP sin APK instalable

[Evidencia histórica original, líneas 1046–1051](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1046-L1051).

### 2026-12-17 — Installer: comprobar el puente no depurable en un único binario

[Evidencia histórica original, líneas 1052–1057](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1052-L1057).

### 2026-12-17 — Termux: separar la prueba gratuita automática de una conversación normal

[Evidencia histórica original, líneas 1058–1061](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1058-L1061).

### 2026-12-17 — Android: que una corrección cambie el trabajo, no solo el registro

[Evidencia histórica original, líneas 1062–1065](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1062-L1065).

### 2026-12-17 — Proyecto 1: comprobar pérdidas y repeticiones al recuperar Telegram

[Evidencia histórica original, líneas 1066–1071](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1066-L1071).

### 2026-12-17 — Installer: conservar la descarga parcial si no cabe reiniciarla

[Evidencia histórica original, líneas 1072–1077](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1072-L1077).

### 2026-12-17 — Proyecto 1: que una respuesta afortunada no valide visión en general

[Evidencia histórica original, líneas 1078–1083](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1078-L1083).

### 2026-12-17 — Installer: preparar el mismo paquete para un catálogo v4 real

[Evidencia histórica original, líneas 1084–1089](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1084-L1089).

### 2026-12-17 — Proyecto 1: comprobar una ruta gratuita sin activarla ni trasladar datos

[Evidencia histórica original, líneas 1090–1095](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1090-L1095).

### 2026-12-17 — Installer: verificar conexión y reanudación reales sin tocar el teléfono

[Evidencia histórica original, líneas 1096–1105](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1096-L1105).

### 2026-12-17 — Bloquear la entrega de Installer si cambia el contenido o su firmante

[Evidencia histórica original, líneas 1106–1111](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1106-L1111).

### 2026-12-17 — Proyecto 1: comprobar audio real antes del transporte y medir el bloqueo

[Evidencia histórica original, líneas 1112–1117](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1112-L1117).

### 2026-12-17 — Impedir que el catálogo excluya las apps al introducir el APK grande

[Evidencia histórica original, líneas 1118–1125](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1118-L1125).

### 2026-12-17 — Proyecto 1: comprobar OCR útil aparte del bitmap de autoevaluación

[Evidencia histórica original, líneas 1126–1131](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1126-L1131).

### 2026-12-17 — El catálogo público anterior no sirve para sustituir v3 sin afectar a Control

[Evidencia histórica original, líneas 1132–1139](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1132-L1139).

### 2026-12-17 — Bloqueo preventivo: la candidata combinada no heredó la protección SQLite

[Evidencia histórica original, líneas 1140–1153](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1140-L1153).

### 2026-12-17 — Firmantes de Installer y del catálogo comprobados; Luna sigue separada

[Evidencia histórica original, líneas 1154–1163](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1154-L1163).

### 2026-12-17 — Verificación del respaldo de firma de Luna y restauración en destino separado

[Evidencia histórica original, líneas 1164–1173](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1164-L1173).

### 2026-12-17 — Aprovisionamiento privado del APK nativo revisado

[Evidencia histórica original, líneas 1174–1297](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1174-L1297).

### 19 dic. — Conexiones permanentes autorizadas por Alfons

[Evidencia histórica original, líneas 1298–1306](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1298-L1306).

### 19 dic., 12:25 UTC — Pruebas separadas y control previo de distribución 1.3.2

[Evidencia histórica original, líneas 1307–1312](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1307-L1312).

### 19 dic., 13:32 UTC — Pista aislada para el tránsito de Installer a 1.3.2

[Evidencia histórica original, líneas 1313–1317](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1313-L1317).

### 19 dic., 14:33 UTC — Validación del APK exacto en la pista de descarga

[Evidencia histórica original, líneas 1318–1322](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1318-L1322).

### 19 dic., 15:32 UTC — Ensayo Android completo en curso

[Evidencia histórica original, líneas 1323–1330](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1323-L1330).

### 19 dic., 16:29 UTC — P1: diagnóstico de capacidad física OCI

[Evidencia histórica original, líneas 1331–1339](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1331-L1339).

### 19 dic., 17:16 UTC — P2: el recorrido completo por Installer pasó en emulador

[Evidencia histórica original, líneas 1340–1343](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1340-L1343).

### 19 dic., 18:31 UTC — P2: criterio factual para el siguiente ensayo de trabajo

[Evidencia histórica original, líneas 1344–1347](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1344-L1347).

### 19 dic., 19:16 UTC — P2: banco para evaluar la próxima candidata; P1: supervisor Linux

[Evidencia histórica original, líneas 1348–1351](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1348-L1351).

### 19 dic., 20:16 UTC — P2: comparación local sobre datos explícitos

[Evidencia histórica original, líneas 1352–1354](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1352-L1354).

### 19 dic., 21:16 UTC — P2: comparación acotada conectada al núcleo de chat

[Evidencia histórica original, líneas 1355–1357](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1355-L1357).

### 19 dic., 22:16 UTC — P2: ensayo de chat Android aislado en ejecución

[Evidencia histórica original, líneas 1358–1361](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1358-L1361).

### 19 dic., 23:16 UTC — P2: el comando funcionó en la interfaz Android sin modelo

[Evidencia histórica original, líneas 1362–1365](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1362-L1365).

### 20 dic., 00:16 UTC — P2: frase acotada verificada; ensayo con modelo integrado

[Evidencia histórica original, líneas 1366–1370](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1366-L1370).

### 20 dic., 01:31 UTC — P2: comparación y modelo local juntos sin conexión

[Evidencia histórica original, líneas 1371–1375](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1371-L1375).

### 20 dic., 02:31 UTC — P2: cálculo local de saldo, pérdidas y comisiones

[Evidencia histórica original, líneas 1376–1380](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1376-L1380).

### 20 dic., 03:31 UTC — P2: el saldo se verificó en la interfaz sin red

[Evidencia histórica original, líneas 1381–1385](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1381-L1385).

### 20 dic., 04:31 UTC — P2: fallo de contexto en emulador y corrección del reintento

[Evidencia histórica original, líneas 1386–1390](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1386-L1390).

### 20 dic., 05:31 UTC — P2: capturas coherentes de SQLite en el ensayo Android

[Evidencia histórica original, líneas 1391–1395](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1391-L1395).

### 20 dic., 06:31 UTC — P2: el perfil pasó; el seguimiento neuronal sigue en rojo

[Evidencia histórica original, líneas 1396–1400](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1396-L1400).

### 20 dic., 06:54 UTC — P2: el reintento lo disparó una respuesta repetida

[Evidencia histórica original, líneas 1401–1404](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1401-L1404).

### 20 dic., 07:31 UTC — P2: separar el contexto recibido del generado

[Evidencia histórica original, líneas 1405–1408](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1405-L1408).

### 20 dic., 07:57 UTC — P2: el modelo recibió los datos; no los incluyó en la respuesta

[Evidencia histórica original, líneas 1409–1411](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1409-L1411).

### 20 dic., 08:32 UTC — P2: reintento de continuación con la escena como referencia

[Evidencia histórica original, líneas 1412–1416](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1412-L1416).

### 20 dic., 08:57 UTC — P2: el segundo turno agotó el plazo; se conserva el borrador

[Evidencia histórica original, líneas 1417–1420](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1417-L1420).

### 20 dic., 09:32 UTC — P2: el motor terminó las dos generaciones; ninguna se guardó para ese turno

[Evidencia histórica original, líneas 1421–1425](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1421-L1425).

### 20 dic., 09:51 UTC — P2: sin ventaja al separar roles; comprobar el fallo visible

[Evidencia histórica original, líneas 1426–1429](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1426-L1429).

### 20 dic., 10:10 UTC — P2: Luna rechazó explícitamente la respuesta del reintento

[Evidencia histórica original, líneas 1430–1432](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1430-L1432).

### 20 dic., 10:13 UTC — P2: contrastar dos cambios de reintento sin relajar el filtro

[Evidencia histórica original, líneas 1433–1435](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1433-L1435).

### 20 dic., 10:16 UTC — P2: las reformulaciones no superaron la referencia

[Evidencia histórica original, líneas 1436–1439](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1436-L1439).

### 20 dic., 10:19 UTC — P2: muestreo sin mejora; comparar un modelo distinto con las mismas reglas

[Evidencia histórica original, líneas 1440–1443](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1440-L1443).

### 20 dic., 10:22 UTC — P2: Qwen3 mejoró una escena en Linux; comprobar exactamente el caso de Android

[Evidencia histórica original, líneas 1444–1447](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1444-L1447).

### 20 dic., 10:33 UTC — P2: el descriptor aún esperaba el modelo anterior

[Evidencia histórica original, líneas 1448–1452](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1448-L1452).

### 20 dic., 10:44 UTC — P2: el modelo abre en Android; la repetición corta todavía se guardaba

[Evidencia histórica original, líneas 1453–1456](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1453-L1456).

### 20 dic., 10:56 UTC — P2: el filtro ya evita guardar una repetición corta; no hay una continuación válida

[Evidencia histórica original, líneas 1457–1460](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1457-L1460).

### 20 dic., revisión 11:16 UTC — P2: paridad del descriptor en Linux; contraste Android sin traducción ARM

[Evidencia histórica original, líneas 1461–1465](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1461-L1465).

### 20 dic., revisión 11:50 UTC — P2: el fallo se reproduce sin traducción ARM

[Evidencia histórica original, líneas 1466–1472](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1466-L1472).

### 20 dic., revisión 12:16 UTC — P2: el muestreo evita el eco, pero no conserva los hechos

[Evidencia histórica original, líneas 1473–1477](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1473-L1477).

### 20 dic., revisión 12:50 UTC — P2: el primer turno conserva los hechos en Linux con 291 tokens de entrada

[Evidencia histórica original, líneas 1478–1486](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1478-L1486).

### 20 dic., revisión 13:16 UTC — P2: el diagnóstico se detuvo al compilar la herramienta auxiliar

[Evidencia histórica original, líneas 1487–1490](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1487-L1490).

### 20 dic., revisión 13:51 UTC — P2: el modelo eligió fin de generación, no alcanzó un límite

[Evidencia histórica original, líneas 1491–1495](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1491-L1495).

### 20 dic., revisión 14:16 UTC — P2: la divergencia aparece en el ejecutable nativo, no requiere APK ni JNI

[Evidencia histórica original, líneas 1496–1500](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1496-L1500).

### 20 dic., revisión 14:57 UTC — P2: las instrucciones de CPU cambian el resultado en el mismo Linux

[Evidencia histórica original, líneas 1501–1505](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1501-L1505).

### 20 dic., revisión 15:31 UTC — P2: el mismo detalle se pierde en Linux ARM64 base

[Evidencia histórica original, líneas 1506–1514](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1506-L1514).

### 20 dic., revisión 15:53 UTC — P2: el contexto importa, todavía falla la continuación

[Evidencia histórica original, líneas 1515–1518](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1515-L1518).

### 20 dic., revisión 16:30 UTC — P2: ampliar el control a avisos y correcciones

[Evidencia histórica original, líneas 1519–1526](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1519-L1526).

### 20 dic., revisión 16:49 UTC — P2: otra arquitectura compacta, con las mismas pruebas

[Evidencia histórica original, líneas 1527–1534](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1527-L1534).

### 20 dic., revisión 17:30 UTC — P2: el primer turno funciona, la continuación aún se repite

[Evidencia histórica original, líneas 1535–1545](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1535-L1545).

### 20 dic., revisión 17:57 UTC — P2: la continuación de dos turnos ya pasa en Android emulado

[Evidencia histórica original, líneas 1546–1550](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1546-L1550).

### 20 dic., revisión 18:31 UTC — P2: el tercer turno se guarda, pero no pasa el criterio de acción

[Evidencia histórica original, líneas 1551–1558](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1551-L1558).

### 20 dic., revisión 18:50 UTC — P2: casos del Redmi y dos fallos separados

[Evidencia histórica original, líneas 1559–1565](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1559-L1565).

### 20 dic., revisión 19:30 UTC — P2: prueba Android de los casos comunicados; P1: recuperación

[Evidencia histórica original, líneas 1566–1570](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1566-L1570).

### 20 dic., revisión 19:49 UTC — cálculo exacto en Android; comprobación de identidad pendiente

[Evidencia histórica original, líneas 1571–1575](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1571-L1575).

### 20 dic., revisión 20:31 UTC — P2: cuatro casos Android resueltos en prueba; P1: cambio de época

[Evidencia histórica original, líneas 1576–1581](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1576-L1581).

### 20 dic., revisión 20:57 UTC — P2: precisión confirmada, siguiente experimento de continuidad

[Evidencia histórica original, líneas 1582–1586](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1582-L1586).

### 20 dic., revisión 21:32 UTC — instrucción causal no suficiente; recuperación parcial comprobada

[Evidencia histórica original, líneas 1587–1595](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1587-L1595).

### 20 dic., revisión 21:57 UTC — distinguir el borrador de la única respuesta guardada

[Evidencia histórica original, líneas 1596–1599](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1596-L1599).

### 20 dic., revisión 22:30 UTC — preflight antes del emulador y comparación de motor acotada

[Evidencia histórica original, líneas 1600–1604](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1600-L1604).

### 20 dic., revisión 23:33 UTC — cierre de revisión y siguiente prueba de uso real

[Evidencia histórica original, líneas 1605–1610](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1605-L1610).

### 21 dic., revisión 00:25 UTC — Android al volver a Inicio y recuperación de borrador; supervisión Termux

[Evidencia histórica original, líneas 1611–1616](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1611-L1616).

### 21 dic., revisión 01:32 UTC — corregido el banco de cierre Android; diagnóstico de runit

[Evidencia histórica original, líneas 1617–1621](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1617-L1621).

### 21 dic., revisión 02:32 UTC — pérdida reproducida, recuperación privada en prueba

[Evidencia histórica original, líneas 1622–1626](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1622-L1626).

### 21 dic., revisión 03:31 UTC — borrador recuperado en Android; control de reparación en Termux

[Evidencia histórica original, líneas 1627–1631](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1627-L1631).

### 21 dic., revisión 04:32 UTC — recuperación de registro dañado verificada; ensayo de actualización en marcha

[Evidencia histórica original, líneas 1632–1636](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1632-L1636).

### 21 dic., revisión 05:31 UTC — historial conservado al actualizar; misma arquitectura de APK en ensayo

[Evidencia histórica original, líneas 1637–1641](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1637-L1641).

### 21 dic., revisión 06:32 UTC — motor original ARM64 aprobado en pruebas funcionales; seguimiento de un encargo

[Evidencia histórica original, líneas 1642–1648](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1642-L1648).

### 21 dic., revisión 07:31 UTC — borrador confirmado, espera de reenvío del emulador ajustada

[Evidencia histórica original, líneas 1649–1652](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1649-L1652).

### 21 dic., revisión 07:54 UTC — revisión de un aviso comprobada; candidato limpio antes de firmar

[Evidencia histórica original, líneas 1653–1658](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1653-L1658).

### 21 dic., revisión 08:34 UTC — candidato limpio verificado; firma e instalación quedan en el Redmi

[Evidencia histórica original, líneas 1659–1663](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1659-L1663).

### 21 dic., revisión 09:31 UTC — recuperación de Termux bloqueada cuando falta un respaldo válido

[Evidencia histórica original, líneas 1664–1667](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1664-L1667).

### 21 dic., 10:24 UTC — actualización física Android 1.3.2

[Evidencia histórica original, líneas 1668–1671](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1668-L1671).

### 21 dic. — fallo físico de cálculo cuando la expresión va en una pregunta

[Evidencia histórica original, líneas 1672–1675](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1672-L1675).

### 21 dic. — verificación preliminar de ambas líneas

[Evidencia histórica original, líneas 1676–1679](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1676-L1679).

### 21 dic. — ensayo de actualización limpia tras el fallo de cálculo

[Evidencia histórica original, líneas 1680–1682](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1680-L1682).

### 21 dic. — corrección 1.3.3 comprobada en el chat Android aislado

[Evidencia histórica original, líneas 1683–1687](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1683-L1687).

### 21 dic. — seguimiento después de la entrega 1.3.3

[Evidencia histórica original, líneas 1688–1692](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1688-L1692).

### 21 dic. — recuperación ejecutada solo en copia y coordinación de perfil

[Evidencia histórica original, líneas 1693–1697](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1693-L1697).

### 21 dic. — verificación de reinicio de la restauración

[Evidencia histórica original, líneas 1698–1702](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1698-L1702).

### 21 dic. — restauración tras el segundo renombre y fixture de perfil publicado

[Evidencia histórica original, líneas 1703–1708](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1703-L1708).

### 21 dic. — nuevo ensayo de recuperación y prueba del compositor de perfil

[Evidencia histórica original, líneas 1709–1714](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1709-L1714).

### 21 dic. — barreras de restauración y diagnóstico local de Groq

[Evidencia histórica original, líneas 1715–1720](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1715-L1720).

### 21 dic. — exclusión en copia y prueba de perfil antes de confirmar

[Evidencia histórica original, líneas 1721–1726](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1721-L1726).

### 21 dic. — controlador Termux original y perfil Android comprobado

[Evidencia histórica original, líneas 1727–1732](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1727-L1732).

### 21 dic. — recepción diferida de parada y continuidad del puente de prueba

[Evidencia histórica original, líneas 1733–1738](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1733-L1738).

### 21 dic. — parada repetida y prerequisitos de la suite Groq

[Evidencia histórica original, líneas 1739–1745](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1739-L1745).

### 21 dic. — recibo de parada atómico y pruebas explícitas del puente

[Evidencia histórica original, líneas 1746–1752](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1746-L1752).

### 21 dic. — diagnóstico Groq confirmado en copia y prueba del actualizador

[Evidencia histórica original, líneas 1753–1759](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1753-L1759).

### 22 dic. — recuperación en copia y pruebas compartidas

[Evidencia histórica original, líneas 1760–1766](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1760-L1766).

### 22 dic. — comprobación conjunta de las candidatas Termux (sin entrega)

[Evidencia histórica original, líneas 1767–1773](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1767-L1773).

### 22 dic. — lotes de avisos y rentabilidad en el ensayo conjunto

[Evidencia histórica original, líneas 1774–1778](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1774-L1778).

### 22 dic. — entrada de Ingresos con límites verificados tras actualizar la copia

[Evidencia histórica original, líneas 1779–1783](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1779-L1783).

### 22 dic. — ruta .42→.43 con memoria limitada (solo copia)

[Evidencia histórica original, líneas 1784–1789](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1784-L1789).

### 22 dic. — variante .43 ensayada sin enlaces duros y con poco margen de RAM

[Evidencia histórica original, líneas 1790–1795](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1790-L1795).

### 22 dic. — copias pendientes si falta el segundo método de publicación

[Evidencia histórica original, líneas 1796–1827](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1796-L1827).

### 25 dic 2026 02:50 UTC — P1 runtime protegido y P2 memoria explícita (QA)

[Evidencia histórica original, líneas 1828–1834](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1828-L1834).

### 25 dic. 2026 03:52 UTC — P1 estado, acciones directas y encuadre; P2 aprendizaje duradero

[Evidencia histórica original, líneas 1835–1842](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1835-L1842).

### 25 dic. 2026 04:46 UTC — P1 integración manual 1126, P2 copia de enseñanzas

[Evidencia histórica original, líneas 1843–1849](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1843-L1849).

### 25 dic. 2026 05:46 UTC — entrada manual real, sin distribución

[Evidencia histórica original, líneas 1850–1859](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1850-L1859).

### 25 dic. 2026 06:03 UTC — P1 Bionic preflight 1127 / P2 selector real cerrado

[Evidencia histórica original, líneas 1860–1877](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1860-L1877).

### 25 dic. 07:44 UTC — calidad rastreable: atribución local P1 1141, P2 en prueba

[Evidencia histórica original, líneas 1878–2383](https://github.com/alfonsmalci-byte/Alfons-Malci/blob/cf10d89e59a7f68adb031f1cddaf2fb0218fdaeb/docs/MANTENIMIENTO_LUNA.md#L1878-L2383).

