# Candidata Luna Autónoma 1.1.0

El mismo paquete `org.luna.autonoma`, con `versionCode 2` frente a la edición instalada
1.0, y el mismo SQLite y directorio privado de modelos. Todavía no es una
publicación. No utiliza Telegram, Termux ni servicios de nube para el chat local.

- El gestor de Android descarga el modelo Qwen2 aprobado cuando el usuario pulsa
  Descargar, solo en una conexión sin medición y sin itinerancia. La descarga
  retoma su identificador al reabrir Luna. Se verifican el tamaño y SHA-256
  antes de sustituir atómicamente el modelo privado. No se descarga sobre un modelo
  ya instalado; si no cabe en la RAM disponible no se inicia una inferencia.
- Identidad y herramientas locales primero; después, el modelo local con
  contexto acotado y una corrección ante repetición evidente. Si no responde o
  repite sin corregirse, se conserva el borrador y no se guarda un falso turno.
- Las claves de seis servicios se guardan por separado y cifradas con
  Android Keystore, fuera de las copias del historial. Guardar una clave no
  activa su servicio. La única comprobación externa habilitada por el código
  de la app es la consulta voluntaria y de solo lectura del límite de OpenRouter,
  sin texto del chat. El cliente OpenRouter Free y el enrutamiento de respaldo
  tienen pruebas controladas, pero la generación externa está desactivada
  hasta poder verificar la política gratuita de la cuenta sin cargos forzados.
  Groq, Gemini, Cerebras, Tavily y Brave no están habilitados para consultas.
- El permiso de Internet se usa para la descarga pública bajo control del usuario
  y la comprobación voluntaria; HTTP no cifrado sigue bloqueado. La inferencia
  local no necesita permisos de red ni cuentas.
- Antes de entregar: prueba real de descarga y cancelación, respuesta local en
  modo avión, conservación de SQLite al actualizar y firma con el certificado
  existente. No utilizar una clave de depuración ni pedir la clave privada SSH
  o la contraseña por chat. El respaldo cifrado solo lo descifra su propietario.
