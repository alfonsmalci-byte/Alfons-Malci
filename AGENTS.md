# AGENTS.md — Coordinación de Luna

Una sola Luna. Alfons es propietario y autoridad final. ChatGPT realiza dirección técnica y auditoría cuando dispone de acceso; Dot supervisa mediante su tarea recurrente; Codex implementa y prueba cuando está disponible. GitHub es el canal compartido, no una garantía de comunicación directa entre agentes.

Usar [docs/MANTENIMIENTO_LUNA.md](docs/MANTENIMIENTO_LUNA.md) como registro único de prioridades, estado y bloqueos. Antes de actuar, revisar main, ramas, PR, commits y Actions; identificar la revisión vigente y evitar duplicar trabajos. Registrar en el documento o PR la tarea asumida, responsable, evidencia, resultado, bloqueo y siguiente paso. No atribuir trabajos a otro agente sin evidencia. Si no se puede invocar Codex o Dot, dejar el encargo documentado para su próxima ejecución autorizada.

Priorizar núcleo, memoria privada, aprendizaje comprobable y ejecución real de trabajos en la app Android existente. Mantener Oracle gratuito y Telegram como líneas separadas ya autorizadas: no bloquear el núcleo por Oracle ni crear otro consumidor. Trabajar en ramas, ejecutar pruebas y distinguir simulaciones de validación real. No fusionar ni desplegar sin controles de seguridad, recuperación y autorización aplicable. No gastar, borrar datos, exponer secretos ni ampliar permisos a ciegas. No repetir fallos sin investigar. Notificar solo avances importantes verificados o bloqueos nuevos. Continuar con la siguiente tarea autorizada cuando sea posible; no asumir ejecución permanente de Codex sin comprobarla.

## Misión permanente: LUNA AI OS

- Seguir [ARQUITECTURA.md](ARQUITECTURA.md). Evolucionar la Luna existente, no crear otra aplicación, bot, memoria o pila paralela. Reutilizar módulos funcionales después de verificar su revisión, dependencias y estado real.
- Construir un núcleo con identidad y comportamiento consistentes, razonamiento, planificación, inventario comprobable de capacidades y autonomía controlada. Integrar un entorno de ejecución aislado estilo Termux en Android nativo; no hacer depender la app de Termux, Telegram ni nube.
- Desarrollar memoria privada cifrada y aprendizaje medible que pueda inspeccionarse, corregirse y recuperarse; no publicar datos personales, historiales, copias, claves ni credenciales. Operar con ejemplos sintéticos en CI.
- Incorporar motores locales y externos, claves gestionadas localmente, conectores, aplicaciones y automejora por etapas. Investigar recursos gratuitos; comprobar coste, cuotas, licencia, permisos, compatibilidad y tratamiento de datos antes de activar. Fallar cerrado ante coste desconocido.
- No simular capacidades ni contar carpetas vacías. Declarar por separado prueba local, emulador, teléfono y producción. Pedir autorización donde sea necesaria para una acción sensible; no retrasar cambios seguros y reversibles de rama.
- Conservación Android: mismo paquete, mismo certificado duradero, datos intactos, código de versión superior para actualizar y recuperación ensayada. No fusionar, desplegar, instalar ni tocar la firma del usuario por una prueba de desarrollo.
- Usar el PR existente y el registro de mantenimiento para coordinación con ChatGPT, Codex y Dot. Cada paso marca revisión, responsable, criterio, resultado, limitaciones y siguiente acción. No declarar que otro agente efectuó trabajo sin evidencia.

**Mínimo esfuerzo, máximo rendimiento. Mínimos gastos, máximo provecho. Una sola Luna.**
