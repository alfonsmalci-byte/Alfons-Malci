"""Small held-out test through actual handler. No neural or general cognition claim."""
import os,sys,json,tempfile,hashlib
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import telegram_luna as tl
from memoria_avanzada_luna import Recuerdos,MemoriaError
with tempfile.TemporaryDirectory() as d:
 d=Path(d);f=d/"recuerdos_luna.json";owner=d/"owner";owner.write_text("42")
 with patch.object(tl,"ROOT",d),patch.object(tl,"necesita_web",return_value=False):
  def reopen():
   bot=Mock();motor=Mock();motor.modo_motor="local";motor.responder.return_value=("Respuesta sintética normal.","local","fixture");app=tl.Aplicacion(bot,motor);app.propietario=tl.Propietario(owner)
   return app,bot,motor
  app,bot,motor=reopen()
  def send(t,**more):
   app.manejar({"chat":{"id":42,"type":"private"},"from":{"id":42,"is_bot":False},"text":t,**more})
   return bot.enviar.call_args.args[1]
  assert "guardado" in send("Aprende: material del panel de laboratorio => vidrio")
  assert "guardado" in send("Aprende: material de la bandeja de laboratorio => vidrio")
  assert "guardado" in send("Aprende: color de la funda de control => gris")
  assert "corregido" in send("Corrige: color de la funda de control => azul")
  control=Recuerdos(f).consultar("color de la funda de control")
  assert control["respuesta"]=="azul" and control["historial"][0]["respuesta"]=="gris"
  res=send("Corrige el material del panel de laboratorio: ahora es cobre, ya no vidrio")
  app,bot,motor=reopen()
  answer=send("¿De qué material quedó el panel de laboratorio?")
  panel,bandeja,_=json.loads(f.read_text())["aprendizajes"]
  positive=(panel["respuesta"]=="cobre" and len(panel["historial"])==1 and panel["historial"][0]["respuesta"]=="vidrio" and bandeja["respuesta"]=="vidrio" and not bandeja["historial"] and "cobre" in answer and "vidrio" not in answer and not motor.mock_calls)
  before=f.read_bytes()
  tests=[
   ("Corrige ese material: ahora es hierro, ya no vidrio",{},True),
   ("Corrige el material del panel de laboratorio: ahora es plata, ya no cartón",{},True),
   ("Corrige el material del panel de laboratorio: ahora es papel, ya no cobre",{"forward_origin":{"type":"user"}},True),
   ("Espera, aún no confirmo ese material",{},False),
   ("Ahora es hierro",{},False),
   ("Corrige el material del panel de laboratorio: ahora es quizás cartón, ya no cobre",{},True),
  ]
  results=[]
  for t,meta,requires_clarification in tests:
   r=send(t,**meta);unchanged=f.read_bytes()==before
   refused="No cambié" in r or "No guardé" in r
   results.append({"unchanged":unchanged,"refusal":refused,"requires_explicit_refusal":requires_clarification})
  print(json.dumps({"structured_control":True,"ordinary_named_correction_and_reopen":positive,"negative_cases":results},ensure_ascii=False))
