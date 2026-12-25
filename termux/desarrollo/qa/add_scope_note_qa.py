"""QA: exact 1160 -> local explicit historical scope receipt, never live permission."""
import hashlib,json,subprocess
from pathlib import Path
root=Path(__file__).parent;new=root/"quietQA";old=root/"exact43"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def code(p):return {x.name:sha(x) for x in sorted(p.glob("*.py"))}
m=json.loads((root/"manual_1150_installed_maps.json").read_text())
m["new"].update({"luna_evidencia_chat.py":"839dad0236a5e089c8b8bc2b8bc3aa46ae2f79727c73f6986be2f9164b22e730","test_luna_scope_evidence_qa.py":"cf88fba6e8c7ead7711c24110dbc45486261128620c860c479f867c94694750e"})
assert code(new)==m["new"] and code(old)==m["old"]
for n,digest in (("scope-note-QA.patch","968a9d00ab9b3a31ec40340d94311c1e46e8ab5fa0f34a8d60ecf2d8fb65e629"),("scope-note-tests-QA.patch","dd0915fe178004185ad39f22a87582035a574bfec468ca5c8a9735833ab54c49")):
    p=root/n;assert sha(p)==digest
    with p.open("rb") as f:subprocess.run(["patch","-p1"],cwd=new,stdin=f,check=True)
target=new/"telegram_luna.py";assert sha(target)=="5cdcf646331f4df3794d7ff160c8306fcad2aa83a50a7e484101d2150d909593"
s=target.read_text()
a="        if anota_actor is not None:\n            if (not anota_actor or _derivado or tiene_adjunto or\n"
assert s.count(a)==1
s=s.replace(a,"        if anota_actor is not None:\n            anota_alcance=evidencia_chat.scope_note(texto_comando,proteger_secretos)\n            if (not (anota_actor or anota_alcance) or _derivado or tiene_adjunto or\n")
a='            respuesta="Anoté tu mensaje en el historial local para poder consultar quién realizó esa acción. Es tu relato, no una comprobación de que ocurrió."'
assert s.count(a)==1
s=s.replace(a,'''            respuesta=("Anoté tu texto como registro histórico de alcance. No cambia permisos vigentes ni ejecuta ninguna acción."
                       if anota_alcance else "Anoté tu mensaje en el historial local para poder consultar quién realizó esa acción. Es tu relato, no una comprobación de que ocurrió.")''')
target.write_text(s);candidate=code(new)
assert set(candidate)==set(m["new"])
assert {n for n in candidate if candidate[n]!=m["new"][n]}=={"luna_evidencia_chat.py","telegram_luna.py","test_luna_scope_evidence_qa.py"} and code(old)==m["old"]
print("SCOPE_NOTE_1163_MAP",json.dumps({n:candidate[n] for n in ("luna_evidencia_chat.py","telegram_luna.py","test_luna_scope_evidence_qa.py")},sort_keys=True),flush=True)
