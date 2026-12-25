"""QA only: explicit reported-action note in the existing provenance history."""
import hashlib,json,subprocess
from pathlib import Path
root=Path(__file__).parent;new=root/"quietQA";old=root/"exact43"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def code(p):return {x.name:sha(x) for x in sorted(p.glob("*.py"))}
m=json.loads((root/"manual_1127_installed_maps.json").read_text())
m["new"].update({"luna_evidencia_chat.py":"04721dda14d230c094e6d0ef2943fe58a1a5938703039d5047bdf15bd1914025","telegram_luna.py":"d5f58fa7574a0f3dd4888fdf05f4b5f896ca0f363be8fc52583b0e541286c9ed","test_luna_actor_evidence_qa.py":"00fe51b05dc20807ada97e016ff4c46d7dea995cae8bdecbf3d83cc9a01a26ce"})
assert code(new)==m["new"] and code(old)==m["old"]
for n,digest in (("actor-teaching-QA.patch","6523c495c1c6308cac7c18600e5d9e7130c0f01d229b07da35be84202bc2fc13"),("actor-teaching-tests-QA.patch","6a7005ab94340f6859c77e8a1643d8feb38751c5fd87330425b34f8c1c6c5c25")):
    p=root/n;assert sha(p)==digest
    with p.open("rb") as f:subprocess.run(["patch","-p1"],cwd=new,stdin=f,check=True)
target=new/"telegram_luna.py";s=target.read_text()
anchor="        if solicitud_ensenanza(texto_comando) is not None:\n"
assert s.count(anchor)==1
block='''        anota_actor=evidencia_chat.actor_teaching(texto_comando)
        if anota_actor is not None:
            if (not anota_actor or _derivado or tiene_adjunto or
                    not isinstance(self.memoria_chat,MemoriaChat) or
                    not evidencia_chat.direct_owner_text(original_mensaje,chat_id,texto_comando,proteger_secretos)):
                self.telegram.enviar(chat_id,"No anoté la acción: necesito un relato directo, inequívoco y sin datos sensibles. Para otros recuerdos puedes escribir «Recuerda que …».")
                return
            respuesta="Anoté tu mensaje en el historial local para poder consultar quién realizó esa acción. Es tu relato, no una comprobación de que ocurrió."
            try:
                guardado=self.memoria_chat.agregar(chat_id,texto_comando,respuesta,owner_text=True)
            except (OSError,historial_guard.HistorialError):
                guardado=False
            if guardado is not True:respuesta="No pude confirmar el guardado de tu mensaje. No sustituiré el historial."
            self.telegram.enviar(chat_id,respuesta)
            return
'''
target.write_text(s.replace(anchor,block+anchor))
candidate=code(new)
assert set(candidate)==set(m["new"])
assert {n for n in candidate if candidate[n]!=m["new"][n]}=={"luna_evidencia_chat.py","telegram_luna.py","test_luna_actor_evidence_qa.py"}
assert code(old)==m["old"]
print("ACTOR_TEACHING_MAP",json.dumps({n:candidate[n] for n in ["luna_evidencia_chat.py","telegram_luna.py","test_luna_actor_evidence_qa.py"]},sort_keys=True),flush=True)
