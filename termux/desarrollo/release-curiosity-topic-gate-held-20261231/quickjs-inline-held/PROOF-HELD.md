# Lector público de JavaScript inline: QA retenido, no navegador completo

El motor QuickJS-NG 0.19.0 ejecuta ECMAScript real en un proceso separado
con el núcleo MIT compilado localmente, sin quickjs-libc, sin módulos host
y sin cargador de módulos. No sustituir Chromium ni afirmar compatibilidad
con SPA, CSS, scripts externos, navegación, formularios o visibilidad.
El resultado contiene exclusivamente texto de elementos con ID y título.
El clic limitado exige etiqueta única y árbol sin fuentes de visibilidad
CSS no comprobadas, pero no equivale a interacción de navegador.
No recibe historia, claves, cookies, perfiles ni información del dueño.
No realiza HTTP; el eventual llamador sería un lector público autorizado
con su propio control de transporte, no el motor.

## Evidencia reproducida
- Fuente pública exacta: https://github.com/quickjs-ng/quickjs/archive/refs/tags/v0.19.0.tar.gz
  SHA-256 99e20b45dc75293abad3a795957de1a5302e16bdbc707c93550aaf20c9891baf.
  Licencia MIT adjunta sin modificaciones (QUICKJS-LICENSE).
- Paquetes firmados Termux contrastados: quickjs-ng 0.19.0 x86_64,
  536020 bytes, SHA-256 bb864450b530929d4ed4205edf0bdbe2bac39d25cda539fd58c30630eab11929;
  aarch64 466736 bytes, SHA-256 5d49c30b8c76c04ff0c7a8f3918d326a9d8a5b5c1c5788c319ab892b4c32d2ee.
  FPR CC72CF8BA7DBFA0182877D045A897D96E57CF20C del InRelease oficial.
  No se instalan ni se usa su CLI. Se eligió núcleo enlazado al ejecutable
  para no depender de una biblioteca de terceros localizada por ruta mutable.
- Linux x86_64: reconstrucción y ejecución real con 5 positivos, 14 rechazos
  y recuperación. El proceso comprueba denegaciones EPERM del kernel para
  openat, socket, execve y mmap ejecutable antes de analizar JSON público,
  y limita tiempo, memoria, salida y procesos pendientes. Sin HTTP.
- SHA de ejecutable de laboratorio reconstruido:
  7dab45a05fdcf62ed845157108c90fa07ee2d92a66f1b5829d2a051d525ceee2.
- La página pública quotes.toscrape.com/js/ contiene script externo; no se
  declara renderizada. El lector retiene esa categoría.
- Flujo QA Android-15 con UID real Termux y kernel, compilación NDK fijada,
  ELF ARM64 estático respecto al núcleo, emulador aislado: PASS 53098709746.
  Véase NATIVE-INLINE-JS-REAL-PASS.md; ARM64 solo compilado, no ejecutado.
- Redmi ARM64 físico, alcance visible, compatibilidad del motor en su
  entorno, integración y autorización de distribución: pendientes.
