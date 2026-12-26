#!/usr/bin/env python3
"""Offline baseline proof against the exact 8.0.42 extract. Not a production configuration."""
import os
import hashlib
import sys
import tempfile
from pathlib import Path

if __name__ != "__main__" or len(sys.argv) != 2:
    raise SystemExit("Pass the directory of the verified 8.0.42 Python source extract.")
source = Path(sys.argv[1]).resolve(strict=True)
pins = {"telegram_luna.py": "f06b8250345da36b88aa23ff44d191a34e6eec142617cf74f09c05a042b73e8d",
        "luna_autoconfiguracion.py": "5c0c93d544e9704357720794e4801985ed973a2c11c8ef5b77bb123861b35024"}
for name, expected in pins.items():
    if hashlib.sha256((source / name).read_bytes()).hexdigest() != expected:
        raise SystemExit("Unexpected audited source: " + name)
sys.path.insert(0, str(source))
scratch = tempfile.TemporaryDirectory(prefix="luna-t842-private-qa-")
os.environ["HOME"] = scratch.name
from unittest.mock import Mock, patch
import socket
import telegram_luna as t
import luna_autoconfiguracion as auto
class RendimientoFalso:
    def ordenar(self, nombres): return list(nombres)
    def registrar(self, *args, **kwargs): pass

class SinRed(socket.socket):
    def connect(self,*args,**kwargs): raise AssertionError("no live sockets")
    def connect_ex(self,*args,**kwargs): raise AssertionError("no live sockets")

marca="FICTICIO_A_NO_COMPARTIR"
mensajes=[{"role":"system","content":"Prueba sintética."},
          {"role":"user","content":marca},{"role":"assistant","content":"Entendido"},
          {"role":"user","content":"Resume."}]
calls=[]
def transporte(url,**kw):
    if kw.get("metodo")!="POST": raise AssertionError("Se esperaba un modelo fijado")
    provider=next(n for n in ("openrouter","groq") if url.startswith(t.PROVEEDORES[n].base_url))
    calls.append((provider,kw["cuerpo"]))
    if provider=="openrouter":
        raise t.HttpJsonError(429,"synthetic rate limit")
    return {"choices":[{"finish_reason":"stop","message":{"content":"Resultado ficticio"}}]}

def motor(solicitante):
    decision=Mock()
    decision.ordenar.side_effect=lambda _t, candidates, _p: candidates
    return t.MotorIA({"LUNA_PROVIDERS":"openrouter,groq","OPENROUTER_API_KEY":"fake","GROQ_API_KEY":"fake",
        "OPENROUTER_MODEL":"openrouter/free","GROQ_MODEL":"fixture/known-name","LUNA_AUTOCONTINUAR":"0"},
        solicitante=solicitante,rendimiento=RendimientoFalso(),decisiones=decision)

with scratch, patch.object(socket,"socket",SinRed), patch.object(socket,"getaddrinfo",side_effect=AssertionError("no live DNS")):
    m=motor(transporte)
    with patch.object(t.cerebro,"modo",return_value="local"),patch.object(t.cerebro,"responder_protegido",side_effect=t.cerebro.CerebroError("fixture")):
        try: m.responder(mensajes)
        except t.LunaError as e: assert "No se consultó la nube" in str(e)
        else: raise AssertionError("local failure should not produce a cloud answer")
    assert not calls
    print("luna_842_local_failure_did_not_send=PASS")
    with patch.object(t.cerebro,"modo",return_value="nube"):
        assert m.responder(mensajes)[1]=="groq"
    assert [n for n,_ in calls]==["openrouter","groq"]
    assert all(f[1]["messages"][1]["content"]==marca for f in calls)
    assert calls[0][1]["provider"]=={"max_price":{"prompt":0,"completion":0}}
    assert "provider" not in calls[1][1]
    print("luna_842_chat_free_429_falls_back_to_unverified_tariff_with_same_synthetic_history=REPRODUCED")
    calls.clear()
    with tempfile.TemporaryDirectory() as work, patch.object(auto,"ruta_estado",return_value=Path(work)/"state.json"),patch.object(t.cerebro,"modo",return_value="nube"):
        m._catalogos_confirmados["openrouter"]=(0,["openrouter/free"])
        for _ in range(2): auto.sonda_periodica(m,{"openrouter":(True,"fake")})
        assert "fallo" in (Path(work)/"state.json").read_text()
    assert len(calls)==1 and calls[0][0]=="openrouter"
    assert calls[0][1]["messages"]==[{"role":"user","content":"Responde únicamente con el número 7."}]
    assert marca not in repr(calls)
    print("luna_842_synthetic_probe_429_no_fallback_or_history=PASS")
