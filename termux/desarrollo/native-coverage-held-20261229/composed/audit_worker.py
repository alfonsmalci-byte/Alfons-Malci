"""Private QA. Actual old launcher and audit function, lab process and files only."""
import os,sys,stat,subprocess,fcntl,json,hashlib,time,tempfile,zipfile,contextlib,pathlib
from pathlib import Path
OLD_PIN='2c9be1064a3bab4ae9318a984014b8aa414c405111010493fb9edafbdfb2a814'
NEW_PIN='ec10c8042421c634232197a6264d7e91f1a627062d8ef565d6abd5d327ec349e'
AUDIT_PIN='823afe6ecea28ab8abd7600816bc1741f56acf179c1ecc01879f2d18efa58532'
MEJORA_PIN='bec92af46b8d2ca485592d1a211d8a7569f3edad69a05a46f9922928c6dd37f4'
NAMES=('.luna_canal.lock','.luna_automejora.lock','.luna_telegram.lock','.luna_auditoria.lock')
def sha(b):return hashlib.sha256(b).hexdigest()
def wait_file(p,child=None):
    until=time.monotonic()+(60 if "LUNA_QA_APP_PREFIX" in os.environ else 15)
    while not p.is_file():
        if child is not None and child.poll() is not None:raise AssertionError(('early child exit',child.returncode))
        assert time.monotonic()<until,p.name
        time.sleep(.015)
def deny(event,args):
    if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):
        raise OSError('blocked external operation in lab')
def leaf(root,mode):
    assert Path.home()==root and root.name.startswith('luna-old-normal-home.')
    sys.addaudithook(deny);sys.path.insert(0,str(root))
    import luna_auditoria_capacidades as a
    assert sha(Path(a.__file__).read_bytes())==AUDIT_PIN and a.NUCLEO_VERSION=='8.0.43'
    # Capture audit state transitions without preventing real writes.
    original=a.guardar
    def guardar(r,d):
        original(r,d)
        with (root/'audit-transitions.jsonl').open('a') as f:f.write(json.dumps({'version':d['version'],'estado':d['estado']})+'\n')
    a.guardar=guardar
    # Only the real offline calculation case; block its body at a precise point.
    calc=a.calculo
    def busy_case(p):
        (root/'entered').touch()
        wait_file(root/'continue')
        return calc(p)
    a.CASOS=[('Cálculo y lógica','local',busy_case if mode=='active' else calc)]
    if mode=='late':
        (root/'ready-before-lock').touch()
        wait_file(root/'continue')
    # Real default-case path (including version checks), no notifications.
    assert a.ejecutar(root,notificar=False)=='terminada'
    if mode in ('active','late'):
        r=json.loads((root/a.ARCHIVO).read_text());assert r['casos'][0]['estado']=='ok'
    print('CHILD',mode,'PASS',flush=True)
def launcher(root,mode):
    assert Path.home()==root and root.name.startswith('luna-old-normal-home.')
    sys.path.insert(0,str(root))
    import luna_auditoria_capacidades as a,luna_mejora_continua as m
    assert sha(Path(a.__file__).read_bytes())==AUDIT_PIN and sha(Path(m.__file__).read_bytes())==MEJORA_PIN
    real=subprocess.Popen;children=[]
    argv=[sys.executable,'-I','-S','-B',__file__,'leaf',str(root),mode]
    def gate(event,args):
        if event=='subprocess.Popen':
            assert not children and args[0]==sys.executable and args[1]==argv and Path(args[2])==root
        elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):
            raise OSError('blocked external operation in lab')
    sys.addaudithook(gate)
    # Only allow actual old launcher Popen, with instrumented interpreter entry for offline fixture.
    def spawn(args,**kw):
        assert args==[sys.executable,str(root/'luna_auditoria_capacidades.py')]
        assert kw==dict(cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        child=real(argv,cwd=root,start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        children.append(child);(root/'child-pid').write_text(str(child.pid));return child
    a.subprocess.Popen=spawn
    # The report is synthetic; actual coordinator's launch is not.
    result=m.ciclo(root,{'ok':True,'version_luna':'8.0.43','pendientes':[],'reparaciones':[]})
    assert len(children)==1 and 'iniciada en segundo plano' in result['estado'],result
    child=children[0]
    try:
        out,err=child.communicate(timeout=90 if "LUNA_QA_APP_PREFIX" in os.environ else 30);assert child.returncode==0,(out,err);print(out,flush=True)
    finally:
        if child.poll() is None:child.terminate();child.communicate(timeout=5)
if __name__=='__main__':
    if sys.argv[1]=='leaf':leaf(Path(sys.argv[2]),sys.argv[3])
    elif sys.argv[1]=='launcher':launcher(Path(sys.argv[2]),sys.argv[3])
    else:raise SystemExit('QA entry only')
