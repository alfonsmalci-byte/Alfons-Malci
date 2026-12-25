"""QA only: add bounded reported actor attribution to exact retained 1127."""
import hashlib,json,subprocess
from pathlib import Path
root=Path(__file__).parent;new=root/"quietQA";old=root/"exact43"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def code(p):return {x.name:sha(x) for x in sorted(p.glob("*.py"))}
mfile=root/"manual_1127_installed_maps.json"
assert sha(mfile)=="9eb9f40938e58af23d886e65295fec58f9aec5dace31d7c37abf2e27539d1662"
m=json.loads(mfile.read_text())
assert code(old)==m["old"] and code(new)==m["new"]
patch=root/"actor-evidence-1127-QA.patch"
assert sha(patch)=="3563498a4afa1bf61724aff8ebbc7688308d1f46b7dafad6061f32ff42d814a1"
with patch.open("rb") as f:subprocess.run(["patch","-p1"],cwd=new,stdin=f,check=True)
assert sha(new/"luna_evidencia_chat.py")=="04721dda14d230c094e6d0ef2943fe58a1a5938703039d5047bdf15bd1914025"
target=new/"telegram_luna.py"
assert sha(target)=="1cf1f79d55c7777836232c0f4b25b358236f59aae7b86c309db02969d4bfce74"
s=target.read_text()
anchor="            tema_literal=evidencia_chat.literal_topic(texto_comando)\n"
assert s.count(anchor)==1
block='''            consulta_actor=evidencia_chat.actor_question(texto_comando)
            if consulta_actor is not None and isinstance(self.memoria_chat,MemoriaChat):
                if _derivado or not evidencia_chat.direct_owner_text(original_mensaje,chat_id,texto_comando,proteger_secretos):
                    self.telegram.enviar(chat_id,"No pude comprobar que la consulta llegara directamente de tu cuenta.")
                    return
                from luna_ingreso_privado import ReceiptError
                try:
                    filas=historial_guard.evidence_rows(self.memoria_chat.ruta,chat_id)
                    vault=self._ingresos_no_contestados()
                    pendientes=vault.read(chat_id) if vault.configured() else None
                    salida=evidencia_chat.actor_reply(filas,consulta_actor,proteger_secretos,
                        unanswered=evidencia_chat.unanswered_rows(pendientes or ()))
                except (OSError,ReceiptError,MemoriaError,historial_guard.HistorialError):
                    salida="No pude comprobar el historial y su procedencia. No atribuiré esa acción ni modificaré recuerdos."
                if salida is not None:
                    self.telegram.enviar(chat_id,salida)
                    return
'''
target.write_text(s.replace(anchor,block+anchor))
test=root/"test_luna_actor_evidence_qa.py"
assert sha(test)=="00fe51b05dc20807ada97e016ff4c46d7dea995cae8bdecbf3d83cc9a01a26ce"
dest=new/test.name
assert not dest.exists()
dest.write_bytes(test.read_bytes())
candidate=code(new)
assert set(candidate)-set(m["new"])=={test.name}
assert {n for n in m["new"] if candidate[n]!=m["new"][n]}=={"luna_evidencia_chat.py","telegram_luna.py"}
assert code(old)==m["old"]
print("ACTOR_CANDIDATE_MAP",json.dumps({n:candidate[n] for n in ["luna_evidencia_chat.py","telegram_luna.py",test.name]},sort_keys=True),flush=True)
