"""Narrow synthetic-only checker contrast; no owner files."""
import contextlib,fcntl,hashlib,importlib.util,json,os,pathlib,shutil,stat,sys,tempfile,subprocess
from unittest.mock import patch
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
B=Path(__file__).parent
assert len(sys.argv)==2
SEED=Path(sys.argv[1]).resolve(strict=True)
def load(name,path,pin):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==pin
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
p=load('prov2',B/'luna-procedencia-compatibilidad-readonly-v2.py','17cfe7f7a9fccacaf24c5e744722c172ecfaceb59a5f77957b08e8f1fca1f879')
v1=load('prov1',B/'provenance-v1-original.py','eddb7cea599b7f4d6d689b6fe89eb30f26ed17dc5940bd5f5b62e729aa9c4612')
prior=load('prior_v2',B/'prior-v2-original.py','fba1c28f1fab4d25823097245a5d8374ae3ded222f2aefc4f290660277f7571f')
PUBLIC=(B/'public-test-puente.py').read_bytes();assert hashlib.sha256(PUBLIC).hexdigest()=='b440638c6340bcc98e00a2781e4358eba4b018b23873505f0fb0d2d344852ec3'
CAND='luna_actualizar.sh';SECRET=b'#!/bin/sh\n# PRIVATE_SYNTHETIC_SECRET_MARKER\nfalse\n';DIGEST=hashlib.sha256(SECRET).hexdigest()
@contextlib.contextmanager
def setup(name=CAND):
    with tempfile.TemporaryDirectory(prefix='luna-provenance-v2-') as tmp:
        root=Path(tmp)/'luna';shutil.copytree(SEED,root);seal=root/'.luna_last_good';manifest=seal/'manifest.json';data=json.loads(manifest.read_bytes())
        for old,new,raw in [('test_fixture_side_effect.py','test_puente_luna.py',PUBLIC),('fixture_only.sh',name,SECRET)]:
            for path in (root,seal):
                f=path/old;mode=stat.S_IMODE(f.stat().st_mode);f.unlink();(path/new).write_bytes(raw);(path/new).chmod(mode)
            data['files'].pop(old);data['files'][new]=hashlib.sha256(raw).hexdigest()
        manifest.write_text(json.dumps(data,sort_keys=True));manifest.chmod(0o600)
        yield root,seal,manifest,data

def run(root,block_name=None,hook=None):
    names=[];dirs=[];real_hash=p.hash_only;real_dir=p.open_dir
    def limited(fd,n,budget):
        assert '/' not in n and n!=block_name,(n,block_name)
        names.append(n);out=real_hash(fd,n,budget)
        if hook:hook(n)
        return out
    def bounded(name,parent=None):
        assert (parent is None and Path(name)==root) or (parent is not None and name=='.luna_last_good')
        dirs.append(name);return real_dir(name,parent)
    with patch.object(p,'hash_only',limited),patch.object(p,'open_dir',bounded):
        try:out='\n'.join(p.examine(root))
        except (OSError,ValueError,TypeError,RecursionError,AttributeError):out='CONTROL=NO_COMPROBADO CANDIDATO_SH=OPACO NO_SE_MODIFICO_NADA'
    assert len(dirs)<=2 and 'PRIVATE_SYNTHETIC_SECRET_MARKER' not in out and str(root) not in out
    return out,names
with setup() as (root,seal,m,data):
    old='\n'.join(v1.examine(root));assert CAND not in old and DIGEST not in old
    out,names=run(root);assert 'CANDIDATO_SH='+CAND+':'+DIGEST in out,out
    assert out=='\n'.join(prior.examine(root))
    print('EXACT_PREVIOUS_OUTPUT_PARITY_NOSITE_PASS')
    assert len(names)==246 and names.count(CAND)==2 and len(set(names))==123
    assert 'NO_CERTIFICA_SELLO_RECURSIVO' in out and 'SOMBRA=0' in out and 'COLISIONES=0' in out and 'MAPA_VIVO=PARCIAL' not in out
    assert all(n+' V=BASE_' in out and ' C=BASE_' in out for n in p.CATALOG)
    print('V1_OPAQUE_V2_ONE_SAFE_SHELL_PASS',len(set(names)))
for n in ('luna_token.sh','luna_persona.sh','alfons_private.sh','luna_configuracion_correo.sh','luna_foo_bar.sh'):
    with setup(n) as (root,seal,m,data):
        out,names=run(root,block_name=n);assert 'CANDIDATO_SH=OPACO' in out and n not in out and DIGEST not in out and len(names)==244
print('PRIVATE_OR_ARBITRARY_BASENAME_NEVER_OPENED_PASS 5')
for which in ('live','seal','symlink','hardlink','mode','pending','busy','shadow','manifest_mutation','unlisted','collision','extra_py'):
    with setup() as (root,seal,m,data):
        hook=None;lock=None;block_name=CAND
        if which=='live':(root/CAND).write_bytes(b'changed');block_name=None
        elif which=='seal':(seal/CAND).write_bytes(b'changed');block_name=None
        elif which=='symlink':(root/CAND).unlink();(root/CAND).symlink_to(root/'.env');block_name=None
        elif which=='hardlink':(root/CAND).unlink();os.link(seal/CAND,root/CAND);block_name=None
        elif which=='mode':(root/CAND).chmod(0o666);block_name=None
        elif which=='pending':(root/'.luna_transaccion_actualizacion.json').write_text('OWNER_SYNTHETIC_SECRET')
        elif which=='busy':lock=os.open(root/'.luna_canal.lock',os.O_RDONLY);fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        elif which=='shadow':(root/'requests').mkdir()
        elif which=='manifest_mutation':
            block_name=None
            def hook(n):
                if n==CAND:m.write_bytes(m.read_bytes()+b' ')
        elif which=='unlisted':data['files'].pop(CAND);data['files']['nested/opaque.sh']=DIGEST;m.write_text(json.dumps(data))
        elif which=='collision':
            old='test_puente_luna.py';new=next(n for n in p.TARGET_ADDED if n not in data['files'])
            for path in (root,seal):(path/old).rename(path/new)
            data['files'][new]=data['files'].pop(old);m.write_text(json.dumps(data))
        elif which=='extra_py':
            old='test_puente_luna.py';new='luna_personal.py'
            for path in (root,seal):(path/old).rename(path/new)
            data['files'][new]=data['files'].pop(old);m.write_text(json.dumps(data))
        try:
            out,names=run(root,block_name=block_name,hook=hook)
            assert 'CANDIDATO_SH=OPACO' in out and CAND not in out and DIGEST not in out,which
            if which=='collision':assert 'COLISIONES=1' in out and 'COLISIONES_DESTINO='+new+':NO_LEIDO' in out
            if which=='shadow':assert 'SOMBRA=1' in out
        finally:
            if lock is not None:os.close(lock)
print('OPAQUE_FAIL_CLOSED_CASES_PASS 12; NO_RECURSIVE_DIR_OPEN_OR_RAW_OUTPUT')

with setup() as (root,seal,m,data):
    n='gestor_keys_luna.py';raw=(root/n).read_bytes();(root/n).write_bytes(raw+b'\n')
    out,names=run(root,block_name=CAND)
    assert 'gestor_keys_luna.py V=BASE_LF2 C=BASE_LF1' in out and 'CANDIDATO_SH=OPACO' in out and 'BASE_112=NO_COINCIDE' in out
print('SEPARATE_PUBLIC_CURRENT_SEAL_LABELS_PASS')
# The only additional digest allowed: known public basename with identical
# live/seal/manifest bytes, never unknown filename or raw contents.
with setup() as (root,seal,m,data):
    n='gestor_keys_luna.py';raw=b'# PRIVATE_SYNTHETIC_KNOWN_NAME_MARKER\n';h=hashlib.sha256(raw).hexdigest()
    (root/n).write_bytes(raw);(seal/n).write_bytes(raw);data['files'][n]=h;m.write_text(json.dumps(data))
    out,names=run(root,block_name=CAND)
    assert n+' V=OTRA_'+h+' C=OTRA_'+h in out and 'PRIVATE_SYNTHETIC_KNOWN_NAME_MARKER' not in out and 'CANDIDATO_SH=OPACO' in out
    (root/n).write_bytes(raw+b'changed');other=hashlib.sha256(raw+b'changed').hexdigest()
    out,names=run(root,block_name=CAND)
    assert n+' V=NO_CATALOGADO C=NO_CATALOGADO' in out and h not in out and other not in out and 'CANDIDATO_SH=OPACO' in out
print('ONLY_MATCHED_KNOWN_BASENAME_OTHER_HASH_PASS')

# Actual CPython startup flags, with all other initial guard predicates
# synthetically true. The negative must exit before accessing any Path or
# invoking examine. No real device path, credentials or user files are used.
negative = r"""
import os,runpy,sys
assert sys.flags.isolated and not sys.flags.no_site and sys.dont_write_bytecode
module=runpy.run_path(sys.argv[1],run_name='nosite_negative')
ns=module['main'].__globals__
ns['HOME']='/synthetic/home';ns['PREFIX']='/synthetic/usr'
os.environ['HOME']=str(ns['HOME']);os.environ['PREFIX']=str(ns['PREFIX']);os.getuid=lambda:10000
assert sys.flags.isolated and sys.dont_write_bytecode and os.getuid()>=10000 and os.environ['HOME']==str(ns['HOME']) and os.environ['PREFIX']==str(ns['PREFIX'])
def fail(*a,**k):raise AssertionError('startup guard reached filesystem or probe')
ns['Path']=fail;ns['examine']=fail
assert ns['main']()==2
"""
r=subprocess.run([sys.executable,'-I','-B','-c',negative,str(B/'luna-procedencia-compatibilidad-readonly-v2.py')],capture_output=True,text=True,timeout=10)
assert r.returncode==0 and r.stdout.strip()=='TERMUX=NO_COMPROBADO' and not r.stderr,(r.returncode,r.stdout,r.stderr)
print('NO_SITE_FALSE_REJECTED_BEFORE_FILESYSTEM_PROBE_PASS')
