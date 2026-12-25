"""Combine the two verified 1205 QA deltas, preserving their independent source proofs."""
import hashlib,json,subprocess,sys
from pathlib import Path
lab=Path(sys.argv[1]).resolve(strict=True)
source=lab/"quietQA"
m=json.loads((lab/"manual_1205_installed_maps.json").read_text())
def sha(data):
    return hashlib.sha256(data).hexdigest()
def code(p):
    return {x.name:sha(x.read_bytes()) for x in p.glob("*.py")}
assert len(m["new"])==196 and len(m["old"])==112
assert code(source)==m["new"] and code(lab/"exact43")==m["old"]
assets={
    "apply_comprobar_referencia_qa.py":"6bfc687f2e924b728fae96920386af349c5731abfbd57c5c6a13f9550a5be6df",
    "luna_comprobar_referencia.py":"d58ed61a015533836536366dc7e1dc34a44d13f4e22228a31633c56faa3de87b",
    "test_luna_comprobar_referencia_qa.py":"67b7c48259c61bc8ec8c161a3f1bc85dd5aae495f209d90fb57b7bc0d5a2e359",
    "sonda-cerrada-1205-QA.patch":"bf4dee3d161afd8ca3c6fbaa4ddaa54d9969788550c1ba153c373f53156d7d87",
}
assert all(sha((lab/k).read_bytes())==v for k,v in assets.items())
p=source/"telegram_luna.py"
baseline=p.read_bytes()
assert sha(baseline)=="259c048eff46beb45b2d9228265530af3e4d93aed3291d2b26438ab8dac7e33c"
subprocess.run([sys.executable,"-B","-I",str(lab/"apply_comprobar_referencia_qa.py"),str(lab)],check=True)
ref=p.read_bytes()
assert sha(ref)=="b16f415fc84b0e8726094bbd05381c31bae4cdeb6183c3d8bc38fe84d1b4d9c9"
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

r=route.encode()
needle=b'        referencia=solicitud_referencia(query)\n'
assert baseline.count(needle)==1 and ref==baseline.replace(needle,r+needle)
subprocess.run(["/usr/bin/patch","--batch","--forward","--fuzz=0","-p1","-i",str(lab/"sonda-cerrada-1205-QA.patch")],cwd=source,check=True)
combined=p.read_bytes()
assert combined.count(r+needle)==1
assert sha(combined.replace(r+needle,needle))=="1c0738c321f4de13ed8758e669a164e51d6264e5907cbaa843c64265ceba05ac"
after=code(source)
known={
    "luna_autoconfiguracion.py":"51c1eb78ee847a11456afba0a384091121d25621986cbd482d542cb6982737c0",
    "luna_auditoria_capacidades.py":"bc11872ccc3a7116190903446a9c4ff4993d71f5239010a9201ad237bef90798",
    "test_luna_autoconfiguracion_842.py":"ac27af419000851c387e24505451d39d9f7d619473cb785dc7f726d828074a58",
    "test_luna_sonda_cerrada_qa.py":"bcd117256f4bba0003cbbbafc7229396d1591bea290f6c38e54ddd627c2baa39",
    "luna_comprobar_referencia.py":assets["luna_comprobar_referencia.py"],
    "test_luna_comprobar_referencia_qa.py":assets["test_luna_comprobar_referencia_qa.py"],
}
added={"luna_comprobar_referencia.py","test_luna_comprobar_referencia_qa.py","test_luna_sonda_cerrada_qa.py"}
assert set(after)==set(m["new"])|added
assert {k for k in m["new"] if after[k]!=m["new"][k]}==set(known)-added|{"telegram_luna.py"}
assert all(after[k]==v for k,v in known.items())
assert code(lab/"exact43")==m["old"]
print("LUNA_COMBINED_EXACT_1205_DELTA_PASS",len(after),after["telegram_luna.py"],flush=True)
