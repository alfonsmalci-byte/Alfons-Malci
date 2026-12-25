"""Apply to one exact synthetic copy of the validated 1205 tree; no release or installer."""
import hashlib,json,sys
from pathlib import Path
lab=Path(sys.argv[1]).resolve(strict=True)
source=lab/"quietQA"
m=json.loads((lab/"manual_1205_installed_maps.json").read_text())
def code(p):
    return {x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in p.glob("*.py")}
assert len(m["new"])==196 and len(m["old"])==112
assert code(source)==m["new"] and code(lab/"exact43")==m["old"]
p=source/"telegram_luna.py"
old=p.read_text()
needle='        referencia=solicitud_referencia(query)\n'
assert old.count(needle)==1 and hashlib.sha256(p.read_bytes()).hexdigest()=="259c048eff46beb45b2d9228265530af3e4d93aed3291d2b26438ab8dac7e33c"
route='''        # Only an explicit direct-owner reference check, never external generation or memory.
        from luna_comprobar_referencia import intent as referencia_check_intent, comprobar as referencia_check
        if referencia_check_intent(query):
            from luna_evidencia_chat import direct_owner_text
            if (_derivado or not direct_owner_text(original_mensaje,chat_id,query.strip(),proteger_secretos)):
                self.telegram.enviar(chat_id,"No comprobé la referencia: necesito una petición directa de tu cuenta, sin secretos, reenvíos, citas ni adjuntos.")
                return
            self.telegram.enviar(chat_id,proteger_secretos(referencia_check(query)))
            return
'''
p.write_text(old.replace(needle,route+needle))
for filename,sha in (("luna_comprobar_referencia.py","d58ed61a015533836536366dc7e1dc34a44d13f4e22228a31633c56faa3de87b"),
                    ("test_luna_comprobar_referencia_qa.py","67b7c48259c61bc8ec8c161a3f1bc85dd5aae495f209d90fb57b7bc0d5a2e359")):
    data=(lab/filename).read_bytes()
    assert hashlib.sha256(data).hexdigest()==sha and not (source/filename).exists()
    (source/filename).write_bytes(data)
after=code(source)
assert set(after)-set(m["new"])=={"luna_comprobar_referencia.py","test_luna_comprobar_referencia_qa.py"}
assert {n for n in m["new"] if after[n]!=m["new"][n]}=={"telegram_luna.py"}
assert code(lab/"exact43")==m["old"]
print("LUNA_REFERENCE_TERMUX_EXACT_1205_BASE_DELTA_PASS",after["telegram_luna.py"],flush=True)
