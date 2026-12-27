"""Disposable exact-source install/rollback; real Tesseract and runit; no real Telegram."""
import difflib, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from provision_ocr_qa import provision_ocr,check
lab=Path(sys.argv[1]).resolve(); source=lab/"quietQA"; old=lab/"exact43"
public=lab/"public-ocr"; olddata=public/"termux"; model=(public/"eng.traineddata").read_bytes()
license_text=(public/"LICENSE.txt").read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def mapping(root):return {p.name:sha(p.read_bytes()) for p in root.glob("*.py")}
def normal(p):return p.read_text().rstrip("\n")+"\n"
def norm_map(root):return {p.name:sha(normal(p).encode()) for p in root.glob("*.py")}
# The cumulative candidate was independently pinned before changing two modules.
mf=Path(sys.argv[2]); assert sha(mf.read_bytes())=="5754142b8b583532a988a3a5735822e07f7ab2cc957ce772bbb28e8ab39b06b8"
j=json.loads(mf.read_bytes());expected={**j["new"]["product"],**j["new"]["test_fixture"]}
actual=mapping(source)
pins={"luna_herramientas_v10.py":"bc4c0c0bc376cec81fc3b2bb017ba329d941e07560dbeff6cd4a4b92ca152767","luna_ocr.py":"365bc0cb95e046d3b50c32457907dd42f449fef2baab820fff76526684971fcd"}
fixture={"test_automejora_luna.py":"51501763b042b3dea24990b1818e18c056e39e504f9a9e051b3cadf9d4fd5fae"}
assert len(expected)==204 and actual==dict(expected,**pins,**fixture)
base_map=mapping(old);assert len(base_map)==112
print("INTEGRATED_204_EXACT_TWO_PRODUCT_DELTAS_AND_ONE_PERMISSION_FIXTURE",json.dumps(dict(pins,**fixture)),flush=True)
# Prepare the same literal delta format the installed .43 motor accepts.
delta={}
for p in sorted(source.glob("*.py")):
    q=old/p.name;b=normal(p)
    if q.exists():
        a=normal(q)
        if a==b:continue
        assert p.name not in ("luna_actualizador_motor.py","luna_canal_entrega.py")
        left,right=a.splitlines(keepends=True),b.splitlines(keepends=True)
        edit=[(i,k,"".join(right[l:m])) for tag,i,k,l,m in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if tag!="equal"]
        delta[p.name]={"base":sha(a.encode()),"final":sha(b.encode()),"ediciones":edit}
    else:delta[p.name]={"base":None,"final":sha(b.encode()),"nuevo":b}
package="BASES = "+repr({sha(normal(old/"sabiduria_luna.py").encode()):delta})+"\n"
print("INTEGRATED_LITERAL_DELTA",len(delta),sha(package.encode()),flush=True)
(lab/"integrated-delta.literal").write_text(package)
# No release or device access. Baseline/installed/rolled back handlers run in
# separate interpreters with synthetic Telegram and real local Tesseract.
driver=lab/"ocr-calc-handler.py"
driver.write_text("""
import sys,hashlib
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,sys.argv[1])
import luna_auditoria_capacidades as a
import telegram_luna as t
from test_telegram_luna import _aplicacion_falsa
assert hashlib.sha256(a.imagen_ocr_prueba()).hexdigest()=='a4403c41d1f94f4767a50bea834da2ca15e522b83f744986c4eac4e23735b1a4'
fixed=sys.argv[2]=='fixed'
app=_aplicacion_falsa(Mock());app.memoria_chat=Mock()
with patch.object(t,'ROOT',Path(sys.argv[1])):
    app.manejar({'chat':{'id':1,'type':'private'},'from':{'id':1,'is_bot':False},'text':'/calcular (1/3)*3'})
out=app.telegram.enviados[-1][1]
assert out.strip() == ('Resultado local: 1' if fixed else 'Resultado local: 0.9999999999999999999999999999'),repr(out)
app.motor.responder.assert_not_called()
for mode in ('auto','linea'):
    if fixed:
        assert 'reconoció LUNA' in a._ocr_prueba(mode)
    else:
        try:a._ocr_prueba(mode)
        except AssertionError as ex:assert 'LLINH' in str(ex)
        else:raise AssertionError('old OCR unexpectedly passed')
print('ACTUAL_HANDLER_AND_OCR_'+sys.argv[2].upper()+'_PASS',flush=True)
""")
def probe(root,fixed):
    env=dict(os.environ,TESSDATA_PREFIX=str(olddata),PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable,"-B","-I",str(driver),str(root),"fixed" if fixed else "old"],env=env,check=True,timeout=60)
# Verify asset failure never overwrites unknown data, including symlinks.
with tempfile.TemporaryDirectory(dir=lab) as x:
    r=Path(x);d=r/"ocr-data";d.mkdir();f=d/"eng.traineddata";f.write_bytes(b"existing")
    try:provision_ocr(r,model,license_text)
    except RuntimeError:pass
    else:raise AssertionError("unknown existing assets accepted")
    assert f.read_bytes()==b"existing"
with tempfile.TemporaryDirectory(dir=lab) as x:
    r=Path(x)
    try:provision_ocr(r,b"X"*len(model),license_text)
    except (ValueError,RuntimeError):pass
    else:raise AssertionError("tampered model accepted")
    assert not (r/"ocr-data").exists() and not list(r.iterdir())
print("OCR_ASSET_TAMPER_AND_EXISTING_FILE_PRESERVATION_PASS",flush=True)
root=lab/"home"/"luna"
assert not root.exists();shutil.copytree(old,root)
# Separate fabricated private user data, never read any real data.
data={".env":b"# synthetic only\n","memoria_telegram.json":b'{"1":[{"role":"user","content":"synthetic"}]}',"modelo-prueba.gguf":b"synthetic durable bytes"}
for n,b in data.items():(root/n).write_bytes(b)
assert mapping(root)==base_map
probe(root,False)
# This is the verified-installation asset hook before the same code transaction;
# it is harmless to the old code on abort and retained for retry. Cached public
# model is not a user file and must never overwrite any existing target.
assert provision_ocr(root,model,license_text)=="prepared_verified"
assert provision_ocr(root,model,license_text)=="already_verified"
assert check(root/"ocr-data")
assert mapping(root)==base_map
probe(root,False)
services=lab/"services";services.mkdir();os.environ["SVDIR"]=str(services)
procs=[]
try:
    for name in ("luna-telegram","luna-automejora"):
        g=services/name;g.mkdir();run=g/"run";run.write_text("#!/bin/sh\nexec /bin/sleep 600\n");run.chmod(0o700)
        procs.append((name,subprocess.Popen(["runsv",str(g)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)))
    for _ in range(60):
        if all(subprocess.run(["sv","status",n],capture_output=True,text=True).stdout.startswith("run:") for n,p in procs):break
        time.sleep(.2)
    else:raise RuntimeError("real runit not ready")
    spec=importlib.util.spec_from_file_location("motor_exact",root/"luna_actualizador_motor.py")
    motor=importlib.util.module_from_spec(spec);spec.loader.exec_module(motor)
    motor.aplicar(root,package,"8.0.44")
    assert norm_map(root)==norm_map(source)
    assert all((root/n).read_bytes()==b for n,b in data.items())
    assert check(root/"ocr-data")
    assert not (root/".luna_transaccion_actualizacion.json").exists()
    probe(root,True)
    print("ORIGINAL_MOTOR_REAL_RUNIT_APPLIED_AND_SEALED_PASS",flush=True)
    # Exercise original recovery implementation using its actual backup.
    backup=list((lab/"home").glob("luna-respaldo-auto-*"))
    assert len(backup)==1
    motor.restaurar(root,{"backup":str(backup[0]),"archivos":list(delta),"objetivo":"8.0.44"})
    assert norm_map(root)==norm_map(old)
    assert all((root/n).read_bytes()==b for n,b in data.items())
    assert check(root/"ocr-data")
    probe(root,False)
    print("ORIGINAL_MOTOR_ROLLBACK_DATA_AND_MODEL_CACHE_PRESERVED_PASS",flush=True)
finally:
    for n,p in procs:
        subprocess.run(["sv","exit",n],capture_output=True,timeout=10)
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=10)
assert mapping(source)==actual and mapping(old)==base_map
print("INTEGRATED_INSTALL_AND_ROLLBACK_HOST_QA_NO_PHONE_NO_RELEASE",flush=True)
