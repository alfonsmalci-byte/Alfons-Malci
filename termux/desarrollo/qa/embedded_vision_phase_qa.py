"""QA: explicit static vision phase inside a verified one-file installer snapshot.
No network until the existing installer has received INSTALAR. No real phone.
The ordinary entry remains vision-off. No external model APIs or dependencies.
"""
from __future__ import annotations
import hashlib,os,sys,threading,base64
from pathlib import Path
import provision_parent_guard_qa as provision
SOURCE_SHA='826cce64d25cd2db5bf2d25c9ea6d89d7674d95ea46743090cc5877648bc7ed8'
WORKER_B64_SHA='8f175c3d911d6a44f2c34bdf3f74fd35d258a3e0a1f92c166a49ab2a6ea30948'
SCRIPT_NAME='provision_parent_guard_qa.py'
WORKER_NAME='objeto_worker_encoded_arm64_qa.b64'

def fetch_from_verified_snapshot(source):
    if type(source) is not bytes or hashlib.sha256(source).hexdigest()!=SOURCE_SHA:
        raise ValueError('helper de activos no coincide')
    code=source.decode('utf-8','strict')
    if not 0<len(code.encode())<64*1024:raise ValueError('helper fuera del límite')
    compile(code,'<luna-vision-worker-verificado>','exec')
    def fetch(pin,dest):
        if threading.current_thread() is not threading.main_thread() or threading.active_count()!=1:
            raise RuntimeError('descarga requiere instalador de un hilo')
        dest=provision._stage_path(dest)
        if provision.DOWNLOAD_PINS[dest.name]!=pin:raise ValueError('activo no reconocido')
        # Same narrow environment and supervising parent guard as the existing helper.
        # Never reopen __file__ (it is a non-filesystem path in VerifiedModules).
        allowed={'PATH','LANG','LC_ALL','SSL_CERT_FILE','SSL_CERT_DIR','HTTP_PROXY','HTTPS_PROXY','NO_PROXY',
                 'http_proxy','https_proxy','no_proxy'}
        env={k:os.environ[k] for k in allowed if k in os.environ}
        env.update(HOME=str(dest.parent),TMPDIR=str(dest.parent),PYTHONDONTWRITEBYTECODE='1')
        provision.guarded_process([sys.executable,'-I','-c',code,'--internal-download',str(dest),str(os.getpid())],cwd=dest.parent,env=env)
        if not provision.verified(dest,pin,0o600):raise ValueError('descarga no verificada')
    return fetch

def options(mode,data):
    """Called by verified outer entry only. Selection never starts a download."""
    if mode=='--abrir':return {'vision_selected':False}
    if mode!='--abrir-vision':raise ValueError('modo de instalación no reconocido')
    source=data[SCRIPT_NAME];encoding=data[WORKER_NAME]
    if type(encoding) is not bytes or hashlib.sha256(encoding).hexdigest()!=WORKER_B64_SHA:
        raise ValueError('worker codificado no coincide')
    # The checked repository file is line-wrapped base64. Only ASCII whitespace
    # is removed from this exact pinned file; decode strictly.
    raw=base64.b64decode(b''.join(encoding.split()),validate=True)
    if len(raw)!=provision.WORKER.size or hashlib.sha256(raw).hexdigest()!=provision.WORKER.sha:
        raise ValueError('worker ARM64 no coincide')
    return {'vision_selected':True,'worker':raw,'fetch':fetch_from_verified_snapshot(source)}
