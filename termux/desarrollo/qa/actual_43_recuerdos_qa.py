"""Actual old and new Recuerdos code, same data file, synthetic inputs."""
from pathlib import Path
import tempfile,subprocess,sys,json,hashlib
lab=Path(__file__).resolve().parent
old=lab/"exact43";new=lab/"quietQA"
with tempfile.TemporaryDirectory() as temp:
    file=Path(temp)/"recuerdos_luna.json"
    def run(root,body):
        script="from pathlib import Path; import sys,json; from memoria_avanzada_luna import Recuerdos; r=Recuerdos(Path(sys.argv[1])); "+body
        p=subprocess.run([sys.executable,"-c",script,str(file)],cwd=root,capture_output=True,text=True,timeout=10)
        assert p.returncode==0,p.stderr
    run(old,"r.recordar('Nota anterior'); r.aprender('tono de prueba','azul')")
    run(new,"assert r.listar()==['Nota anterior']; assert r.consultar('tono de prueba')['respuesta']=='azul'; r.recordar('Nota nueva'); r.aprender('tono de prueba','verde')")
    run(old,"assert r.listar()==['Nota anterior','Nota nueva']; assert r.consultar('tono de prueba')['respuesta']=='verde'; r.recordar('Nota del retorno'); r.aprender('tono de prueba','rojo')")
    run(new,"assert r.listar()==['Nota anterior','Nota nueva','Nota del retorno']; x=r.consultar('tono de prueba'); assert x['respuesta']=='rojo' and [i['respuesta'] for i in x['historial']]==['azul','verde']")
    d=json.loads(file.read_bytes());assert d["version"]==1 and file.stat().st_mode&0o777==0o600
    print("ACTUAL_43_RECUIDOS_ROLLBACK_3_NOTES_2_CORRECTIONS_PRESERVED")
