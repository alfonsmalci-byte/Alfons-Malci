#!/usr/bin/env python3
"""Prueba de JavaScript del candidato 8.0.44 en Termux, sin instalar Luna.
No se ejecuta JavaScript de terceros: usa un documento sintético en Chromium aislado.
"""
import hashlib
from pathlib import Path
import platform
import shutil
import subprocess
import os
import sys
import tempfile

JS_SHA = "05e4ca682ba4a0fa54c8d756b34620c6270562b488172438bab69d3c5ab7c436"
JS_SOURCE = "\"\"\"Renderizado real de un documento público con Chromium, sin red del navegador.\n\nEl lector HTTP de Luna obtiene el HTML. Chromium recibe sólo una copia pública\nen una URL data:. La red está en un namespace nuevo, no hay perfil del usuario,\ncookies previas, claves, descargas o navegación autenticada. No hay fallback\n--no-sandbox ni instalación automática de software. No resuelve SPA externas.\n\"\"\"\nfrom __future__ import annotations\nimport base64\nimport fcntl\nimport json\nimport os\nfrom pathlib import Path\nimport select\nimport shutil\nimport signal\nimport subprocess\nimport sys\nimport tempfile\nimport time\n\nfrom luna_recursos import memoria_kb\nfrom luna_herramientas_v10 import proteger_secretos\n\nMAX_HTML = 60_000\nMAX_SALIDA = 12_000\nMAX_RESPUESTA = 1_000_000\nSEGUNDOS = 25\nRAM_MB = 1024\n\n\nclass NavigatorJSError(ValueError):\n    pass\n\n\ndef _motor():\n    for name in (\"google-chrome-stable\", \"google-chrome\", \"chromium\", \"chromium-browser\"):\n        path = shutil.which(name)\n        if path:\n            return path\n    return None\n\n\ndef _entorno(home):\n    # No hereda .env, cookies, tokens, proxies ni HOME real.\n    result = {k: os.environ[k] for k in (\"PATH\", \"LANG\", \"LC_ALL\") if k in os.environ}\n    result.update(HOME=str(home), TMPDIR=str(home), XDG_CONFIG_HOME=str(home),\n                  XDG_CACHE_HOME=str(home), PYTHONDONTWRITEBYTECODE=\"1\")\n    return result\n\n\ndef _terminar(p):\n    # No usar el nombre del proceso ni matar Chromium de otro usuario.\n    try:\n        os.killpg(p.pid, signal.SIGKILL)\n    except ProcessLookupError:\n        pass\n    p.wait(timeout=3)\n\n\ndef renderizar_documento(html, clic=None):\n    \"\"\"Renderiza JS inline y un clic explícito opcional; sin acceso a red.\"\"\"\n    if not isinstance(html, str) or not html or len(html.encode(\"utf-8\")) > MAX_HTML:\n        raise NavigatorJSError(\"El documento supera 60 KB o está vacío.\")\n    if clic is not None and (not isinstance(clic, str) or not 1 <= len(clic.strip()) <= 80 or any(ord(c) < 32 for c in clic)):\n        raise NavigatorJSError(\"Indica el texto exacto del botón, hasta 80 caracteres.\")\n    clic = clic.strip() if clic else None\n    libre = memoria_kb().get(\"MemAvailable\")\n    if libre is None or libre < RAM_MB * 1024:\n        raise NavigatorJSError(\"JavaScript aplazado: se requieren 1024 MB de RAM disponible comprobada.\")\n    chrome, unshare = _motor(), shutil.which(\"unshare\")\n    if not chrome or not unshare:\n        raise NavigatorJSError(\"Chromium aislado no está disponible; no ejecuté JavaScript.\")\n    try:\n        namespace = os.readlink(\"/proc/self/ns/net\")\n    except OSError:\n        raise NavigatorJSError(\"No se pudo comprobar el aislamiento de red.\") from None\n    with tempfile.TemporaryDirectory(prefix=\"luna-js-\") as home:\n        cmd = [unshare, \"--user\", \"--map-current-user\", \"--net\", \"--\",\n               sys.executable, str(Path(__file__).resolve()), \"--worker\", namespace, chrome, home]\n        with tempfile.TemporaryFile(dir=home) as salida, tempfile.TemporaryFile(dir=home) as errores:\n            try:\n                p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=salida,\n                                     stderr=errores, env=_entorno(home), cwd=home, start_new_session=True)\n                try:\n                    p.communicate(json.dumps({\"html\": html, \"clic\": clic}).encode(), timeout=SEGUNDOS)\n                except subprocess.TimeoutExpired:\n                    _terminar(p)\n                    raise NavigatorJSError(\"JavaScript interrumpido por el límite de tiempo.\") from None\n                # El grupo lo creó Luna para esta sola petición. Limpiar\n                # posibles descendientes, incluso si el worker ya salió.\n                try:\n                    os.killpg(p.pid, signal.SIGKILL)\n                except ProcessLookupError:\n                    pass\n                if p.returncode != 0:\n                    raise NavigatorJSError(\"Motor o aislamiento no disponible; no se ejecutó una lectura JavaScript verificable.\")\n                salida.seek(0)\n                data = salida.read(MAX_RESPUESTA+1)\n                if len(data) > MAX_RESPUESTA:\n                    raise NavigatorJSError(\"Respuesta JavaScript demasiado grande.\")\n                result = json.loads(data)\n            except (OSError, UnicodeError, json.JSONDecodeError, subprocess.SubprocessError):\n                raise NavigatorJSError(\"No se pudo completar el navegador JavaScript aislado.\") from None\n        if not isinstance(result, dict) or result.get(\"error\"):\n            raise NavigatorJSError(\"El navegador aislado no confirmó una lectura.\")\n        return result\n\n\ndef _comprobar_red(namespace):\n    # Linux: fallar cerrado si el namespace no cambió o existe otra interfaz.\n    if os.readlink(\"/proc/self/ns/net\") == namespace:\n        raise NavigatorJSError(\"No hay namespace de red nuevo.\")\n    # /proc/net/dev refleja el namespace actual. No configurar rutas ni loopback.\n    nombres = [line.split(\":\")[0].strip() for line in Path(\"/proc/net/dev\").read_text().splitlines()[2:] if \":\" in line]\n    if nombres != [\"lo\"]:\n        raise NavigatorJSError(\"El namespace no está aislado.\")\n    # Algunos kernels presentan una tabla vacía o rutas de loopback.\n    # No confundir líneas vacías con rutas ni aceptar otra interfaz/default.\n    rutas=[line.split() for line in Path(\"/proc/net/route\").read_text().splitlines() if line.strip()]\n    if rutas and rutas[0][0]!=\"Iface\":\n        raise NavigatorJSError(\"Tabla de rutas no reconocida.\")\n    if any(len(r)<2 or r[0]!=\"lo\" or r[1]==\"00000000\" for r in rutas[1:]):\n        raise NavigatorJSError(\"Ruta de red inesperada.\")\n\n\nclass _CDP:\n    \"\"\"Canal privado por tubería: no abre puertos de depuración.\"\"\"\n    def __init__(self, chrome, home):\n        # Este código se ejecuta en un worker dedicado, no en Telegram.\n        pares = [*os.pipe(), *os.pipe()]\n        altos = [fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 10) for fd in pares]\n        for fd in pares:\n            os.close(fd)\n        rcmd, wcmd, rresp, wresp = altos\n        os.dup2(rcmd, 3)\n        os.dup2(wresp, 4)\n        args = [chrome, \"--headless\", \"--remote-debugging-pipe\",\n                \"--user-data-dir=\"+str(Path(home)/\"profile\"),\n                \"--disable-background-networking\", \"--disable-sync\",\n                \"--disable-extensions\", \"--disable-component-update\",\n                \"--no-first-run\", \"--no-default-browser-check\",\n                \"--disable-gpu\", \"--mute-audio\", \"--disable-breakpad\", \"--disable-crash-reporter\", \"about:blank\"]\n        try:\n            self.proc = subprocess.Popen(args, stdin=subprocess.DEVNULL,\n                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,\n                                         pass_fds=(3,4), env=_entorno(home), cwd=home)\n        except BaseException:\n            os.close(wcmd); os.close(rresp)\n            raise\n        finally:\n            for fd in (3,4,rcmd,wresp):\n                os.close(fd)\n        self.w, self.r = wcmd, rresp\n        self.buf = bytearray()\n        self.numero = 0\n        self.fin = time.monotonic()+18\n        self.session = None\n\n    def close(self):\n        # Cierre ordenado para que Chromium vacíe y deje de escribir el perfil.\n        # Browser.close puede cerrar la tubería antes de devolver un resultado.\n        if self.proc.poll() is None:\n            self.fin=time.monotonic()+2\n            try:\n                self.call(\"Browser.close\")\n            except (NavigatorJSError,OSError,ValueError):\n                pass\n        for fd in (self.w,self.r):\n            os.close(fd)\n        try:\n            self.proc.wait(timeout=3)\n        except subprocess.TimeoutExpired:\n            self.proc.terminate()\n            try:\n                self.proc.wait(timeout=2)\n            except subprocess.TimeoutExpired:\n                self.proc.kill();self.proc.wait(timeout=2)\n\n    def call(self, method, params=None, session=False):\n        self.numero += 1\n        msg = {\"id\": self.numero, \"method\": method, \"params\": params or {}}\n        if session:\n            msg[\"sessionId\"] = self.session\n        body = json.dumps(msg).encode()+b\"\\0\"\n        while body:\n            left=self.fin-time.monotonic()\n            if left <= 0 or not select.select([], [self.w], [], left)[1]:\n                raise NavigatorJSError(\"El navegador agotó su tiempo.\")\n            body=body[os.write(self.w,body[:4096]):]\n        while True:\n            while b\"\\0\" in self.buf:\n                raw, _, resto = self.buf.partition(b\"\\0\")\n                self.buf = bytearray(resto)\n                event=json.loads(raw)\n                if event.get(\"id\") != self.numero:\n                    continue\n                if event.get(\"error\"):\n                    raise NavigatorJSError(\"El navegador rechazó la operación.\")\n                return event[\"result\"]\n            left=self.fin-time.monotonic()\n            if left <= 0 or not select.select([self.r], [], [], left)[0]:\n                raise NavigatorJSError(\"El navegador agotó su tiempo.\")\n            nuevo=os.read(self.r,16384)\n            if not nuevo:\n                raise NavigatorJSError(\"El navegador se cerró sin resultado.\")\n            self.buf.extend(nuevo)\n            if len(self.buf)>MAX_RESPUESTA:\n                raise NavigatorJSError(\"Respuesta del navegador demasiado grande.\")\n\n    def evaluar(self, expresion):\n        res=self.call(\"Runtime.evaluate\",{\"expression\":expresion,\"returnByValue\":True},True)\n        if res.get(\"exceptionDetails\"):\n            raise NavigatorJSError(\"No se pudo leer el DOM.\")\n        return res[\"result\"].get(\"value\")\n\n\ndef _worker(html, clic, namespace, chrome, home):\n    _comprobar_red(namespace)\n    if os.getuid()==0:\n        raise NavigatorJSError(\"No ejecutar Chromium como root.\")\n    cdp=_CDP(chrome,home)\n    try:\n        # Se comprueba que es un navegador real y que no se deshabilitó su sandbox.\n        version=cdp.call(\"Browser.getVersion\").get(\"product\",\"\")\n        if not version or \"Chrome\" not in version and \"Chromium\" not in version:\n            raise NavigatorJSError(\"Motor no identificado.\")\n        target=cdp.call(\"Target.createTarget\",{\"url\":\"about:blank\"})[\"targetId\"]\n        cdp.session=cdp.call(\"Target.attachToTarget\",{\"targetId\":target,\"flatten\":True})[\"sessionId\"]\n        cdp.call(\"Page.enable\",session=True)\n        cdp.call(\"Network.enable\",session=True)\n        # Defensa adicional: todas las transacciones fuera de data: se bloquean.\n        cdp.call(\"Network.setBlockedURLs\",{\"urls\":[\"http://*\",\"https://*\",\"file://*\",\"ws://*\",\"wss://*\",\"ftp://*\"]},True)\n        # Documento de origen opaco: no usa file:// ni un origen autenticado.\n        url=\"data:text/html;base64,\"+base64.b64encode(html.encode()).decode()\n        cdp.call(\"Page.navigate\",{\"url\":url},True)\n        for _ in range(25):\n            try:\n                if cdp.evaluar(\"document.readyState === 'complete' && location.protocol === 'data:'\"):\n                    break\n            except NavigatorJSError:\n                pass\n            time.sleep(.15)\n        else:\n            raise NavigatorJSError(\"El documento no terminó de cargar.\")\n        time.sleep(.5)\n        estado=\"no solicitado\"\n        if clic:\n            # Sólo botones visibles únicos, nunca formularios ni enlaces.\n            label=json.dumps(clic,ensure_ascii=True)\n            expression=\"\"\"(() => {\n              const matches = [...document.querySelectorAll('button')].filter(b =>\n                b.innerText.trim() === LABEL && b.getClientRects().length &&\n                getComputedStyle(b).visibility === 'visible' && !b.disabled && !b.form);\n              if(matches.length !== 1) return 'no realizado: botón ausente o ambiguo';\n              matches[0].click(); return 'clic local ejecutado';\n            })()\"\"\".replace(\"LABEL\",label)\n            estado=cdp.evaluar(expression)\n            time.sleep(.5)\n        result=cdp.evaluar(\"\"\"(() => ({titulo:document.title.slice(0,200),\n            texto:(document.body?.innerText || '').slice(0,12000),\n            botones:[...document.querySelectorAll('button')].filter(b=>b.getClientRects().length && !b.disabled && !b.form).slice(0,20).map(b=>b.innerText.trim().slice(0,80)),\n            origen:location.protocol}))()\"\"\")\n        if not isinstance(result,dict) or result.get(\"origen\")!=\"data:\":\n            raise NavigatorJSError(\"El documento cambió de origen; lectura rechazada.\")\n        result.update(motor=version, clic=estado, javascript_ejecutado=True, red_navegador=False)\n        return result\n    finally:\n        cdp.close()\n\n\ndef abrir_js(url, clic=None):\n    # Descarga inicial con el lector original que valida DNS e IP y TLS;\n    # no se envía la conversación ni se pasan credenciales al navegador.\n    from luna_navegacion import descargar_publico\n    final, html=descargar_publico(url)\n    r=renderizar_documento(html,clic)\n    texto=proteger_secretos(str(r[\"texto\"]))[:MAX_SALIDA]\n    botones=[proteger_secretos(str(b))[:80] for b in r.get(\"botones\",[]) if b]\n    return (\"Navegación JavaScript aislada (documento público descargado; sin red del navegador).\\n\"\n            + final + \"\\nMotor: \"+str(r[\"motor\"])+\"\\nInteracción: \"+str(r[\"clic\"])\n            + \"\\n\\n\"+texto+(\"\\n\\nBotones visibles: \"+\", \".join(botones) if botones else \"\")\n            +\"\\nNo se han enviado formularios, iniciado sesión ni ejecutado acciones en el sitio.\")\n\n\nif __name__==\"__main__\":\n    if len(sys.argv)==5 and sys.argv[1]==\"--worker\":\n        try:\n            args=json.loads(sys.stdin.buffer.read(400000))\n            print(json.dumps(_worker(args[\"html\"], args.get(\"clic\"), *sys.argv[2:]), ensure_ascii=False))\n        except (NavigatorJSError, OSError, ValueError, KeyError, subprocess.SubprocessError):\n            raise SystemExit(2)\n"
DEPS = {
    "luna_recursos.py": "f20425977b247c98640a545cc8cd313df1679dbbbe05ff6c503ced3301792fe9",
    "luna_herramientas_v10.py": "2221ae27c8692646b093d0e37084c0b9e2f5d903b5fdd2d441c5673bd9753c3c",
}
HTML = """<!doctype html><meta charset="utf-8"><title>Prueba Luna JavaScript</title>
<div id="estado">sin ejecutar</div><div id="red">pendiente</div>
<button type="button" id="ver">Ver detalles</button>
<form><button>Enviar</button></form>
<script>
document.getElementById('estado').textContent='JS ejecutado: '+(6*7);
document.getElementById('ver').addEventListener('click',()=>document.getElementById('estado').textContent='Clic confirmado: '+(6*7));
fetch('http://127.0.0.1:8000/luna-qa').then(()=>document.getElementById('red').textContent='red abierta').catch(()=>document.getElementById('red').textContent='red bloqueada');
</script>"""

def sha(data):
    return hashlib.sha256(data).hexdigest()

def probar(root):
    print("PRUEBA REAL DE JAVASCRIPT — solo diagnóstico, sin instalación.", flush=True)
    print("Python:", platform.python_version(), "| Arquitectura:", platform.machine(), flush=True)
    if root.is_symlink() or not root.is_dir():
        raise RuntimeError("No encontré ~/luna; no se crea otra instalación.")
    if sha(JS_SOURCE.encode("utf-8")) != JS_SHA:
        raise RuntimeError("Huella del navegador incorrecta.")
    with tempfile.TemporaryDirectory(prefix="luna-qa-javascript-") as tmp:
        stage = Path(tmp)
        for nombre, esperada in DEPS.items():
            p = root / nombre
            if p.is_symlink() or not p.is_file():
                raise RuntimeError("Falta el módulo esperado: "+nombre)
            raw = p.read_bytes()
            if sha(raw) != esperada:
                raise RuntimeError("Revisión distinta del módulo: "+nombre)
            (stage / nombre).write_bytes(raw)
        (stage / "luna_navigator_js.py").write_text(JS_SOURCE, encoding="utf-8")
        sys.path.insert(0, str(stage))
        try:
            import luna_navigator_js as nav
            if Path(nav.__file__).resolve().parent != stage.resolve():
                raise RuntimeError("No se cargó el candidato temporal.")
            libre = nav.memoria_kb().get("MemAvailable")
            chrome = nav._motor()
            ns = shutil.which("unshare")
            print("RAM disponible:", str(libre//1024)+" MB" if libre is not None else "no medible", flush=True)
            print("Chromium:", "encontrado" if chrome else "NO INSTALADO O NO DISPONIBLE", flush=True)
            print("Aislamiento unshare:", "comando presente (aún no verificado)" if ns else "NO DISPONIBLE", flush=True)
            aislamiento_ok = False
            if ns:
                try:
                    original = os.readlink("/proc/self/ns/net")
                    check = subprocess.run(
                        [ns, "--user", "--map-current-user", "--net", "--", sys.executable, "-I", "-c",
                         "import os; print(os.readlink('/proc/self/ns/net'))"],
                        capture_output=True, text=True, timeout=5,
                        env=nav._entorno(stage), cwd=stage)
                    aislamiento_ok = check.returncode == 0 and check.stdout.strip().startswith("net:[") and check.stdout.strip() != original
                    if aislamiento_ok:
                        print("Namespace de red nuevo: comprobado.", flush=True)
                    else:
                        print("No se pudo crear el namespace:", (check.stderr.strip() or "sin aislamiento verificable")[:240], flush=True)
                except (OSError, subprocess.SubprocessError) as exc:
                    print("No se pudo crear el namespace:", str(exc)[:240], flush=True)
            if not chrome or not aislamiento_ok:
                print("RESULTADO: JS PENDIENTE — falta un navegador o el aislamiento. No se simula la lectura.", flush=True)
                return 2
            print("Ejecutando el motor exacto con documento sintético y clic seguro...", flush=True)
            real = nav.renderizar_documento(HTML, "Ver detalles")
            if not (real.get("javascript_ejecutado") is True
                    and real.get("red_navegador") is False
                    and real.get("clic") == "clic local ejecutado"
                    and "Clic confirmado: 42" in real.get("texto","")
                    and "red bloqueada" in real.get("texto","")
                    and "Enviar" not in real.get("botones",[])):
                raise RuntimeError("El resultado no demuestra JavaScript, clic y red bloqueada.")
            print("OK: JavaScript ejecutado, cálculo 42 y clic local confirmado.", flush=True)
            print("OK: red del navegador bloqueada. Motor:", real["motor"], flush=True)
            neg = nav.renderizar_documento(HTML, "Enviar")
            if not (neg.get("javascript_ejecutado") is True
                    and neg.get("red_navegador") is False
                    and neg.get("clic","").startswith("no realizado")
                    and "JS ejecutado: 42" in neg.get("texto","")
                    and "red bloqueada" in neg.get("texto","")):
                raise RuntimeError("No se demostró el bloqueo del formulario.")
            print("OK: formulario bloqueado.", flush=True)
            print("RESULTADO: JS VERIFICADO EN ESTE DISPOSITIVO (documento local, sin red del navegador).", flush=True)
            return 0
        finally:
            sys.path.remove(str(stage))

if __name__ == "__main__":
    try:
        rc=probar(Path.home()/"luna")
    except (Exception, KeyboardInterrupt) as exc:
        print("RESULTADO: JS NO VERIFICADO —", str(exc) or type(exc).__name__, flush=True)
        rc=2
    print("Luna instalada y sus datos no se han modificado.", flush=True)
    raise SystemExit(rc)
