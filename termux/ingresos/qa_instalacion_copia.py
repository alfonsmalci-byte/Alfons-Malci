import os,sys,sqlite3,hashlib,subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path.home()/"luna"
sys.path.insert(0,str(ROOT))
import luna_actualizador_motor as motor
import luna_canal_entrega as channel
packet=Path(sys.argv[1]).read_text()
assert channel.version_local(ROOT)=="8.0.43"
for name,data in {".env":b"SYNTHETIC=fixture-not-real\n","memoria_telegram.json":b'{"42":[{"role":"user","content":"synthetic"}]}',"modelo.gguf":b"synthetic model fixture"}.items():
 (ROOT/name).write_bytes(data)
db=Path.home()/".luna-ingresos"/"mercado.sqlite3"
db.parent.mkdir()
with sqlite3.connect(db) as c:
 c.execute("CREATE TABLE results(id INTEGER PRIMARY KEY, track TEXT NOT NULL, received INTEGER NOT NULL, cost INTEGER NOT NULL, minutes INTEGER NOT NULL, note TEXT, created INTEGER NOT NULL)")
 c.execute("INSERT INTO results VALUES(1,'web',1000,0,60,'synthetic',1)")
paths=[ROOT/".env",ROOT/"memoria_telegram.json",ROOT/"modelo.gguf",db]
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
state={"luna-telegram":"run","luna-automejora":"run"}
calls=[]
def sv(action,name):
 calls.append((action,name))
 if action=="up":state[name]="run"
 if action=="down":state[name]="down"
 return subprocess.CompletedProcess([],0,state[name]+": "+name,"")
with patch.object(motor.shutil,"which",wraps=motor.shutil.which) as which,patch.object(motor,"servicio",sv),patch.object(motor.time,"sleep",lambda n:None):
 original=which._mock_wraps
 which.side_effect=lambda n,*a,**k: "/synthetic/sv" if n=="sv" else original(n,*a,**k)
 motor.aplicar(ROOT,packet,"8.0.44")
assert channel.version_local(ROOT)=="8.0.44"
assert not (ROOT/".luna_transaccion_actualizacion.json").exists()
assert before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
assert state=={"luna-telegram":"run","luna-automejora":"run"}
assert (ROOT/"luna_ingresos_integracion.py").is_file()
import luna_ingresos
c=luna_ingresos.db_open(db)
assert c.execute("SELECT received FROM results WHERE id=1").fetchone()==(1000,)
c.close()
print("QA_INSTALL_INGRESOS_PASS: .43 -> .44; .env, memoria, modelo y base ingresos sintéticos intactos; migración preserva resultado; servicios simulados.")
