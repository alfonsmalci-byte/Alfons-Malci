"""Old exact .43 and candidate use same legacy Recuerdos data under isolated HOME."""
from pathlib import Path
import tempfile,subprocess,sys,json
lab=Path(__file__).resolve().parent
old=lab/"exact43";new=lab/"quietQA"
with tempfile.TemporaryDirectory() as t:
 file=Path(t)/"recuerdos_luna.json"
 def run(root,body):
  script="from pathlib import Path; import sys; from memoria_avanzada_luna import Recuerdos; r=Recuerdos(Path(sys.argv[1])); "+body
  p=subprocess.run([sys.executable,"-c",script,str(file)],cwd=root,capture_output=True,text=True,timeout=10)
  assert p.returncode==0,p.stderr
 run(old,"r.aprender('material del panel','madera'); r.recordar('nota anterior')")
 run(new,"assert r.corregir_campo('el material del panel','madera','aluminio')=='corregido'")
 run(old,"assert r.consultar('material del panel')['respuesta']=='aluminio'; r.aprender('material del panel','cobre'); r.recordar('nota del retorno')")
 run(new,"a=r.recuperar_campo('el material del panel')[0]; assert a['respuesta']=='cobre' and [i['respuesta'] for i in a['historial']]==['madera','aluminio']; assert r.listar()==['nota anterior','nota del retorno']")
 assert json.loads(file.read_text())["version"]==1
 print("ACTUAL_43_NATURAL_CORRECTION_ROLLBACK_2_VERSIONS_PRESERVED")
