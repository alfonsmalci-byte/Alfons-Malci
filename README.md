# Luna Agent — versión integrada verificable 8.0

Luna reúne en un solo bot para Termux el razonamiento, la búsqueda, la memoria,
la rotación de modelos y el manejo de archivos de Telegram. El núcleo funciona
con la biblioteca estándar; la lectura de PDF usa `pypdf` cuando está instalado.

La versión 8 configura seis proveedores de IA, Telegram, Tavily y Brave, pero
ya no llama “activas” a las claves únicamente por estar escritas en `.env`.
Separa configuración, autenticación, respuesta completa y resultado exacto.
Incluye un motor de vuelos estructurado mediante
SerpAPI/Google Flights: no confunde enlaces genéricos con un precio verificado y
no afirma que una búsqueda terminó si faltan la fecha o la fuente de vuelos.
Consulta `RESUMEN_LUNA_COMPLETO.md` para ver la separación segura entre Termux,
archivos históricos y nube.

## Automejora segura y políglota

El mantenimiento ejecuta siete etapas locales y ligeras y guarda el resultado
concreto de cada etapa:

- **Centinela:** revisa código, JSON privados, permisos, espacio,
  bloqueo del proceso, registro y servicio.
- **Diagnóstico:** separa un error real de código de una caída temporal o una
  dependencia ausente.
- **Reparación:** solo ejecuta acciones permitidas: proteger archivos, quitar un
  bloqueo obsoleto, restaurar memoria desde copia válida, reinstalar `pypdf`,
  levantar el servicio o volver a la última versión buena.
- **Verificación:** compila todos los `.py`, valida los `.sh` y ejecuta toda la
  batería de pruebas después de cualquier reparación.
- **Políglota:** reconoce más de 30 lenguajes y valida cada archivo con un
  analizador seguro. Si el compilador local no existe, lo declara en lugar de
  fingir una prueba.
- **Evolución:** observa una mejora válida durante tres ciclos completos antes
  de convertirla en la nueva versión buena; conserva la anterior para volver
  atrás.
- **Actualización:** una vez al día revisa el repositorio configurado. Solo
  instala una versión numéricamente superior que conserve capacidades, no
  contenga archivos privados y supere todas las pruebas; si falla, revierte.

El mantenimiento corre cada cinco minutos como servicio independiente
`luna-automejora`. No modifica `.env`, tokens ni memoria válida. Guarda un
estado consultable con `/automejora`; `/reparar` fuerza un ciclo y `/actualizar`
fuerza la revisión del repositorio.

## Lenguajes de programación

Luna puede leer, explicar y revisar archivos Python, Shell, JavaScript,
TypeScript, JSON/JSONL, YAML, TOML, XML, HTML, CSS/SCSS, SQL, C/C++, Go, Rust,
Java, Kotlin, PHP, Ruby, Lua, R, Swift, Dart, C#, PowerShell, Perl, Haskell,
Scala, Vue, Svelte, Markdown, Dockerfile, Makefile y CMake.

Las comprobaciones internas de Python, JSON, TOML, XML, HTML, INI y estructuras
de texto no necesitan instalar nada. Para Bash, JavaScript, C/C++, Go, Rust,
PHP, Ruby, Lua, R, Swift o PowerShell usa la herramienta local correspondiente
solo si ya está disponible. Nunca ejecuta el programa recibido y no instala
compiladores grandes por sorpresa.

Puedes enviar esos archivos directamente por Telegram. `/lenguajes` muestra
qué encontró, qué pudo validar y qué herramienta falta. El centinela incluye
todo el código reconocido en la copia recuperable, mueve a cuarentena un
archivo nuevo con sintaxis rota y restaura uno conocido desde la última versión
buena.

Ningún programa puede garantizar la reparación de cualquier fallo desconocido.
Luna arregla automáticamente los casos comprobables y reversibles. Ante un
problema nuevo, conserva los datos, informa lo pendiente y evita aplicar código
inventado a ciegas.

## Qué incorpora

- Reglas de honestidad, verificación y prevención de bucles.
- Separación entre hechos, inferencias y dudas.
- Medición de cobertura por fuentes independientes.
- Protección frente a instrucciones maliciosas encontradas en páginas web.
- Memoria privada local que Git no publica.
- Filtro de relevancia que impide usar noticias ajenas al tema solicitado.
- Fotos, notas de voz y documentos enviados directamente por Telegram.
- Orden adaptativo de proveedores según éxitos y latencia, manteniendo los
  proveedores gratuitos por delante de DeepSeek y OpenAI.
- Catálogo de modelos renovado cada seis horas desde cada API para elegir
  versiones estables superiores sin cambiar la configuración; las APIs de pago
  continúan al final.
- Pruebas automáticas antes de ejecutar la búsqueda en GitHub Actions.

## Actualizar y comprobar en Termux

```bash
cd ~/luna && git pull && python -m unittest -v && python luna.py --mente
```

Para hacer una búsqueda:

```bash
python luna.py "qué quieres investigar"
```

Luna separa dos clases de consulta. Para preguntas generales usa DuckDuckGo,
Bing RSS y Wikipedia; para información reciente añade Google News y GDELT.
Así una pregunta sobre reparar una bicicleta no termina respondida con titulares
sin relación. También activa Tavily o Brave automáticamente si sus claves ya
existen en `.env`, sin exigirlas para funcionar.

El informe queda en `resultados/ultima_busqueda.json` e incluye la cobertura de
fuentes. Una cobertura alta significa que aparecieron varios orígenes; no
garantiza por sí sola que todos digan la verdad.

## Memoria privada opcional

Puedes crear en Termux un archivo llamado `memoria_privada.json`:

```json
{
  "nombre_preferido": "Alfons",
  "objetivos": ["mejorar Luna"],
  "preferencias": ["respuestas claras y directas"]
}
```

El archivo se excluye de Git y se conserva durante el traspaso a Oracle. Para
incluirlo en solicitudes a tus proveedores de IA, activa
`LUNA_SHARE_PRIVATE_MEMORY=1` en la configuración privada. El historial de
conversación es independiente y Luna usa fragmentos recientes y relevantes
como contexto para el modelo. Guarda contraseñas y tokens fuera de la memoria.

## Límite real de esta versión

Este núcleo transmite reglas y método de trabajo, no copia el modelo interno de
ChatGPT ni sus pesos. Las respuestas de Telegram se generan mediante las APIs
que Alfons tenga configuradas en su `.env` privado.

## Telegram en Termux

El puente `telegram_luna.py`:

- conecta el bot de Telegram con Luna;
- usa Groq, Gemini, Cerebras, OpenRouter, DeepSeek y OpenAI en modo automático;
- cambia al siguiente proveedor cuando uno falla;
- guarda la conversación únicamente en `memoria_telegram.json` dentro del móvil;
- vincula el bot al primer chat privado que le escriba y rechaza otros usuarios;
- puede buscar en Internet con `/busca tema` (`/buscar` sigue siendo alias) o
  cuando detecta una consulta actual;
- analiza fotos con Gemini, OpenRouter u OpenAI;
- transcribe notas de voz con Groq Whisper;
- lee PDF, DOCX, TXT, MD, CSV y JSON sin guardar el adjunto recibido.

Ejemplo de búsqueda real desde Telegram:

```text
/busca precio actual de Bitcoin
```

En búsquedas generales Luna muestra los resultados encontrados y sus enlaces.
En vuelos exige origen, destino y fecha exactos. Con `SERPAPI_API_KEY` consulta
Google Flights y solo muestra horario y precio si la respuesta estructurada los
contiene. Si falta la fecha, la clave o un dato verificable, lo dice claramente;
no entrega enlaces genéricos como si fueran un vuelo concreto.

Ejemplo de vuelo verificable:

```text
/busca primer vuelo de Albania a Milano Malpensa mañana
```

El orden inicial prioriza Groq GPT-OSS 120B, Gemini, Cerebras GPT-OSS 120B y el
router gratuito de OpenRouter. Si todos fallan, puede usar DeepSeek u OpenAI;
esas dos APIs podrían consumir saldo según la cuenta. Se puede cambiar el orden
con `LUNA_PROVIDERS` dentro del `.env`.

Comprobar autenticación sin generar texto ni gastar búsquedas:

```bash
python telegram_luna.py --check
```

La salida distingue una clave configurada de una respuesta completa. Para una
prueba externa explícita que genera una respuesta mínima por IA y una búsqueda
por Tavily/Brave (consume cuota), usa:

```bash
python telegram_luna.py --check-real
```

Iniciar el bot:

```bash
python telegram_luna.py
```

Durante la primera prueba puedes detenerlo con `CTRL+C`. Nunca publiques `.env`,
`.telegram_owner`, `memoria_privada.json` ni `memoria_telegram.json`.

## Mantener Luna activa

El instalador incluido usa `termux-services` para ejecutar Luna en segundo plano
y reiniciarla si el proceso falla:

```bash
bash instalar_servicio_termux.sh
```

Comprobar el servicio y ver su registro:

```bash
sv status luna-telegram
tail -f "$PREFIX/var/log/sv/luna-telegram/current"
```

En Telegram, `/vigilar` comprueba las APIs sin generar texto. Las alertas
automáticas están desactivadas salvo que se configuren expresamente. El
intervalo predeterminado es de 10 minutos; se puede cambiar en `.env`, por
ejemplo con `LUNA_HEALTH_INTERVAL=300`.

Para arrancar después de reiniciar Android instala
[Termux:Boot](https://github.com/termux/termux-boot), ábrelo una vez y deja
Termux con batería **Sin restricciones**. Cerrar una ventana de Termux no detiene
el servicio, pero Android sí puede impedir todo reinicio después de pulsar
**Forzar detención**; ninguna aplicación local puede avisar mientras está
forzosamente detenida.

El comando `/diagnostico` autentica sin gastar búsquedas y muestra la última
búsqueda real registrada. `/nube` hace una conexión SSH real y comprueba el
estado que devuelve systemd. Desde Termux se puede consultar el mismo estado
con `python luna_control.py nube` o con el instalador en modo de solo lectura.

### Recuperación y traspaso a Oracle

```bash
bash desplegar_luna_oracle.sh --solo-comprobar --host IP_ORACLE --key RUTA_CLAVE
```

La clave del servidor debe estar verificada en `known_hosts`. Si SSH funciona
y el servicio está inactivo, el instalador puede trasladar el bot supervisado
desde Termux a esa máquina. Usa la rama `luna-auditoria-20261209` por defecto.
Acepta el `.env` existente en Oracle. Si el servidor carece de él, la opción
`--copiar-claves` lo transfiere por SSH con permisos privados.

El traspaso exige que ambos entornos tengan el mismo token. Conserva el
propietario, el historial, el cursor de Telegram y la memoria privada en Termux
y los copia a Oracle. Si Oracle tiene un archivo distinto, el traspaso se
interrumpe y conserva ambas versiones. Termux queda pausado durante el
traspaso y después del primer `getUpdates` exitoso en Oracle. Si el reinicio
falla, se intenta detener Oracle antes de reactivar Termux. Si no se puede
confirmar la detención, Termux permanece pausado.

Para volver a Termux después de usar Oracle, detén y deshabilita primero
`luna-telegram.service` en Oracle y reconcilia el historial y el cursor
generados allí. Después puedes retirar `~/luna/.luna_en_oracle` y el archivo
`down` del servicio Termux y arrancar la copia local con `sv up luna-telegram`.

El workflow manual **Luna Oracle Check** consulta la región configurada y sus
compartimentos accesibles mediante operaciones de inventario. Informa de los
estados de instancias, volúmenes y copias. Un inventario parcial queda marcado
como fallo. El workflow no crea ni recupera instancias.

Comandos nuevos:

```text
/automejora   último mantenimiento realmente ejecutado
/reparar      revisión y reparación inmediata
/actualizar   busca, prueba e instala solo una versión superior
/rendimiento  orden aprendido de proveedores
/lenguajes    estado real del motor políglota
/nube         SSH y servicio real en Oracle
```

Android sigue teniendo un límite físico: si se pulsa **Forzar detención** sobre
Termux, Android mata tanto Luna como su centinela. Ambos vuelven a arrancar al
abrir Termux o mediante Termux:Boot si el sistema permite el inicio.

## GitHub Actions

En GitHub abre **Actions → Luna - búsqueda y núcleo → Run workflow**. La
ejecución debe pasar primero las pruebas y después mostrar `✅ INTERNET OK`.

## Seguridad

Nunca pongas API keys, contraseñas, tokens ni memoria privada dentro del código
del repositorio público. Cuando Luna necesite una API, usa GitHub Secrets o una
variable local de Termux.
