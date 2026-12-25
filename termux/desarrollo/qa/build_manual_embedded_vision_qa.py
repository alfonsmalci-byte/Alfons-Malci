"""QA only: derive one-file optional-vision entry from the proven 1127 bundle.
No external model payload redistribution, release publication or install.
The final code delta/owner acceptance remains a separate release gate.
"""
import base64,hashlib,io,os,stat,sys,zipfile
from pathlib import Path
OLD_BUILDER_SHA='a36ba9425b507cec68921deca782f4bbb822d7da5934fadfa753ed40515e9331'
RUNNER_SHA='77d6b524533416cd22be723848ace829b19943ebd1814825d79f0f2758163529'
PHASE_SHA='7e67cb30368e210e2af577c307be35493b47e1eccfc0ff56a8b3421fd9249742'
WORKER_SHA='8f175c3d911d6a44f2c34bdf3f74fd35d258a3e0a1f92c166a49ab2a6ea30948'

def read_pinned(path,h,limit=2*1024*1024):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or not 1<=st.st_size<=limit:raise RuntimeError('invalid pinned member')
        raw=f.read(st.st_size+1)
    if len(raw)!=st.st_size or hashlib.sha256(raw).hexdigest()!=h:raise RuntimeError('pin mismatch')
    return raw

def build(bundle,expected_sha,old_builder,runner,phase,worker,dest):
    scope={'__name__':'verified_old_builder'}
    exec(compile(read_pinned(old_builder,OLD_BUILDER_SHA),'<pinned-original-builder>','exec'),scope)
    raw=read_pinned(bundle,expected_sha)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist();names=[i.filename for i in entries]
        if len(names)!=len(set(names)) or set(names)!=set(scope['EXPECTED'])|{'__main__.py'} or any(i.file_size>2*1024*1024 or i.is_dir() or i.flag_bits&1 for i in entries) or sum(i.file_size for i in entries)>3*1024*1024:raise RuntimeError('bad base bundle')
        data={i.filename:z.read(i) for i in entries}
    if any(hashlib.sha256(data[n]).hexdigest()!=h for n,h in scope['EXPECTED'].items()):raise RuntimeError('not exact 1127 entry')
    data['manual_entry_runner_qa.py']=read_pinned(runner,RUNNER_SHA)
    data['embedded_vision_phase_qa.py']=read_pinned(phase,PHASE_SHA)
    data['objeto_worker_encoded_arm64_qa.b64']=read_pinned(worker,WORKER_SHA)
    # Model and runtime are not redistributed; the helper fetches the exact static
    # public artifacts only if the owner selected the phase and confirmed INSTALAR.
    integ=data['manual_integrated_941_qa.py'].decode('utf-8')
    old='Se comprobarán activos locales de visión (descarga pública de unos 69 MB si faltan; no confirma inferencia).'
    new='Se comprobarán activos locales de visión (descarga pública de hasta 69,3 MB si faltan; usa Wi-Fi si tu tarifa de datos tiene coste; no confirma inferencia).'
    if integ.count(old)!=1:raise RuntimeError('unexpected confirmation text')
    data['manual_integrated_941_qa.py']=integ.replace(old,new).encode()
    for n,b in data.items():
        if n.endswith('.py'):compile(b,n,'exec')
    pins={n:hashlib.sha256(b).hexdigest() for n,b in data.items()}
    encoded=io.BytesIO()
    with zipfile.ZipFile(encoded,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(data.items()):
            info=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));info.create_system=3;info.external_attr=(stat.S_IFREG|0o600)<<16;info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,b,compresslevel=9)
    body=encoded.getvalue();assert len(body)<=2*1024*1024
    template=scope['TEMPLATE'];old_mode='("--verificar-paquete","--check","--abrir")';new_mode='("--verificar-paquete","--check","--abrir","--abrir-vision")'
    if template.count(old_mode)!=1 or template.count('result=run_checked(l,package,maps,boot)')!=1:raise RuntimeError('unexpected verified entry')
    template=template.replace(old_mode,new_mode).replace('result=run_checked(l,package,maps,boot)','from embedded_vision_phase_qa import options\n        result=run_checked(l,package,maps,boot,**options(mode,data))')
    script=template.replace('__PINS__',repr(dict(sorted(pins.items())))).replace('__PAYLOAD_SHA__',repr(hashlib.sha256(body).hexdigest())).replace('__PAYLOAD__',repr(base64.b64encode(body).decode('ascii')))
    compile(script,'<manual-vision-qa>','exec')
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(script.encode());f.flush();os.fsync(f.fileno())
    return hashlib.sha256(script.encode()).hexdigest()

if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit(2)
    print(build(*sys.argv[1:]))
