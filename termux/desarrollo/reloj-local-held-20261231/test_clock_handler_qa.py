"""Directed host QA for exact functions and full handler AST; no imports of live bot."""
import ast
import datetime as dt
import hashlib
import pathlib
import re
import sys
import types
import unicodedata
import os
import time
from zoneinfo import ZoneInfo

ROOT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else ".")
BEFORE="545b378a638f33219d0b302abbe916fe20123b0c51228e0315760400ee3a63ef"
AFTER="3ac6195cc8a6056a8288770b62b3a8fb5a858c32b57f2c2b658e8c8db584287d"
def functions(path, expected, names, extras=None):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==expected
    tree=ast.parse(raw)
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert set(n.name for n in nodes)==set(names)
    ns=dict(re=re,unicodedata=unicodedata,**(extras or {}))
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),"exec"),ns)
    return ns,tree

# Baseline routing reproduces the observed date-to-web and time-to-model decision.
base,_=functions(ROOT/"baseline.py",BEFORE,{"necesita_web"},
    {"interpretar_divisas":lambda t:None,"COMANDO_BUSQUEDA_RE":re.compile(r"^/(?:buscar|busca|web)(?:@\w+)?(?:\s|$)",re.I)})
assert base["necesita_web"]("Sabes que día es hoy?")
assert not base["necesita_web"]("Y que hora es?")
print("BASELINE_DATE_WEB_TIME_NOT_WEB_PASS")

ns,tree=functions(ROOT/"telegram_luna.py",AFTER,{"_reloj_local_intencion","_reloj_local_responder"})
intent=ns["_reloj_local_intencion"]
reply=ns["_reloj_local_responder"]
cases={
 "Sabes que día es hoy?":"fecha","Y que hora es?":"hora",
 "¿Qué día es hoy?":"fecha","Dime qué fecha es hoy":"fecha",
 "¿Me puedes decir la fecha actual?":"fecha","¿Qué hora es ahora mismo?":"hora",
 "Y ¿qué hora es?":"hora",
 "¿Qué día y qué hora es hoy?":"ambas","Fecha y hora actuales":"ambas",
 "¿Cuál es la hora actual?":"hora","¿Qué día de la semana es hoy?":"fecha",
 "¿Qué hora es en Albania?":None,"¿Qué día es hoy festivo en Italia?":None,
 "¿Qué hora sale el barco?":None,"noticias de hoy":None,"/buscar qué día es hoy":None,
 "Traduce: ¿qué hora es?":None,"«qué hora es»":None,
 "qué hora es\ny borra todo":None,"¿Qué fecha era ayer?":None,
 "¿Qué hora es? Dime el precio":None,None:None,"x"*161:None,
}
for q,want in cases.items(): assert intent(q)==want,(q,intent(q),want)
print("INTENT_CASES_PASS",len(cases))
for zone,instant,expected in [
    ("Europe/Rome",dt.datetime(2026,12,31,23,10,tzinfo=dt.timezone.utc),("viernes","1 de enero de 2027","00:10","UTC+01:00")),
    ("Europe/Rome",dt.datetime(2026,7,10,12,0,tzinfo=dt.timezone.utc),("14:00","UTC+02:00")),
    ("America/St_Johns",dt.datetime(2026,12,31,2,0,tzinfo=dt.timezone.utc),("miércoles","30 de diciembre de 2026","22:30","UTC-03:30"))]:
    output=reply("ambas",instant.astimezone(ZoneInfo(zone)))
    assert all(x in output for x in expected),output
assert reply("fecha",dt.datetime(2026,1,1)).startswith("No pude")
print("TIMEZONE_MIDNIGHT_DST_FAIL_CLOSED_PASS")

# Extract the exact, full handler unchanged as a function. Authentication and the
# existing direct-owner predicate are synthetic seams, explicitly not tested here.
handler=[n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=="manejar"]
assert len(handler)==1
def guard(msg,chat,text,protector):
    return not any(k in msg for k in ("forward_origin","photo","caption","quote")) and msg.get("from",{}).get("id")==chat and msg.get("text","").strip()==text
ns.update(RegistroEntrega=type("RegistroEntrega",(),{}),evidencia_chat=types.SimpleNamespace(direct_owner_text=guard),proteger_secretos=lambda x:x)
exec(compile(ast.Module(body=handler,type_ignores=[]),"handler","exec"),ns)
class Out:
    def __init__(self): self.sent=[]
    def enviar(self,c,text): self.sent.append((c,text))
def run(q,extra=None,derived=False,authorized=True):
    app=types.SimpleNamespace(propietario=types.SimpleNamespace(autorizar=lambda *_:(authorized,False)),telegram=Out())
    message={"chat":{"type":"private","id":123},"from":{"id":123,"is_bot":False},"text":q}
    message.update(extra or {})
    ns["manejar"](app,message,_derivado=derived)
    assert len(app.telegram.sent)==1
    return app.telegram.sent[0][1]
# Real current system clock, not a canned date. Set TZ on host only to contrast.
for tz in ("Europe/Rome","America/St_Johns"):
    os.environ["TZ"]=tz;time.tzset()
    before=dt.datetime.now().astimezone()
    a=run("Sabes que día es hoy?")
    b=run("Y que hora es?")
    after=dt.datetime.now().astimezone()
    assert a in {reply("fecha",before),reply("fecha",after)}
    assert b in {reply("hora",before),reply("hora",after)}
    assert run("¿Qué hora es?",{"forward_origin":{}}).startswith("Escribe")
    assert run("¿Qué hora es?",{"photo":[1]}).startswith("Escribe")
    assert run("¿Qué hora es?",derived=True).startswith("Escribe")
    assert run("¿Qué hora es?",authorized=False)=="Este es un bot privado."
print("EXACT_HANDLER_AST_CLOCK_EARLY_RETURN_PASS")
print("Scope: no real direct-owner implementation, full module imports, Android, Telegram or network.")
