# P2 — Diagnóstico exacto de enrutamiento del cambio de idioma (HELD QA)

31 diciembre 2026, 23:47 UTC. Dot. [QA 5560e463e42bfa219775c0ebc672a216129746a8](https://github.com/alfonsmalci-byte/Alfons-Malci/commit/5560e463e42bfa219775c0ebc672a216129746a8); [run 53057404996/job 164293893622](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/53057404996/job/164293893622) SUCCESS.

Reconstrucción íntegra del mapa vigente 62 producto +118 QA, con las tres correcciones previas exactas (provider deadline, GGUF integrity, clock follow-up), sin ejecutar sus suites anteriores. Manifiesto final SHA-256 919a21f2d63ce4f43ea82939768b56004286eac7df986b5b070f01677ad46221. LunaContext.java 8d101185d69e4430945fe12099c900f274bda1e04d2746900030d9a24a5e2bbb, LunaBrain.java a26eec98ea52e73d5892e541b7279eb80ab08d9b2afec85a5a73222769f6de47 y MainActivity.java f69ba40d0a89920e076332eb7f97595a9f6339c2b5d44ff8b2fd41d465deb6c2. El mapa se mantuvo intacto después.

**11 criterios independientes aprobados en Java**, con hechos sintéticos. Se llama al mismo método LunaBrain.answer de MainActivity y se detiene inmediatamente al recibir las entradas al generador (excepción Captured; no se devuelve una respuesta falsa). El reintento solo es activado con el EmptyAnswer real, no con una respuesta fabricada.

- Cita incidental «Kutia e gjelbër» y petición explícita española: hecho anterior «La tarjeta del juego está en la caja verde.» permanece, también la instrucción y cita; ambos permanecen en reintento vacío.
- Petición explícita albanesa «Ku është karta? Përgjigju vetëm në shqip.»: hecho anterior español e instrucción actual permanecen, tanto en entrada inicial como en reintento.
- Petición autocontenida albanesa sin historial conserva la solicitud; tema español no relacionado no incluye hecho ni cita anteriores.
- Contraste de fallo local: entrada del callback externo conserva la solicitud pero no el historial; callback no ejecuta red ni devuelve respuesta. En producto FREE_ACCOUNT_POLICY_VERIFIED=false, no se activa ningún proveedor.

Conclusión: para estos casos y esta entrada Java, el descarte de historial ni de la instrucción lingüística explica el fallo neuronal de los modelos pequeños observados antes. No equivale a Send/SQLite en Android real, inferencia, respuesta correcta, ni corrección instalada. No más descargas ni muestras repetidas sin criterio de mejora; la limitación ahora está acotada al punto posterior a la entrada o a la recuperación efectiva del historial en dispositivo. El próximo contraste útil es el Send real con una mejora de calidad demostrada y sin pérdida de historial, sin simular una traducción o un resultado. Sin APK, modelo, firma, datos personales, pago o cambio de producción.

Probe SHA-256 23e8f7bbf5204d40db72b5cdf0f3ece005fde62fbc408a14a9712b7469987ce8; workflow 476b6dd9f12d49ca2ad2e72474e32efc6553ee58761a2f09f1c5c313abca5832. La entrega permanece retenida.
