"""Prueba de Chromium real en namespace Linux creado por el laboratorio."""
import json
import os
from pathlib import Path
import tempfile
import sys
import time
import subprocess
import signal
import luna_navigator_js as nav
from luna_navigator_js import _motor, _comprobar_red

html="""<!doctype html><meta charset="utf-8"><title>Fixture JavaScript</title>
<div id="estado">inicial</div><div id="red">pendiente</div>
<button type="button" id="ver">Ver detalles</button>
<form><button>Enviar</button></form>
<script>
document.getElementById('estado').textContent='JS ejecutado';
document.getElementById('ver').addEventListener('click',()=>document.getElementById('estado').textContent='Clic confirmado');
fetch('http://127.0.0.1:8000/privado').then(()=>document.getElementById('red').textContent='red abierta').catch(()=>document.getElementById('red').textContent='red bloqueada');
</script>"""
namespace=sys.argv[1]
_comprobar_red(namespace)
chrome=_motor()
assert chrome, "Chromium real no instalado en runner"
def ejecutar(click):
    with tempfile.TemporaryDirectory(prefix="luna-browser-fixture-") as home:
        cmd=[sys.executable,str(Path(nav.__file__).resolve()),"--worker",namespace,chrome,home]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=nav._entorno(home),cwd=home,start_new_session=True)
        try:
            out,err=p.communicate(json.dumps({"html":html,"clic":click}).encode(),timeout=25)
        finally:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.wait(timeout=3)
        assert p.returncode==0,("worker failure",p.returncode,err[:200])
        r=json.loads(out)
        assert r.get("javascript_ejecutado"),r
        print("REAL_WORKER_RESULT",r,flush=True)
        return r
r=ejecutar("Ver detalles")
assert r["javascript_ejecutado"] and r["red_navegador"] is False
assert r["clic"]=="clic local ejecutado",r
assert "Clic confirmado" in r["texto"] and "red bloqueada" in r["texto"],r
assert "Enviar" not in r["botones"],r
print("REAL_CHROMIUM_CLICK_OK",r["motor"],r["clic"],r["texto"].replace("\n"," | "),flush=True)
r=ejecutar("Enviar")
assert r["clic"].startswith("no realizado") and "JS ejecutado" in r["texto"],r
print("REAL_CHROMIUM_FORM_DENIED",r["clic"],flush=True)
