# Investigación automática: filtro de tema público — candidato HELD

31 dic. 2026 20:33–20:36 UTC. Dot, Trabajo 1. Base exacta f3 de 206 fuentes, mapa `49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0`; **no** se modifica el mapa validado en los gates nativos anteriores. No se leyó cola real del propietario ni se hizo petición externa.

## Reproducción y corrección

`luna_curiosidad.py` `f59f035d2ede714ab67a7791c49a563b43875acd0634212cf9e04a36fd8e8cb9` aceptaba tres temas sintéticos (contacto codificado, indicador de credencial codificado dos veces y un indicador sintético no cubierto por el patrón antiguo). Una fila de cola histórica con tema codificado alcanzó DNS en el flujo real `Curiosidad.ejecutar()`; el hook de auditoría impidió el syscall (además `unshare -Urn`, sin red externa). No hubo transmisión. La reserva diaria del baseline se consumió y el estado terminó `sin_fuentes`.

Delta único `curiosity-public-topic.patch` (`512cdd23482abac0deefc094d3984a676818eee146ea3fc6ddda825e84993925`), fruto `c06aac4a42936c9f0b144a4838a2bffae2f07371b0608af6715672dd626f7e18`: reutilizar `indicios_secreto`, los indicadores de privacidad precedentes y decodificación acotada sin publicar la cadena decodificada; revalidar entrada, frontera de investigación directa y fila histórica antes de reservar cuota. Fila retenida con fecha/evidencia previa preservadas, próximo intento +30 días, sin incrementar intento/fallo ni reservar cuota. No es clasificador universal de información privada.

## Evidencia local, no emulador/Redmi

`contrast.py` `b72d8ed3335efba888d14b818623cc501e01aec02565d06059c73cd55f46891d`, Python `-I -S -B`, verificación completa del mapa206 previo antes de importar, HOME sintético, denegación de socket/DNS antes de syscall:

- Baseline 3/3 admitidos; uno histórico llegó a la frontera DNS (1 intento bloqueado antes de la llamada, evidencia previa intacta, cuota consumida).
- Candidato 3/3 entradas rechazadas; fila histórica `tema_retenido`, cero DNS, conserva evidencia/fecha, no consume cuota; siete pruebas directas de tema inválido sin DNS; semillas conocidas y porcentaje normal admitidos.
- Tema público activo legítimo sigue ruta real al límite DNS (denegado), persiste `sin_fuentes` y bloquea nuevo intento por 24 h. No confirma lectura ni aprendizaje de una página pública.
- Suite existente `test_luna_curiosidad_820` 11/11 aprobadas, sobre copia de 206 fuentes con único delta y HOME sintético aislado de red. No sumar a gate nativo anterior.

`compose_topics.py` `3bbd246f301f78158f174261bf398f5f5da0aae46b3cd41d914fa1a69f330fb3` aplica sin fuzz, autentica recibo y mapas anteriores, deriva desde 112 canónicas, verifica cada byte de 206 salidas y conserva 205 fuentes. Actualiza hash de fuente y línea AST de único subprocess en el registro de roles, no su autorización. Recibo de derivación `composition-receipt.json` `61a9ea1b17188e1d60431e38248a7951ab27cac73182911b46980ee4fa25716c` referencia los nuevos mapas/delta/roles. Fuentes históricas de composición en `release-voice-composition-held-20261231`.

## Siguiente acción

Retarget de consumidores del mapa, delta, registro de roles y pin ruta Curiosidad en el supervisor/worker/registro exacto de la última composición; probar nuevo ciclo activo con bloqueo heredado y cuota/evidencia conservadas mediante hijo real. Aún no hay revalidación nativa del candidato ni lectura pública positiva; no transformar este contraste en certificación. No tocar variantes/firma/servicio real del Redmi ni distribuir. 0 €.
