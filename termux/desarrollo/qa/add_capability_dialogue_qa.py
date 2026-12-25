"""QA: exact 1144 -> local capability guide, no external inference or tool execution."""
import hashlib,json
from pathlib import Path
root=Path(__file__).parent;new=root/"quietQA";old=root/"exact43"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def code(p):return {x.name:sha(x) for x in sorted(p.glob("*.py"))}
p=root/"manual_1144_installed_maps.json";assert sha(p)=="89c5eed6960ef0ec3c22000882c51045b25c1d2cf33a65d0de5e7f86b3ac8f68"
m=json.loads(p.read_text());assert code(new)==m["new"] and code(old)==m["old"]
for n,digest in (("luna_capacidades_dialogo.py","c3aaad63927d72830f3958c4fb017ba81a391f2e875014380c004596bc1de342"),("test_luna_capacidades_dialogo_qa.py","e2e2687d1634076420da8e82feed1e1c2d4032b20b8b8b9d7514baa60ec41155")):
    p=root/n;assert sha(p)==digest
    assert not (new/n).exists();(new/n).write_bytes(p.read_bytes())
target=new/"telegram_luna.py";assert sha(target)=="88ebf173c516a9975021fcbb4c4b6855757a8e836c1e8fbe8b1f2c368f455b19"
s=target.read_text();anchor="            consulta_actor=evidencia_chat.actor_question(texto_comando)\n"
assert s.count(anchor)==1
block='''            import luna_capacidades_dialogo as consulta_capacidad
            tipo_capacidad=consulta_capacidad.intent(texto_comando)
            if tipo_capacidad is not None and isinstance(self.memoria_chat,MemoriaChat):
                if _derivado or not evidencia_chat.direct_owner_text(original_mensaje,chat_id,texto_comando,proteger_secretos):
                    self.telegram.enviar(chat_id,"No pude comprobar que la consulta llegara directamente de tu cuenta.")
                    return
                try:
                    previa=None
                    if tipo_capacidad!="comparacion":
                        ultima=historial_guard.latest_user(self.memoria_chat.ruta,chat_id)
                        if (ultima and ultima[0].get("origin")=="owner_text" and
                                evidencia_chat.plain_evidence(ultima[0].get("content"),proteger_secretos)):
                            previa=ultima[0]["content"]
                    salida=consulta_capacidad.reply(texto_comando,previa)
                except (OSError,historial_guard.HistorialError):
                    self.telegram.enviar(chat_id,"No pude comprobar el contexto guardado. Dime si te refieres al OCR o al detector; no modificaré tus datos.")
                    return
                if salida is not None:
                    try:
                        guardado=self.memoria_chat.agregar(chat_id,texto_comando,salida,owner_text=True)
                    except (OSError,historial_guard.HistorialError):
                        guardado=False
                    if guardado is not True:salida+=" No pude confirmar conservar esta respuesta en el historial."
                    self.telegram.enviar(chat_id,salida)
                    return
'''
target.write_text(s.replace(anchor,block+anchor))
candidate=code(new)
assert set(candidate)-set(m["new"])=={"luna_capacidades_dialogo.py","test_luna_capacidades_dialogo_qa.py"}
assert {n for n in m["new"] if candidate[n]!=m["new"][n]}=={"telegram_luna.py"}
assert code(old)==m["old"]
print("CAPABILITY_DIALOGUE_MAP",json.dumps({n:candidate[n] for n in ["telegram_luna.py","luna_capacidades_dialogo.py","test_luna_capacidades_dialogo_qa.py"]},sort_keys=True),flush=True)
