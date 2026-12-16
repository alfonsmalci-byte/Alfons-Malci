# Ensayo con supervisor runit real, servicios sintéticos

Se usaron `sv` y `runsv` de [Debian runit 2.2.0-3 amd64](https://packages.debian.org/trixie/amd64/runit), paquete SHA-256 `12f60cd5e149cf89b0bf21960c7a73014b2ae34d7ee443bd31b23fbd94b985fd`, extraído en un directorio temporal sin modificar servicios del sistema. Ejecutar `python3 termux/qa/verificar_runit_825.py /ruta/sv /ruta/runsv` con binarios locales verificados.

Se probaron tres casos dos veces: parada tardía confirmada antes de escribir; tiempo agotado sin escritura ni sellado; y rechazo de arranque de automejora por un chequeo real de runit, con restauración y verificación de ambos servicios. Las pruebas usan el código público y los parches de QA, procesos temporales sin red y datos sintéticos. Solo el supervisor es real: los procesos son de prueba y la suite y el sellador son dobles. No acredita Termux físico, Telegram ni automejora real. No se toca ningún actualizador publicado.
